import os
from datetime import date
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend import core, main
from backend.integrations import parse_feed, parse_ics

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(core,'DB',tmp_path/'testing.sqlite3')
    monkeypatch.setattr(core,'DATA_DIR',tmp_path)
    monkeypatch.setattr(main,'DATA_DIR',tmp_path)
    (tmp_path/'uploads').mkdir()
    with TestClient(main.app) as c:
        yield c

def init(c):
    r=c.post('/api/auth/setup',json={'username':'familia','display_name':'Persona A','password':'UnaContrasenaSegura123'})
    assert r.status_code==200,r.text

def test_auth_requires_session_and_two_users(client):
    assert client.get('/api/users').status_code==401
    init(client)
    assert client.get('/api/auth/status').json()['user']['username']=='familia'
    assert client.post('/api/users',json={'username':'persona_b','display_name':'Persona B','password':'OtraClaveSegura123'}).status_code==200
    assert client.post('/api/users',json={'username':'tercero','display_name':'Persona C','password':'TerceraContrasena123'}).status_code==409
    assert client.post('/api/auth/logout').status_code==200
    assert client.get('/api/users').status_code==401
    assert client.post('/api/auth/login',json={'username':'persona_b','password':'OtraClaveSegura123'}).status_code==200
    assert len(client.get('/api/users').json())==2

def test_ha_entity_state_requires_selection_and_session(client,monkeypatch):
    assert client.get('/api/ha/devices/switch.test/state').status_code==401
    init(client)
    calls=[]
    async def fake_request(path,**kwargs):
        calls.append(path)
        return {'entity_id':'switch.test','state':'on','attributes':{'friendly_name':'Test'}}
    monkeypatch.setattr(main.domotics,'request_api',fake_request)
    assert client.get('/api/ha/devices/switch.test/state').status_code==400
    assert not calls
    with core.connect() as db:db.execute('INSERT INTO ha_entities(entity_id) VALUES(?)',('switch.test',))
    response=client.get('/api/ha/devices/switch.test/state')
    assert response.status_code==200
    assert response.json()['state']=='on'
    assert calls==['/api/states/switch.test']

def test_rss_parsing():
    xml=b'<rss><channel><item><title>Prueba</title><link>https://example.com/noticia</link><pubDate>Mon</pubDate></item></channel></rss>'
    items=parse_feed(xml,'Ejemplo')
    assert items[0]['title']=='Prueba'
    assert items[0]['source']=='Ejemplo'

def test_ics_recurring_events():
    ics=b'''BEGIN:VCALENDAR\nVERSION:2.0\nBEGIN:VEVENT\nDTSTART;VALUE=DATE:20261001\nDTEND;VALUE=DATE:20261002\nSUMMARY:Cita semanal\nRRULE:FREQ=WEEKLY;COUNT=10\nEND:VEVENT\nEND:VCALENDAR'''
    events=parse_ics(ics,'Familia','#5566aa',date(2026,10,1),date(2026,10,31))
    assert len(events)==5
    assert all(x['all_day'] for x in events)
