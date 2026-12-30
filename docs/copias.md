# Copias de seguridad

Mientras la aplicación está en marcha crea una copia al día. También puedes crearlas y descargarlas en **Ajustes → Copias de seguridad**. Se conservan unas siete diarias y cuatro semanales.

Cada ZIP incluye la base de datos y los archivos subidos, pero no la clave que cifra el token de Home Assistant.

Si el servidor es una Raspberry Pi, descarga copias de vez en cuando o guárdalas en otro disco: una tarjeta SD puede fallar.

## Guardarlas en otro disco

En `docker-compose.yml`, cambia `ma_hogar_backups:/backups` por una carpeta del equipo en la que pueda escribir el usuario con UID 10001:

```yaml
volumes:
  - ma_hogar_data:/data
  - /mnt/usb/ma-hogar:/backups
```

## Restaurar

Hazlo siempre con la aplicación parada.

Con Docker:

```bash
docker compose stop ma-hogar
docker compose run --rm --no-deps --entrypoint python ma-hogar \
  /app/scripts/restore_backup.py /backups/NOMBRE_DE_LA_COPIA.zip
docker compose up -d
```

Sin Docker:

```bash
DATA_DIR=local-data python scripts/restore_backup.py backups/NOMBRE_DE_LA_COPIA.zip
```

Antes de restaurar se guarda lo que había con la extensión `.pre-restore`. No restaures archivos ZIP de origen desconocido.
