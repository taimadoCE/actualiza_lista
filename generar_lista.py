
from pathlib import Path
from urllib.request import Request, urlopen
import re
import sys


# ==========================================
# CONFIGURACIÓN
# ==========================================

URL_ORIGEN = (
    "https://raw.githubusercontent.com/"
    "diegofornite1983-lgtm/Mi-lista-/refs/heads/main/"
    "Mi%20lista%20acestream"
)

ARCHIVO_SALIDA = Path("lista_origen.m3u")


# ==========================================
# DESCARGAR LISTA ORIGINAL
# ==========================================

def descargar_lista():
    print("Descargando lista original...")

    request = Request(
        URL_ORIGEN,
        headers={"User-Agent": "GitHub-Actions"}
    )

    with urlopen(request, timeout=60) as response:
        contenido = response.read().decode("utf-8-sig")

    if not contenido.lstrip().startswith("#EXTM3U"):
        raise ValueError(
            "El archivo descargado no es una lista M3U válida."
        )

    print("Descarga completada.")

    return contenido


# ==========================================
# LIMPIAR NOMBRES DE GROUP-TITLE
# ==========================================

def limpiar_group_title(contenido):
    print("Limpiando nombres de grupos...")

    cambios = 0

    def limpiar(match):
        nonlocal cambios

        nombre_original = match.group(2)

        # Eliminar caracteres iniciales que no sean
        # letras ni números.
        nombre = re.sub(
            r'^[^\w]*',
            '',
            nombre_original,
            flags=re.UNICODE
        )

        # Eliminar caracteres finales que no sean
        # letras ni números.
        nombre = re.sub(
            r'[^\w]*$',
            '',
            nombre,
            flags=re.UNICODE
        )

        nombre = nombre.strip()

        if nombre != nombre_original:
            cambios += 1

        return match.group(1) + nombre + '"'

    contenido = re.sub(
        r'(?i)(group-title\s*=\s*")([^"]*)"',
        limpiar,
        contenido
    )

    print(f"Group-title modificados: {cambios}")

    return contenido


# ==========================================
# LIMPIAR NOMBRES DE LOS CANALES
# ==========================================

def limpiar_nombres_canales(contenido):
    print("Limpiando nombres de canales...")

    cambios = 0

    def limpiar(match):
        nonlocal cambios

        prefijo = match.group(1)
        nombre_original = match.group(2)

        # Eliminar símbolos, emojis, puntuación y espacios
        # que aparezcan al principio del nombre.
        nombre = re.sub(
            r'^[^\w]*',
            '',
            nombre_original,
            flags=re.UNICODE
        )

        nombre = nombre.lstrip()

        if nombre != nombre_original:
            cambios += 1

        return prefijo + nombre

    contenido = re.sub(
        r'(?m)^(#EXTINF:[^\r\n]*,)([^\r\n]*)',
        limpiar,
        contenido
    )

    print(f"Nombres de canales modificados: {cambios}")

    return contenido


# ==========================================
# ELIMINAR LÍNEAS EXTGRP
# ==========================================

def eliminar_extgrp(contenido):
    print("Eliminando líneas EXTGRP...")

    lineas_originales = contenido.splitlines(keepends=True)

    lineas_finales = [
        linea
        for linea in lineas_originales
        if not re.match(
            r'^\s*#?EXTGRP\b',
            linea,
            flags=re.IGNORECASE
        )
    ]

    eliminadas = len(lineas_originales) - len(lineas_finales)

    print(f"Líneas EXTGRP eliminadas: {eliminadas}")

    return "".join(lineas_finales)


# ==========================================
# GUARDAR LISTA FINAL
# ==========================================

def guardar_lista(contenido):
    ARCHIVO_SALIDA.write_text(
        contenido,
        encoding="utf-8",
        newline=""
    )

    print(f"Archivo generado: {ARCHIVO_SALIDA}")


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():
    try:
        contenido = descargar_lista()

        # 1. Limpiar nombres de grupos.
        contenido = limpiar_group_title(contenido)

        # 2. Limpiar nombres de canales.
        contenido = limpiar_nombres_canales(contenido)

        # 3. Eliminar líneas EXTGRP.
        contenido = eliminar_extgrp(contenido)

        # 4. Guardar lista definitiva.
        guardar_lista(contenido)

        print("-----------------------------------")
        print("ACTUALIZACIÓN COMPLETADA")
        print("-----------------------------------")

    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
