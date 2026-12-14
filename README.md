# Actualizador automático de listas M3U con Cloudflare Workers

Worker de Cloudflare escrito en Python que descarga, limpia y actualiza automáticamente una lista M3U en un repositorio de GitHub. Se ejecuta cada 15 minutos mediante un Cron Trigger y sustituye al proceso anterior basado en GitHub Actions.

El resultado es un archivo `lista_origen.m3u` siempre actualizado en el repositorio.

## Tabla de contenidos

1. [Características](#características)
2. [Funcionamiento](#funcionamiento)
3. [Estructura del proyecto](#estructura-del-proyecto)
4. [Programación automática](#programación-automática)
5. [Configuración de GitHub](#configuración-de-github)
6. [Configuración de Cloudflare](#configuración-de-cloudflare)
7. [Código principal](#código-principal)
8. [Instalación](#instalación)
9. [Pruebas en local](#pruebas-en-local)
10. [Despliegue](#despliegue)
11. [Supervisión y registros](#supervisión-y-registros)
12. [Solución de problemas](#solución-de-problemas)
13. [Seguridad](#seguridad)
14. [Tecnologías](#tecnologías)

## Características

- Descarga automática de la lista M3U original.
- Validación de que el contenido es una lista M3U (`#EXTM3U`).
- Limpieza de nombres de grupos (`group-title`).
- Limpieza de nombres de canales.
- Eliminación de líneas `EXTGRP`.
- Detección de cambios respecto al archivo existente.
- Actualización automática del archivo en GitHub.
- Sin commits cuando no hay cambios.
- Ejecución programada cada 15 minutos.
- Registro de errores y resultados con Cloudflare Observability.

## Funcionamiento

1. Cloudflare ejecuta el Worker mediante un Cron Trigger.
2. El Worker descarga la lista M3U desde su URL de origen.
3. Comprueba que el contenido es una lista M3U válida.
4. Limpia los nombres de los grupos.
5. Limpia los nombres de los canales.
6. Elimina las líneas `EXTGRP`.
7. Consulta el archivo existente en GitHub.
8. Compara ambos contenidos.
9. Si hay diferencias, actualiza `lista_origen.m3u` mediante la API de GitHub.
10. Si no las hay, termina sin generar un commit.

```text
          CLOUDFLARE WORKERS
                  |
          Cron Trigger (cada 15 min)
                  |
                  v
          Descargar lista M3U
                  |
                  v
          Validar contenido
                  |
                  v
          Limpiar group-title
                  |
                  v
          Limpiar nombres de canales
                  |
                  v
          Eliminar líneas EXTGRP
                  |
                  v
          Consultar GitHub
                  |
                  v
          Comparar contenidos
                  |
             +----+----+
             |         |
          Cambios    Sin cambios
             |         |
             v         v
        Actualizar   Finalizar
          GitHub
             |
             v
       lista_origen.m3u
```

## Estructura del proyecto

Los archivos específicos de Cloudflare están dentro de la carpeta `Cloudflare`.

```text
actualiza_lista/
│
├── lista_origen.m3u
│
└── Cloudflare/
    │
    ├── wrangler.jsonc
    │
    └── src/
        └── entry.py
```

Los archivos adicionales, como `package.json` y `pyproject.toml`, se generan al inicializar Cloudflare Workers.

## Programación automática

El Cron Trigger se define en `wrangler.jsonc`:

```json
"triggers": {
  "crons": [
    "*/15 * * * *"
  ]
}
```

La expresión ejecuta el proceso en los minutos 00, 15, 30 y 45 de cada hora. No hace falta tener un ordenador encendido ni lanzar nada manualmente.

## Configuración de GitHub

El Worker usa la API oficial de GitHub para consultar y actualizar el archivo de destino.

| Variable | Descripción |
|---|---|
| `GITHUB_OWNER` | Propietario del repositorio |
| `GITHUB_REPO` | Nombre del repositorio |
| `GITHUB_BRANCH` | Rama donde se encuentra el archivo |
| `GITHUB_TOKEN` | Secreto de autenticación de GitHub |

Las tres primeras variables se configuran en `wrangler.jsonc`. El token se guarda como secreto de Cloudflare y nunca debe incluirse en el código fuente.

### Crear el token de GitHub

Crea un **Fine-grained Personal Access Token** con acceso únicamente al repositorio de destino y este permiso:

- Repository permissions → **Contents: Read and write**

### Guardar el secreto en Cloudflare

Desde la carpeta del proyecto:

```bash
npx wrangler secret put GITHUB_TOKEN
```

Introduce el token cuando Wrangler lo solicite.

## Configuración de Cloudflare

Archivo `wrangler.jsonc`:

```jsonc
{
  "$schema": "node_modules/wrangler/config-schema.json",
  "name": "actualizador-m3u",
  "main": "src/entry.py",

  "workers_dev": false,
  "preview_urls": false,

  "compatibility_date": "2026-12-08",
  "compatibility_flags": [
    "python_workers"
  ],
  "observability": {
    "enabled": true
  },
  "triggers": {
    "crons": [
      "*/15 * * * *"
    ]
  },
  "vars": {
    "GITHUB_OWNER": "TU_PROPIETARIO",
    "GITHUB_REPO": "TU_REPOSITORIO",
    "GITHUB_BRANCH": "main"
  }
}
```

Sustituye:

- `TU_PROPIETARIO`: propietario del repositorio de destino.
- `TU_REPOSITORIO`: nombre del repositorio de destino.

El nombre del Worker (`name`) debe coincidir con el usado en Cloudflare.

## Código principal

Archivo `src/entry.py`. **Importante:** antes de usarlo, sustituye la URL de ejemplo por la URL real de la lista M3U original.

```python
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
```

## Instalación

Requisitos: Node.js, npm y [uv](https://docs.astral.sh/uv/).

1. Crea la carpeta del proyecto:

   ```bash
   mkdir actualizar-lista-m3u
   cd actualizar-lista-m3u
   ```

2. Crea `package.json`:

   ```bash
   npm init -y
   ```

3. Crea el proyecto Python Worker:

   ```bash
   uvx --from workers-py pywrangler init
   ```

   Opciones a seleccionar:

   - Template: **Worker only**
   - Git version control: **No**
   - Directorio: el indicado para el proyecto

4. Instala Wrangler:

   ```bash
   npm install --save-dev wrangler
   ```

## Pruebas en local

Inicia el entorno de desarrollo con la simulación de ejecuciones programadas:

```bash
npm run dev -- --test-scheduled
```

En otra terminal, lanza la ejecución programada:

```bash
curl "http://localhost:8787/cdn-cgi/local/scheduled?cron=*+*+*+*+*"
```

El resultado aparece en la terminal donde corre el Worker. Mensajes esperados:

```text
INICIANDO ACTUALIZACIÓN M3U

Descargando lista original...
Descarga completada.

Limpiando nombres de grupos...
Group-title modificados: ...

Limpiando nombres de canales...
Nombres de canales modificados: ...

Eliminando líneas EXTGRP...
Líneas EXTGRP eliminadas: ...

Se han detectado cambios. Actualizando GitHub...

Lista M3U actualizada correctamente.

ACTUALIZACIÓN COMPLETADA
```

También puede aparecer `No hay cambios en la lista.`, que es normal cuando el archivo ya está actualizado.

## Despliegue

Configura antes el secreto `GITHUB_TOKEN` en Cloudflare y después publica:

```bash
npm run deploy
```

Una vez desplegado, el Worker se ejecuta automáticamente según el Cron Trigger.

## Supervisión y registros

Consulta las ejecuciones y errores en:

1. Cloudflare Dashboard.
2. Workers & Pages.
3. Selecciona el Worker.
4. Logs u Observability.

Para comprobar la programación, ve a **Settings → Triggers → Cron Triggers**. Debe aparecer:

```text
*/15 * * * *
```

## Solución de problemas

**Error al descargar la lista**

- Comprueba que la URL de origen es correcta.
- Comprueba que el archivo original sigue disponible.
- Comprueba que el contenido descargado empieza por `#EXTM3U`.

**Error de autenticación con GitHub**

- Comprueba que el secreto `GITHUB_TOKEN` está configurado en Cloudflare.
- Comprueba que el token no ha caducado.
- Comprueba que tiene permisos de lectura y escritura sobre *Contents* del repositorio.

**Error al actualizar el archivo**

- Comprueba que el propietario y el nombre del repositorio son correctos.
- Comprueba que la rama configurada existe.
- Comprueba que el archivo de destino es accesible.

**"No hay cambios en la lista"**

No es un error. El contenido procesado coincide con el archivo existente en GitHub, así que no se genera ningún commit.

## Seguridad

- No incluyas tokens de GitHub en el código.
- No publiques contraseñas ni secretos.
- No guardes credenciales directamente en `wrangler.jsonc`.
- Usa secretos de Cloudflare para las credenciales.
- Limita los permisos del token al repositorio necesario.
- No compartas archivos locales que contengan credenciales.

## Tecnologías

- Cloudflare Workers
- Python Workers
- Wrangler
- GitHub REST API
- Cron Triggers

## Resultado final

La lista M3U se mantiene actualizada sin GitHub Actions ni un ordenador encendido. Cloudflare ejecuta el proceso cada 15 minutos, descarga la lista original, aplica las limpiezas y actualiza el archivo de destino cuando detecta cambios.
