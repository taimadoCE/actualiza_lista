import re
import base64
import json

from workers import WorkerEntrypoint, fetch


# ==========================================
# CONFIGURACIÓN
# ==========================================

URL_ORIGEN = (
    "[https://raw.githubusercontent.com/](https://raw.githubusercontent.com/)"
    "USUARIO_ORIGEN/REPOSITORIO_ORIGEN/refs/heads/main/"
    "ARCHIVO_ORIGEN"
)

ARCHIVO_SALIDA = "lista_origen.m3u"


# ==========================================
# DESCARGAR LISTA ORIGINAL
# ==========================================

async def descargar_lista():

    print("Descargando lista original...")

    response = await fetch(
        URL_ORIGEN,
        headers={"User-Agent": "Cloudflare-Worker"},
        cache="no-store"
    )

    if not response.ok:
        raise Exception(
            f"Error descargando lista: HTTP {response.status}"
        )

    contenido = await response.text()

    contenido = contenido.lstrip("\ufeff")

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

        nombre = re.sub(
            r'^[^\w]*',
            '',
            nombre_original,
            flags=re.UNICODE
        )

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
# ACTUALIZAR ARCHIVO EN GITHUB
# ==========================================

async def actualizar_github(contenido, env):

    owner = env.GITHUB_OWNER
    repo = env.GITHUB_REPO
    branch = env.GITHUB_BRANCH
    token = env.GITHUB_TOKEN

    url = (
        f"[https://api.github.com/repos/](https://api.github.com/repos/)"
        f"{owner}/{repo}/contents/{ARCHIVO_SALIDA}"
        f"?ref={branch}"
    )

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
        "User-Agent": "Cloudflare-M3U-Worker"
    }

    # Obtener archivo existente

    response = await fetch(
        url,
        method="GET",
        headers=headers,
        cache="no-store"
    )

    sha = None
    contenido_actual = None

    if response.status == 200:

        archivo = await response.json()

        sha = archivo["sha"]

        raw_url = archivo.get("download_url")

        if raw_url:

            raw_response = await fetch(
                raw_url,
                cache="no-store"
            )

            if not raw_response.ok:
                raise Exception(
                    "No se pudo descargar el archivo actual de GitHub."
                )

            contenido_actual = await raw_response.text()

        elif archivo.get("content"):

            contenido_actual = base64.b64decode(
                archivo["content"]
            ).decode("utf-8")

        else:
            raise Exception(
                "GitHub no ha proporcionado el contenido del archivo."
            )

    elif response.status != 404:

        error = await response.text()

        raise Exception(
            f"Error consultando GitHub: "
            f"HTTP {response.status} - {error}"
        )

    # Comprobar diferencias

    if contenido == contenido_actual:

        print("No hay cambios en la lista.")
        return

    print("Se han detectado cambios. Actualizando GitHub...")

    # Codificar contenido en Base64

    contenido_b64 = base64.b64encode(
        contenido.encode("utf-8")
    ).decode("ascii")

    body = {
        "message": "Actualizacion automatica de lista M3U",
        "content": contenido_b64,
        "branch": branch
    }

    if sha:
        body["sha"] = sha

    # Crear o actualizar archivo

    response = await fetch(
        url.split("?"),
        method="PUT",
        headers=headers,
        body=json.dumps(body)
    )

    if not response.ok:

        error = await response.text()

        raise Exception(
            f"Error actualizando GitHub: "
            f"HTTP {response.status} - {error}"
        )

    print("Lista M3U actualizada correctamente.")


# ==========================================
# WORKER PRINCIPAL
# ==========================================

class Default(WorkerEntrypoint):

    async def scheduled(self, controller, env, ctx):

        try:

            print("===================================")
            print("INICIANDO ACTUALIZACIÓN M3U")
            print("===================================")

            print(f"Cron: {controller.cron}")

            contenido = await descargar_lista()

            contenido = limpiar_group_title(contenido)

            contenido = limpiar_nombres_canales(contenido)

            contenido = eliminar_extgrp(contenido)

            await actualizar_github(contenido, self.env)

            print("===================================")
            print("ACTUALIZACIÓN COMPLETADA")
            print("===================================")

        except Exception as error:

            print(f"ERROR: {error}")
            raise
