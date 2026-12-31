# Dialogue Insight 0.9.0 para KOTOR II

> [!WARNING]
> **Versión preliminar.** Queda probar dentro del juego las nuevas etiquetas y la compatibilidad con el juego base. El modo opcional cambia archivos de módulo originales. Conserva las copias verificadas y restaura antes de actualizar o cambiar otros mods.

Windows Steam en inglés con Python 3.10 o posterior. Elige juego base o [TSLRCM en inglés de Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=485537937) en la misma biblioteca.

1. Cierra KOTOR II, pausa las descargas, descomprime el ZIP fuera de Steam y abre **Install.cmd**.
2. Elige **1 Base game** o **2 TSLRCM Workshop** y pulsa **1 Check**. Indica la carpeta steamapps si se solicita.
3. **1 Standard** usa solo Override. **2 Include shared dialogues** modifica además 24 archivos del juego base o 28 de Workshop para distinguir conversaciones con el mismo nombre en distintas zonas. Si no quieres editar módulos, elige 1.
4. Si la comprobación es correcta, vuelve a ejecutar el instalador, selecciona el mismo perfil, **2 Install** y el mismo alcance. Revisa las rutas y escribe **INSTALL**. Conserva las copias en `%LOCALAPPDATA%\DialogueInsight\Backups` y los instaladores anteriores.
5. Para comprobar el resultado, ejecuta **1 Check**. Para deshacerlo o cambiar de alcance, utiliza **3 Restore** y escribe **RESTORE**. Recuperarás el estado anterior, incluida la versión previa si actualizaste. Si hay archivos externos modificados, conserva las copias y evita forzar la restauración.

Las etiquetas con *Possible* señalan consecuencias condicionadas o menús sin espacio para una comprobación dinámica. Pueden seguir visibles en los límites de influencia o alineamiento. Superar una prueba de influencia no implica ganar puntos.

## Si decides instalar TSLRCM durante una partida o en la siguiente

**Los [autores de TSLRCM](https://deadlystream.com/files/file/578-tsl-restored-content-mod/) indican que sus cambios son incompatibles con las partidas del juego base.** Al pasar a TSLRCM tendrás que empezar una partida nueva. Instalar o actualizar únicamente Dialogue Insight no exige reiniciar la partida. Restaurar la copia de Dialogue Insight tampoco convierte los guardados.

1. Cierra el juego y abre **Install.cmd → 1 Base game → 3 Restore**. Escribe **RESTORE** y espera la confirmación. Si queda instalada una versión anterior, restaura también esa versión. Este paso funciona incluso si ya descargaste TSLRCM.
2. Si todavía no lo tienes, suscríbete a TSLRCM en inglés y espera a que Steam termine. Conserva tus partidas del juego base por separado.
3. Abre **Install.cmd → 2 TSLRCM Workshop → 1 Check**. Tras la comprobación, vuelve a abrirlo y selecciona **2 TSLRCM Workshop → 2 Install**. Escribe **INSTALL**. Empieza una partida nueva con TSLRCM.

El menú inicial **3 Switching to TSLRCM** muestra esta secuencia en inglés. Los guardados y dialog.tlk se conservan intactos en ambos modos.

## Licencia

Copyright (C) 2026 Sourenics

El código original de Dialogue Insight, su instalador y su documentación se distribuyen bajo la [Licencia Pública General de GNU, versión 3 exclusivamente](LICENSE) (GPL-3.0-only), sin garantía.

La licencia no cubre los recursos de KOTOR II ni de TSLRCM. Sus respectivos titulares conservan sus derechos sobre esos recursos. El instalador utiliza tus copias locales.
