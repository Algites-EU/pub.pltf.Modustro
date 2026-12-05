package eu.algites.pltf.modustro.builder.usage;

/**
 * Immutable portable contract metadata for one Modustro Usage ID.
 * A contract is defined by Modustro, not by Gradle or an individual tool artifact.
 * A tool may declare support for the contract and add its own configuration constraints.
 */
public interface AIiUsageDefinition {
    /** @return stable category/Usage ID such as {@code execute:source_generation} */
    String usageId();

    /**
     * Returns the broad portable semantics of this usage, e.g. {@code binding} or
     * {@code execution}. This is intentionally an extensible string, not a closed enum.
     * @return nonblank kind identifier
     */
    String kind();

    /**
     * Returns the canonical JSON-schema identifier for the complete Usage payload.
     * @return nonblank schema ID (typically the schema's {@code $id})
     */
    String payloadSchemaId();

    /**
     * Optionally identifies a contract-level schema for the Configuration object, separate
     * from the entire Usage payload. The tool selected for an execution may apply a more
     * specific additional schema without redefining the portable Usage.
     * @return configuration schema identifier, or null if not separately defined
     */
    String configurationSchemaId();

    /**
     * Returns the default logical Modustro execution phase if applicable.
     * Binding usages do not have a phase. This does not restrict permitted overrides.
     * @return default phase name, or null for nonexecuting usages
     */
    String defaultPhase();
}
