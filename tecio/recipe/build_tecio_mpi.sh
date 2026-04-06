#!/usr/bin/env bash
set -euxo pipefail

MPI_CC="$(command -v mpicc)"
MPI_CXX="$(command -v mpicxx)"
BUILD_DIR="${SRC_DIR}/teciompisrc/build-conda"

cmake -S "${SRC_DIR}/teciompisrc" -B "${BUILD_DIR}" \
  ${CMAKE_ARGS} \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="${PREFIX}" \
  -DCMAKE_PREFIX_PATH="${PREFIX}" \
  -DCMAKE_C_COMPILER="${MPI_CC}" \
  -DCMAKE_CXX_COMPILER="${MPI_CXX}" \
  -DMPI_C_COMPILER="${MPI_CC}" \
  -DMPI_CXX_COMPILER="${MPI_CXX}" \
  -DBoost_INCLUDE_DIR="${PREFIX}/include" \
  -DBoost_LIBRARY_DIR="${PREFIX}/lib" \
  -DCMAKE_CXX_STANDARD=14 \
  -DCMAKE_CXX_EXTENSIONS=OFF

cmake --build "${BUILD_DIR}" --parallel "${CPU_COUNT:-1}"
cmake --install "${BUILD_DIR}"
