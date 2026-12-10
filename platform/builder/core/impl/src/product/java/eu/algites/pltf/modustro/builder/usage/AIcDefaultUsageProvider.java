package eu.algites.pltf.modustro.builder.usage;

import eu.algites.pltf.modustro.builder.schema.model.AInSchemaDataFormat;
import java.io.InputStream;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;

/**
 * Immutable default provider backed by versioned XML/YAML/JSON Usage definitions.
 * Schema file lookup remains separate from CPDiscovery provider selection.
 */
public final class AIcDefaultUsageProvider implements AIiUsageProvider {
    private final AIcdUsageDefinition definition;
    private final Map<AInSchemaDataFormat, AIcdUsageSchemaReference> payloadSchemas;
    private final Map<AInSchemaDataFormat, AIcdUsageSchemaReference> configurationSchemas;

    /**
     * Creates one provider from verified canonical source references.
     *
     * @param aDefinition immutable Usage metadata (legacy schema IDs describe JSON)
     * @param aPayloadSchemas required per-format payload schema references
     * @param aConfigurationSchemas optional per-format Configuration schema references
     */
    public AIcDefaultUsageProvider(AIcdUsageDefinition aDefinition,
            Map<AInSchemaDataFormat, AIcdUsageSchemaReference> aPayloadSchemas,
            Map<AInSchemaDataFormat, AIcdUsageSchemaReference> aConfigurationSchemas) {
        definition = Objects.requireNonNull(aDefinition, "definition");
        payloadSchemas = Map.copyOf(Objects.requireNonNull(aPayloadSchemas, "payloadSchemas"));
        configurationSchemas = Map.copyOf(Objects.requireNonNull(aConfigurationSchemas, "configurationSchemas"));
        if (!payloadSchemas.containsKey(AInSchemaDataFormat.JSON)) {
            throw new IllegalArgumentException("JSON payload schema required: " + definition.usageId());
        }
    }

    /** {@inheritDoc} */
    @Override public AIiUsageDefinition getDefinition() { return definition; }

    /** {@inheritDoc} */
    @Override public InputStream openPayloadSchema() {
        return openPayloadSchema(AInSchemaDataFormat.JSON);
    }

    /** {@inheritDoc} */
    @Override public InputStream openPayloadSchema(AInSchemaDataFormat aFormat) {
        AIcdUsageSchemaReference locReference = payloadSchemas.get(Objects.requireNonNull(aFormat, "format"));
        if (locReference == null) throw new IllegalArgumentException("Unknown payload schema format: " + aFormat);
        return openRequiredResource(locReference.classpathResource());
    }

    /** {@inheritDoc} */
    @Override public String getPayloadSchemaId(AInSchemaDataFormat aFormat) {
        AIcdUsageSchemaReference locReference = payloadSchemas.get(Objects.requireNonNull(aFormat, "format"));
        return locReference == null ? null : locReference.schemaId();
    }

    /** {@inheritDoc} */
    @Override public Optional<InputStream> openConfigurationSchema() {
        return openConfigurationSchema(AInSchemaDataFormat.JSON);
    }

    /** {@inheritDoc} */
    @Override public Optional<InputStream> openConfigurationSchema(AInSchemaDataFormat aFormat) {
        AIcdUsageSchemaReference locReference = configurationSchemas.get(Objects.requireNonNull(aFormat, "format"));
        return locReference == null ? Optional.empty() : Optional.of(openRequiredResource(locReference.classpathResource()));
    }

    /** {@inheritDoc} */
    @Override public String getConfigurationSchemaId(AInSchemaDataFormat aFormat) {
        AIcdUsageSchemaReference locReference = configurationSchemas.get(Objects.requireNonNull(aFormat, "format"));
        return locReference == null ? null : locReference.schemaId();
    }

    private InputStream openRequiredResource(String aResource) {
        InputStream locStream = AIcDefaultUsageProvider.class.getClassLoader().getResourceAsStream(aResource);
        if (locStream == null) {
            throw new IllegalStateException("Missing Usage schema resource '" + aResource
                    + "' for " + definition.usageId());
        }
        return locStream;
    }
}
