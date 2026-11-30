#!/usr/bin/env bash
set -euo pipefail

scenario=${1:?Usage: bash run.sh control|hypre|tecio build-directory}
build_dir=${2:?Pass a fresh build directory}
source_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
case "$scenario" in control|hypre|tecio) ;; *) exit 2 ;; esac
if [[ -e "$build_dir/CMakeCache.txt" ]]; then
  echo "Use a fresh build directory for each scenario" >&2
  exit 2
fi
mkdir -p "$build_dir/logs"
build_dir=$(cd "$build_dir" && pwd)
exec > >(tee "$build_dir/logs/run.log") 2>&1

uname -a
[[ $(uname -m) == arm64 ]]
sw_vers
ifconfig
"${CONDA_PYTHON_EXE:-python3}" - <<'PY'
import os
import re

safe = {
    "FI_PROVIDER", "FI_PROVIDER_PATH", "FI_LOG_LEVEL", "FI_LOG_PROV",
    "FI_TCP_IFACE", "FI_SOCKETS_IFACE", "FI_OFI_RXM_USE_SRX",
    "MPICH_OFI_NIC_POLICY", "MPIR_CVAR_CH4_NETMOD", "MPIR_CVAR_CH4_OFI_IFNAME",
    "MPIR_CVAR_CH4_OFI_ENABLE_ATOMICS", "MPIR_CVAR_CH4_OFI_ENABLE_TAGGED",
    "MPIR_CVAR_CH4_OFI_ENABLE_RMA", "HYDRA_IFACE", "HYDRA_LAUNCHER",
}
settings = {key: value for key, value in os.environ.items()
            if key.startswith(("MPI", "MPICH", "MPIR_", "OFI_", "FI_", "HYDRA_", "I_MPI_"))}
print("Inherited MPI/OFI settings. Unlisted values are withheld to avoid secrets.")
for key, value in sorted(settings.items()):
    visible = key in safe and not re.search(r"[\r\n]|://|token|password|secret", value, re.I)
    print(f"{key}={value if visible else '[value withheld]'}")
if not settings:
    print("(none)")
PY
conda list --show-channel-urls | tee "$build_dir/logs/conda-list.txt"
conda list --explicit > "$build_dir/logs/conda-explicit.txt"
conda list --json > "$build_dir/logs/conda-list.json"
command -v "${CC:?Activate the Conda C compiler package}"
command -v "${CXX:?Activate the Conda C++ compiler package}"
"$CC" --version
"$CXX" --version
mpicc -show
mpicxx -show
mpichversion
mpiexec --version
cmake --version
ninja --version
cmake -S "$source_dir" -B "$build_dir" -G Ninja \
  -DSCENARIO="$scenario" -DCMAKE_PREFIX_PATH="${CONDA_PREFIX:?Activate the scenario environment}" \
  -DCMAKE_C_COMPILER="$CC" -DCMAKE_CXX_COMPILER="$CXX" \
  -DMPI_C_COMPILER="$CONDA_PREFIX/bin/mpicc" \
  -DMPI_CXX_COMPILER="$CONDA_PREFIX/bin/mpicxx" \
  -DMPIEXEC_EXECUTABLE="$CONDA_PREFIX/bin/mpiexec"
cmake --build "$build_dir" --target mpich_consumer --verbose
ctest --test-dir "$build_dir" --verbose --output-on-failure --no-tests=error \
  --output-junit "$build_dir/logs/ctest.xml"
