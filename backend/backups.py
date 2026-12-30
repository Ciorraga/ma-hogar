"""Consistent SQLite+uploaded-files backups. HA encryption key not included."""
from __future__ import annotations
import asyncio, hashlib, io, json, os, sqlite3, threading, zipfile
from datetime import datetime, timezone
from pathlib import Path
from . import core

BACKUP_DIR=Path(os.getenv('BACKUP_DIR',str(core.DATA_DIR.parent/'backups')))
BACKUP_DIR.mkdir(parents=True,exist_ok=True)
_LOCK=threading.Lock()
MAX_BACKUP_SIZE=750_000_000

def create_backup():
    with _LOCK:
        stamp=datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
        filename=f'ma-hogar-{stamp}.zip'
        tmp=BACKUP_DIR/(filename+'.tmp')
        dest=BACKUP_DIR/filename
        try:
            with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
                # SQLite online backup handles WAL and ongoing writers safely.
                backup_file=core.DATA_DIR/('backup-'+stamp+'.sqlite3')
                try:
                    src=sqlite3.connect(core.DB,timeout=20)
                    try:
                        with sqlite3.connect(backup_file) as dst:src.backup(dst)
                    finally:src.close()
                    z.write(backup_file,'hogar.sqlite3')
                finally:backup_file.unlink(missing_ok=True)
                count=0
                for path in sorted((core.DATA_DIR/'uploads').rglob('*')):
                    if not path.is_file():continue
                    if not path.resolve().is_relative_to((core.DATA_DIR/'uploads').resolve()):continue
                    z.write(path,'uploads/'+path.relative_to(core.DATA_DIR/'uploads').as_posix())
                    count+=1
                z.writestr('backup-info.json',json.dumps({'version':4,'created_at':datetime.now(timezone.utc).isoformat(),
                   'uploaded_files':count,'notice':'Contiene datos personales y un token cifrado de Home Assistant; guardar en un lugar privado. No incluye la clave de cifrado.'}))
            if tmp.stat().st_size>MAX_BACKUP_SIZE:raise ValueError('La copia supera 750 MB; usa un destino con más capacidad.')
            os.replace(tmp,dest)
            prune()
            return metadata(dest)
        finally:tmp.unlink(missing_ok=True)

def metadata(path):
    s=path.stat();return {'filename':path.name,'bytes':s.st_size,'created_at':datetime.fromtimestamp(s.st_mtime,timezone.utc).isoformat()}

def list_backups():
    return [metadata(p) for p in sorted(BACKUP_DIR.glob('ma-hogar-*.zip'),reverse=True) if p.is_file()]

def prune():
    # 7 recent daily backups; up to 4 older weekly reference points.
    paths=sorted((p for p in BACKUP_DIR.glob('ma-hogar-*.zip') if p.is_file()),reverse=True)
    kept_days=set();kept_weeks=set()
    for p in paths:
        d=datetime.fromtimestamp(p.stat().st_mtime,timezone.utc)
        day=d.date().isoformat();week=d.strftime('%G-%V')
        if day not in kept_days and len(kept_days)<7:kept_days.add(day);continue
        if week not in kept_weeks and len(kept_weeks)<4:kept_weeks.add(week);continue
        p.unlink()

def backup_path(filename):
    if not filename.startswith('ma-hogar-') or not filename.endswith('.zip') or Path(filename).name!=filename:
        raise ValueError('Nombre de copia no válido')
    result=BACKUP_DIR/filename
    if not result.is_file():raise FileNotFoundError(filename)
    return result

async def scheduler():
    # Do not launch external cron or write to repository. Run daily only while app is live.
    while True:
        try:
            if not core.DB.is_file():
                await asyncio.sleep(3600);continue
            day=datetime.now(timezone.utc).strftime('%Y%m%d')
            if not any(p.name.startswith('ma-hogar-'+day) for p in BACKUP_DIR.glob('ma-hogar-*.zip')):
                await asyncio.to_thread(create_backup)
        except Exception as exc:
            import logging
            logging.getLogger('ma-hogar').warning('Backup automático: %s',str(exc))
        await asyncio.sleep(3600)
