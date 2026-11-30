# Reproduce the macOS MPICH consumer failure

Run the plain MPI control and installed package consumers for [issue 5](https://github.com/OpFlow-dev/third-party/issues/5) on ARM64 macOS.
The diagnostic checks two ranks through `MPI_Finalize` and preserves each command's failure status.

The supplied local baseline uses MPICH `4.3.2=hb31c3fa_105`, libfabric `2.7.0=hce30654_0`, and libfabric1 `2.7.0=hb001647_0`.
Its `mpich-control-default.log` prints ranks 0 and 1 of 2, then reports:

```text
Fatal error in internal_Finalize: Other MPI error
MPI_Finalize failed
OFI call tsenddata failed (default nic=bridge101: No such file or directory)
```

The supplied `consumer-hypre-mpich-off.log` and `consumer-tecio-mpich.log` compile and link successfully, then report the same finalization failure.
Those local environments install build-1 packages from local channels.
The workflow installs the corresponding published packages from `opflow-dev` instead.
This diagnostic makes no claim that the original host failure is fixed.

| Scenario | Published package | Behavior |
| --- | --- | --- |
| control | `conda-forge::mpich=4.3.2=hb31c3fa_105` | Print each rank, check a two-rank collective, and finalize MPI. |
| hypre | `opflow-dev::hypre=3.0.0=mpi_mpich_openmp_off_h3cd5759_1` | Link `HYPRE::HYPRE`, initialize HYPRE, read its version, finalize HYPRE, and finalize MPI. |
| tecio | `opflow-dev::tecio-mpi=2025r2=mpi_mpich_h7f6484b_1` | Link `tecio::teciompi`, open and close the writer collectively, map one partition to rank 0, write `[0, 1]`, read both values back, and finalize MPI. |

Every scenario uses the pinned MPICH package.
The HYPRE check covers API initialization, not a solver.
The TecIO check uses two participating ranks with one data-writing rank, as in the supplied baseline.
The installed reader API also verifies one zone, one variable, and two values.

## Run locally

Use a Conda-enabled Bash shell on ARM64 macOS with the Xcode command line tools installed.
Run these commands from the repository root.
Choose a new work directory for every run.
The channel order matters because the TecIO MPI package requires the matching `opflow-dev` serial dependency.

```bash
set -euo pipefail
work_dir=$(mktemp -d "$PWD/.codex-mpich.XXXXXX")
for scenario in control hypre tecio; do
	packages=(conda-forge::mpich=4.3.2=hb31c3fa_105 clang_osx-arm64 clangxx_osx-arm64 cmake ninja)
	case "$scenario" in
		hypre) packages+=(opflow-dev::hypre=3.0.0=mpi_mpich_openmp_off_h3cd5759_1) ;;
		tecio) packages+=(opflow-dev::tecio-mpi=2025r2=mpi_mpich_h7f6484b_1) ;;
	esac
	conda create --yes --prefix "$work_dir/env-$scenario" \
		--override-channels --channel opflow-dev --channel conda-forge \
		--strict-channel-priority "${packages[@]}"
done
```

Activate and run each scenario separately.
Each block captures and prints the diagnostic's status so that an expected failure does not exit a shell with `set -e` enabled.
A nonzero status means that the scenario failed.
The activated environment and `work_dir` remain available for the troubleshooting retry.
Disable nounset during Conda activation because the compiler hooks read unset backup variables, then restore it before the diagnostic.

```bash
set +u
conda activate "$work_dir/env-control"
set -u
if bash diagnostics/mpich-macos/run.sh control "$work_dir/build-control"; then
	control_status=0
else
	control_status=$?
fi
printf 'control baseline status=%s\n' "$control_status"
```

```bash
set +u
conda activate "$work_dir/env-hypre"
set -u
if bash diagnostics/mpich-macos/run.sh hypre "$work_dir/build-hypre"; then
	hypre_status=0
else
	hypre_status=$?
fi
printf 'hypre baseline status=%s\n' "$hypre_status"
```

```bash
set +u
conda activate "$work_dir/env-tecio"
set -u
if bash diagnostics/mpich-macos/run.sh tecio "$work_dir/build-tecio"; then
	tecio_status=0
else
	tecio_status=$?
fi
printf 'tecio baseline status=%s\n' "$tecio_status"
```

For an optional process-scoped TCP retry of the local finalization failure, see [Troubleshooting](troubleshooting.md).

## Run on GitHub Actions

The [workflow](../../.github/workflows/mpich-macos-diagnostic.yml) runs on pull requests that change this diagnostic or its workflow.
You can also select **Run workflow** in GitHub Actions, or dispatch an available branch with:

```bash
gh workflow run mpich-macos-diagnostic.yml --repo OpFlow-dev/third-party --ref "$branch"
```

The matrix creates three fresh environments on separate `macos-latest` jobs.
The installer explicitly selects ARM64, and `uname -m` must report `arm64` before installation.
`fail-fast: false` lets every scenario finish independently.
CMake selects one consumer target, and CTest launches two ranks with `TIMEOUT 45`.
A failed configure, build, test, or timeout fails the job.
The artifact upload runs after failures.

Each artifact contains raw command output, the Conda package list with channel URLs, explicit package URLs, and JSON package records.
It also contains compiler and MPI versions, `ifconfig`, CMake configuration evidence, CTest logs and JUnit output, and any TecIO output file.
MPI and OFI environment variable names are logged.
Only known diagnostic settings expose their values, with URLs and secret-like values withheld.
The diagnostic inherits networking settings and does not override providers or interfaces.

A single orchestration script could own environment creation and subprocess timeouts.
The matrix and CTest approach keeps environment isolation in Actions and timeout handling in CTest.
The shared script records evidence and runs the same CMake commands locally and in CI.
Compare the control and consumer artifacts before attributing a failure to either library.
A clean runner pass provides evidence about that runner and the recorded packages.
