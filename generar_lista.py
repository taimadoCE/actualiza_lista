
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
        # letras ni números (incluye espacios Unicode).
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

        # Eliminar espacios sobrantes.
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

        contenido = limpiar_group_title(contenido)

        guardar_lista(contenido)

        print("-----------------------------------")
        print("ACTUALIZACIÓN COMPLETADA")
        print("-----------------------------------")

    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
