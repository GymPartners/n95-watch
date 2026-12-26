#!/bin/bash
# Pack phone/ into dist/n95watch.sisx. Needs Docker and a copy of Ensymble in tools/ensymble (see docs/building.md).
# Usage: ./build.sh 3.0.2      Another place: ENSYMBLE=/path ./build.sh 3.0.2
set -euo pipefail
cd "$(dirname "$0")"; V=${1:?give a version, for example 3.0.2}; ENS=${ENSYMBLE:-$PWD/tools/ensymble}
[ -f "$ENS/ensymble.py" ] || { echo "Ensymble not found in $ENS. See docs/building.md"; exit 1; }
mkdir -p dist
# Ensymble passes all OpenSSL arguments as one word; the sed line corrects that in a temporary copy.
docker run --rm --network none -u "$(id -u):$(id -g)" -v "$PWD:/w" -v "$ENS:/e:ro" -w /tmp python:2.7-slim sh -c "
 export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
 cp -r /e e && cp -r /w/phone app && sed -i 's/cmdline = (opensslcommand, command)/cmdline = [opensslcommand] + command.split()/' e/ensymble/utils/cryptutil.py && \
 PYTHONPATH=e/ensymble/utils python e/ensymble.py py2sis --appname=N95Watch --version=$V --lang=EN \
  --caption='N95 Watch' --shortcaption='N95 Watch' --icon=/w/design/icon.svg --extrasdir=extras --drive=C \
  --vendor='That Ringtone Guy' --heapsize=100k,4M \
  --caps=NetworkServices+LocalServices+ReadUserData+WriteUserData+UserEnvironment app /w/dist/n95watch.sis"
mv dist/n95watch.sis dist/n95watch.sisx; ls -l dist/n95watch.sisx
