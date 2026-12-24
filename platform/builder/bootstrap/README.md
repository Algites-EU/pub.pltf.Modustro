# Universal repository bootstrap

This directory owns the Builder bootstrap implementation for all selected Modustro
source repositories. No per-repository bootstrap scripts are invoked.

Invoke `bash platform/builder/bootstrap/bootstrap.sh --prepare-only` to build and verify
without uploading. The normal bootstrap discovers source artifacts from their
`modustro-artifact.yml` descriptors. Its Defs and SDO stages are no-ops when
there is no eligible input. It does not require any code generator to be present
in an ordinary library repository. XML Schema documents containing only
built-in scalar global elements (such as an annotation vocabulary's
``xs:element name="title" type="xs:string"``) do not define a DataObject
TYPE and are excluded from Defs source generation. Named or complex types,
unsupported global constructions and malformed XSDs still reach Defs for
normal validation; no invalid input is silently accepted.

## Workspace bootstrap (recommended for a full source build)

Place the six product checkouts and `pub.gov.Algites` side by side.
From their common parent:

```bash
python3 pub.pltf.Modustro/platform/builder/bootstrap/workspace-session.py --repo pub.pltf.Modustro --plan-only
python3 pub.pltf.Modustro/platform/builder/bootstrap/workspace-session.py --repo pub.pltf.Modustro --prepare-only
# Instead of --prepare-only, use --upload to publish after successful tests.
# Use --upload-prepared with the same --repo selections to upload without rebuilding.
```

Remote upload validates all selected publication manifests before the first push.
One Cloudsmith authentication session covers all selected repositories; each
artifact publishes its Maven files and Python wheel/sdist together, skipping
technologies the artifact does not declare. Separate standalone invocations
still have separate authentication sessions.

The session resolves the union of the selected product and develop dependency
closures once. Only product edges dictate production build order. Every final
artifact is selected for one batch; only explicitly declared self-hosting ABI
seeds have an intermediate, non-final publication. Compatible artifacts from
one checkout share a Gradle task graph. Local products are published as they
become available to consumers. After finalization Gradle runs the artifact's
TestNG tests and invokes artifact-local pytest against exact session wheels in
isolated environments. Tests do not recompile production source. A failure
prevents remote publication. Independent verification tasks continue to report
other failures. The session does not reuse success markers from an earlier run.
Use `--skip-tests` to explicitly omit the TestNG and pytest phase with either
`--prepare-only` or `--upload`. Product builds, publication integrity checks and
finalization remain enabled. Standalone bootstrap accepts the same option but
already omits the session test phase.

Use `--ignore-empty-source-gen-boot-folders` for standalone or session builds
to allow existing empty `*.gen.boot` folders, for example when introducing new
schemas. The option is inherited by prerequisite and session builds. Missing
or unsafe folders and empty regular generated output remain errors.

Local Java and Python release publications reject changes to existing
publication bytes by default. Identical publications may be reused. Use
`--force-release-overwrite` with standalone bootstrap or workspace sessions to
explicitly replace local release publications (including Python Simple index
hashes). The option is inherited by prerequisite builds and is equivalent to
`MODUSTRO_BOOTSTRAP_FORCE_RELEASE_OVERWRITE=1`. A compiler ABI seed can be
replaced by the final publication of that same artifact during bootstrap,
without the option. Snapshot publication behavior and remote Cloudsmith upload
policy are unchanged. Before either technology is promoted, the bootstrap
checks both staged publication batches for collisions. Each publisher reports
new, skipped (identical SHA-256), and overwritten files separately. The
summary counts publication files, not artifact coordinates; repository index
metadata may still be refreshed.
Only use the option while preparing a release locally,
not to change an already published release.

The new entry point defaults to local preparation. Repeat `--repo /path/to/repo`
to select a subset (its dependency closure is still built and tested; only
explicitly selected owners are uploaded). The legacy governance bootstrap must be invoked separately. The regular per-repository commands
remain available and preserve their existing standalone behavior, including
their separate dependency preparation semantics. Do not call each standalone
bootstrap in a loop when a single workspace session is intended.

Prerequisites: Python with PyYAML, packaging, setuptools and wheel, a compatible
JDK/Gradle, and accessible third-party dependency repositories/caches. Session
reports and exact publication manifests are under the first selected checkout's
`build/run/workspace-bootstrap/session-*` (or the specified `--work-directory`).
TestNG XML reports are under each verification project's `build/test-results/test`;
pytest XML reports are in the session verification artifact folders.

## Shared infrastructure configuration

`platform/builder/bootstrap/modustro-bootstrap.yml` defines the common Maven and Python
publication endpoints and remote Maven/Python dependency resolution URLs. It
contains no credentials. The bootstrap accepts the environment overrides
`MODUSTRO_BOOTSTRAP_JAVA_RELEASE` and
`MODUSTRO_BOOTSTRAP_PYTHON_REQUIRES`, with native defaults Java 17 and
Python >=3.11. Run-scoped intermediate files, manifests and diagnostics live
under `build/run/bootstrap/`; published local Java Maven and Python wheel/sdist
artifacts are separate from remote Cloudsmith uploads.

`MODUSTRO_BOOTSTRAP_DEPENDENCY_MODE=source` discovers related source
repositories and builds the needed declared Modustro dependencies in
prerequisite order, using the resulting local artifacts. `--prepare-only`
verifies and promotes products locally without uploading. `--upload-prepared`
uploads previously verified complete distributions without rebuilding them.
The normal source-mode dependency graph is not a promise to compile unrelated
external libraries from source or to build every artifact in every checkout.

## Technology-scoped configuration resources

Source trees distinguish configuration by scope and technology. Shared
configuration under `config` is copied into both technology distributions;
only `config.java` is included in a JAR, and only `config.python` in a wheel or
sdist. These roots apply under both `src/product` and `src/develop`, with
`develop` reserved for tests and build-time inputs. The source-mode bootstrap
must use the prepared local dependency artifacts; it must not silently fetch
remote snapshots for an internal dependency explicitly requested from source.

The effective resource roots are:

| Root | Java compile/runtime or test | Python wheel/sdist or development |
| --- | --- | --- |
| `src/product/config` | Product JAR | Product Python distribution |
| `src/product/config.java` | Product JAR only | Excluded |
| `src/product/config.python` | Excluded | Product Python distribution only |
| `src/develop/config` | Development/test resource path | Development/test resource path |
| `src/develop/config.java` | Java test resource path only | Excluded |
| `src/develop/config.python` | Excluded | Python development/build input only |

Generated Gradle projects set `main.resources` from the Java product roots
and `test.resources` from the Java development roots. Python staging includes
only common and Python product roots; development files are never treated as
packaged product resources. Java `META-INF/services` registrations belong in
`config.java` and remain available to `ServiceLoader`.

`src/develop/config.python/pyproject-entry-points.toml` is a **build-time**
input for the native Python bootstrap. Its declared entry points are transferred
into the generated wheel's metadata, but the source TOML file itself is not
packaged. Verifying the wheel must therefore inspect the installed entry points,
not demand the TOML as a product resource. This convention applies to every repository using the shared native bootstrap.

All temporary configuration files and invocation staging directories belong
under the repository's `build/` tree. Disposable invocation state is removed
after use; build artifacts and diagnostic manifests may remain for inspection. Generated
`src/product/{java,python}.gen` sources are the intentional generator outputs,
not temporary bootstrap state. The `*.gen.boot` sources in the Defs generator are
an exceptional, committed self-hosting seed. Only configured self-hosting
artifacts copy complete freshly generated `*.gen` sources into `*.gen.boot` after
successful standalone builds or the complete workspace session. They can be retired only after the initial compiler build
has another reliable source of the canonical model.

## Output directories and safe regeneration

Complete bootstrap regeneration empties all selected `src/product/*.gen` and
`src/develop/*.gen` directories once, including `config.gen`. Empty roots are
retained as generation opt-in markers. Seed (`*.gen.boot`), external (`*.extgen`)
and handwritten sources are preserved. `--root` and workspace batch selection
limit cleanup; symlinked generated roots are rejected. Plan-only and
upload-prepared do not clean. ABI seed invocations that run generation follow
the same rule; seed sources themselves remain untouched.

Standalone generator CLI cleanup remains optional. Bootstrap passes `false`
explicitly to each generator because the shared output roots were already
cleaned before the complete Defs/SDO pipeline. No generator may erase another
producer's outputs between stages. Do not maintain handwritten files in `*.gen`.

Generator ownership manifests exist **only under**
`build/<artifact-path>/{defscodegen|sdocodegen}/`. They are not included
in portable `.tgz` archives and are not authoritative schema sources.
Without a manifest, the generator can update known current outputs but
cannot reliably identify obsolete historical files for removal.

See `bootstrap.sh`, `build.sh`, and the generator-specific `*-REFERENCE.md`
documents for implementation details.

### Ordinary Java SDO preparation

After Defs and Python SDO generation, `bootstrapSdoJava` schedules Java SDO
preparation for each selected artifact with Java interface sources. Each
artifact's preparation depends on its declared compile/runtime dependency
artifacts, not on its own `compileJava` or `jar`. During this preparation pass,
any prerequisite project's `compileJava` depends on its own SDO preparation.
Thus a model is generated before being compiled and consumed by dependent
projects, irrespective of repository boundaries. Artifacts without eligible
DataObjects skip the generator without resolving the generator CLI.

Fresh Defs Java sources are direct generator inputs. The JDK source launcher
runs `SdoJavaInputs.java` to identify handwritten read-only DataObject interfaces
by their source/binary inheritance graph and compile just those inputs and
necessary source dependencies into a disposable build directory. Ordinary
handwritten consumers of not-yet-generated SDOs are not compiled in this step.
The generator sees prerequisite classpath entries and source-owned resources,
never the owning artifact's previously compiled product output. Final publication
runs in a separate Gradle invocation after all SDO tasks have completed.

The initial all-JAR pass is restricted to artifacts with a Java bootstrap
snapshot, a declared compiler CLI, or an explicit compiler ABI seed.

### Generated bootstrap snapshots

An existing `src/product/<technology>.gen.boot` declares a persistent seed.
The seed phase selects it exclusively; final compilation selects `.gen`.
After successful generation, compilation, packaging and local publication
verification, a standalone bootstrap promotes its selected sources. Workspace
sessions defer promotion until all final batches, requested tests and any
requested upload succeed. All selected original snapshots are archived in a
retained `bootstrap-sources-backup.tar.gz` under the build work directory before
any replacement. Copy failures restore all original snapshots and propagate the
error. Seed-only builds never promote. `--update-bootstrap-sources` explicitly
promotes existing generated sources without building; in session mode it selects
the requested repositories. Root and session artifact selection restrict promotion. No snapshot
is created implicitly, no generated names are interpreted, and no files are
transferred between artifacts. Generator semantic regressions belong to
artifact-local tests.

### Generator self-hosting and schema closure (shared engine)

The same scripts and bootstrap commands are used by all participating repositories.
The optional `platform/builder/bootstrap/policies/<repository-id>.yml` selects
the self-hosted source compiler (`CliArtifactId`) and its runtime artifacts
(`RuntimeArtifactIds`). ABI seed candidates are discovered dynamically: any
artifact with at least one actual `src/product/*.gen.boot` directory qualifies,
irrespective of technology or repository. Only candidates in the compiler and
runtime prerequisite closure are seeded before the compiler becomes available;
those seeds are subsequently finalized in dependency order. Other artifacts
are built normally. The generated Gradle project uses the same directory-based
discovery to validate the single-artifact ABI seed invocation in source mode.
No separate seed, trigger or rebuild list is maintained.

A bootstrap invocation pre-resolves schema identities from the selected
`--root` artifacts and their transitive Modustro product and schema-only
development dependencies. Each `src/product/{xmldefs,jsondefs,yamldefs}` schema
uses its publication `.meta.yml` identity. The resulting
`build/run/schema-locations/<UUID>.properties` maps each public schema URL to
its local absolute filename and is passed as
`--schema-locations-property-file` to Defs Codegen. Missing declarations are
errors rather than silently downloading different remote content. A
`develop_implementation` dependency used only to locate an XSD annotation
vocabulary does not become an unrelated Python runtime dependency.

For documentation labels, XMLDEFS uses the imported `algdoc:title` vocabulary
from `documentation/intf`; JSONDEFS and YAMLDEFS already have the standardized
JSON Schema `title` and `description` keywords and need no analogous external
documentation schemas. The XML Schema built-in `xs:documentation` supplies its
standard description.

`--upload-prepared` is separate from normal `--upload`: it skips generation
and building, verifies the complete prepared Maven snapshot and newest
matching Python wheel and sdist for the selected root before uploading, and
then uses the existing Cloudsmith publication adapter.


## Java test inputs

Java tests receive the outgoing Gradle API and runtime dependency names through
`modustro.test.apiDependencies` and `modustro.test.runtimeDependencies`
(comma-separated), and packaged product runtime dependencies through
`modustro.test.runtimeArtifacts` (separated by the platform path separator).
The common generated Gradle build provides these inputs. The Modustro repository
plugin provides the same convention for normal builds. Artifact-local build
scripts are not required. Test-only dependencies are excluded from the product
runtime inputs. Running tests does not depend on generating a POM or publishing.

### Source root isolation

`*.extgen` remains an additive, externally generated source root. `*.gen.boot` is a tracked, exclusive alternative to `*.gen` for the explicit bootstrap compiler ABI phase only. Standard builds and source-root discovery never include `*.gen.boot`. A final build uses fresh `*.gen`; promotion occurs at the end of the successful standalone build or workspace session.


### Gradle execution policy

`MODUSTRO_BOOTSTRAP_GRADLE_DAEMON` defaults to `1` (persistent daemon;
`0` selects a disposable execution). The bootstrap never stops a shared daemon.
`MODUSTRO_BOOTSTRAP_REFRESH_DEPENDENCIES` defaults to `0` (ordinary Gradle
resolution); `1` forces refresh. These options are inherited by prerequisite
builds and workspace verification. Publication checksum checks remain enabled.

### Explicit Defs generation inputs

An optional `DefsInputPaths` mapping in `policies/<repository-id>.yml` selects
schema files or subdirectories for a repository-relative artifact source branch
(e.g. `some/artifact/src/product`). Entries are paths relative to that branch
and start with a schema technology directory. Absent a mapping, all applicable
schema roots are selected. Validation-only compatibility schemas can remain in
the published resources and reference catalog without generating obsolete APIs.
