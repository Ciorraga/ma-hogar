"""Persistencia y reglas de negocio de ma-hogar (solo biblioteca estándar)."""
from __future__ import annotations
import hashlib, hmac, os, secrets, sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATA_DIR = Path(os.getenv('DATA_DIR', Path(__file__).resolve().parents[1] / 'local-data'))
DATA_DIR.mkdir(parents=True, exist_ok=True)
(DATA_DIR / 'uploads').mkdir(exist_ok=True)
DB = DATA_DIR / 'hogar.sqlite3'

@contextmanager
def connect():
    con = sqlite3.connect(DB, timeout=20)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys=ON')
    con.execute('PRAGMA busy_timeout=10000')
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def init_db():
    with connect() as db:
        db.executescript('''
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            display_name TEXT NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            expires_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS calendars(id INTEGER PRIMARY KEY, label TEXT NOT NULL, url TEXT NOT NULL,
            color TEXT NOT NULL DEFAULT '#6366f1', created_by INTEGER REFERENCES users(id));
        CREATE TABLE IF NOT EXISTS news_sources(id INTEGER PRIMARY KEY, name TEXT NOT NULL, url TEXT NOT NULL UNIQUE);
        CREATE TABLE IF NOT EXISTS ha_entities(entity_id TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS local_holidays(id INTEGER PRIMARY KEY, date TEXT NOT NULL UNIQUE, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS weather_cities(id INTEGER PRIMARY KEY, geo_id INTEGER UNIQUE, name TEXT NOT NULL, admin1 TEXT NOT NULL DEFAULT '', country TEXT NOT NULL DEFAULT '', latitude REAL NOT NULL, longitude REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS statements(id INTEGER PRIMARY KEY, filename TEXT NOT NULL, bank TEXT,
            created_by INTEGER REFERENCES users(id), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY, statement_id INTEGER NOT NULL REFERENCES statements(id) ON DELETE CASCADE,
            day TEXT NOT NULL, concept TEXT NOT NULL, amount_cents INTEGER NOT NULL, category TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS movements_day ON movements(day);
        CREATE TABLE IF NOT EXISTS category_rules(key TEXT NOT NULL, sign INTEGER NOT NULL, category TEXT NOT NULL, PRIMARY KEY(key,sign));
        CREATE TABLE IF NOT EXISTS bank_profiles(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE, config TEXT NOT NULL);
        ''')
        if not db.execute('SELECT 1 FROM weather_cities LIMIT 1').fetchone():
            db.execute("INSERT INTO weather_cities(name,latitude,longitude) VALUES('Madrid',40.4168,-3.7038)")

def iso_now(): return datetime.now(timezone.utc).isoformat()

def pass_hash(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(),salt=salt,n=2**14,r=8,p=1)
    return salt.hex()+':'+digest.hex()

def pass_verify(password, stored):
    try:
        salt, value = stored.split(':')
        return hmac.compare_digest(pass_hash(password,bytes.fromhex(salt)).split(':')[1],value)
    except (ValueError,TypeError): return False

SESSION_DAYS=21

def session_expiry():
    return (datetime.now(timezone.utc)+timedelta(days=SESSION_DAYS)).isoformat()

def create_session(db, uid):
    token = secrets.token_urlsafe(32)
    db.execute('DELETE FROM sessions WHERE expires_at < ?', (iso_now(),))
    db.execute('INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)',
               (hashlib.sha256(token.encode()).hexdigest(),uid,session_expiry()))
    return token
