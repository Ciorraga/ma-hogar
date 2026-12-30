"""Fuentes externas: Open-Meteo, RSS/Atom e ICS."""
from __future__ import annotations
import asyncio, hashlib, ipaddress, socket, time, urllib.parse, xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from zoneinfo import ZoneInfo
import httpx
import icalendar
import recurring_ical_events
from dateutil import parser as dtparser

TIMEOUT=14
_cache={}

def safe_https_url(url, calendar=False):
    """Reject obvious SSRF/local targets and disallow redirects."""
    p=urllib.parse.urlsplit(url)
    if p.scheme!='https' or not p.hostname or p.username or p.password or p.port not in (None,443):
        raise ValueError('Se requiere una URL HTTPS pública válida')
    host=p.hostname.lower().rstrip('.')
    if calendar and host not in ('calendar.google.com','www.google.com','calendar.googleusercontent.com'):
        raise ValueError('Utiliza la dirección iCal privada de Google Calendar')
    if host=='localhost' or host.endswith('.local') or host.endswith('.internal'):
        raise ValueError('No se admiten direcciones internas')
    try:
        resolved=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
        if not resolved or any(not ipaddress.ip_address(i[4][0]).is_global for i in resolved):
            raise ValueError('La dirección debe ser pública')
    except socket.gaierror as exc:
        raise ValueError('No se puede resolver el dominio') from exc
    return url

async def get_bytes(url, max_size=2_000_000, calendar=False):
    """Fetch a bounded HTTPS resource, validating every HTTP redirect."""
    async with httpx.AsyncClient(timeout=TIMEOUT,follow_redirects=False) as client:
        current=url
        for attempt in range(4):
            safe_https_url(current,calendar=calendar)
            async with client.stream('GET',current,headers={'User-Agent':'ma-hogar/1.0'}) as res:
                if 300<=res.status_code<400:
                    target=res.headers.get('location')
                    if not target:raise ValueError('Redirección sin destino')
                    current=urllib.parse.urljoin(current,target)
                    continue
                res.raise_for_status()
                output=bytearray()
                async for piece in res.aiter_bytes():
                    output.extend(piece)
                    if len(output)>max_size:raise ValueError('Respuesta demasiado grande')
                return bytes(output)
        raise ValueError('Demasiadas redirecciones')

async def cached_fetch(key, ttl, producer):
    current=_cache.get(key)
    if current and time.time()-current[0]<ttl:return current[1]
    try:
        result=await producer()
        _cache[key]=(time.time(),result)
        return result
    except Exception:
        if current:return {**current[1],'stale':True} if isinstance(current[1],dict) else current[1]
        raise


async def search_cities(query: str):
    """Open-Meteo Geocoding: desambiguar localidades sin aceptar coordenadas escritas por el usuario."""
    query=query.strip()
    if len(query)<2 or len(query)>100: raise ValueError('Introduce al menos dos letras de la localidad')
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        response=await client.get('https://geocoding-api.open-meteo.com/v1/search',
                                  params={'name':query,'count':8,'language':'es','format':'json'})
        response.raise_for_status()
    return [geo_place(r) for r in response.json().get('results',[]) if valid_place(r)]

def valid_place(r):
    try:
        return (int(r['id'])>0 and -90<=float(r['latitude'])<=90 and
                -180<=float(r['longitude'])<=180 and bool(r['name']))
    except (TypeError,ValueError,KeyError): return False

def geo_place(r):
    return {'geo_id':int(r['id']), 'name':str(r['name'])[:100],
            'admin1':str(r.get('admin1',''))[:120], 'country':str(r.get('country',''))[:100],
            'latitude':float(r['latitude']), 'longitude':float(r['longitude'])}

async def resolve_city(geo_id: int):
    if not 0<geo_id<2_000_000_000: raise ValueError('Localidad no válida')
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        response=await client.get('https://geocoding-api.open-meteo.com/v1/get',params={'id':geo_id})
        response.raise_for_status()
    record=response.json()
    if not valid_place(record) or int(record['id'])!=geo_id: raise ValueError('Localidad no encontrada')
    return geo_place(record)

async def weather(lat,lon,city):
    async def request():
        params={'latitude':lat,'longitude':lon,'timezone':'auto',
                'current':'temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,is_day',
                'daily':'temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code,sunrise,sunset',
                'forecast_days':7}
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            r=await client.get('https://api.open-meteo.com/v1/forecast',params=params)
            r.raise_for_status()
            d=r.json()
        return {'city':city,'current':d.get('current'), 'daily':d.get('daily'),'stale':False}
    return await cached_fetch(f'weather:{lat}:{lon}',900,request)

def _rss_val(node,names):
    for n in names:
        x=node.find(n)
        if x is not None and x.text:return ' '.join(x.text.split())
    return ''

class _FeedImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.src = None
    def handle_starttag(self, tag, attrs):
        if tag.lower() == 'img' and not self.src:
            self.src = dict(attrs).get('src')


def _public_image(url):
    if not isinstance(url, str): return None
    url = url.strip()
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ('http', 'https') or not parts.hostname or parts.username or parts.password:
        return None
    host = parts.hostname.lower().rstrip('.')
    if host == 'localhost' or host.endswith(('.local', '.internal')):
        return None
    try:
        address = ipaddress.ip_address(host)
        if not address.is_global: return None
    except ValueError: pass
    return url[:1800]


def _rss_image(item, atom=False):
    media='{http://search.yahoo.com/mrss/}'
    candidates=[]
    for tag in (media+'content', media+'thumbnail', 'enclosure'):
        for node in item.findall(tag):
            if tag == 'enclosure' and not node.attrib.get('type', '').lower().startswith('image/'):
                continue
            candidates.append(node.get('url'))
    if atom:
        for node in item.findall('{http://www.w3.org/2005/Atom}link'):
            if node.get('rel') == 'enclosure' and node.get('type','').startswith('image/'):
                candidates.append(node.get('href'))
    for tag in ('description','{http://purl.org/rss/1.0/modules/content/}encoded',
                '{http://www.w3.org/2005/Atom}summary','{http://www.w3.org/2005/Atom}content'):
        node=item.find(tag)
        if node is not None and node.text:
            parser=_FeedImageParser()
            try:parser.feed(node.text)
            except ValueError:pass
            candidates.append(parser.src)
    return next((validated for c in candidates if (validated:=_public_image(c))), None)


def parse_feed(data, name):
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():
        raise ValueError('Feed XML no permitido')
    root=ET.fromstring(data)
    result=[]
    items=root.findall('.//item')
    atom=False
    if not items:
        atom=True
        items=root.findall('.//{http://www.w3.org/2005/Atom}entry')
    for item in items[:25]:
        if atom:
            namespace='{http://www.w3.org/2005/Atom}'
            title=_rss_val(item,[namespace+'title'])
            link=next((x.get('href','') for x in item.findall(namespace+'link') if x.get('rel','alternate') in ('alternate','')), '')
            published=_rss_val(item,[namespace+'published',namespace+'updated'])
        else:
            title=_rss_val(item,['title'])
            link=_rss_val(item,['link'])
            published=_rss_val(item,['pubDate','{http://purl.org/dc/elements/1.1/}date'])
        if title and link.startswith(('https://','http://')):
            result.append({'title':title[:300], 'url':link[:1500], 'source':name,
                           'published':published[:100], 'image':_rss_image(item,atom=atom)})
    return result

async def news(sources):
    results=[]; errors=[]
    for source in sources:
        try:
            async def producer():
                data=await get_bytes(source['url'])
                return parse_feed(data,source['name'])
            articles=await cached_fetch('news:'+source['url'],1200,producer)
            results.extend(articles)
        except Exception as ex:errors.append(f"{source['name']}: {str(ex)[:120]}")
    # Avoid duplicate links across overlapping RSS sources.
    distinct={}
    for row in results:
        distinct.setdefault(row['url'].split('?')[0],row)
    def published_epoch(item):
        try:
            parsed=dtparser.parse(item.get('published',''))
            if parsed.tzinfo is None:parsed=parsed.replace(tzinfo=timezone.utc)
            return parsed.timestamp()
        except (ValueError,OverflowError,TypeError):return 0
    return {'items':sorted(distinct.values(),key=published_epoch,reverse=True)[:80], 'errors':errors}

LOCAL_TZ=ZoneInfo('Europe/Madrid')

def _local(value):
    """Hora local de casa; las horas sin zona (flotantes) se interpretan como locales."""
    return value.replace(tzinfo=LOCAL_TZ) if value.tzinfo is None else value.astimezone(LOCAL_TZ)

def _expand_ics(content,start,end):
    """Eventos que tocan [start,end]: repeticiones, excepciones y ocurrencias movidas incluidas.

    'last_day' es el último día ocupado (inclusive); en iCalendar el fin es exclusivo.
    """
    if b'BEGIN:VCALENDAR' not in content[:3000].upper():raise ValueError('No parece un archivo iCalendar')
    calendar=icalendar.Calendar.from_ical(content.decode('utf-8-sig','replace'))
    result=[]
    for item in recurring_ical_events.of(calendar,skip_bad_series=True).between(start,end+timedelta(days=1)):
        if str(item.get('STATUS','')).upper()=='CANCELLED':continue
        first,last=item.start,item.end
        all_day=not isinstance(first,datetime)
        if all_day:last_day=max(first,last-timedelta(days=1))
        else:
            first,last=_local(first),_local(last)
            last_day=max(first,last-timedelta(microseconds=1)).date()
        if last_day<start or (first if all_day else first.date())>end:continue
        result.append({'title':str(item.get('SUMMARY') or 'Sin título'),'start':first.isoformat(),
            'end':last.isoformat(),'last_day':last_day.isoformat(),'all_day':all_day,
            'location':str(item.get('LOCATION') or '')})
    return sorted(result,key=lambda e:e['start'])[:300]

def _range(from_date,to_date):
    return from_date or date.today()-timedelta(days=7), to_date or date.today()+timedelta(days=45)

def parse_ics(content,label,color,from_date=None,to_date=None):
    return [{**e,'calendar':label,'color':color} for e in _expand_ics(content,*_range(from_date,to_date))]

_expanded={}

async def calendars(sources, from_date=None,to_date=None):
    all_events=[];errors=[]
    start,end=_range(from_date,to_date)
    for source in sources:
        try:
            async def producer():return await get_bytes(source['url'],max_size=5_000_000,calendar=True)
            data=await cached_fetch('ics:'+source['url'],900,producer)
            # Expandir es costoso en una Raspberry: solo se repite si cambia el archivo o el rango.
            key=(hashlib.sha256(data).digest(),start,end)
            if key not in _expanded:
                events=await asyncio.to_thread(_expand_ics,data,start,end)
                if len(_expanded)>=64:_expanded.clear()
                _expanded[key]=events
            all_events+=[{**e,'calendar':source['label'],'color':source['color']} for e in _expanded[key]]
        except Exception as ex:errors.append(f"{source['label']}: {str(ex)[:120]}")
    # Same event imported from two subscribed calendars is shown only once when title+time agree.
    unique={}
    for e in all_events:unique.setdefault((e['title'].casefold(),e['start'][:16]),e)
    return {'items':sorted(unique.values(),key=lambda e:e['start'])[:300], 'errors':errors}
