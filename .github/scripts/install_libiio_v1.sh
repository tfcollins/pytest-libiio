#!/bin/bash
set -euo pipefail

LIBIIO_V1_COMMIT="e6064c815710edce1f0870c401f96de2d12f9840"

sudo apt-get -qq update
sudo apt-get install -y git cmake libaio-dev libusb-1.0-0-dev libxml2-dev libzstd-dev flex bison

mkdir -p libiio-v1
git -C libiio-v1 init
git -C libiio-v1 remote add origin https://github.com/analogdevicesinc/libiio.git
git -C libiio-v1 fetch --depth 1 origin "${LIBIIO_V1_COMMIT}"
git -C libiio-v1 checkout --detach FETCH_HEAD
test "$(git -C libiio-v1 rev-parse HEAD)" = "${LIBIIO_V1_COMMIT}"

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
