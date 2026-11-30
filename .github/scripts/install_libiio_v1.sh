#!/bin/bash
set -euo pipefail

sudo apt-get -qq update
sudo apt-get install -y git cmake libaio-dev libusb-1.0-0-dev libxml2-dev libzstd-dev flex bison

git clone -b 'main' --single-branch --depth 1 https://github.com/analogdevicesinc/libiio.git libiio-v1
cmake -S libiio-v1 -B libiio-v1/build \
  -DHAVE_DNS_SD=OFF \
  -DWITH_EMU_BACKEND=ON \
  -DWITH_IIOD_EMU=ON \
  -DWITH_TESTS=OFF \
  -DWITH_DOC=OFF
cmake --build libiio-v1/build -j"$(nproc)"
sudo cmake --install libiio-v1/build
if ! command -v iiod-emu >/dev/null 2>&1 && [ -x libiio-v1/build/iiod-emu/iiod-emu ]; then
  sudo install -m 755 libiio-v1/build/iiod-emu/iiod-emu /usr/local/bin/iiod-emu
fi
sudo ldconfig
