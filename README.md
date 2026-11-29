# 📺 Actualiza lista M3U

Repositorio que **descarga, limpia y republica automáticamente** una lista M3U (canales Acestream) alojada en otro repositorio de GitHub. Un workflow de GitHub Actions lo ejecuta cada hora y solo hace commit cuando la lista resultante ha cambiado.

---

## Índice

1. [Descripción general](#descripción-general)
2. [Características](#características)
3. [Estructura del repositorio](#estructura-del-repositorio)
4. [Cómo funciona el script](#cómo-funciona-el-script)
5. [Ejemplos de transformación](#ejemplos-de-transformación)
6. [Automatización con GitHub Actions](#automatización-con-github-actions)
7. [Instalación y uso local](#instalación-y-uso-local)
8. [Configuración](#configuración)
9. [Uso de la lista generada](#uso-de-la-lista-generada)
10. [Solución de problemas](#solución-de-problemas)
11. [Limitaciones y notas](#limitaciones-y-notas)
12. [Aviso legal](#aviso-legal)

---

## Descripción general

La lista de origen contiene nombres de grupos y de canales con emojis, símbolos y adornos al principio o al final. Eso desordena la lista en muchos reproductores y la hace difícil de ordenar o buscar.

Este proyecto:

- Descarga la lista original.
- La valida y la normaliza.
- La guarda como `lista_origen.m3u` en este repositorio.
- Repite el proceso cada hora sin intervención manual.

## Características

- ✅ Sin dependencias externas: solo biblioteca estándar de Python 3.
- ✅ Validación del contenido descargado (debe empezar por `#EXTM3U`).
- ✅ Limpieza de `group-title`, de nombres de canal y de líneas `EXTGRP`.
- ✅ Contadores de cambios en la salida del script.
- ✅ Commit automático solo si hay cambios reales.
- ✅ Ejecución manual disponible desde la pestaña *Actions*.
- ✅ Control de concurrencia para evitar ejecuciones solapadas.
- ✅ Código de salida distinto de 0 ante cualquier error, para que el workflow falle visiblemente.

## Estructura del repositorio
