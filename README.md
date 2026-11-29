# Actualiza lista M3U

Descarga una lista M3U de otro repositorio, la limpia y la guarda como `lista_origen.m3u`. Un workflow de GitHub Actions lo hace automáticamente cada hora.

## Archivos

### `generar_lista.py`

Script en Python 3 (sin dependencias externas) que:

1. Descarga la lista original desde la URL definida en `URL_ORIGEN`.
2. Comprueba que el contenido empiece por `#EXTM3U`. Si no, termina con error.
3. Limpia los `group-title`: quita los símbolos, emojis y espacios del principio y del final.
4. Limpia los nombres de canal (el texto tras la coma en `#EXTINF`): quita los símbolos y espacios del principio.
5. Elimina las líneas `EXTGRP` / `#EXTGRP`.
6. Guarda el resultado en `lista_origen.m3u`.

### `.github/workflows/actualizar-lista.yml`

Workflow "Actualizar lista M3U" que:

- Se ejecuta cada hora, en el minuto 3 (hora UTC), o a mano desde la pestaña *Actions*.
- Ejecuta `generar_lista.py`.
- Si `lista_origen.m3u` ha cambiado, hace commit y push con el usuario `github-actions[bot]`. Si no ha cambiado, no hace nada.
- Usa el permiso `contents: write` y evita ejecuciones simultáneas con un grupo de concurrencia.

### `lista_origen.m3u`

Lista resultante. La genera y actualiza el workflow automáticamente.

## Uso local

```bash
python generar_lista.py
```

## Configuración

- Cambia la lista de origen editando `URL_ORIGEN` en `generar_lista.py`.
- Cambia la frecuencia editando la línea `cron` de `actualizar-lista.yml`.
