"""Ajustes: localidades, calendarios, noticias, fondo y refresco."""
import io
from PIL import Image
from backend import main
from backend.integrations import _cache
from test_app import client, init


def test_geocoding_city_changes_and_invalid_search(client,monkeypatch):
    init(client)
    async def fake_search(q):
        return [{'geo_id':1,'name':'Madrid','admin1':'Madrid','country':'España','latitude':40.4,'longitude':-3.7}]
    async def fake_resolve(geo_id):
        return {'geo_id':geo_id,'name':'Alcalá de Henares' if geo_id==42 else 'Arganda del Rey',
                'admin1':'Madrid','country':'España','latitude':40.2,'longitude':-3.5}
    monkeypatch.setattr(main,'search_cities',fake_search)
    monkeypatch.setattr(main,'resolve_city',fake_resolve)
    assert client.get('/api/weather/search?q=Madrid').json()['items'][0]['name']=='Madrid'
    added=client.post('/api/weather/cities',json={'geo_id':42})
    assert added.status_code==200,added.text
    cid=added.json()['id']
    assert len(client.get('/api/weather/cities').json())==2
    assert client.post('/api/weather/cities',json={'geo_id':42}).status_code==409
    assert client.put(f'/api/weather/cities/{cid}',json={'geo_id':43}).status_code==200
    assert next(x for x in client.get('/api/weather/cities').json() if x['id']==cid)['name']=='Arganda del Rey'
    assert client.delete(f'/api/weather/cities/{cid}').status_code==200
    only=client.get('/api/weather/cities').json()[0]['id']
    assert client.delete(f'/api/weather/cities/{only}').status_code==400


def test_calendar_and_rss_edit(client,monkeypatch):
    init(client)
    monkeypatch.setattr(main,'safe_https_url',lambda url,calendar=False:url)
    c=client.post('/api/calendars',json={'label':'Usuario A','url':'https://calendar.google.com/one.ics','color':'#5a6b7c'})
    assert c.status_code==200,c.text
    cid=client.get('/api/config').json()['calendars'][0]['id']
    assert client.get(f'/api/calendars/detail/{cid}').json()['url'].endswith('one.ics')
    assert client.put(f'/api/calendars/{cid}',json={'label':'Familia','url':'https://calendar.google.com/two.ics','color':'#123abc'}).status_code==200
    assert client.get(f'/api/calendars/detail/{cid}').json()['label']=='Familia'
    assert 'url' not in client.get('/api/config').json()['calendars'][0]
    s=client.post('/api/news/sources',json={'name':'Noticias','url':'https://example.org/old.xml'})
    assert s.status_code==200,s.text
    sid=client.get('/api/config').json()['sources'][0]['id']
    assert client.put(f'/api/news/sources/{sid}',json={'name':'Más noticias','url':'https://example.org/new.xml'}).status_code==200
    assert client.get('/api/config').json()['sources'][0]['name']=='Más noticias'
    assert client.get('/api/calendars/detail/9999').status_code==404


def test_wallpaper_upload_download_and_restore(client,monkeypatch,tmp_path):
    init(client)
    monkeypatch.setattr(main,'WALLPAPER',tmp_path/'wallpaper.webp')
    image=Image.new('RGB',(400,300),(35,80,120))
    buff=io.BytesIO();image.save(buff,format='PNG')
    uploaded=client.put('/api/theme/background',content=buff.getvalue(),headers={'Content-Type':'image/png'})
    assert uploaded.status_code==200,uploaded.text
    assert client.get('/api/config').json()['wallpaper'] is True
    r=client.get('/api/theme/background')
    assert r.status_code==200 and r.headers['content-type'].startswith('image/webp')
    with Image.open(io.BytesIO(r.content)) as saved:assert saved.width==400
    assert client.put('/api/theme/background',content=b'notimage',headers={'Content-Type':'image/png'}).status_code==400
    assert client.put('/api/theme/background',content=buff.getvalue(),headers={'Content-Type':'text/plain'}).status_code==400
    assert client.delete('/api/theme/background').status_code==200
    assert client.get('/api/config').json()['wallpaper'] is False
    assert client.get('/api/theme/background').status_code==404


def test_manual_refresh_clears_external_cache(client):
    init(client)
    _cache.clear()
    _cache.update({'weather:1':(1,{}),'news:x':(1,{}),'ics:x':(1,b'ics'),'keep:x':(1,{})})
    assert client.post('/api/refresh').status_code==200
    assert list(_cache)==['keep:x']
    _cache.clear()
