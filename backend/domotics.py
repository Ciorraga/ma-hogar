"""Home Assistant integration. Keep the token server-side; never return it to browsers."""
from __future__ import annotations
import ipaddress, os, re, socket, json, asyncio
from websockets.asyncio.client import connect as ws_connect
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from cryptography.fernet import Fernet, InvalidToken
from .core import DATA_DIR, connect

SUPPORTED = ('light', 'switch', 'climate', 'fan', 'cover', 'sensor', 'binary_sensor')
CONTROL = {'light': ('turn_on', 'turn_off'), 'switch': ('turn_on','turn_off'),
           'fan': ('turn_on','turn_off'), 'cover': ('open_cover','close_cover'),
           'climate': ('set_temperature','set_hvac_mode')}
KEY_FILE = DATA_DIR/'ha-secret.key'

def cipher():
    if not KEY_FILE.exists():
        # Key lives outside backups so a restored installation requires a new HA token.
        key=Fernet.generate_key()
        try:
            with KEY_FILE.open('xb') as stream:stream.write(key)
            KEY_FILE.chmod(0o600)
        except FileExistsError:pass
    return Fernet(KEY_FILE.read_bytes())

def store_config(url,token):
    with connect() as db:
        if token:
            db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                       ('ha_token',cipher().encrypt(token.encode()).decode()))
        db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',('ha_url',url))

def config():
    with connect() as db:s=dict(db.execute("SELECT key,value FROM settings WHERE key IN ('ha_url','ha_token')"))
    token=''
    if s.get('ha_token'):
        try:token=cipher().decrypt(s['ha_token'].encode()).decode()
        except (InvalidToken,ValueError):pass
    return s.get('ha_url',''),token

def local_url(url):
    """Only private/loopback destinations, no credentials, redirects, paths or public hosts."""
    try:
        p=urlsplit(url.strip());port=p.port
        if p.scheme not in ('http','https') or not p.hostname or p.username or p.password or p.query or p.fragment or p.path not in ('','/'):
            raise ValueError()
        if port is not None and not 1<=port<=65535:raise ValueError()
        host=p.hostname.strip('[]')
        try:ips=[ipaddress.ip_address(host)]
        except ValueError:
            resolved=socket.getaddrinfo(host,port or (443 if p.scheme=='https' else 80),type=socket.SOCK_STREAM)
            ips=[ipaddress.ip_address(r[4][0]) for r in resolved]
        if not ips or not all((ip.is_private or ip.is_loopback) and not (ip.is_unspecified or ip.is_multicast or ip.is_link_local) for ip in ips):raise ValueError()
        return url.strip().rstrip('/')
    except (ValueError,OSError) as exc:
        raise ValueError('Indica la URL local de Home Assistant, por ejemplo http://192.168.1.50:8123 (sin ruta).') from exc

async def request_api(path,method='GET',data=None,override=None):
    url,token=override or config()
    if not url or not token:raise ValueError('Configura la URL y el token de Home Assistant en Ajustes.')
    local_url(url)
    try:
        async with httpx.AsyncClient(timeout=10,follow_redirects=False,trust_env=False) as client:
            response=await client.request(method,url+path,json=data,
                headers={'Authorization':'Bearer '+token,'Accept':'application/json'})
        if response.status_code in (301,302,307,308):raise ValueError('Home Assistant redirige a otra URL. Indica directamente su dirección local.')
        if response.status_code==401:raise ValueError('Home Assistant ha rechazado el token.')
        if response.status_code>=400:raise ValueError('Home Assistant devolvió HTTP '+str(response.status_code))
        if len(response.content)>6_000_000:raise ValueError('La respuesta de Home Assistant es demasiado grande.')
        return response.json()
    except httpx.RequestError as exc:raise ValueError('No se puede conectar con Home Assistant desde el contenedor. Comprueba IP y puerto.') from exc

def sanitize(raw):
    entity_id=raw.get('entity_id','')
    domain=entity_id.split('.',1)[0]
    if domain not in SUPPORTED:return None
    attrs=raw.get('attributes') or {}
    fields=('friendly_name','unit_of_measurement','device_class','current_temperature',
            'temperature','min_temp','max_temp','hvac_modes','hvac_action','brightness','supported_color_modes')
    return {'entity_id':entity_id,'name':str(attrs.get('friendly_name') or entity_id)[:100],
            'domain':domain,'state':str(raw.get('state','unknown'))[:80],
            'attributes':{k:attrs[k] for k in fields if k in attrs and isinstance(attrs[k],(str,int,float,list,bool))},
            'last_changed':raw.get('last_changed')}

def selected():
    with connect() as db:return [r[0] for r in db.execute('SELECT entity_id FROM ha_entities ORDER BY entity_id')]

def is_selected(entity_id):return entity_id in selected()

async def entity_state(entity_id):
    if not re.fullmatch(r'[a-z_]+\.[a-z0-9_]+',entity_id) or not is_selected(entity_id):
        raise ValueError('Dispositivo no habilitado en ma-hogar.')
    result=sanitize(await request_api('/api/states/'+entity_id))
    if not result or result['entity_id']!=entity_id:raise ValueError('Estado del dispositivo no disponible.')
    return result

async def discover():
    raw=await request_api('/api/states')
    devices,entities=await registries()
    device_map={d['id']:d for d in devices}
    entity_map={e['entity_id']:e for e in entities}
    result=[]
    for item in raw:
        s=sanitize(item)
        if not s:continue
        entry=entity_map.get(s['entity_id'],{})
        if entry.get('disabled_by'):continue
        device_id=entry.get('device_id')
        device=device_map.get(device_id,{})
        s.update(device_id=device_id,device_name=device.get('name_by_user') or device.get('name') or 'Dispositivo',
                 entity_category=entry.get('entity_category'),hidden=bool(entry.get('hidden_by')))
        result.append(s)
    return sorted(result,key=lambda e:(e['device_name'].casefold(),e['name'].casefold()))

async def registries():
    url,token=config()
    local_url(url)
    endpoint=('wss' if url.startswith('https:') else 'ws')+url[url.index(':'):]+ '/api/websocket'
    try:
        async with asyncio.timeout(15):
            async with ws_connect(endpoint,open_timeout=10,max_size=6_000_000,proxy=None) as ws:
                hello=json.loads(await ws.recv())
                if hello.get('type')!='auth_required':raise ValueError('Respuesta WebSocket inesperada de Home Assistant.')
                await ws.send(json.dumps({'type':'auth','access_token':token}))
                if json.loads(await ws.recv()).get('type')!='auth_ok':raise ValueError('Home Assistant ha rechazado el token WebSocket.')
                results=[]
                for i,command in enumerate(('config/device_registry/list','config/entity_registry/list'),1):
                    await ws.send(json.dumps({'id':i,'type':command}))
                    reply=json.loads(await ws.recv())
                    if not reply.get('success'):raise ValueError('No se pueden consultar los registros de Home Assistant. Revisa los permisos del token.')
                    results.append(reply['result'])
                return results
    except ValueError:raise
    except Exception as exc:raise ValueError('No se pueden obtener los dispositivos por WebSocket. Comprueba conexión y permisos de Home Assistant.') from exc

async def visible():
    ids=set(selected())
    if not ids:return []
    available=await discover()
    # Existing entity selections identify their physical devices without guessing names.
    device_ids={e['device_id'] for e in available if e['entity_id'] in ids and e.get('device_id')}
    expanded=[e for e in available if e['entity_id'] in ids or e.get('device_id') in device_ids]
    with connect() as db:
        db.executemany('INSERT OR IGNORE INTO ha_entities(entity_id) VALUES(?)',[(e['entity_id'],) for e in expanded])
    return expanded

async def control(entity_id,action,value=None):
    if not re.fullmatch(r'[a-z_]+\.[a-z0-9_]+',entity_id) or not is_selected(entity_id):
        raise ValueError('Dispositivo no habilitado en ma-hogar.')
    domain=entity_id.split('.',1)[0]
    if action not in CONTROL.get(domain,()):raise ValueError('Acción no admitida para este dispositivo.')
    payload={'entity_id':entity_id}
    if action=='set_temperature':
        if not isinstance(value,(int,float)) or isinstance(value,bool) or not 5<=value<=40:
            raise ValueError('Temperatura incorrecta (5-40 °C).')
        payload['temperature']=float(value)
    elif action=='set_hvac_mode':
        if value not in ('off','heat','cool','auto','heat_cool','dry','fan_only'):
            raise ValueError('Modo de climatización no admitido.')
        payload['hvac_mode']=value
    await request_api('/api/services/'+domain+'/'+action,'POST',payload)
    return {'ok':True}
