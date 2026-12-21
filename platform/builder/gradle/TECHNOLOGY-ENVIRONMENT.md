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

## Gradle plugin development

The Modustro Bootstrap tool and the full Builder support the aggregate
`techenv:java:gradle_plugin_development` (declared alongside Kotlin above)
and the following individual capabilities:

| Capability (prefix `techenv:java:`) | Effect |
| --- | --- |
| `gradle_plugin_development` | Enable all four detailed capabilities; the bootstrap also applies the native Gradle plugin-development plugin |
| `gradle_api` | Gradle distribution API on the production compile and test classpaths |
| `gradle_testkit` | Gradle distribution TestKit on the test classpath |
| `gradle_local_groovy` | Distribution Groovy on the production compile and test classpaths |
| `gradle_plugin_test_metadata` | Generate plugin-under-test classpath metadata for tests |

The aggregate and individual forms can coexist without repeating their effects.
Repeated declarations of the same ID are invalid. No Gradle environment
dependency is converted to a Maven coordinate.

Session verification consumes the finalized published plugin JAR and its
production runtime dependency closure. It uses Gradle's metadata task to
expose that classpath to TestKit, instead of applying the plugin-development
plugin to an empty verification project. Test-only libraries are excluded from
the nested plugin classpath.

The full Builder expands the aggregate after dependency inheritance and
deduplicates capability effects. It retains the native metadata task when
`java-gradle-plugin` is applied; otherwise it registers the standard Gradle
metadata task using the main runtime classpath. Metadata is available to tests
and is not published as a product resource. Plugin IDs and implementation
classes remain artifact-specific configuration.

The independent `platform/builder/tool/bootstrap` tool supports these
capabilities; the old repository-local bootstrap scripts remain unchanged.
