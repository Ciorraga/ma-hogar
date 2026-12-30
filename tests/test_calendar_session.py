"""Regresiones: calendario iCal (repeticiones, varios días, zonas) y caducidad de sesión."""
from datetime import date, datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from backend import core, main
from backend.integrations import parse_ics

def ics(*events):
    body=''.join('BEGIN:VEVENT\r\n'+'\r\n'.join(e)+'\r\nEND:VEVENT\r\n' for e in events)
    return ('BEGIN:VCALENDAR\r\nVERSION:2.0\r\n'+body+'END:VCALENDAR\r\n').encode()

def december(*events):
    return parse_ics(ics(*events),'Familia','#123456',date(2026,12,1),date(2026,12,31))

def test_moved_occurrence_replaces_the_original():
    base=['UID:1','SUMMARY:Inglés','DTSTART;TZID=Europe/Madrid:20261201T170000','DTEND;TZID=Europe/Madrid:20261201T180000','RRULE:FREQ=WEEKLY;COUNT=3']
    moved=['UID:1','SUMMARY:Inglés','RECURRENCE-ID;TZID=Europe/Madrid:20261208T170000','DTSTART;TZID=Europe/Madrid:20261209T170000','DTEND;TZID=Europe/Madrid:20261209T180000']
    assert [e['start'][:10] for e in december(base,moved)]==['2026-12-01','2026-12-09','2026-12-15']

def test_all_day_recurrence_with_until_date():
    items=december(['UID:2','SUMMARY:Basura','DTSTART;VALUE=DATE:20260907','DTEND;VALUE=DATE:20260908','RRULE:FREQ=WEEKLY;UNTIL=20270630'])
    assert [e['start'] for e in items]==['2026-12-07','2026-12-14','2026-12-21','2026-12-28']

def test_excluded_and_cancelled_events_are_hidden():
    items=december(['UID:3','SUMMARY:Clase','DTSTART:20261201T100000Z','RRULE:FREQ=DAILY;COUNT=3','EXDATE:20261202T100000Z'],
                   ['UID:4','SUMMARY:Anulado','STATUS:CANCELLED','DTSTART:20261210T100000Z'])
    assert [e['start'][:10] for e in items]==['2026-12-01','2026-12-03']

def test_multiday_event_started_before_range():
    item,=december(['UID:5','SUMMARY:Vacaciones','DTSTART;VALUE=DATE:20261115','DTEND;VALUE=DATE:20261206'])
    assert (item['start'],item['last_day'],item['all_day'])==('2026-11-15','2026-12-05',True)

def test_utc_events_use_local_day_and_midnight_end_is_exclusive():
    late,evening=december(['UID:6','SUMMARY:Vuelo','DTSTART:20261228T233000Z','DTEND:20261229T010000Z'],
                          ['UID:7','SUMMARY:Cena','DTSTART:20261229T200000Z','DTEND:20261229T230000Z'])
    assert late['start'].startswith('2026-12-29T00:30')
    assert evening['last_day']=='2026-12-29'

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(core,'DB',tmp_path/'hogar.sqlite3')
    monkeypatch.setattr(core,'DATA_DIR',tmp_path)
    monkeypatch.setattr(main.backups,'BACKUP_DIR',tmp_path)
    (tmp_path/'uploads').mkdir()
    with TestClient(main.app) as c:
        assert c.post('/api/auth/setup',json={'username':'demo','display_name':'Demo','password':'Password-demo-123'}).status_code==200
        yield c

def set_expiry(delta):
    with core.connect() as db:db.execute('UPDATE sessions SET expires_at=?',((datetime.now(timezone.utc)+delta).isoformat(),))

def test_session_is_renewed_while_in_use(client):
    assert 'set-cookie' not in client.get('/api/users').headers
    set_expiry(timedelta(days=2))
    assert 'ma_session=' in client.get('/api/users').headers['set-cookie']
    with core.connect() as db:expires=db.execute('SELECT expires_at FROM sessions').fetchone()[0]
    assert datetime.fromisoformat(expires)>datetime.now(timezone.utc)+timedelta(days=20)
    assert 'expires_at' not in client.get('/api/auth/status').json()['user']

def test_expired_session_is_not_renewed(client):
    set_expiry(timedelta(seconds=-1))
    assert client.get('/api/users').status_code==401

def test_logout_wins_over_renewal(client):
    set_expiry(timedelta(days=2))
    assert client.post('/api/auth/logout').status_code==200
    assert client.get('/api/users').status_code==401
