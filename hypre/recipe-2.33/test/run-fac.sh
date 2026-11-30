#!/usr/bin/env bash
set -euo pipefail

# Conda compiler activation supplies CMAKE_ARGS as a list of shell words.
# shellcheck disable=SC2086
cmake -S test -B fac-build ${CMAKE_ARGS:-} \
  -DCMAKE_PREFIX_PATH="${PREFIX}" \
  -DEXPECT_MPI="$1" \
  -DEXPECT_OPENMP="$2"
cmake --build fac-build

export OMP_NUM_THREADS=2
export LC_ALL=C
fac_args=(-in external/hypre/src/test/TEST_fac/3lev.in -solver 99)
if [[ "$1" == ON ]]; then
  "${PREFIX}/bin/mpiexec" -n 2 ./fac-build/sstruct_fac "${fac_args[@]}" -P 2 1 1 | tee fac.log
else
  ./fac-build/sstruct_fac "${fac_args[@]}" -r 2 1 1 | tee fac.log
fi

# The fixture sets max_iter to 20 and its relative residual tolerance to 1e-6.
awk '
  /^Iterations = / {
    iterations++
    valid_iterations = ($3 ~ /^[0-9]+$/ && $3 > 0 && $3 <= 20)
  }
  /^Final Relative Residual Norm = / {
    residuals++
    valid_residual = ($6 ~ /^[0-9]+(\.[0-9]+)?([eE][-+]?[0-9]+)?$/ && $6 + 0 < 1e-6)
  }
  END { exit !(iterations == 1 && residuals == 1 && valid_iterations && valid_residual) }
' fac.log
