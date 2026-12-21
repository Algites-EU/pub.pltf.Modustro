# Modustro Builder bootstrap tool

Initial extraction of the repository bootstrap engine into an independent Python artifact.
The original `devops/bootstrap` remains unchanged during migration. The engine is packaged
with its Python, Gradle and Java helper resources; it does not depend on built Modustro artifacts.

## Usage

From the target repository root (Linux):

```sh
/path/to/platform/builder/tool/bootstrap/bootstrap.sh --plan-only
/path/to/platform/builder/tool/bootstrap/bootstrap.sh --prepare-only
```

Use `--repository /path/to/checkout` to select another repository. Existing `--root` and action
options remain available. The default action is upload, as in the original engine.
`MODUSTRO_BOOTSTRAP_DEPENDENCY_MODE` retains `source`, `local` and `remote`.

After installing the wheel, invoke `python -m eu.algites.pltf.modustro.builder.tool.bootstrap`
with the same options. `--session --repo PATH ... --plan-only` selects the workspace session CLI.

On Windows, run `bootstrap.bat` from the target checkout or pass `--repository`.
The launchers require Python 3.11+, PyYAML, packaging and filelock. Native Gradle
uses gradlew.bat on Windows and gradlew on Unix. External tools must be installed
for the selected action. The optional legacy governance session stage still
requires Bash and is rejected on native Windows.

## Migration boundary

The target checkout still provides `devops/bootstrap/modustro-bootstrap.yml` and optional
`bootstrap-specializations.yml`. Recursive source prerequisites and session batches use
this Python engine. Existing repository launchers remain unchanged. The local index
retains byte-range locking for interoperability with the Java publisher; repository
and session locks use filelock. Native Windows integration remains unverified.

## Verification

Run pytest on `src/develop/python` with the product source root on PYTHONPATH, or against
an installed distribution. A complete build and Windows execution require integration verification.

### Python typing metadata

Bootstrap staging creates PEP 561 `py.typed` markers in directories containing
Python modules or stubs, excluding the source root and namespace-only ancestors.
Explicit markers are preserved. The wheel and source distribution are checked
against the staged files, including these markers. Source trees are not modified.
This mirrors the standard Gradle packaging rule without changing the existing
bootstrap orchestration. Sharing the packaging implementation is deferred.

### Gradle parallel execution

The standalone bootstrap passes `--parallel --max-workers 8` to Gradle
by default, including native builds, Maven resolution probes and session
verification. No repository or user Gradle properties need to be changed.
Set `MODUSTRO_BOOTSTRAP_GRADLE_MAX_WORKERS` to a positive integer to override
the worker limit, or `MODUSTRO_BOOTSTRAP_GRADLE_PARALLEL=0` to disable project
parallelism. These settings do not parallelize individual pytest or TestNG
test suites. Repository batches retain their existing dependency order.

### Parallel Defs generation

When both Java and Python are selected, the Python Defs CLI prepares each
target in a separate process. Each process sees all selected schemas and keeps
its own naming cache for this invocation. Only the parent publishes the combined
sources after both processes succeed. This can increase peak memory usage.
Set `MODUSTRO_BOOTSTRAP_DEFS_PARALLEL=0` to serialize Defs without changing
Gradle. Disabling Gradle parallelism or setting its worker limit to one also
selects serial generation. Single-target runs and SDO generation are unchanged.

### Python test durations

Session verification reports up to 30 slowest pytest setup, call and teardown
phases taking at least one second per artifact. JUnit XML reporting and test
selection are unchanged.

### Session products

Each workspace build owns a fresh `products/` directory, private Maven and
Python repositories, and a JSON receipt per checkout, artifact, version and
phase. An artifact lock covers selection through publication. Receipts are
atomically replaced after successful packaging and record exact paths and
SHA-256 digests. Repeated requests reuse intact products before source cleanup.
ABI seeds cannot satisfy final requests. No new build searches previous sessions.
The separate source prerequisite planner also scopes receipts to one invocation.

Independent checkouts can build concurrently. Sessions sharing a checkout
serialize access to generated sources. Verified finals are copied to the
configured local repositories under a publication lock after session tests.

### Repeat verification without rebuilding products

Use the same `--repo` arguments and repository order as the original session:

```sh
./bootstrap.sh --session --repo /path/to/repository --verify-session /path/to/session-id
```

A session name alone is resolved under the usual workspace-bootstrap parent
(or `--work-directory`). Repeat `--verify-artifact ARTIFACT_ID` to restrict the
verification to specific final artifacts. All final manifests remain available
for dependency resolution. Tests are read from the current checkout; production
artifacts are not regenerated or rebuilt. A fresh verification directory is
created and the original reports are retained. New sessions verify the private repositories and recorded hashes.
Legacy sessions retain the shared repository lock. The original build must have completed every final batch;
changed plans, missing distributions and changed local Maven binaries are
rejected. Legacy sessions have no recorded Python wheel checksums, so keep the
original wheel files unchanged. Product source or dependency changes require a
new product build. This action never uploads, invokes governance, or promotes
bootstrap source snapshots, even after successful verification.
