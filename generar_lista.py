
from pathlib import Path
from urllib.request import Request, urlopen
import re
import sys
import unicodedata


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
# LIMPIAR TODOS LOS SÍMBOLOS DE GROUP-TITLE
# ==========================================

def limpiar_group_title(contenido):
    print("Limpiando group-title...")

    cambios = 0

    def limpiar(match):
        nonlocal cambios

        valor = match.group(2)
        original = valor

        while valor:
            caracter = valor[0]
            categoria = unicodedata.category(caracter)

            if (
                categoria.startswith("S")
                or categoria.startswith("P")
                or categoria.startswith("C")
                or caracter.isspace()
            ):
                valor = valor[1:]
            else:
                break

        if valor != original:
            cambios += 1

        return match.group(1) + valor + '"'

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
