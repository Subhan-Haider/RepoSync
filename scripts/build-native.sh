#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
args=(--noconfirm --windowed --name RepoSync --add-data VERSION:. --add-data src/fonts:fonts --add-data src/icons:icons --hidden-import _cffi_backend --copy-metadata keyring)
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64)
    mkdir -p build/RepoSync.iconset
    for n in 16 32 128 256 512; do
      sips -z "$n" "$n" assets/Branchport-Logo.png --out "build/RepoSync.iconset/icon_${n}x${n}.png"
      if ((n < 512)); then
        sips -z "$((2*n))" "$((2*n))" assets/Branchport-Logo.png --out "build/RepoSync.iconset/icon_${n}x${n}@2x.png"
      fi
    done
    iconutil -c icns build/RepoSync.iconset -o build/RepoSync.icns
    args+=(--icon build/RepoSync.icns --osx-bundle-identifier com.subhanhaider.RepoSync --hidden-import keyring.backends.macOS)
    ;;
  Linux-x86_64)
    args+=(--hidden-import keyring.backends.SecretService)
    ;;
  *) echo "Unsupported target"; exit 1 ;;
esac
python -m PyInstaller "${args[@]}" src/app.py
testdir=$(mktemp -d)
if [[ $(uname) == Darwin ]]; then
  ditto -c -k --keepParent dist/RepoSync.app dist/RepoSync-macOS-arm64.zip
  ditto -x -k dist/RepoSync-macOS-arm64.zip "$testdir"
  exe=./RepoSync.app/Contents/MacOS/RepoSync
else
  tar -czf dist/RepoSync-Linux-x86_64.tar.gz -C dist RepoSync
  tar -xzf dist/RepoSync-Linux-x86_64.tar.gz -C "$testdir"
  exe=./RepoSync/RepoSync
fi
cd "$testdir"
QT_QPA_PLATFORM=offscreen "$exe" --smoke
test -s smoke-data/dashboard.png
test -s smoke-data/Reports/repositories.xlsx
