# Modustro Builder Gradle integration

`gradle` is the compiled Gradle integration edge (the former `gradleinit` artifact). Builder `core/intf` and
`core/impl` remain independent of Gradle. The existing metadata orchestration is
compiled here instead of being evaluated as Settings/Project script plugins;
Input-subscription and output-publication normalization still delegates portable semantics to Core.

## Optional licensing integration

The consuming build may supply a local licensing script using the Gradle property
`modustro.licensingScript` or the environment variable `MODUSTRO_LICENSING_SCRIPT`.
The Gradle property takes precedence. Relative paths are resolved against the root
project directory. No licensing script is discovered or downloaded by Modustro.

For example, from an Algites repository with a sibling governance checkout:

```bash
./gradlew build -Pmodustro.licensingScript=../pub.gov.Algites/gradle/tool/licensing/algites-licensing.gradle.kts
```

The script is applied to the root project after repository metadata is available
and before packaging metadata is resolved. It must register the root extra property
`modustroLicensesForPathAndContentKind` with type
`(String, String) -> List<Map<String, String?>>`. The optional root task
`verifyModustroArtifactLicensing`, if present, is a dependency of Java JAR and Python
project metadata generation tasks. These are provider-independent Modustro
integration hooks. A consuming build can also provide the resolver directly
without specifying a script. The Algites licensing script exposes both hooks
through adapters while retaining its existing Algites-specific interfaces.

Without a script or resolver, no additional license metadata is generated.
Without a verification task, no licensing verification dependency is added.
An explicitly configured blank or missing script, a script application failure,
or a configured script that fails to supply the resolver is an error.

## Version Scope dependency defaults

An omitted `VersionRequirement` on a `DependencyKind: modustro` dependency
inherits the **effective version of its declaring artifact**, but only if the
referenced artifact is found in the **same Version Scope** of the same source
repository. The metadata resolver matches the canonical local `ArtifactId`,
`VariantId` and (when supplied) `GroupId`; it does not infer versions from a
matching name in another repository. The resolved metadata contains an
explicit `VersionRequirement.Exact`, so native dependency handlers and the
published dependency metadata receive an ordinary exact version requirement.

An explicitly declared `VersionRequirement` always takes precedence, including
an explicitly null `Exact`. A missing version for a known local dependency in
another Version Scope is an error: that dependency must state its own version
requirement. Missing versions for external dependencies are **not** populated
from the consumer's Version Scope. `DependencyConstraints` continue to require
their own explicit `VersionRequirement`.

The rule applies after descriptor inheritance and also when metadata resolution
is restricted to a single artifact or subtree: the resolver can inspect the
repository's artifact identities to identify local targets outside the selected
subtree. Version-scope membership is determined by the nearest effective
version declaration, not by the directory's common parent alone.

## Consumer bootstrap

Use the Modustro repository root `settings.gradle.kts` as the 1.1 consumer example.
The governance `modustro-bootstrap-settings.template.gradle.kts` must be
updated separately during CI cutover. The consumer Settings file loads
one artifact and applies `eu.algites.pltf.modustro.builder.settings`. The artifact
exports the new `pub.pltf.Modustro_platform.builder.runtime:1.1-SNAPSHOT` bundle transitively. No endpoint
operation table, Builder imports, discovery-script URLs or independent Project
buildscript dependencies belong in consumer Settings.

Coordinate:

```text
eu.algites.pltf.modustro.builder:pub.pltf.Modustro_platform.builder.gradle:1.1-SNAPSHOT
```

The Settings plugin owns one `AIcModustroGradleRuntime` per Gradle build domain.
It discovers artifact projects and isolated builds, resolves descriptor metadata,
registers repositories from effective InputSubscriptions and initializes credential providers. The Project
plugin `eu.algites.pltf.modustro.builder.repository` reuses that runtime, exposes
compatibility metadata properties and registers the existing metadata CLI tasks.
Public defaults are bundled from the canonical governance defaults file during
packaging; explicit `ALGITES_REPOSITORY_*_DEFAULTS_FILE` overrides retain precedence.
No raw GitHub download is performed by the initialization plugin.

Applied Project scripts inherit the top-level Settings bootstrap classpath. No
applied Settings script is needed. Isolated build roots use the same small
Settings bootstrap and construct their own runtime; live Builder objects are
never handed across included-build boundaries.

## 1.1 self-hosting requirements

This module is built against the **Modustro-owned** 1.1 runtime bundle, not the
legacy governance `modustrobuild:1.0-SNAPSHOT`. Its public defaults are bundled
from `src/product/resources/algites-repository-defaults-public.yml`, pinned to
`pub.gov.Algites` revision `c48a16651528eb537713bb6657742e84316299aa`.
Governance may own future versions of these defaults, but the published plugin
must never attempt a raw network fetch during Settings initialization.

The standalone 1.1 bootstrap publishes `core.intf`, `core.impl`, `runtime` and
`gradle` together in dependency order. To update an already-running CI, switch
`pub.gov.Algites` applied build scripts and their generator adapters to 1.1
before replacing the old published plugin; merely replacing the Settings JAR
will not update the applied scripts or 1.0 Codegen APIs.

## First publication

**Publish this artifact before activating the new root Settings in CI.
The Maven coordinates change with this rename; consumers still using the old
`pub.gov.Algites_devops.build.modustro.builder.gradleinit` coordinate must update their
Settings bootstrap to the new coordinate. The Gradle plugin IDs
`eu.algites.pltf.modustro.builder.settings` and
`eu.algites.pltf.modustro.builder.repository` do **not** change.** Its
first build must not load the consumer Settings that already require gradle.
Publish CoreIntf, CoreImpl and the new runtime bundle from the same checkpoint first: this integration
uses their current publication-domain API. The accompanying bootstrap archive
contains freshly rebuilt Maven artifacts and their matching POM/module metadata;
older Core JARs cannot supply the new bridge contracts.
The bootstrap script creates temporary independent Settings and builds the
1.1 modules against source projects and published external 1.1 dependencies.
It does not rewrite repository Settings or load its plugin. Use JDK 17 and
the repository's Gradle 9.2.1 wrapper:

```bash
MODUSTRO_BOOTSTRAP_DEPENDENCY_MODE=source \
  bash platform/builder/bootstrap/bootstrap.sh --root platform/builder --prepare-only
```

The isolated bootstrap stages and verifies each Maven JAR, POM and Gradle
`.module` under `build/run/builder-bootstrap/`, then promotes them into the
Modustro local Maven repository. The versioned runtime bundle relies on
transitive POM/`.module` metadata; publishing its empty JAR alone is insufficient.
Plugin marker artifacts are not required: consumers apply the plugin from
the explicitly loaded Gradle artifact. To publish with the existing Cloudsmith
CLI and credentials instead of preparing locally, use:

```bash
MODUSTRO_BOOTSTRAP_DEPENDENCY_MODE=source \
  bash platform/builder/bootstrap/bootstrap.sh --root platform/builder --upload
```

The `--prepare-only` action installs verified artifacts into the Modustro local
repository without Cloudsmith upload. To consume that
local bootstrap, explicitly enable `-Pmodustro.useMavenLocalForResolution=true`
or `MODUSTRO_USE_MAVEN_LOCAL_FOR_RESOLUTION=true`. Maven Local is otherwise off.
`MODUSTRO_GRADLE_EXECUTABLE` optionally selects another Gradle executable, and
`modustro.gradle.version` optionally overrides the bootstrap publication version.
The former `modustro.gradleinit.version` is accepted as a fallback. The same applies to
`modustro.gradleinit.bootstrapRepositoryUrl` and the old
`MODUSTRO_GRADLEINIT_BOOTSTRAP_USERNAME` / `MODUSTRO_GRADLEINIT_BOOTSTRAP_PASSWORD` variables.

## Metadata helper builds

Temporary helper builds copy the same Settings bootstrap and set
`modustro.gradle.metadataOnly=true` in their `gradle.properties`.
The old `modustro.gradleinit.metadataOnly` property remains accepted as a fallback. This installs
compiled metadata/credential services and the shared Builder classpath without
requiring a source-repository descriptor in the helper directory. The universal
documentation workflow uses this mode.

## Validation

TestNG/Gradle TestKit integration tests exercise the actual top-level buildscript
bootstrap, Settings/Project/applied-Project class identity, subscription/publication inheritance,
project discovery, metadata-only helper initialization and isolated-build inheritance with domain-local Gradle paths. Gradle plugin validation
checks the compiled adapter. Core classes are not shaded or copied into the plugin.


Native Java/Python, documentation and schema publication tasks now pass only
serializable payload paths, coordinates, publication plans and credential-profile
metadata to compiled task classes. A shared invocation-scoped BuildService owns
the Core scheduler and resolves credentials at execution, keeping secrets and
live Project/script objects out of configuration cache. It preserves required
completion barriers and awaits best-effort attempts before teardown. A TestKit
regression publishes a local payload on two invocations with cache reuse.

Publication tasks depend on a preparation task that declares all expected native
outputs through serializable providers. The service includes missing declared
outputs in failed scope records, drains complete output trees, and then finalizes
artifacts and Version Scopes. Successful scope finalizers can request one
repository docs-site refresh. Native publication records retain the full lower
execution tree and protect COMPLETE records within one invocation.

For isolated domains, `modustroExportPublicationResults` commits complete local
artifact trees. `modustroFinalizePublicationScopes` waits for included-domain
receipts and finalizes each shared Version Scope at its owning domain. Plain JSON
packets reconstruct immutable Core values without sharing live Gradle objects.
Missing producers and stale or contradictory packets prevent COMPLETE. Resolved
credential values are excluded; finalizer credentials are resolved at execution
against the originating domain's directory.

The phase controller supplies a shared `MODUSTRO_BUILD_INVOCATION_ID` across its
child and parent builds. Direct composite publication needs a fresh common ID
through that environment variable or `-Pmodustro.build.invocationId=<fresh-id>`.
Native publication fails before upload if it is missing. Committed packets and
COMPLETE records cannot be replaced within one invocation; a new native attempt
requires a new ID. The repository-root domain alone publishes the aggregate docs
site after successful scope finalization.

Effective metadata is obtained through a Gradle ValueSource. Generated output
directories do not invalidate configuration cache when their appearance leaves
the effective metadata unchanged; descriptor changes remain observable.

TestKit checks include a real root/included-build publication, mixed Java/Python
output identities, a missing included producer, a missing shared invocation ID,
and configuration-cache reuse. Consult the checkpoint validation report for the
executed checks and any remaining bootstrap limitations.
