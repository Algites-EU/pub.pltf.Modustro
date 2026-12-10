package eu.algites.pltf.modustro.builder.gradle.dependency;

import eu.algites.pltf.modustro.builder.model.AIxModelValidationException;
import eu.algites.pltf.modustro.builder.dependency.model.AIcDependencyIdentity;
import eu.algites.pltf.modustro.builder.dependency.model.AIcVersionRequirement;
import java.util.ArrayList;
import java.util.Set;
import org.testng.Assert;
import org.testng.annotations.Test;

/** Native version normalization is a product responsibility of Gradle integration. */
public class AItcDependencyVersionTechnologyBridgeTest {
    @Test
    public void testNativeExactVersions() {
        for (String locKind : Set.of("java", "python")) {
            var locIdentity = new AIcDependencyIdentity(locKind, null, "example", null);
            var locRequirement = new AIcVersionRequirement("2.3", null, null, null, Set.of(), null);
            var locResult = AIcDependencyVersionTechnologyBridge.normalize(
                    locIdentity, locRequirement, locKind, new ArrayList<>());
            Assert.assertEquals(locResult.exact(), "2.3");
        }
    }

    @Test
    public void testUnsupportedTechnologyFailsExplicitly() {
        var locIdentity = new AIcDependencyIdentity("example", null, "sample", null);
        var locRequirement = new AIcVersionRequirement("2.3", null, null, null, Set.of(), null);
        Assert.expectThrows(AIxModelValidationException.class, () ->
                AIcDependencyVersionTechnologyBridge.normalize(
                        locIdentity, locRequirement, "unsupported", new ArrayList<>()));
    }
}
