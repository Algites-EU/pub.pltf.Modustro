package eu.algites.pltf.modustro.builder.usage;

import java.util.Objects;

/**
 * Immutable implementation of Modustro Usage metadata read from a versioned catalog.
 * @param usageId qualified Usage ID
 * @param kind portable semantic kind
 * @param payloadSchemaId canonical JSON-schema identifier
 * @param configurationSchemaId optional contract-level Configuration schema identifier
 * @param defaultPhase default execution phase, or null for a binding
 */
public record AIcdUsageDefinition(String usageId, String kind, String payloadSchemaId,
                                 String configurationSchemaId, String defaultPhase) implements AIiUsageDefinition {
    /**
     * Validates the catalog-supplied Usage metadata.
     * @param usageId qualified Usage ID
     * @param kind portable semantic kind
     * @param payloadSchemaId canonical payload schema identifier
     * @param configurationSchemaId optional configuration schema ID
     * @param defaultPhase optional default execution phase
     */
    public AIcdUsageDefinition {
        requireValue(usageId, "usageId");
        requireValue(kind, "kind");
        requireValue(payloadSchemaId, "payloadSchemaId");
        if ("execution".equals(kind) && (defaultPhase == null || defaultPhase.isBlank())) {
            throw new IllegalArgumentException("Executable Usage requires DefaultPhase: " + usageId);
        }
        if (!"execution".equals(kind) && defaultPhase != null) {
            throw new IllegalArgumentException("Non-executable Usage must not define DefaultPhase: " + usageId);
        }
    }

    private static void requireValue(String aValue, String aField) {
        if (Objects.requireNonNull(aValue, aField).isBlank()) {
            throw new IllegalArgumentException(aField + " must not be blank");
        }
    }
}
