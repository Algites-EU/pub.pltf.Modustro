# Java technology environment capabilities

Kotlin JVM compilation is part of the Java TechnologyKind, not a separate
artifact technology. Declare the capability in the artifact descriptor:

```yaml
Dependencies:
  - DependencyKind: techenv
    Items:
      - ArtifactId: techenv:java:kotlin_compilation
        Usages:
          - TechnologyEnvironmentUsage: techenv:java:kotlin_compilation
```

The dependency identity slot (`ArtifactId`) carries the capability identifier
for inheritance and deduplication; it is not a Maven artifact coordinate.
The legacy scalar usage notation is also accepted by the bootstrap bridge.
No GroupId, version constraint, variant, or required build output is allowed.
The Java TechnologyKind must be present.

The bootstrap loads the Kotlin JVM plugin only when a selected artifact
requests it. The compiled Modustro repository adapter uses the same capability
from effective metadata. The Kotlin compiler/plugin version follows the Gradle
distribution's embedded Kotlin version, rather than individual artifact pins.
Kotlin product sources are under `src/product/kotlin` and
`src/product/kotlin.gen`; the bootstrap seed phase can select
`src/product/kotlin.gen.boot` instead of the completed generated tree.
Development sources are under `src/develop/kotlin` and
`src/develop/kotlin.gen`. Kotlin and Java share the Java toolchain and JVM
output, the Java JAR publication and TestNG test lifecycle.

The TechnologyKind definition exposes an optional capability ID schema URI
and capability definitions with ID, title and optional configuration schema
URI. The Kotlin compilation capability currently has no configuration payload.
