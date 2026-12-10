package eu.algites.pltf.modustro.builder.technology.model;

import eu.algites.pltf.modustro.builder.capability.model.AIcCapabilityDefinition;
import eu.algites.pltf.modustro.builder.output.model.AIcBuildOutputTypeDefinition;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;

/**
 * Gradle-independent definition of one Modustro Builder TechnologyKind.
 */
public final class AIcTechnologyKindDefinition {

    private final String technologyKind;
    private final String environmentCapabilityIdSchema;
    private final List<AIcTechnologyKindEnvironmentCapabilityDefinition> environmentCapabilityDefinitions;
    private final List<AIcCapabilityDefinition> capabilities;
    private final List<AIcBuildOutputTypeDefinition> buildOutputTypes;
    private final Set<String> defaultBuildOutputTypes;
    private final Set<String> defaultDependencyOutputTypes;

    /**
     * Creates an {@code AIcTechnologyKindDefinition} instance.
     *
     * @param aTechnologyKind TechnologyKind identifier
     * @param aCapabilities capability definitions
     * @param aBuildOutputTypes build-output type definitions
     * @param aDefaultBuildOutputTypes default artifact build-output types
     * @param aDefaultDependencyOutputTypes default dependency output types
     */
    public AIcTechnologyKindDefinition(
        String aTechnologyKind,
        List<AIcCapabilityDefinition> aCapabilities,
        List<AIcBuildOutputTypeDefinition> aBuildOutputTypes,
        Set<String> aDefaultBuildOutputTypes,
        Set<String> aDefaultDependencyOutputTypes
    ) {
        this(aTechnologyKind, aCapabilities, aBuildOutputTypes, aDefaultBuildOutputTypes, aDefaultDependencyOutputTypes, null);
    }

    /** Creates a technology definition with an optional environment capability ID schema URI. */
    public AIcTechnologyKindDefinition(
        String aTechnologyKind,
        List<AIcCapabilityDefinition> aCapabilities,
        List<AIcBuildOutputTypeDefinition> aBuildOutputTypes,
        Set<String> aDefaultBuildOutputTypes,
        Set<String> aDefaultDependencyOutputTypes,
        String aEnvironmentCapabilityIdSchema
    ) {
        this(aTechnologyKind, aCapabilities, aBuildOutputTypes, aDefaultBuildOutputTypes, aDefaultDependencyOutputTypes, aEnvironmentCapabilityIdSchema, List.of());
    }

    public AIcTechnologyKindDefinition(String aTechnologyKind, List<AIcCapabilityDefinition> aCapabilities,
        List<AIcBuildOutputTypeDefinition> aBuildOutputTypes, Set<String> aDefaultBuildOutputTypes,
        Set<String> aDefaultDependencyOutputTypes, String aEnvironmentCapabilityIdSchema,
        List<AIcTechnologyKindEnvironmentCapabilityDefinition> aEnvironmentCapabilityDefinitions) {
        environmentCapabilityDefinitions = List.copyOf(aEnvironmentCapabilityDefinitions);
        var locIds = new LinkedHashSet<String>();
        for (var locDefinition : environmentCapabilityDefinitions) {
            if (!locDefinition.id().startsWith("techenv:" + aTechnologyKind + ":") ||
                !locIds.add(locDefinition.id()) || aEnvironmentCapabilityIdSchema == null) {
                throw new IllegalArgumentException("Invalid environment capability: " + locDefinition.id());
            }
        }
        if (aEnvironmentCapabilityIdSchema != null && !java.net.URI.create(aEnvironmentCapabilityIdSchema).isAbsolute()) {
            throw new IllegalArgumentException("Environment capability ID schema URI must be absolute.");
        }
        environmentCapabilityIdSchema = aEnvironmentCapabilityIdSchema;
        technologyKind = Objects.requireNonNull(aTechnologyKind, "technologyKind").trim();
        if (technologyKind.isEmpty()) {
            throw new IllegalArgumentException("technologyKind must not be blank.");
        }
        capabilities = List.copyOf(Objects.requireNonNull(aCapabilities, "capabilities"));
        buildOutputTypes = List.copyOf(Objects.requireNonNull(aBuildOutputTypes, "buildOutputTypes"));
        defaultBuildOutputTypes = Set.copyOf(new LinkedHashSet<>(Objects.requireNonNull(aDefaultBuildOutputTypes, "defaultBuildOutputTypes")));
        defaultDependencyOutputTypes = Set.copyOf(new LinkedHashSet<>(Objects.requireNonNull(aDefaultDependencyOutputTypes, "defaultDependencyOutputTypes")));
    }

    /**
     * Returns the TechnologyKind identifier.
     * @return TechnologyKind identifier
     */
    public String technologyKind() {
        return technologyKind;
    }

    public List<AIcTechnologyKindEnvironmentCapabilityDefinition> environmentCapabilityDefinitions() {
        return environmentCapabilityDefinitions;
    }

    /** @return optional environment capability ID schema URI, or null */
    public String environmentCapabilityIdSchema() {
        return environmentCapabilityIdSchema;
    }

    /**
     * Returns capabilities defined for this TechnologyKind.
     * @return immutable capability-definition list
     */
    public List<AIcCapabilityDefinition> capabilities() {
        return capabilities;
    }

    /**
     * Returns BuildOutputTypes defined for this TechnologyKind.
     * @return immutable build-output definition list
     */
    public List<AIcBuildOutputTypeDefinition> buildOutputTypes() {
        return buildOutputTypes;
    }

    /**
     * Returns the default BuildOutputTypes for a TechnologyKind.
     * @return immutable default BuildOutputType set
     */
    public Set<String> defaultBuildOutputTypes() {
        return defaultBuildOutputTypes;
    }

    /**
     * Returns BuildOutputTypes required by default when depending on this TechnologyKind.
     * @return immutable default dependency-output set
     */
    public Set<String> defaultDependencyOutputTypes() {
        return defaultDependencyOutputTypes;
    }
}
