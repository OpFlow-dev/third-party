"""Promote the four tested Apple Silicon MPI variants of HYPRE 2.33.0."""

import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import zipfile

from conda_package_streaming.package_streaming import stream_conda_info
import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry


REPOSITORY = "OpFlow-dev/third-party"
CI_WORKFLOW = ".github/workflows/hypre-ci.yml"
CI_INPUTS = (CI_WORKFLOW, "hypre/recipe-2.33", "hypre/recipe/conda_build_config.yaml")
VARIANTS = (("openmpi", "off"), ("openmpi", "on"), ("mpich", "off"), ("mpich", "on"))
SUBDIR = "osx-arm64"
PACKAGE = "hypre"
VERSION = "2.33.0"
CHANNEL = "opflow-dev"
SHA256 = r"[0-9a-f]{64}"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def github(path, *options):
    return subprocess.check_output(
        ["gh", "api", f"repos/{REPOSITORY}/actions/{path}", *options], timeout=90
    )


def github_list(path, key):
    pages = json.loads(github(path, "--paginate", "--slurp"))
    return [item for page in pages for item in page[key]]


def select_artifacts(run_id, default_branch, repository_id):
    require(re.fullmatch(r"[1-9][0-9]*", run_id), "source_run_id must be a GitHub Actions run ID")
    run_path = f"runs/{run_id}"
    run = json.loads(github(run_path))
    require(
        run["id"] == int(run_id)
        and run["path"] == CI_WORKFLOW
        and run["event"] == "push"
        and run["head_branch"] == default_branch
        and run["repository"]["id"] == run["head_repository"]["id"] == repository_id,
        f"Run {run_id} must be a same-repository {CI_WORKFLOW} push run on {default_branch}",
    )
    source = run["head_sha"]
    require(re.fullmatch(r"[0-9a-f]{40}", source), f"Run {run_id} has an invalid source commit")
    require(
        subprocess.run(["git", "merge-base", "--is-ancestor", source, "HEAD"], check=False).returncode == 0,
        f"Source commit {source} must be an ancestor of the release checkout",
    )
    require(
        subprocess.run(["git", "diff", "--quiet", source, "HEAD", "--", *CI_INPUTS], check=False).returncode == 0,
        f"HYPRE build inputs changed since source commit {source}",
    )

    # A partial rerun can leave successful jobs in earlier attempts. Check the
    # latest attempt of each required job even if the overall run failed.
    jobs = github_list(f"{run_path}/jobs?filter=all&per_page=100", "jobs")
    artifacts = github_list(f"{run_path}/artifacts?per_page=100", "artifacts")
    selected = []
    for mpi, omp in VARIANTS:
        job_name = f"build (macos-latest | mpi={mpi}, openmp={omp} | hypre {VERSION})"
        matches = [job for job in jobs if job["name"] == job_name]
        require(matches, f"Missing source job {job_name}")
        latest = max(job["run_attempt"] for job in matches)
        newest = [job for job in matches if job["run_attempt"] == latest]
        require(len(newest) == 1, f"Expected one latest attempt of {job_name}")
        job = newest[0]
        require(
            job["run_id"] == run["id"] and job["head_sha"] == source
            and job["status"] == "completed" and job["conclusion"] == "success",
            f"Job {job['id']} ({job_name}) must have completed successfully",
        )
        for step_name in ("Build package variant", f"Store HYPRE {VERSION} package"):
            steps = [step for step in job["steps"] if step["name"] == step_name]
            require(len(steps) == 1 and steps[0]["conclusion"] == "success", f"Job {job['id']} did not complete {step_name}")

        name = f"hypre-{VERSION}-macos-latest-mpi_{mpi}-openmp_{omp}"
        artifact = artifact_for_job(job, artifacts, name)
        origin = artifact["workflow_run"]
        require(
            not artifact["expired"]
            and origin["id"] == run["id"]
            and origin["repository_id"] == origin["head_repository_id"] == repository_id
            and origin["head_sha"] == source and origin["head_branch"] == default_branch
            and re.fullmatch(f"sha256:{SHA256}", artifact.get("digest") or ""),
            f"Artifact {name} must have intact provenance and a SHA-256 digest",
        )
        print(f"Selected job {job['id']} (attempt {latest}) and artifact {artifact['id']} for {mpi} OpenMP {omp}", flush=True)
        selected.append(artifact)

    return selected


def artifact_for_job(job, artifacts, name):
    matches = [artifact for artifact in artifacts if artifact["name"] == name]
    require(matches, f"Missing artifact {name}")
    if len(matches) == 1:
        return matches[0]

    # upload-artifact v4 logs the exact artifact ID. Use that ID when a retry
    # leaves artifacts with the same name in more than one attempt.
    logs = github(f"jobs/{job['id']}/logs").decode("utf-8", errors="replace")
    pattern = rf"Artifact {re.escape(name)} has been successfully uploaded! Final size is \d+ bytes\. Artifact ID is (\d+)\b"
    ids = set(re.findall(pattern, logs))
    require(len(ids) == 1, f"Expected one uploaded artifact ID for job {job['id']} ({name})")
    artifact_id = int(ids.pop())
    selected = [artifact for artifact in matches if artifact["id"] == artifact_id]
    require(len(selected) == 1, f"Artifact {artifact_id} for job {job['id']} is missing or ambiguous")
    return selected[0]


def expected_build(filename, mpi, omp):
    pattern = rf"{PACKAGE}-{re.escape(VERSION)}-(mpi_{mpi}_openmp_{omp}_h[0-9a-f]{{7}}_0)\.conda"
    match = re.fullmatch(pattern, filename)
    require(match, f"Unexpected archive name for {mpi} OpenMP {omp}: {filename!r}")
    return match[1]


def inspect_conda(path, build, mpi, omp):
    index_path, variants_path = "info/index.json", "info/hash_input.json"
    metadata = {}
    for archive, member in stream_conda_info(str(path)):
        if member.name in (index_path, variants_path):
            require(member.isfile() and member.name not in metadata, f"Invalid Conda metadata in {path.name}")
            with archive.extractfile(member) as stream:
                metadata[member.name] = json.load(stream)

    expected = {
        index_path: {"name": PACKAGE, "version": VERSION, "subdir": SUBDIR,
                     "arch": "arm64", "build": build, "build_number": 0},
        variants_path: {"mpi": mpi, "openmp": omp, "target_platform": SUBDIR},
    }
    for kind, fields in expected.items():
        require(
            kind in metadata and all(metadata[kind].get(key) == value for key, value in fields.items()),
            f"Unexpected {kind} metadata in {path.name}",
        )


def stage_archive(artifact, package_dir, mpi, omp):
    data = github(f"artifacts/{artifact['id']}/zip")
    digest = hashlib.sha256(data).hexdigest()
    require(f"sha256:{digest}" == artifact["digest"], f"ZIP checksum mismatch for {artifact['name']}")

    # Use the exact path layout produced by the CI package glob. Read the entry
    # rather than extracting any paths or links from the artifact.
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        entries = archive.infolist()
        require(len(entries) == 1, f"Expected one file in artifact {artifact['name']}")
        entry = entries[0]
        dirname, _, filename = entry.filename.rpartition("/")
        require(
            dirname == SUBDIR and not entry.is_dir()
            and stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG),
            f"Expected one regular {SUBDIR} file in artifact {artifact['name']}",
        )
        build = expected_build(filename, mpi, omp)
        path = package_dir / filename
        with archive.open(entry) as source, path.open("xb") as target:
            shutil.copyfileobj(source, target)

    inspect_conda(path, build, mpi, omp)
    return {"filename": filename, "sha256": file_hash(path)}


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def public_session():
    # A new upload can take a short time to appear on the public CDN.
    session = requests.Session()
    retry = Retry(total=5, backoff_factor=2, respect_retry_after_header=False,
                  status_forcelist=(404, 429, 500, 502, 503, 504))
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def verify_public(session, package):
    filename = package["filename"]
    url = f"https://conda.anaconda.org/{CHANNEL}/{SUBDIR}/{filename}"
    with session.get(url, timeout=20, stream=True) as response:
        response.raise_for_status()
        digest = hashlib.file_digest(response.raw, "sha256").hexdigest()
    require(digest == package["sha256"], f"Public checksum mismatch for {filename}: {digest}")
    print(f"Verified public {SUBDIR}/{filename} SHA-256 {digest}", flush=True)


def publication_plan(session, packages):
    response = session.get(f"https://api.anaconda.org/release/{CHANNEL}/{PACKAGE}/{VERSION}", timeout=20)
    response.raise_for_status()
    distributions = response.json()["distributions"]
    pending = []
    for package in packages:
        basename = f"{SUBDIR}/{package['filename']}"
        matches = [entry for entry in distributions if entry["basename"] == basename]
        if not matches:
            print(f"Ready to upload {basename} SHA-256 {package['sha256']}", flush=True)
            pending.append(package)
            continue
        require(
            len(matches) == 1 and matches[0].get("sha256") == package["sha256"],
            f"Refusing to replace existing archive {basename} with a different or unknown SHA-256",
        )
        require("main" in matches[0]["labels"], f"Existing archive {basename} is missing the main label")
        verify_public(session, package)
    return pending


def prepare(package_dir):
    artifacts = select_artifacts(os.environ["SOURCE_RUN_ID"], os.environ["DEFAULT_BRANCH"],
                                 int(os.environ["GITHUB_REPOSITORY_ID"]))
    package_dir.mkdir()
    packages = [stage_archive(artifact, package_dir, *variant) for artifact, variant in zip(artifacts, VARIANTS)]
    with public_session() as session:
        publication_plan(session, packages)
    (package_dir / "manifest.json").write_text(json.dumps(packages), encoding="utf-8")


def publish(package_dir):
    token = os.environ.pop("ANACONDA_API_TOKEN", "")
    require(token, "Missing ANACONDA_API_TOKEN secret")
    packages = json.loads((package_dir / "manifest.json").read_text(encoding="utf-8"))
    require(len(packages) == len(VARIANTS), "Expected all four validated archives")
    for package, (mpi, omp) in zip(packages, VARIANTS):
        expected_build(package["filename"], mpi, omp)
        require(file_hash(package_dir / package["filename"]) == package["sha256"],
                f"Local checksum changed for {package['filename']}")

    with public_session() as session:
        for package in publication_plan(session, packages):
            # Skip protects against a concurrent upload after the plan lookup.
            # Public verification still requires an exact byte match.
            subprocess.run(
                ["binstar", "upload", "--user", CHANNEL, "--label", "main", "--no-register",
                 "--skip-existing", str(package_dir / package["filename"])],
                env={**os.environ, "ANACONDA_API_TOKEN": token}, check=True, timeout=180,
            )
            verify_public(session, package)


if __name__ == "__main__":
    target = Path(os.environ["RUNNER_TEMP"]) / "hypre-233-release"
    {"prepare": prepare, "publish": publish}[sys.argv[1]](target)
