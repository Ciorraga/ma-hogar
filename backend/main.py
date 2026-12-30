"""ma-hogar: web y API en el mismo proceso, sin servicios auxiliares."""
from __future__ import annotations
import hashlib, json, os, re, sqlite3, uuid, io, asyncio, base64, binascii
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from . import domotics, festivos, backups, bank_statement, bank_files, economy
from .core import (DATA_DIR, connect, init_db, pass_hash, pass_verify,
                   create_session, iso_now, session_expiry, SESSION_DAYS)
from .integrations import (weather, news, calendars, safe_https_url,
                           search_cities, resolve_city)

@asynccontextmanager
async def lifespan(app):
    init_db()
    task=asyncio.create_task(backups.scheduler())
    try:yield
    finally:
        task.cancel()
        try:await task
        except asyncio.CancelledError:pass

app=FastAPI(title='ma-hogar',version='1.0.0',docs_url=None,redoc_url=None,lifespan=lifespan)
FRONT=Path(__file__).resolve().parents[1]/'frontend'

def row(r):return dict(r) if r is not None else None

def rows(seq):return [dict(r) for r in seq]

def require_user(request:Request,response:Response):
    cookie=request.cookies.get('ma_session','')
    if not cookie:raise HTTPException(401,'Inicia sesión')
    digest=hashlib.sha256(cookie.encode()).hexdigest()
    with connect() as db:
        user=db.execute('SELECT u.id,u.username,u.display_name,s.expires_at FROM users u JOIN sessions s ON u.id=s.user_id '
                        'WHERE s.token_hash=? AND s.expires_at>?',(digest,iso_now())).fetchone()
        # Renovación deslizante, como mucho una vez al día: un dispositivo en uso no se desconecta.
        renew=user and datetime.fromisoformat(user['expires_at'])<datetime.now(timezone.utc)+timedelta(days=SESSION_DAYS-1)
        if renew:db.execute('UPDATE sessions SET expires_at=? WHERE token_hash=?',(session_expiry(),digest))
    if not user:raise HTTPException(401,'Sesión no válida o caducada')
    if renew:set_cookie(response,cookie)
    return {k:user[k] for k in ('id','username','display_name')}

def write_guard(request:Request):
    # Browser Origin check protects cookie-authenticated mutating requests from remote sites.
    origin=request.headers.get('origin')
    if origin:
        from urllib.parse import urlsplit
        p=urlsplit(origin)
        if p.netloc != request.headers.get('host') or p.scheme not in ('http','https'):
            raise HTTPException(403,'Origen no autorizado')

@app.middleware('http')
async def guard(request:Request,call_next):
    if request.method not in ('GET','HEAD','OPTIONS'):
        write_guard(request)
    return await call_next(request)

class Login(BaseModel):
    username:str=Field(min_length=2,max_length=40)
    password:str=Field(min_length=10,max_length=128)
class Setup(Login):
    display_name:str=Field(min_length=2,max_length=60)

def set_cookie(resp:Response,token:str):
    resp.set_cookie('ma_session',token,httponly=True,samesite='lax',secure=os.getenv('COOKIE_SECURE')=='1',
                    max_age=SESSION_DAYS*86400,path='/')

@app.get('/api/auth/status')
def status(request:Request,response:Response):
    with connect() as db:
        count=db.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    if not count:return {'setup':True,'user':None}
    try:user=require_user(request,response)
    except HTTPException:user=None
    return {'setup':False,'user':user}

@app.post('/api/auth/setup')
def setup(data:Setup,response:Response):
    with connect() as db:
        if db.execute('SELECT COUNT(*) FROM users').fetchone()[0]:raise HTTPException(409,'Configuración ya realizada')
        cur=db.execute('INSERT INTO users(username,display_name,password_hash) VALUES(?,?,?)',
                       (data.username.strip(),data.display_name.strip(),pass_hash(data.password)))
        token=create_session(db,cur.lastrowid)
    set_cookie(response,token)
    return {'ok':True}

@app.post('/api/auth/login')
def login(data:Login,response:Response):
    with connect() as db:
        user=db.execute('SELECT * FROM users WHERE username=?',(data.username.strip(),)).fetchone()
        if not user or not pass_verify(data.password,user['password_hash']):
            raise HTTPException(401,'Usuario o contraseña incorrectos')
        token=create_session(db,user['id'])
    set_cookie(response,token)
    return {'ok':True}

@app.post('/api/auth/logout')
def logout(request:Request,response:Response,user=Depends(require_user)):
    token=request.cookies.get('ma_session')
    if token:
        with connect() as db:db.execute('DELETE FROM sessions WHERE token_hash=?',
                                         (hashlib.sha256(token.encode()).hexdigest(),))
    response.delete_cookie('ma_session',path='/')
    return {'ok':True}

@app.get('/api/users')
def get_users(user=Depends(require_user)):
    with connect() as db:return rows(db.execute('SELECT id,username,display_name FROM users ORDER BY id'))

@app.post('/api/users')
def add_user(data:Setup,user=Depends(require_user)):
    with connect() as db:
        if db.execute('SELECT COUNT(*) FROM users').fetchone()[0]>=2:
            raise HTTPException(409,'Solo se admiten dos usuarios')
        try:
            db.execute('INSERT INTO users(username,display_name,password_hash) VALUES(?,?,?)',
                       (data.username.strip(),data.display_name.strip(),pass_hash(data.password)))
        except sqlite3.IntegrityError:raise HTTPException(409,'Ya existe ese usuario')
    return {'ok':True}

@app.get('/api/config')
def get_config(user=Depends(require_user)):
    with connect() as db:
        settings=dict(db.execute('SELECT key,value FROM settings').fetchall())
        return {'settings':settings,
                'calendars':rows(db.execute('SELECT id,label,color FROM calendars')),
                'sources':rows(db.execute('SELECT * FROM news_sources')),
                'cities':rows(db.execute('SELECT * FROM weather_cities ORDER BY id')),
                'wallpaper':WALLPAPER.is_file(),
                'wallpaper_version':settings.get('wallpaper_version','')}

class GeoSelection(BaseModel):
    geo_id:int=Field(gt=0)

@app.get('/api/weather/cities')
def list_cities(user=Depends(require_user)):
    with connect() as db:return rows(db.execute('SELECT * FROM weather_cities ORDER BY id'))

@app.get('/api/weather/search')
async def geocode_cities(q:str,user=Depends(require_user)):
    try:return {'items':await search_cities(q)}
    except ValueError as ex:raise HTTPException(400,str(ex))
    except Exception as ex:raise HTTPException(503,'No se pudo buscar la localidad') from ex

@app.post('/api/weather/cities')
async def add_city(body:GeoSelection,user=Depends(require_user)):
    try: place=await resolve_city(body.geo_id)
    except ValueError as ex:raise HTTPException(400,str(ex))
    except Exception as ex:raise HTTPException(503,'No se pudo validar la localidad') from ex
    with connect() as db:
        if db.execute('SELECT COUNT(*) FROM weather_cities').fetchone()[0]>=8:
            raise HTTPException(400,'Máximo ocho ciudades')
        try:
            cur=db.execute('INSERT INTO weather_cities(geo_id,name,admin1,country,latitude,longitude) VALUES(?,?,?,?,?,?)',
                           tuple(place[k] for k in ('geo_id','name','admin1','country','latitude','longitude')))
        except sqlite3.IntegrityError:raise HTTPException(409,'Esta ciudad ya está añadida')
    return {'id':cur.lastrowid,**place}

@app.put('/api/weather/cities/{city_id}')
async def edit_city(city_id:int,body:GeoSelection,user=Depends(require_user)):
    try:place=await resolve_city(body.geo_id)
    except ValueError as ex:raise HTTPException(400,str(ex))
    except Exception as ex:raise HTTPException(503,'No se pudo validar la localidad') from ex
    with connect() as db:
        try:
            cur=db.execute('UPDATE weather_cities SET geo_id=?,name=?,admin1=?,country=?,latitude=?,longitude=? WHERE id=?',
                           tuple(place[k] for k in ('geo_id','name','admin1','country','latitude','longitude'))+(city_id,))
        except sqlite3.IntegrityError:raise HTTPException(409,'Esta ciudad ya está añadida')
        if not cur.rowcount:raise HTTPException(404,'Ciudad no encontrada')
    return {'ok':True}

@app.delete('/api/weather/cities/{city_id}')
def remove_city(city_id:int,user=Depends(require_user)):
    with connect() as db:
        if db.execute('SELECT COUNT(*) FROM weather_cities').fetchone()[0]<=1:
            raise HTTPException(400,'Debe quedar al menos una localidad')
        cur=db.execute('DELETE FROM weather_cities WHERE id=?',(city_id,))
        if not cur.rowcount:raise HTTPException(404,'Ciudad no encontrada')
    return {'ok':True}

@app.get('/api/weather')
async def get_weather(city_id:int|None=None,user=Depends(require_user)):
    with connect() as db:
        place=(db.execute('SELECT * FROM weather_cities WHERE id=?',(city_id,)).fetchone()
               if city_id is not None else db.execute('SELECT * FROM weather_cities ORDER BY id LIMIT 1').fetchone())
    if not place: raise HTTPException(404,'Ciudad no encontrada')
    try:result=await weather(place['latitude'],place['longitude'],place['name'])
    except Exception as ex:raise HTTPException(503,'No se pudo consultar el tiempo. Comprueba Internet.') from ex
    return {**result,'city_id':place['id'],'country':place['country'],'admin1':place['admin1']}

class CalSource(BaseModel):
    label:str=Field(min_length=2,max_length=70)
    url:str=Field(min_length=12,max_length=3000)
    color:str='#6366f1'
@app.post('/api/calendars')
def add_calendar(body:CalSource,user=Depends(require_user)):
    try:safe_https_url(body.url,calendar=True)
    except ValueError as ex:raise HTTPException(400,str(ex))
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',body.color):raise HTTPException(400,'Color incorrecto')
    with connect() as db:
        if db.execute('SELECT COUNT(*) FROM calendars').fetchone()[0]>=8:raise HTTPException(400,'Máximo ocho calendarios')
        db.execute('INSERT INTO calendars(label,url,color,created_by) VALUES(?,?,?,?)',
                   (body.label.strip(),body.url,body.color,user['id']))
    return {'ok':True}

@app.get('/api/calendars/detail/{id}')
def calendar_detail(id:int,response:Response,user=Depends(require_user)):
    response.headers['Cache-Control']='no-store'
    with connect() as db: data=db.execute('SELECT id,label,url,color FROM calendars WHERE id=?',(id,)).fetchone()
    if not data:raise HTTPException(404,'Calendario no encontrado')
    return row(data)

@app.put('/api/calendars/{id}')
def edit_calendar(id:int,body:CalSource,user=Depends(require_user)):
    try:safe_https_url(body.url,calendar=True)
    except ValueError as ex:raise HTTPException(400,str(ex))
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',body.color):raise HTTPException(400,'Color incorrecto')
    with connect() as db:
        cur=db.execute('UPDATE calendars SET label=?,url=?,color=? WHERE id=?',
                       (body.label.strip(),body.url,body.color,id))
        if not cur.rowcount:raise HTTPException(404,'Calendario no encontrado')
    return {'ok':True}

@app.delete('/api/calendars/{id}')
def remove_calendar(id:int,user=Depends(require_user)):
    with connect() as db:db.execute('DELETE FROM calendars WHERE id=?',(id,))
    return {'ok':True}

@app.get('/api/calendars/events')
async def get_events(month:str|None=None,user=Depends(require_user)):
    start=end=None
    if month:
        try:
            start=date.fromisoformat(month+'-01')
            from dateutil.relativedelta import relativedelta
            end=start+relativedelta(months=1,days=7)
            start=start-relativedelta(days=7)
        except ValueError:raise HTTPException(400,'Mes incorrecto')
    with connect() as db:sources=rows(db.execute('SELECT * FROM calendars'))
    result=await calendars(sources,start,end)
    years=set(range(start.year,end.year+1)) if start and end else {date.today().year,date.today().year+1}
    try:result['items']=sorted((result.get('items') or [])+festivos.events(years),key=lambda e:e['start'])[:350]
    except Exception:pass
    return result

class Feed(BaseModel):
    name:str=Field(min_length=2,max_length=80)
    url:str=Field(min_length=12,max_length=3000)
@app.post('/api/news/sources')
def add_source(body:Feed,user=Depends(require_user)):
    try:safe_https_url(body.url)
    except ValueError as ex:raise HTTPException(400,str(ex))
    with connect() as db:
        if db.execute('SELECT COUNT(*) FROM news_sources').fetchone()[0]>=12:raise HTTPException(400,'Máximo doce fuentes')
        try:db.execute('INSERT INTO news_sources(name,url) VALUES(?,?)',(body.name.strip(),body.url))
        except sqlite3.IntegrityError:raise HTTPException(409,'Fuente ya añadida')
    return {'ok':True}
@app.put('/api/news/sources/{id}')
def edit_source(id:int,body:Feed,user=Depends(require_user)):
    try:safe_https_url(body.url)
    except ValueError as ex:raise HTTPException(400,str(ex))
    with connect() as db:
        try:cur=db.execute('UPDATE news_sources SET name=?,url=? WHERE id=?',(body.name.strip(),body.url,id))
        except sqlite3.IntegrityError:raise HTTPException(409,'URL ya registrada en otra fuente')
        if not cur.rowcount:raise HTTPException(404,'Fuente no encontrada')
    return {'ok':True}

@app.delete('/api/news/sources/{id}')
def delete_source(id:int,user=Depends(require_user)):
    with connect() as db:db.execute('DELETE FROM news_sources WHERE id=?',(id,))
    return {'ok':True}
@app.get('/api/news')
async def get_news(user=Depends(require_user)):
    with connect() as db:sources=rows(db.execute('SELECT * FROM news_sources'))
    return await news(sources)

class BankFile(BaseModel):
    file_base64:str=Field(min_length=1,max_length=14000000)

class BankInspect(BankFile):
    header_row:int|None=Field(default=None,ge=1,le=60)

class BankProfileConfig(BaseModel):
    columns:list[str]=Field(min_length=2,max_length=100)
    date:str=Field(max_length=130)
    value_date:str=Field(default='',max_length=130)
    concept:str=Field(max_length=130)
    amount:str=Field(default='',max_length=130)
    debit:str=Field(default='',max_length=130)
    credit:str=Field(default='',max_length=130)
    date_order:Literal['dmy','mdy','ymd']='dmy'
    decimal:Literal['comma','dot']='comma'
    invert:bool=False

class BankProfile(BaseModel):
    name:str=Field(min_length=2,max_length=80)
    config:BankProfileConfig

class BankTest(BankFile):
    config:BankProfileConfig

def bank_raw(encoded):
    try:raw=base64.b64decode(encoded,validate=True)
    except (binascii.Error,ValueError):raise HTTPException(400,'Archivo no válido.')
    if len(raw)>10_000_000:raise HTTPException(413,'Máximo 10 MB por archivo')
    return raw

def bank_config(config):
    data=config.model_dump()
    try:bank_files.check_config(data)
    except ValueError as ex:raise HTTPException(400,str(ex))
    return data

def bank_profiles_all():
    with connect() as db:return [{'id':r['id'],'name':r['name'],'config':json.loads(r['config'])} for r in db.execute('SELECT * FROM bank_profiles ORDER BY name')]

@app.get('/api/bank/profiles')
def bank_profiles(user=Depends(require_user)):return bank_profiles_all()

@app.post('/api/bank/profiles')
def bank_profile_add(body:BankProfile,user=Depends(require_user)):
    config=bank_config(body.config)
    with connect() as db:
        try:cur=db.execute('INSERT INTO bank_profiles(name,config) VALUES(?,?)',(body.name.strip(),json.dumps(config,ensure_ascii=False)))
        except sqlite3.IntegrityError:raise HTTPException(409,'Ya hay un banco con ese nombre')
    return {'id':cur.lastrowid}

@app.put('/api/bank/profiles/{profile_id}')
def bank_profile_edit(profile_id:int,body:BankProfile,user=Depends(require_user)):
    config=bank_config(body.config)
    with connect() as db:
        try:cur=db.execute('UPDATE bank_profiles SET name=?,config=? WHERE id=?',(body.name.strip(),json.dumps(config,ensure_ascii=False),profile_id))
        except sqlite3.IntegrityError:raise HTTPException(409,'Ya hay un banco con ese nombre')
        if not cur.rowcount:raise HTTPException(404,'Banco no encontrado')
    return {'ok':True}

@app.delete('/api/bank/profiles/{profile_id}')
def bank_profile_remove(profile_id:int,user=Depends(require_user)):
    with connect() as db:db.execute('DELETE FROM bank_profiles WHERE id=?',(profile_id,))
    return {'ok':True}

@app.post('/api/bank/profiles/inspect')
def bank_profile_inspect(body:BankInspect,user=Depends(require_user)):
    try:return bank_files.inspect(bank_raw(body.file_base64),body.header_row)
    except ValueError as ex:raise HTTPException(400,str(ex))

@app.post('/api/bank/profiles/test')
def bank_profile_test(body:BankTest,user=Depends(require_user)):
    config=bank_config(body.config)
    try:result=bank_files.parse(bank_files.read_rows(bank_raw(body.file_base64)),config)
    except ValueError as ex:raise HTTPException(400,str(ex))
    return {'count':len(result['items']),'items':result['items'][:5],'warnings':result['warnings']}

class Statement(BankFile):
    filename:str=Field(default='extracto',max_length=200)

def read_statement(raw):
    """Banco configurado a mano, si alguno encaja; si no, las columnas se reconocen solas."""
    if raw.startswith(b'%PDF-'):return None,bank_statement.parse_pdf(raw)
    rows_=bank_files.read_rows(raw)
    found=[p for p in bank_profiles_all() if bank_files.matches(rows_,p['config'])]
    if found:
        if any(p['config']!=found[0]['config'] for p in found):raise ValueError('Varios bancos configurados encajan con este archivo. Deja solo uno en Ajustes → Bancos.')
        return found[0]['name'],bank_files.parse(rows_,found[0]['config'])
    unknown='No se reconocen las columnas de este archivo. Indícalas una vez en Ajustes → Bancos y vuelve a subirlo.'
    try:
        guess=bank_files.detect(rows_);config={**guess['suggestion'],'columns':guess['columns']}
        bank_files.check_config(config);result=bank_files.parse(rows_,config)
    except ValueError as ex:raise ValueError(unknown) from ex
    # Mejor preguntar que rellenar el panel con datos mal leídos.
    if len(result['warnings'])>len(result['items']):raise ValueError(unknown)
    if len(result['items'])>2 and all(x['amount_cents']>0 for x in result['items']):
        raise ValueError('Todos los importes son positivos y no se distinguen gastos de ingresos. Indícalo en Ajustes → Bancos y vuelve a subirlo.')
    return None,result

@app.post('/api/economy/statements')
def add_statement(body:Statement,user=Depends(require_user)):
    try:bank,result=read_statement(bank_raw(body.file_base64))
    except ValueError as ex:raise HTTPException(400,str(ex))
    if not result['items']:raise HTTPException(400,'No hay movimientos en este archivo.')
    with connect() as db:saved=economy.import_items(db,user['id'],Path(body.filename).name or 'extracto',bank,result['items'])
    return {**saved,'warnings':result['warnings']}

@app.delete('/api/economy/statements/{statement_id}')
def remove_statement(statement_id:int,user=Depends(require_user)):
    with connect() as db:db.execute('DELETE FROM statements WHERE id=?',(statement_id,))
    return {'ok':True}

@app.get('/api/economy')
def get_economy(month:str|None=None,user=Depends(require_user)):
    with connect() as db:return economy.overview(db,month)

class CategoryEdit(BaseModel):
    category:str=Field(max_length=40)
    scope:Literal['one','all']|None=None

@app.put('/api/economy/movements/{movement_id}')
def edit_category(movement_id:int,body:CategoryEdit,user=Depends(require_user)):
    if body.category not in economy.CATEGORIES:raise HTTPException(400,'Categoría desconocida')
    with connect() as db:
        movement=db.execute('SELECT * FROM movements WHERE id=?',(movement_id,)).fetchone()
        if not movement:raise HTTPException(404,'Movimiento no encontrado')
        return economy.set_category(db,movement,body.category,body.scope)

WALLPAPER=DATA_DIR/'uploads'/'wallpaper.webp'

@app.put('/api/theme/background')
async def upload_wallpaper(request:Request,user=Depends(require_user)):
    from PIL import Image, ImageOps, UnidentifiedImageError
    if request.headers.get('content-type','').split(';')[0].lower() not in ('image/jpeg','image/png','image/webp'):
        raise HTTPException(400,'Usa una imagen JPG, PNG o WebP')
    buffer=bytearray()
    async for chunk in request.stream():
        buffer.extend(chunk)
        if len(buffer)>6_000_000:raise HTTPException(413,'Imagen superior a 6 MB')
    raw=bytes(buffer)
    if not raw:raise HTTPException(400,'Imagen vacía')
    try:
        with Image.open(io.BytesIO(raw)) as image:
            if image.width*image.height>25_000_000:raise HTTPException(413,'Imagen con resolución excesiva')
            image=ImageOps.exif_transpose(image)
            image.thumbnail((2400,1800))
            image=image.convert('RGB')
            temp=WALLPAPER.with_name('wallpaper-'+uuid.uuid4().hex+'.tmp')
            try:
                image.save(temp,format='WEBP',quality=82,method=4)
                os.replace(temp,WALLPAPER)
            finally:temp.unlink(missing_ok=True)
    except (UnidentifiedImageError,OSError,ValueError) as ex:
        raise HTTPException(400,'No se ha podido interpretar la imagen') from ex
    version=uuid.uuid4().hex[:16]
    with connect() as db:
        db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',('wallpaper_version',version))
    return {'ok':True,'version':version}

@app.delete('/api/theme/background')
def delete_wallpaper(user=Depends(require_user)):
    WALLPAPER.unlink(missing_ok=True)
    with connect() as db:db.execute("DELETE FROM settings WHERE key='wallpaper_version'")
    return {'ok':True}

@app.get('/api/theme/background')
def get_wallpaper(user=Depends(require_user)):
    if not WALLPAPER.is_file():raise HTTPException(404,'No hay fondo personalizado')
    return FileResponse(WALLPAPER,media_type='image/webp',headers={'Cache-Control':'private, no-store'})

@app.post('/api/refresh')
def refresh_data(user=Depends(require_user)):
    # Actualización manual: anular solo las cachés de proveedores externos.
    from .integrations import _cache
    for key in list(_cache):
        if key.startswith(('weather:','news:','ics:')):_cache.pop(key,None)
    return {'ok':True}


# Domótica: la URL y el token nunca salen hacia el navegador.
class HAConfig(BaseModel):
    url:str=Field(min_length=8,max_length=300)
    token:str=Field(default='',max_length=1024)

@app.get('/api/ha/config')
def ha_config(user=Depends(require_user)):
    url,token=domotics.config()
    return {'url':url,'has_token':bool(token),'selected':domotics.selected()}

@app.put('/api/ha/config')
def ha_save(body:HAConfig,user=Depends(require_user)):
    try:url=domotics.local_url(body.url)
    except ValueError as ex:raise HTTPException(400,str(ex))
    old_url,old_token=domotics.config()
    if not body.token and not old_token:raise HTTPException(400,'Introduce un token de larga duración de Home Assistant.')
    domotics.store_config(url,body.token.strip())
    return {'ok':True}

@app.delete('/api/ha/config')
def ha_remove(user=Depends(require_user)):
    with connect() as db:
        db.execute("DELETE FROM settings WHERE key IN ('ha_url','ha_token')")
        db.execute('DELETE FROM ha_entities')
    return {'ok':True}

@app.get('/api/ha/test')
async def ha_test(user=Depends(require_user)):
    try:
        response=await domotics.request_api('/api/')
        return {'ok':True,'message':response.get('message','Conexión correcta')}
    except ValueError as ex:raise HTTPException(503,str(ex))

@app.get('/api/ha/entities')
async def ha_all_entities(user=Depends(require_user)):
    try:return {'items':await domotics.discover(),'selected':domotics.selected()}
    except ValueError as ex:raise HTTPException(503,str(ex))

class HASelection(BaseModel):
    entity_ids:list[str]=Field(max_length=2000)

@app.put('/api/ha/entities')
async def ha_select(body:HASelection,user=Depends(require_user)):
    try:available={e['entity_id'] for e in await domotics.discover()}
    except ValueError as ex:raise HTTPException(503,str(ex))
    ids=list(dict.fromkeys(body.entity_ids))
    if any(e not in available for e in ids):raise HTTPException(400,'Hay dispositivos no reconocidos por Home Assistant')
    with connect() as db:
        db.execute('DELETE FROM ha_entities')
        db.executemany('INSERT INTO ha_entities(entity_id) VALUES(?)',[(e,) for e in ids])
    return {'ok':True,'selected':ids}

@app.get('/api/ha/devices')
async def ha_devices(user=Depends(require_user)):
    url,token=domotics.config()
    if not url or not token:return {'configured':False,'items':[]}
    try:return {'configured':True,'items':await domotics.visible()}
    except ValueError as ex:return {'configured':True,'items':[],'error':str(ex)}

class HAAction(BaseModel):
    action:str=Field(max_length=30)
    value:float|str|None=None

@app.get('/api/ha/devices/{entity_id}/state')
async def ha_entity_state(entity_id:str,user=Depends(require_user)):
    try:return await domotics.entity_state(entity_id)
    except ValueError as ex:raise HTTPException(400,str(ex))

@app.post('/api/ha/devices/{entity_id}/action')
async def ha_action(entity_id:str,body:HAAction,user=Depends(require_user)):
    try:return await domotics.control(entity_id,body.action,body.value)
    except ValueError as ex:raise HTTPException(400,str(ex))

# Festivos: nacionales y autonómicos automáticos; los dos locales se introducen
# según el calendario laboral oficial del ayuntamiento, sin inventar fechas.
@app.get('/api/holidays/config')
def holidays_config(user=Depends(require_user)):
    with connect() as db:loc=[dict(r) for r in db.execute('SELECT id,date,name FROM local_holidays ORDER BY date')]
    return {'config':festivos.cfg(),'regions':festivos.REGIONS,'local':loc}

class HolidayConfig(BaseModel):
    region:str='MD'
    city:str=Field(default='',max_length=100)
    enabled:bool=True

@app.put('/api/holidays/config')
def holidays_save(body:HolidayConfig,user=Depends(require_user)):
    if body.region not in festivos.REGIONS:raise HTTPException(400,'Comunidad autónoma desconocida')
    with connect() as db:
        for key,value in [('holiday_region',body.region),('holiday_city',body.city.strip()),('holidays_enabled','1' if body.enabled else '0')]:
            db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,value))
    return {'ok':True}

class LocalHoliday(BaseModel):
    date:date
    name:str=Field(min_length=2,max_length=100)

@app.post('/api/holidays/local')
def holidays_local_add(body:LocalHoliday,user=Depends(require_user)):
    with connect() as db:
        try:db.execute('INSERT INTO local_holidays(date,name) VALUES(?,?)',(body.date.isoformat(),body.name.strip()))
        except sqlite3.IntegrityError:raise HTTPException(409,'Ya hay un festivo local en esa fecha')
    return {'ok':True}

@app.delete('/api/holidays/local/{holiday_id}')
def holidays_local_remove(holiday_id:int,user=Depends(require_user)):
    with connect() as db:
        cur=db.execute('DELETE FROM local_holidays WHERE id=?',(holiday_id,))
        if not cur.rowcount:raise HTTPException(404,'Festivo no encontrado')
    return {'ok':True}

# Backups: volcados transaccionales y PDFs, fuera del volumen de datos principal.
@app.get('/api/backups')
def get_backups(user=Depends(require_user)):
    return {'items':backups.list_backups()}

@app.post('/api/backups')
async def new_backup(user=Depends(require_user)):
    try:return await asyncio.to_thread(backups.create_backup)
    except (OSError,ValueError) as ex:raise HTTPException(503,'No se pudo crear la copia: '+str(ex)[:180])

@app.get('/api/backups/{filename}')
def download_backup(filename:str,user=Depends(require_user)):
    try:path=backups.backup_path(filename)
    except (ValueError,FileNotFoundError):raise HTTPException(404,'Copia no encontrada')
    return FileResponse(path,media_type='application/zip',filename=path.name,headers={'Cache-Control':'private, no-store'})

@app.get('/api/health')
def health():return {'ok':True}

@app.get('/')
def root():return FileResponse(FRONT/'index.html')
@app.get('/{page:path}')
def static_files(page:str):
    # Only assets under frontend and no API fallback.
    if page.startswith('api/') or '..' in page or page.startswith('/'):
        raise HTTPException(404)
    target=(FRONT/page).resolve()
    if not target.is_relative_to(FRONT.resolve()) or not target.is_file():
        return FileResponse(FRONT/'index.html')
    return FileResponse(target)
