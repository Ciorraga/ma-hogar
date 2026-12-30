# Home Assistant

ma-hogar no instala Home Assistant: se conecta al que ya tengas.

1. En Home Assistant, abre tu perfil → **Seguridad** y crea un token de acceso de larga duración.
2. En ma-hogar, ve a **Ajustes → Home Assistant** e indica la dirección local (por ejemplo, `http://192.168.1.50:8123`) y el token.
3. Guarda, comprueba la conexión, busca los dispositivos, marca los que quieras y guarda la selección.

## A tener en cuenta

- La dirección debe ser accesible **desde el servidor de ma-hogar**. Con Docker, `localhost` apunta al propio contenedor: usa la IP del equipo.
- Solo se admiten direcciones locales y solo se puede actuar sobre los dispositivos seleccionados.
- El token se cifra con una clave guardada junto a los datos (`ha-secret.key`). Esa clave no entra en las copias de seguridad: al restaurar en otra instalación, vuelve a introducir el token.
