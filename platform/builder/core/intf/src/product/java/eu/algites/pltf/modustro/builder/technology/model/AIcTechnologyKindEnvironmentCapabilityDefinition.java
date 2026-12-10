package eu.algites.pltf.modustro.builder.technology.model;

import java.net.URI;

/** Contract for a technology-specific build environment capability. */
public record AIcTechnologyKindEnvironmentCapabilityDefinition(String id, String title, String configurationSchema) {
    public AIcTechnologyKindEnvironmentCapabilityDefinition {
        if (id == null || !id.matches("techenv:[a-z][a-z0-9_]*:[a-z][a-z0-9_]*"))
            throw new IllegalArgumentException("Invalid environment capability ID: " + id);
        if (title == null || title.isBlank()) throw new IllegalArgumentException("Missing capability title.");
        if (configurationSchema != null && !URI.create(configurationSchema).isAbsolute())
            throw new IllegalArgumentException("Configuration schema must be an absolute URI.");
    }
}
