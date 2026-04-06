#!/usr/bin/env bash
set -euxo pipefail

BUILD_DIR="${SRC_DIR}/teciosrc/build-conda"

cmake -S "${SRC_DIR}/teciosrc" -B "${BUILD_DIR}" \
  ${CMAKE_ARGS} \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="${PREFIX}" \
  -DCMAKE_PREFIX_PATH="${PREFIX}" \
  -DBoost_INCLUDE_DIR="${PREFIX}/include" \
  -DBoost_LIBRARY_DIR="${PREFIX}/lib" \
  -DCMAKE_CXX_STANDARD=14 \
  -DCMAKE_CXX_EXTENSIONS=OFF

cmake --build "${BUILD_DIR}" --parallel "${CPU_COUNT:-1}"
cmake --install "${BUILD_DIR}"
