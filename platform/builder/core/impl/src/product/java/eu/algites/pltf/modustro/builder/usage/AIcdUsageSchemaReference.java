package eu.algites.pltf.modustro.builder.usage;

import java.util.Objects;

/**
 * Canonical schema identity and classpath resource for one serialization format.
 * The catalog owns the immutable mapping from format to this reference.
 *
 * @param schemaId published schema identifier or XML target namespace
 * @param classpathResource schema path relative to the corresponding product definition root
 */
record AIcdUsageSchemaReference(String schemaId, String classpathResource) {
    /**
     * Validates a schema reference read from the versioned Usage catalog.
     * @param schemaId nonblank canonical schema identity
     * @param classpathResource nonblank relative resource path
     */
    AIcdUsageSchemaReference {
        if (Objects.requireNonNull(schemaId, "schemaId").isBlank()) {
            throw new IllegalArgumentException("Schema identity must not be blank");
        }
        if (Objects.requireNonNull(classpathResource, "classpathResource").isBlank()
                || classpathResource.startsWith("/")) {
            throw new IllegalArgumentException("Invalid schema classpath resource: " + classpathResource);
        }
    }
}
