#!/usr/bin/env bash
# Sets up Path of Building (PoE2) headless in ~/pob. See project memory pob-headless.md.
set -euo pipefail
cd ~
[ -d pob2 ] || git clone --depth 1 https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2 pob2
if ! command -v luajit >/dev/null || ! luajit -e 'local a=1 a+=1' 2>/dev/null; then
  [ -d LuaJIT ] || git clone https://github.com/LuaJIT/LuaJIT
  cd LuaJIT
  # pinned commit from PathOfBuilding-SimpleGraphic vcpkg port (supports += and ?.)
  PIN=$(curl -s https://raw.githubusercontent.com/PathOfBuildingCommunity/PathOfBuilding-SimpleGraphic/master/vcpkg-ports/luajit/portfile.cmake | grep -oE 'REF [0-9a-f]{40}' | awk '{print $2}' || true)
  [ -n "$PIN" ] && git checkout -q "$PIN" || git checkout -q 2460b3ff
  make -j8 >/dev/null && make install >/dev/null
  cd ~
fi
command -v luarocks >/dev/null || { apt-get update -q >/dev/null; apt-get install -y -q luarocks >/dev/null; }
luarocks --lua-version=5.1 list 2>/dev/null | grep -q luautf8 || luarocks --lua-version=5.1 install luautf8 >/dev/null
echo "PoB ready: $(cd ~/pob2 && git log -1 --format=%cd) "
