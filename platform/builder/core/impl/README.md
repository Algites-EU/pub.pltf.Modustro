# Modustro Builder core implementation

This artifact contains Gradle-independent reusable implementations of the contracts from `core/intf`.

Phase 1 established:

- scalar inheritance with absent / explicit-null / explicit-value semantics;
- keyed collection inheritance with `merge_missing_items` and `remove_missing_items` membership policies;
- merge-only set inheritance for properties such as dependency usages and required dependency output types;
- validation of TechnologyKind and BuildOutputType definitions, including virtual dependency output alternatives.

The former Phase-2 `DependencyTechnologyHandler` abstraction was removed because
its native usage mapping resided in Core and silently collapsed Python bindings
(or returned `NO_OP`). Current declarative dependencies and version constraints
remain in `core/intf` without a native configuration-name mapping. A technology-
independent expansion stage and provider-discovered native translation are described
in `platform/builder/MODUSTRO-BUILDER-REFERENCE.md` §2.7 and §3.5; these are not
claimed to be implemented by this cleanup. The old native dependency-resolution-
plan canonical schemas were removed together with their unused Java model.

The version-scheme conversion bridge was moved to `platform/builder/gradle`, where
native build-system translation belongs. It is a utility, not a replacement for
provider-discovered dependency translators.

Phase 3 adds the build-output producer layer and activates it in the Gradle adapter:

- hard-wired producers for `java_classes_jar`, `java_sources_jar`, `java_javadoc_jar`, `python_wheel`, and `python_sdist`;
- a producer registry keyed by `TechnologyKind + BuildOutputType`;
- portable production plans consuming `PreparedSourceSet`;
- built-in default output selection through the existing TechnologyKind definitions;
- explicit rejection of virtual dependency-only outputs such as `python_distribution` as directly producible outputs.

Phase 4 adds demand-driven capabilities. Production plans declare their capability requirements, `AIcBuiltinCapabilityDemandPlanner` deduplicates them and expands prerequisites, and the active Gradle adapter materializes the resulting source-processing and dependency-resolution boundaries. Native documentation is represented by the same graph rather than by a separate dependency chain.

Phase 5 adds the effective external-I/O pipeline:

- `AIcInputSubscriptionResolver` merges inherited subscriptions by technology, selector and stable `Id`;
- `AIcPublicationConfiguration` expands output selectors and recursively merge-composes publication endpoints, concrete
  publications and recursive publication finalization actions, plus flat higher finalization lists;
- `AIcPublicationPlanner` creates independent root publication jobs, injects the implicit root build-record action and
  resolves the cross-lane endpoint registry used by target actions;
- `AIcPublicationScheduler` owns root/local order, complete output/artifact/Version Scope barriers, retries, timeouts,
  cancellation, failure policy, progress and required-completion propagation;
- transport and finalization adapters execute one attempt and remain independent of Gradle;
- `AIcBuiltinAdapterCatalog` registers all six adapter categories, including Version Scope snapshot cleanup and
  repository docs-refresh requests.

Portable regression entry points cover recursive scheduling, all four barriers, retry/timeout and credential failures,
missing outputs, immutable snapshots, Maven build-record transport and Cloudsmith/Repsy snapshot cleanup. TestNG wrappers
call the same check classes. The portable domain bridge additionally round-trips complete immutable result trees,
validates missing/stale/duplicate domain results, and checks immutable atomic handoff storage. Gradle orchestration
has separate TestKit coverage in `gradle`.

Run the publication regression suite with the standard Gradle `check` lifecycle (TestNG).
This checks the publication/subscription/catalog packages and all core interfaces without external dependencies;
it does not replace the full CoreImpl, Gradle integration, TestNG or generated-definition bootstrap checks.

The `schema/AIcJacksonSchemaDataLoader` implementation now belongs to this artifact. It loads YAML, JSON and XML representations using Jackson; the shared `AIiSchemaDataLoader` contract resides in `core/intf`. Jackson XML is therefore an implementation dependency of `core/impl`.


## Phase 6 publication services

Phase 6 adds Gradle-independent publication services. `AIcGlobalPublicationPathValidator` enforces the canonical path contract at the publication trust boundary, and `AIcGlobalPublicationDeployMetadataResolver` owns draft revision advancement, draft-to-release transition, and released-content immutability. Storage/provider adapters remain outside Builder Core.

## Default portable Usage catalog

`AIcDefaultUsageProviderFactory` supplies the `algites-default` implementation of
`AIiUsageProviderFactory`, discovered through Java ServiceLoader. Usage contracts are
loaded once from `META-INF/modustro/builder/usage/usage-contracts-v1.json`; each entry
links independently versioned XML, YAML and JSON payload and optional Configuration schemas. `AIcUsageResolver` uses CPDiscovery for
ordered provider selection with optional default fallback.

When adding built-in categories, update **both** the catalog and the factory's
`@AIaCategoryProviderFactory(categories=...)`; `AItcUsageProviderFactoryTest` checks
that the two sets agree. Tool-specific `Configuration` validation, execution mapping
and generated Java/Python payload objects are future integrations, not implicit
responsibilities of these metadata objects.

## Bundled portable Usage contract definitions

The default `algites-default` CPDiscovery provider has its service registration and
versioned `usage-contracts-v1.json` catalog under `src/product/config/META-INF/`.
The actual Usage payload and Configuration schema definitions live under
`src/product/{xmldefs,yamldefs,jsondefs}/eu/algites/pltf/modustro/builder/usage/`,
with one canonical definition per format and matching `.meta.yml` publication sidecars.
The source-root resource packaging convention makes the relative `eu/algites/...`
paths available on the Java classpath; `src/product/resources` is not used.
