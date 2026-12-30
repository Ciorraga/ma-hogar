# Economía

Economía se rellena únicamente con los extractos del banco. Pulsa **Subir extracto** o arrastra el archivo a la pantalla.

## Archivos admitidos

- Excel (`.xlsx`, `.xls`) y CSV de cualquier banco cuyas columnas se reconozcan.
- PDF de ING con texto seleccionable. Cada banco maqueta el PDF a su manera: con otros, descarga Excel o CSV.

Si las columnas no se reconocen, indícalas una vez en **Ajustes → Bancos y extractos**.

Puedes subir extractos que se solapen: solo se añade lo que falte. Las filas que no se puedan leer se avisan. El archivo no se guarda, solo sus movimientos.

## Tipos de gasto

Se asignan por este orden:

1. Lo que hayas corregido antes para ese comercio.
2. El nombre del comercio, si es conocido.
3. La categoría que traiga el propio banco.

Lo demás queda **Sin clasificar**. Al cambiar el tipo de un movimiento se cambian los del mismo comercio y se recuerda para los próximos extractos. Con Bizum, transferencias y cajeros solo cambia ese movimiento.

Los traspasos entre cuentas propias no cuentan como gasto ni como ingreso, y las devoluciones de un comercio restan de su tipo.

La lista de comercios está en `backend/economy.py`, por si quieres ampliarla.

## Quitar un extracto

En **Extractos subidos** puedes eliminar uno con todos sus movimientos.
