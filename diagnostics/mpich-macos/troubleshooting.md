# Try TCP for a local MPICH finalization failure

Use this optional check if the ARM64 macOS diagnostic reaches `MPI_Finalize` and fails with the `bridge101` error reported in [issue 5](https://github.com/OpFlow-dev/third-party/issues/5).
The check changes `FI_PROVIDER` for one process and its children.
Keep the default diagnostic result as the baseline.

## Retry the existing build

First activate the matching scenario environment as described in [Run locally](README.md#run-locally).
Use the build directory already configured and compiled in that environment.
Start with no existing `FI_PROVIDER` or `FI_TCP_IFACE` override.
For example, after the README's control run, use:

```bash
build_dir="$work_dir/build-control"
env FI_PROVIDER=tcp ctest --test-dir "$build_dir" --verbose --output-on-failure --no-tests=error
```

For HYPRE or TecIO, activate that scenario's environment and select its corresponding build directory before retrying.
CTest reuses the compiled executable and the configured MPI launcher.
A successful retry exits with status `0` and reports that the two-rank test passed.

Do not export these settings globally or add them to shell startup files, Conda activation scripts, recipes, or workflow defaults.
The `env FI_PROVIDER=tcp` prefix applies only to this invocation.

## Compare the baseline, TCP, and baseline again

Keep the environment, compiled executable, build directory, and other MPI settings identical across all three runs.
The following Bash block removes the two probe settings for each baseline and leaves `FI_TCP_IFACE` unset for the TCP run.
Each CTest command runs inside an `if`, so an expected failure does not stop a shell that has `set -e` enabled.

```bash
(
	comparison_dir=$(mktemp -d "$build_dir/provider-comparison.XXXXXX")
	for mode in baseline tcp revert; do
		if [[ "$mode" == tcp ]]; then
			provider_env=(env -u FI_TCP_IFACE FI_PROVIDER=tcp)
		else
			provider_env=(env -u FI_TCP_IFACE -u FI_PROVIDER)
		fi
		if "${provider_env[@]}" ctest --test-dir "$build_dir" \
			--verbose --output-on-failure --no-tests=error \
			> "$comparison_dir/$mode.log" 2>&1; then
			status=0
		else
			status=$?
		fi
		printf '%s status=%s log=%s\n' "$mode" "$status" "$comparison_dir/$mode.log"
	done
)
```

On the affected host, the recorded pattern is baseline status `8`, TCP status `0`, then baseline status `8` again.
Inspect both baseline logs for the original `MPI_Finalize` and `bridge101` error.
A nonzero status alone can also indicate a different failure.
If the default run already passes, retain that result and leave the provider override optional.

## Evidence and limits

Three alternating default and TCP trials used the same existing compiled diagnostic and package environment for each scenario on the affected host.
Every default trial failed during `MPI_Finalize` with `OFI call tsenddata failed (default nic=bridge101: No such file or directory)`.
Every TCP trial completed successfully.

| Scenario | Default, `FI_PROVIDER` unset | `FI_PROVIDER=tcp` | Diagnostic coverage |
| --- | --- | --- | --- |
| Plain MPI control | 3 failures, CTest status `8` | 3 passes, CTest status `0` | Two ranks, a collective, and MPI finalization. |
| HYPRE | 3 failures, CTest status `8` | 3 passes, CTest status `0` | HYPRE initialization, version lookup, HYPRE finalization, and MPI finalization. |
| TecIO | 3 failures, CTest status `8` | 3 passes, CTest status `0` | Collective writer operations, readback of `[0, 1]`, and MPI finalization. |

The local trials used MPICH `4.3.2=hb31c3fa_105`, libfabric `2.7.0=hce30654_0`, and libfabric1 `2.7.0=hb001647_0`.
The HYPRE package was `3.0.0=mpi_mpich_openmp_off_h3cd5759_1`.
The TecIO MPI package was `2025r2=mpi_mpich_h7f6484b_1`.
The local consumer environments installed these build-1 packages from local channels.
The TCP comparison did not reinstall packages or rebuild executables.

The corresponding published package builds passed all three default diagnostics on the clean hosted ARM64 macOS runner in [run 46382317577](https://github.com/OpFlow-dev/third-party/actions/runs/46382317577).
The [issue 5 result comment](https://github.com/OpFlow-dev/third-party/issues/5#issuecomment-7273111538) records that separate result.
The local trials and hosted run have different hosts and package sources.

Additional local control probes found that `FI_TCP_IFACE=en0` alone and `FI_TCP_IFACE=lo0` alone still produced the original finalization failure.
`FI_PROVIDER=tcp` passed without an interface setting, and adding `FI_TCP_IFACE=en0` also passed.
Adding `FI_TCP_IFACE=lo0` to TCP failed during MPI initialization with an `ep_enable` bad-file-descriptor error.
Use the provider override alone for this optional check.

A separate matched control comparison with `FI_LOG_LEVEL=info` recorded `Using sockets provider 2.7` in the failing default run.
The passing `FI_PROVIDER=tcp` run recorded `Using tcp provider 2.7`.
Both runs opened the same fabric subnet associated with `bridge101`.
The logs establish a provider change, without evidence that TCP avoids that bridge.
A final control run without the override reproduced the original finalization failure.

These results cover two ranks on one host.
The HYPRE diagnostic covers initialization, not a solver.
The TecIO diagnostic verifies its small write and readback case.
The TCP pass isolates a process-level setting that avoids the observed local failure.
The cause of the sockets finalization failure remains unresolved.
The trials do not prove that an underlying provider bug is fixed or provide multi-node or performance results.
