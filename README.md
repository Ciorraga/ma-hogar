![ma-hogar: panel de gestión del hogar](docs/img/banner.jpg)

# ma-hogar

![Versión 1.0.0](https://img.shields.io/badge/versi%C3%B3n-1.0.0-blue)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](#instalación-con-docker)
![Raspberry Pi: ARM64](https://img.shields.io/badge/Raspberry%20Pi-ARM64-A22846?logo=raspberrypi&logoColor=white)
[![Compatible con Home Assistant](https://img.shields.io/badge/Home%20Assistant-compatible-18BCF2?logo=homeassistant&logoColor=white)](docs/home-assistant.md)

Panel familiar autoalojado y en español: el tiempo, el calendario, la domótica, las noticias y los gastos de casa en una sola web. Funciona en un PC o en una Raspberry Pi, y tus datos se quedan en tu equipo.

![Pantalla de inicio](docs/img/inicio.jpg)

*Las capturas usan datos inventados.*

## Qué hace

- **Inicio:** reloj, tiempo, próximos eventos, domótica y noticias sobre un cielo que cambia con la hora y el tiempo de tu localidad. Los bloques se pueden ocultar y reordenar.
- **Economía:** subes el extracto del banco y ves gastos e ingresos por meses y por tipo. [Guía](docs/economia.md).
- **Domótica:** controla luces, enchufes, persianas, ventiladores y termostatos mediante Home Assistant. [Guía](docs/home-assistant.md).
- **Calendario:** calendarios privados de Google (iCal, solo lectura) y festivos de España.
- **Noticias:** las fuentes RSS que elijas.
- **Extras:** hasta dos usuarios, tema claro y oscuro, foto de fondo, modo tablet y [copias de seguridad](docs/copias.md) diarias.

![Economía](docs/img/economia.jpg)

## Instalación con Docker

Necesitas Docker con el complemento Compose, en Linux AMD64 o ARM64 (Raspberry Pi OS de 64 bits).

```bash
git clone https://github.com/Ciorraga/ma-hogar.git
cd ma-hogar
cp .env.example .env
docker compose up -d --build
```

Abre <http://localhost:8080> y crea el primer usuario. El segundo se crea desde Ajustes.

Para entrar desde otros dispositivos de casa, pon `HOST_BIND=0.0.0.0` en `.env`, repite `docker compose up -d` y abre `http://IP_DEL_SERVIDOR:8080`. Crea el primer usuario nada más arrancar: hasta entonces puede hacerlo cualquiera en tu red.

Para actualizar:

```bash
git pull
docker compose up -d --build
```

> No uses `docker compose down -v`: borra la base de datos y las copias.

## Sin Docker

Necesitas Python 3.12 o posterior.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --host 127.0.0.1 --port 8080
```

Los datos se guardan en `local-data/` y las copias en `backups/`.

## Configuración

| Variable | Valor por defecto | Para qué sirve |
| --- | --- | --- |
| `HOST_BIND` | `127.0.0.1` | Con Docker, dirección en la que se publica el puerto. |
| `COOKIE_SECURE` | `0` | Ponlo a `1` solo si accedes por HTTPS. |
| `DATA_DIR` | `local-data` (`/data` en Docker) | Base de datos y archivos. |
| `BACKUP_DIR` | `backups` (`/backups` en Docker) | Copias de seguridad. |

Lo demás se configura en **Ajustes**: localidades del tiempo, calendarios, noticias, festivos, Home Assistant, bancos y apariencia.

- **Calendario de Google:** en la web de Google Calendar, abre los ajustes del calendario, entra en «Integrar el calendario» y copia la dirección secreta en formato iCal. Trátala como una contraseña.
- **Festivos:** elige tu comunidad. Los festivos locales de tu municipio se añaden a mano.

## Seguridad y privacidad

- Está pensado **solo para tu red local**. No lo expongas a Internet ni abras el puerto en el router: sin un proxy HTTPS, el tráfico va sin cifrar.
- Las contraseñas se guardan con `scrypt` y el token de Home Assistant, cifrado.
- Los extractos se procesan en tu servidor y el archivo no se conserva.
- Sí salen conexiones a Internet para el tiempo (Open-Meteo), la búsqueda de localidades, los calendarios y las fuentes RSS. Las imágenes de las noticias las carga tu navegador desde cada medio.
- Las copias de seguridad contienen datos personales: guárdalas en un sitio privado.

## Desarrollo

Backend en FastAPI con SQLite; frontend en HTML, CSS y JavaScript sin framework ni paso de compilación.

```text
backend/    API y lógica
frontend/   Interfaz web
scripts/    Restauración de copias
tests/      Pruebas de Python y JavaScript
docs/       Guías
```

```bash
pip install -r requirements-dev.txt
python -m pytest -q
node --test tests/*.cjs
```

## Licencia

[MIT](LICENSE). La tipografía [Onest](frontend/fonts/OFL.txt) se distribuye con la licencia SIL Open Font License, y cada dependencia de Python conserva la suya.
