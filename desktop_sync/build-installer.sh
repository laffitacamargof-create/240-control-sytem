#!/usr/bin/env bash
# Construye ControlSystem240-Setup.exe (Windows x64) desde Linux con MinGW,
# para probarlo con Wine de 64 bits. La publicacion oficial se compila en
# Windows CI con build-installer.ps1 (MSVC); el codigo fuente es el mismo.
# Uso: build-installer.sh [directorio-dist]   (defecto: ../dist)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$HERE")"
DIST="${1:-$ROOT/dist}"
CC="${MINGW_CC:-x86_64-w64-mingw32-gcc}"
WINDRES="${MINGW_WINDRES:-x86_64-w64-mingw32-windres}"
VERSION="$(tr -d ' \r\n' < "$DIST/version.txt")"
mkdir -p "$DIST/setup"

for exe in ControlSystem240.exe ControlSystem240Manager.exe ControlSystem240Onboarding.exe; do
  test -f "$DIST/$exe" || { echo "Falta la carga util: $DIST/$exe" >&2; exit 1; }
done

cat > "$DIST/payload.rc" <<EOF
1 ICON "$ROOT/app.ico"
101 RCDATA "$DIST/ControlSystem240.exe"
102 RCDATA "$DIST/ControlSystem240Manager.exe"
103 RCDATA "$DIST/ControlSystem240Onboarding.exe"
104 RCDATA "$HERE/install.ps1"
105 RCDATA "$HERE/update.ps1"
106 RCDATA "$HERE/run-sync.ps1"
107 RCDATA "$HERE/reconfigure.ps1"
108 RCDATA "$DIST/version.txt"
EOF

"$WINDRES" "$DIST/payload.rc" -O coff -o "$DIST/payload.res"
"$CC" -O2 -municode -mwindows -DCS240_VERSION="L\"$VERSION\"" \
  -o "$DIST/setup/ControlSystem240-Setup.exe" \
  "$HERE/installer.c" "$DIST/payload.res" \
  -lshell32 -lole32 -luuid -ladvapi32 -luser32
echo "Instalador x64 construido: $DIST/setup/ControlSystem240-Setup.exe (version $VERSION)"
