# Modustro Builder core interfaces

This artifact is the Gradle-independent public contract layer of Modustro Builder.

It contains:

- technology, capability, build-output, dependency, version and inheritance model types;
- portable Java interfaces for inheritance, model validation, and Usage provider discovery;
- portable dependency-resolution plan and diagnostic contracts;
- technology-neutral `PreparedSourceSet` plus portable build-output producer and production-plan contracts;
- canonical versioned definitions in YAML-definition, JSON-definition and XML-definition source roots;
- schema-data loading contracts for mapping YAML, JSON and XML documents to generated or handwritten data-object types;
- strict global-publication user sidecars for canonical source definitions plus a separate deployment-owned metadata contract for published state;
- Phase-6 publication endpoint-selection and deploy-state contracts for `modustro_docs_site` and `schema_site`.

The dependency model uses `DependencyKind: modustro` for Modustro-controlled artifact references. Dependency/constraint groups use `ItemsInheritancePolicy` to control membership, while a surviving same-identity dependency always merge-composes its `Usages` and `RequiredBuildOutputTypes`; neither property participates in dependency identity. `VariantId` remains part of the dependency identity. Version scalars support explicit `null` clearing, and the hard `Exclude` collection has its own item-inheritance policy.

## Definition-driven generated sources

Modustro Builder automatically discovers canonical definitions below `src/product/yamldefs`, `src/product/jsondefs`, and `src/product/xmldefs`. During the `source_native_processing` lifecycle boundary it derives SourceKind from the source root, the generated package/module namespace from the path below that root, and Java/Python generation targets from the artifact TechnologyKinds. The reusable Defs Codegen Java API from `pub.tool.General` materializes reproducible generated sources below the standard `.gen` source roots. Generated files are derived state and MUST NOT be edited manually.

The external-I/O model deliberately separates canonical serialized data from the effective Builder domain model:

```text
canonical yamldefs/jsondefs/xmldefs definition
    -> generated AIcgd..._N / AIng..._N source type
    -> schema-data loading
    -> inheritance/defaulting/semantic validation
    -> handwritten effective subscription/publication model
```

`InputSubscriptions` is the input-side contract. `OutputPublications` is the output-side contract. Publication execution
adds portable transport and four typed finalization adapter APIs, immutable payload/endpoint models, complete boundary
results, and execution-lineage types. Publication-level finalization is recursive; higher output/artifact/Version Scope
lists are flat. Publication action lineage retains ancestors and exactly one canonical input URI and optional output URI
per step. Higher finalizers receive complete lower execution trees. Nested configuration/metadata maps and collections
are copied into unmodifiable snapshots, and output results distinguish completed from missing planned work.

## Schema-data loading

`AIiSchemaDataLoader` is the representation-mapping boundary for YAML, JSON and XML. A loader maps a document to the requested generated or handwritten data-object class. It intentionally does not apply descriptor inheritance, effective defaults, cross-field semantic validation, or effective-model construction.

`AInSchemaDataFormat` identifies the supported serialization family. The Jackson implementation belongs to `core/impl`; the public contract remains in this interface artifact. `AIcInputSubscriptionCatalog` is the immutable effective subscription view used by input-resolution adapters after declaration resolution.

No Gradle API type is part of this artifact's public or implementation dependencies.

## Phase 6 publication contracts

Phase 6 adds portable publication contracts without introducing storage-provider APIs into Builder Core. `AInGlobalPublicationState` and `AIcGlobalPublicationDeployMetadata` represent trusted deployment state independently from author-controlled sidecars. Canonical publication user/deploy metadata definitions and the Modustro publication capability configuration definitions are now included in definition-driven Java source generation so execution adapters can consume versioned generated DTOs rather than ad-hoc maps.

## Builder descriptor schema migration

The complete set of 17 canonical Builder/repository YAML descriptor schemas formerly maintained by `pub.gov.Algites/devops/build/yamldefs` is included here under `src/product/yamldefs/eu/algites/tool/build/yamldefs/`, preserving its public `GlobalPublicationPathId` namespace and URL compatibility. The schema `$id` links point to the new source repository. These schemas and sidecars are intentionally retained in the legacy governance repository during migration; **do not publish both sources concurrently to the same definition endpoint**. Switch publication ownership to `pub.pltf.Modustro` during the Builder migration. The existing nested `eu/algites/pltf/modustro/builder/...` schemas remain untouched.

## Portable Usage contracts (new, additive SPI)

The `eu.algites.pltf.modustro.builder.usage` package defines
`AIiUsageProviderFactory`, `AIiUsageProvider` and `AIiUsageDefinition`. The Usage ID
is the CPDiscovery category. Implementations supply portable schemas and optionally
matching generated Java payload types; tool implementation and Gradle adapters are not
part of this contract. The fallback provider ID is the constant
`AIsBuilderProviderIds.ALGITES_DEFAULT` (`algites-default`).

`core/impl` contains the default provider, a versioned classpath catalog of built-in
Usage definitions, their JSON schemas and `AIcUsageResolver`. At this stage descriptor
parsing still uses legacy scalar usages; registration of contracts does not change it.
See `platform/builder/MODUSTRO-BUILDER-REFERENCE.md` §3.5.3.

## Canonical descriptor schemas: current versus planned

The 17 migrated repository and Builder descriptor YAML definitions remain in
`src/product/yamldefs/eu/algites/tool/build/yamldefs/` for compatibility with
existing published `$schema` URLs. The target for new parallel XML/YAML/JSON
representations is `src/product/{xmldefs,yamldefs,jsondefs}/eu/algites/pltf/modustro/builder/descriptor/`.
Those descriptor variants have not yet been migrated; do not change published
identity or create a second competing owner before validating all imported fragments.

The portable Usage *interface contracts* remain here in `.../usage/`; the
built-in default Usage definitions live in the `core/impl` artifact.
