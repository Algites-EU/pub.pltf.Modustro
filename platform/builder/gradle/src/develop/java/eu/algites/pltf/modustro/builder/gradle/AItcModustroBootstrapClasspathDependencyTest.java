package eu.algites.pltf.modustro.builder.gradle;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.regex.Pattern;
import org.testng.Assert;
import org.testng.annotations.Test;

/** Guards the direct runtime dependency of the Settings plugin against omissions. */
public final class AItcModustroBootstrapClasspathDependencyTest {
    private static Path AIcRepository() throws IOException {
        Path locRepository = Path.of(System.getProperty("user.dir")).toAbsolutePath();
        while (locRepository != null && !Files.isRegularFile(locRepository.resolve("modustro-source-repository.yml"))) {
            locRepository = locRepository.getParent();
        }
        if (locRepository == null) throw new IOException("Cannot locate Modustro source repository.");
        return locRepository;
    }

    /** Check the descriptor and the API visible to the plugin class loader. */
    @Test
    public void AIcDeclaresDirectCoreInterfacesDependency() throws IOException, ClassNotFoundException {
        Path locRepository = AIcRepository();
        Path locGradleIntegration = locRepository.resolve("platform/builder/gradle");
        String locDescriptor = Files.readString(locGradleIntegration.resolve("modustro-artifact.yml"));
        String locGroup = "eu.algites.pltf.modustro.builder";
        String locArtifact = "pub.pltf.Modustro_platform.builder.core.intf";
        Class<?> locApi = eu.algites.pltf.modustro.builder.subscription.model.AIcInputSubscription.class;
        Assert.assertSame(Class.forName(locApi.getName(), false, AIcModustroGradleRuntime.class.getClassLoader()), locApi);
        String locPublishedApi = System.getProperty("modustro.test.apiDependencies");
        for (String locDependency : java.util.List.of(locArtifact, "pub.pltf.Modustro_platform.builder.runtime")) {
            Pattern locCanonicalDependency = Pattern.compile(
                    "(?m)^\\s*- GroupId: " + Pattern.quote(locGroup) +
                    "\\s*\\R\\s*ArtifactId: " + Pattern.quote(locDependency) +
                    "\\s*\\R\\s*Usages: \\[product_api\\]");
            Assert.assertTrue(locCanonicalDependency.matcher(locDescriptor).find(),
                    "Expected product_api dependency: " + locDependency);
            if (locPublishedApi != null) {
                Assert.assertTrue(java.util.Arrays.asList(locPublishedApi.split(",")).contains(locDependency),
                        "Missing API dependency in verification plan: " + locDependency);
            }
        }
    }
}
