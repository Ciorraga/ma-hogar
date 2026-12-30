"""Home Assistant, festivos y copias de seguridad."""
import json, sqlite3, zipfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend import main, core, domotics, backups

@pytest.fixture
def home(tmp_path,monkeypatch):
    monkeypatch.setattr(core,'DB',tmp_path/'hogar.sqlite3')
    monkeypatch.setattr(core,'DATA_DIR',tmp_path)
    monkeypatch.setattr(main,'DATA_DIR',tmp_path)
    monkeypatch.setattr(backups,'BACKUP_DIR',tmp_path/'backups')
    (tmp_path/'backups').mkdir()
    (tmp_path/'uploads').mkdir()
    monkeypatch.setattr(domotics,'KEY_FILE',tmp_path/'ha-secret.key')
    with TestClient(main.app) as c:
        assert c.post('/api/auth/setup',json={'username':'hogar','display_name':'Familia','password':'Password-super-1234'}).status_code==200
        yield c,tmp_path

def test_ha_config_discovery_selected_controls_and_token_is_private(home,monkeypatch):
    client,base=home
    assert client.get('/api/ha/config').json()['has_token'] is False
    assert client.post('/api/ha/devices/light.salon/action',json={'action':'turn_on'}).status_code==400
    assert client.put('/api/ha/config',json={'url':'https://example.com:8123','token':'abc'}).status_code==400
    r=client.put('/api/ha/config',json={'url':'http://192.168.1.42:8123','token':'highly-sensitive-token'})
    assert r.status_code==200,r.text
    assert 'highly-sensitive-token' not in client.get('/api/ha/config').text
    assert 'highly-sensitive-token' not in (base/'hogar.sqlite3').read_bytes().decode('utf-8','ignore')
    assert domotics.config()==('http://192.168.1.42:8123','highly-sensitive-token')
    samples=[{'entity_id':'light.salon','state':'off','attributes':{'friendly_name':'Salón'}},
             {'entity_id':'switch.tv','state':'on','attributes':{'friendly_name':'TV'}},
             {'entity_id':'person.family','state':'home','attributes':{}}]
    seen=[]
    async def fake_req(path,method='GET',data=None,override=None):
        seen.append((path,method,data))
        if path=='/api/':return {'message':'API running.'}
        if path=='/api/states':return samples
        return []
    async def fake_registries():return [],[]
    monkeypatch.setattr(domotics,'request_api',fake_req)
    monkeypatch.setattr(domotics,'registries',fake_registries)
    assert client.get('/api/ha/test').status_code==200
    r=client.get('/api/ha/entities')
    assert len(r.json()['items'])==2
    assert client.put('/api/ha/entities',json={'entity_ids':['person.family']}).status_code==400
    assert client.put('/api/ha/entities',json={'entity_ids':['light.salon']}).status_code==200
    assert client.get('/api/ha/devices').json()['items'][0]['name']=='Salón'
    assert client.post('/api/ha/devices/switch.tv/action',json={'action':'turn_off'}).status_code==400
    assert client.post('/api/ha/devices/light.salon/action',json={'action':'turn_on'}).status_code==200
    assert ('/api/services/light/turn_on','POST',{'entity_id':'light.salon'}) in seen
    assert client.delete('/api/ha/config').status_code==200
    assert client.get('/api/ha/devices').json()['configured'] is False

def test_calendar_holidays_and_local_entries(home,monkeypatch):
    client,_=home
    year=2026
    r=client.get('/api/calendars/events?month=2026-01')
    assert r.status_code==200,r.text
    assert any('Festivo' in e['title'] and e['start']=='2026-01-01' for e in r.json()['items'])
    assert client.put('/api/holidays/config',json={'region':'XX','city':'Arganda del Rey','enabled':True}).status_code==400
    assert client.put('/api/holidays/config',json={'region':'MD','city':'Arganda del Rey','enabled':True}).status_code==200
    assert client.post('/api/holidays/local',json={'date':'2026-09-08','name':'Fiesta local'}).status_code==200
    r=client.get('/api/calendars/events?month=2026-09')
    assert any('Fiesta local' in x['title'] for x in r.json()['items'])
    hid=client.get('/api/holidays/config').json()['local'][0]['id']
    assert client.delete('/api/holidays/local/'+str(hid)).status_code==200
    assert client.put('/api/holidays/config',json={'region':'MD','enabled':False}).status_code==200
    assert client.get('/api/calendars/events?month=2026-01').json()['items']==[]

def test_backup_includes_sqlite_and_uploads_but_not_credentials(home,monkeypatch):
    client,data=home
    (data/'uploads'/'wallpaper.webp').write_bytes(b'%PDF-1.5 fake')
    client.put('/api/ha/config',json={'url':'http://192.168.1.10:8123','token':'private-token'})
    r=client.post('/api/backups')
    assert r.status_code==200,r.text
    name=r.json()['filename']
    assert name.startswith('ma-hogar-')
    files=client.get('/api/backups').json()['items']
    assert any(f['filename']==name for f in files)
    content=client.get('/api/backups/'+name)
    assert content.status_code==200
    with zipfile.ZipFile(__import__('io').BytesIO(content.content)) as z:
        assert 'hogar.sqlite3' in z.namelist()
        assert 'uploads/wallpaper.webp' in z.namelist()
        assert not any('ha-secret.key' in x for x in z.namelist())
        assert z.read('uploads/wallpaper.webp').startswith(b'%PDF-')
        dest=data/'verify.sqlite3';dest.write_bytes(z.read('hogar.sqlite3'))
        with sqlite3.connect(dest) as db:assert db.execute('SELECT count(*) FROM users').fetchone()[0]==1
    with pytest.raises(ValueError):backups.backup_path('../../etc/passwd')
    assert client.get('/api/backups/no.zip').status_code==404

def test_new_backup_can_be_restored(home,monkeypatch):
    client,data=home
    name=client.post('/api/backups').json()['filename']
    from scripts import restore_backup
    target=data/'otra';target.mkdir()
    monkeypatch.setattr(restore_backup,'DATA',target)
    restore_backup.restore(data/'backups'/name)
    with sqlite3.connect(target/'hogar.sqlite3') as db:assert db.execute('SELECT COUNT(*) FROM users').fetchone()[0]==1
