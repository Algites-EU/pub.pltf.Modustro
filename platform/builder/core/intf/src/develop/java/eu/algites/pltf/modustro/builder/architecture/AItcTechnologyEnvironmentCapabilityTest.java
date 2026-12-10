package eu.algites.pltf.modustro.builder.architecture;

import eu.algites.pltf.modustro.builder.technology.model.AIcTechnologyKindEnvironmentCapabilityDefinition;
import eu.algites.pltf.modustro.builder.technology.model.AIcTechnologyKindDefinition;
import java.util.List;
import java.util.Set;
import org.testng.Assert;
import org.testng.annotations.Test;

public final class AItcTechnologyEnvironmentCapabilityTest {
    @Test
    public void AIcCapabilityContract() {
        var locCapability = new AIcTechnologyKindEnvironmentCapabilityDefinition(
            "techenv:java:kotlin_compilation", "Kotlin compilation", null);
        var locDefinition = new AIcTechnologyKindDefinition("java", List.of(), List.of(),
            Set.of(), Set.of(), "urn:test:java", List.of(locCapability));
        Assert.assertEquals(locDefinition.environmentCapabilityDefinitions(), List.of(locCapability));
        Assert.expectThrows(IllegalArgumentException.class, () ->
            new AIcTechnologyKindEnvironmentCapabilityDefinition("java:kotlin_compilation", "Kotlin", null));
        Assert.expectThrows(IllegalArgumentException.class, () ->
            new AIcTechnologyKindEnvironmentCapabilityDefinition(locCapability.id(), "Kotlin", "relative"));
        Assert.expectThrows(IllegalArgumentException.class, () ->
            new AIcTechnologyKindDefinition("python", List.of(), List.of(), Set.of(), Set.of(),
                "urn:test:python", List.of(locCapability)));
    }
}
