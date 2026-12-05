package eu.algites.pltf.modustro.builder.usage;

import eu.algites.pltf.modustro.builder.model.schema.AInSchemaDataFormat;
import java.io.InputStream;
import java.util.Optional;

/**
 * Provider of a portable Modustro Usage contract and its schema resource.
 * Implementations must not invoke build tools or Gradle operations. The payload schema
 * covers the Modustro-level declaration; additional tool-specific Configuration schemas
 * are resolved separately from the selected tool implementation.
 */
public interface AIiUsageProvider {
    /**
     * Returns the immutable registered contract definition.
     * @return Usage definition, never null
     */
    AIiUsageDefinition getDefinition();

    /**
     * Opens a new independent stream containing the Usage payload JSON schema.
     * The caller is responsible for closing the stream. This method is suitable for
     * validation and editor/schema tooling and does not perform validation itself.
     * @return readable schema stream, never null
     * @throws IllegalStateException if a registered schema is missing or unreadable
     */
    InputStream openPayloadSchema();

    /**
     * Opens a schema for the requested serialization family, keeping its own
     * canonical format-specific schema identity and representation.
     *
     * @param aFormat YAML, JSON or XML definition family
     * @return independent readable schema stream (caller must close it)
     * @throws IllegalArgumentException if the format is not supported
     * @throws IllegalStateException if a registered resource is missing
     */
    default InputStream openPayloadSchema(AInSchemaDataFormat aFormat) {
        if (aFormat == AInSchemaDataFormat.JSON) return openPayloadSchema();
        throw new IllegalArgumentException("Unsupported Usage schema format: " + aFormat);
    }

    /**
     * Finds the canonical identifier for the requested payload schema family.
     * The legacy no-argument definition accessor continues to denote JSON.
     *
     * @param aFormat requested serialization family
     * @return schema ID or null when the format is not provided
     */
    default String getPayloadSchemaId(AInSchemaDataFormat aFormat) {
        return aFormat == AInSchemaDataFormat.JSON ? getDefinition().payloadSchemaId() : null;
    }

    /**
     * Opens a separate contract-level Configuration schema if one is registered.
     * The caller must close the returned stream. A tool may further refine this schema
     * with its own configuration-specific constraints.
     * @return open schema stream if declared; otherwise empty
     * @throws IllegalStateException if a declared schema resource cannot be opened
     */
    default Optional<InputStream> openConfigurationSchema() {
        return Optional.empty();
    }

    /**
     * Opens the contract-level Configuration schema for the requested format.
     * Tool-specific Configuration validation remains a separate responsibility.
     *
     * @param aFormat requested serialization family
     * @return independent stream, or empty if no schema exists for this family
     */
    default Optional<InputStream> openConfigurationSchema(AInSchemaDataFormat aFormat) {
        return aFormat == AInSchemaDataFormat.JSON ? openConfigurationSchema() : Optional.empty();
    }

    /**
     * Finds the configuration-schema identifier for a requested format.
     *
     * @param aFormat requested serialization family
     * @return schema ID or null if unavailable
     */
    default String getConfigurationSchemaId(AInSchemaDataFormat aFormat) {
        return aFormat == AInSchemaDataFormat.JSON ? getDefinition().configurationSchemaId() : null;
    }

    /**
     * Optionally exposes an available generated Java data type for the Usage payload.
     * Absence does not invalidate the schema or prevent schema-based processing.
     * The type, when supplied, must represent the declared payload schema revision.
     * @return generated Java model type, if bundled and compatible
     */
    default Optional<Class<?>> getGeneratedPayloadType() {
        return Optional.empty();
    }

    /**
     * Optionally exposes a generated Java type representing the portable Configuration
     * contract. A tool-specific DTO is outside this provider's responsibilities.
     * @return compatible generated configuration type if bundled
     */
    default Optional<Class<?>> getGeneratedConfigurationType() {
        return Optional.empty();
    }
}
