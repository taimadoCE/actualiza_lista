📺 Generador automático de lista M3U
Este repositorio contiene un sistema automatizado que descarga una lista M3U desde un repositorio externo de GitHub, realiza varias tareas de limpieza y genera una lista final llamada lista_origen.m3u.
El proceso se ejecuta automáticamente mediante GitHub Actions, sin necesidad de mantener un ordenador encendido ni ejecutar scripts manualmente.
🔄 Funcionamiento
El sistema realiza las siguientes operaciones:
Descarga la lista M3U original desde su repositorio de origen.
Limpia los nombres de los grupos (group-title).
Limpia los nombres de los canales.
Elimina todas las líneas EXTGRP.
Genera el archivo final lista_origen.m3u.
Comprueba si existen cambios respecto a la versión anterior.
Si hay modificaciones, crea un commit y actualiza el repositorio de GitHub.
🧹 Limpieza de la lista
1. Limpieza de nombres de grupos
Elimina los símbolos, emojis, signos de puntuación y espacios que aparecen al principio y al final de cada group-title.
Ejemplos:
AntesDespués⭐ ELCANO ⭐ELCANO🔥 DEPORTES ⚽DEPORTES🏎️ F1 🏎️F1📺 CINECINE💎 PREMIUM 💎PREMIUM
2. Limpieza de nombres de canales
Elimina los símbolos, emojis, signos de puntuación y espacios que aparecen antes del nombre de cada canal.
Ejemplos:
AntesDespués⭐ MOVISTAR PLUSMOVISTAR PLUS🔥 ANTENA 3ANTENA 3🏎️ F1F1📺 LA 1 HDLA 1 HD
Se conserva el resto del nombre del canal.
3. Eliminación de líneas EXTGRP
Elimina completamente todas las líneas que comiencen por EXTGRP o #EXTGRP, independientemente de si utilizan mayúsculas o minúsculas.
Ejemplos:
text
#EXTGRP:DEPORTES
EXTGRP:INFANTIL
#extgrp:CINE

Todas estas líneas desaparecen de la lista final.
⏰ Actualización automática
La automatización está configurada mediante GitHub Actions con la siguiente expresión cron:
yaml
schedule:
  - cron: '3 * * * *'

Esto significa que el proceso se ejecuta todos los días, a todas las horas, en el minuto 3.
Horario UTC:
00:03
01:03
02:03
03:03
Y así sucesivamente.
GitHub Actions utiliza UTC, por lo que el horario local en España depende de la época del año.
También es posible ejecutar el proceso manualmente desde la pestaña Actions, utilizando la opción Run workflow.
📂 Estructura del repositorio
text
repositorio/
│
├── .github/
│   └── workflows/
│       └── actualizar-lista.yml
│
├── generar_lista.py
│
├── lista_origen.m3u
│
└── README.md

🛠️ Tecnologías utilizadas
Python 3: descarga, procesamiento y limpieza de la lista.
GitHub Actions: automatización de las ejecuciones.
Git: control de cambios y publicación de la lista resultante.
No necesita librerías externas de Python. Utiliza exclusivamente módulos incluidos en la biblioteca estándar.
📄 Archivo generado
El resultado del procesamiento es:
lista_origen.m3u
La lista se actualiza automáticamente cuando se detectan cambios en el contenido procesado.
🔗 Origen de la lista
La lista original se descarga desde:
Mi lista acestream – Repositorio de origen
⚙️ Ejecución manual
Para ejecutar el proceso desde un equipo con Python instalado:
bash
python generar_lista.py

El archivo lista_origen.m3u se generará en la carpeta de trabajo.
📝 Actualizaciones
Los cambios en la lista final se guardan automáticamente mediante GitHub Actions.
Si el contenido procesado no ha cambiado, no se crea ningún commit nuevo.
Sistema de actualización y limpieza automática de listas M3U mediante GitHub Actions.
