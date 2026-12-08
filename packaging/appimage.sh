#!/usr/bin/env bash
# Transforma dist/<nome> (gerado pelo PyInstaller) em dist/<nome>.AppImage.
# Uso: packaging/appimage.sh <nome> <título> <usa terminal: true ou false>
# Requer o appimagetool; informe o caminho em APPIMAGETOOL se não estiver no PATH.
set -euo pipefail
cd "$(dirname "$0")/.."

nome=$1 titulo=$2 terminal=$3
appdir=build/$nome.AppDir

mkdir -p "$appdir/usr"
cp -r "dist/$nome" "$appdir/usr/bin"
cp packaging/icone.png "$appdir/loteria.png"
# O atalho da tela se chama loteria.desktop, como em setDesktopFileName no main.py.
atalho=$nome
[ "$nome" != loteria-gui ] || atalho=loteria
cat > "$appdir/$atalho.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=$titulo
Exec=$nome
Icon=loteria
Terminal=$terminal
Categories=Game;
DESKTOP
cat > "$appdir/AppRun" <<APPRUN
#!/bin/sh
exec "\$(dirname "\$(readlink -f "\$0")")/usr/bin/$nome" "\$@"
APPRUN
chmod +x "$appdir/AppRun"

ARCH=x86_64 "${APPIMAGETOOL:-appimagetool}" --appimage-extract-and-run "$appdir" "dist/$nome.AppImage"
