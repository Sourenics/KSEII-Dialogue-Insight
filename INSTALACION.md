# Instalación de Dialogue Insight 0.7.0

Esta versión incluye la 0.6 y añade 155 predicciones en Nar Shaddaa y las reacciones de compañeros. Las nuevas conversaciones están pendientes de validación en partida. Las etiquetas y el instalador están en inglés. No necesitas instalar las versiones anteriores.

## Requisitos

Windows, Python 3.10 o posterior, KOTOR II en inglés y TSLRCM en inglés de Steam Workshop (485537937). El juego y TSLRCM deben estar en la misma biblioteca. El instalador solo admite los archivos de la versión comprobada.

1. Extrae el ZIP completo fuera de Steam. Cierra el juego y espera a que terminen las descargas del Workshop.
2. Abre **Install.cmd**, elige **1** y comprueba la ruta. Si se solicita, pega la ruta de la carpeta **steamapps** de tu biblioteca.
3. Vuelve a abrir **Install.cmd** y elige **2**. Una instalación nueva sustituye 12 diálogos del Workshop y añade 26 copias de diálogo y 43 scripts. Al actualizar desde la 0.6 solo se sustituye 000react.dlg y se añaden 26 copias y 23 scripts. Escribe **INSTALL** para aceptar o pulsa Intro para cancelar.
4. Espera al mensaje de verificación. Puedes usar una partida existente.

La copia verificada de los originales y su manifiesto se guardan en `%LOCALAPPDATA%\DialogueInsight\Backups\`. Conserva esa carpeta. No la publiques. El instalador no escribe en las partidas, el Override base ni dialog.tlk.

## Desinstalación

Cierra el juego, abre **Install.cmd**, elige **3** y escribe **RESTORE**. Se restaurarán los diálogos originales y se quitarán los archivos añadidos que coincidan con esta versión. Los cambios desconocidos bloquean la operación para proteger otros mods.

Si actualizaste desde la 0.6, RESTORE vuelve a la 0.6. Conserva también tus copias anteriores. Desinstala la 0.7 antes de retirar una versión previa. Una actualización de Steam puede sustituir archivos. Si la comprobación falla, revisa el archivo indicado antes de intentar restaurar.

## Licencia

Copyright (C) 2026 Sourenics

El código original de Dialogue Insight, su instalador y su documentación se distribuyen bajo la [Licencia Pública General de GNU, versión 3 exclusivamente](LICENSE) (GPL-3.0-only), sin garantía.

La licencia no cubre los recursos de KOTOR II ni de TSLRCM. Sus respectivos titulares conservan sus derechos sobre esos recursos. El instalador utiliza tus copias locales.
