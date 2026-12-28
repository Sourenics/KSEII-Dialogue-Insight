# Dialogue Insight 0.8.0 para KOTOR II

> [!WARNING]
> **La 0.8.0 es una versión preliminar. El soporte para el juego base sin TSLRCM es experimental.** La instalación y la restauración superaron las pruebas en una biblioteca temporal de Steam. Aún falta probar este modo dentro del juego.
>
> El modo TSLRCM en inglés de Workshop conserva los archivos de la 0.7.0. Se han probado varias conversaciones en partida y quedan ramificaciones por verificar.

Para Windows, Steam, juego en inglés y Python 3.10 o posterior. Elige el juego base o [TSLRCM en inglés de Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=485537937) en la misma biblioteca. Otras traducciones y la edición independiente de TSLRCM quedan fuera de esta versión.

## Instalación

1. Cierra el juego, pausa las descargas y extrae el ZIP completo fuera de Steam.
2. Abre **Install.cmd**. Elige **1 Base game** para jugar sin TSLRCM o **2 TSLRCM Workshop** si ya lo utilizas. Pulsa **1 Check**. Si pide una carpeta, indica la carpeta steamapps de tu biblioteca.
3. Si la comprobación es correcta, abre de nuevo el instalador, elige el mismo modo y pulsa **2 Install**. Revisa la ruta y escribe **INSTALL**. Conserva el instalador y las copias de `%LOCALAPPDATA%\DialogueInsight\Backups`. Si ya tienes la 0.7 verificada en Workshop, los 81 archivos siguen siendo los mismos.
4. Para deshacer los cambios, selecciona el modo instalado, **3 Restore** y escribe **RESTORE**. Si actualizaste desde la 0.6 en Workshop, se conserva ese núcleo. Necesitarás su copia anterior para quitarlo también. Si Steam u otro mod ha cambiado un archivo, evita sobrescribirlo a mano.

## Si decides instalar TSLRCM durante una partida o en la siguiente

**Los [autores de TSLRCM](https://deadlystream.com/files/file/578-tsl-restored-content-mod/) indican que sus cambios son incompatibles con las partidas del juego base.** Al pasar a TSLRCM tendrás que empezar una partida nueva. Instalar o actualizar únicamente Dialogue Insight no exige reiniciar la partida. Restaurar la copia de Dialogue Insight tampoco convierte los guardados.

1. Cierra el juego y abre **Install.cmd → 1 Base game → 3 Restore**. Escribe **RESTORE** y espera la confirmación. Este paso funciona incluso si ya descargaste TSLRCM.
2. Si todavía no lo tienes, suscríbete a TSLRCM en inglés y espera a que Steam termine. Conserva tus partidas del juego base por separado.
3. Abre **Install.cmd → 2 TSLRCM Workshop → 1 Check**. Tras la comprobación, vuelve a abrirlo y selecciona **2 TSLRCM Workshop → 2 Install**. Escribe **INSTALL**. Empieza una partida nueva con TSLRCM.

El menú inicial **3 Switching to TSLRCM** muestra esta secuencia en inglés. El instalador solo modifica archivos de Override. Los módulos, dialog.tlk y los guardados se conservan intactos.

## Licencia

Copyright (C) 2026 Sourenics

El código original de Dialogue Insight, su instalador y su documentación se distribuyen bajo la [Licencia Pública General de GNU, versión 3 exclusivamente](LICENSE) (GPL-3.0-only), sin garantía.

La licencia no cubre los recursos de KOTOR II ni de TSLRCM. Sus respectivos titulares conservan sus derechos sobre esos recursos. El instalador utiliza tus copias locales.
