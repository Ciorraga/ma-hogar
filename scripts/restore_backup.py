"""OFFLINE restore of a trusted ma-hogar backup. Stop the web process first.

Example:
  docker compose stop ma-hogar
  docker compose run --rm --no-deps --entrypoint python ma-hogar /app/scripts/restore_backup.py /backups/ma-hogar-...zip
"""
from __future__ import annotations
import os, shutil, sqlite3, sys, tempfile, zipfile
from pathlib import Path

DATA=Path(os.environ.get('DATA_DIR','/data'))
MAX_UNPACKED=2_000_000_000

def restore(archive):
    archive=Path(archive)
    if not archive.is_file() or not zipfile.is_zipfile(archive):raise ValueError('Copia ZIP incorrecta.')
    with zipfile.ZipFile(archive) as z:
        members=z.infolist()
        if not any(i.filename=='hogar.sqlite3' for i in members):raise ValueError('La copia no incluye SQLite.')
        if sum(i.file_size for i in members)>MAX_UNPACKED:raise ValueError('La copia descomprimida es demasiado grande.')
        for entry in members:
            name=entry.filename
            if name not in ('hogar.sqlite3','backup-info.json') and not name.startswith('uploads/'):
                raise ValueError('Contenido inesperado: '+name)
            path=Path(name)
            if path.is_absolute() or '..' in path.parts or (entry.external_attr >> 16)&0o170000==0o120000:
                raise ValueError('Ruta insegura en la copia.')
        with tempfile.TemporaryDirectory(prefix='ma-hogar-restore-',dir=DATA) as work:
            root=Path(work)
            z.extractall(root)
            restored=root/'hogar.sqlite3'
            db=sqlite3.connect(f'file:{restored}?mode=ro',uri=True)
            try:
                if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('SQLite no supera integrity_check.')
                for table in ('users','settings'):
                    db.execute('SELECT 1 FROM '+table+' LIMIT 1')
            finally:db.close()
            stamp='pre-restore'
            dbpath=DATA/'hogar.sqlite3'
            if dbpath.exists():shutil.copy2(dbpath,DATA/('hogar.sqlite3.'+stamp))
            dest=DATA/'uploads'
            if dest.exists():
                saved=DATA/'uploads.pre-restore'
                if saved.exists():shutil.rmtree(saved)
                dest.rename(saved)
            (root/'uploads').rename(dest) if (root/'uploads').exists() else dest.mkdir(parents=True)
            os.replace(restored,dbpath)
            for suffix in ('-wal','-shm'):(DATA/('hogar.sqlite3'+suffix)).unlink(missing_ok=True)
    print('Restauración completada. Arranca ahora ma-hogar y vuelve a iniciar sesión.')
    print('Si restauras en una instalación distinta, tendrás que introducir otra vez el token de Home Assistant.')

if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('Uso: restore_backup.py /backups/ma-hogar-xxxx.zip')
    restore(sys.argv[1])
