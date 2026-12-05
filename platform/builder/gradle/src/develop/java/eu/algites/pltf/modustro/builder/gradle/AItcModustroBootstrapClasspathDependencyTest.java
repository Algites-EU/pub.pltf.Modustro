package eu.algites.pltf.modustro.builder.gradle;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.regex.Pattern;
import org.testng.Assert;
import org.testng.annotations.Test;

/** Guards the direct runtime dependency of the Settings plugin against omissions in either build mode. */
public final class AItcModustroBootstrapClasspathDependencyTest {
    private static Path AIcRepository() throws IOException {
        Path locRepository = Path.of(System.getProperty("user.dir")).toAbsolutePath();
        while (locRepository != null && !Files.isRegularFile(locRepository.resolve("modustro-source-repository.yml"))) {
            locRepository = locRepository.getParent();
        }
        if (locRepository == null) throw new IOException("Cannot locate Modustro source repository.");
        return locRepository;
    }

    /** Both the Modustro descriptor and the standalone bootstrap must export the referenced API type. */
    @Test
    public void AIcDeclaresDirectCoreInterfacesDependency() throws IOException {
        Path locRepository = AIcRepository();
        Path locGradleIntegration = locRepository.resolve("platform/builder/gradle");
        String locDescriptor = Files.readString(locGradleIntegration.resolve("modustro-artifact.yml"));
        String locStandalone = Files.readString(locGradleIntegration.resolve("build.gradle.kts"));
        String locRuntime = Files.readString(locGradleIntegration.resolve(
                "src/product/kotlin/eu/algites/pltf/modustro/builder/gradle/AIcModustroGradleRuntime.kt"));
        String locGroup = "eu.algites.pltf.modustro.builder";
        String locArtifact = "pub.pltf.Modustro_platform.builder.core.intf";
        Assert.assertTrue(locRuntime.contains("model.subscription.AIcInputSubscription::class.java"),
                "The Settings runtime references the core interface directly.");
        for (String locDependency : java.util.List.of(locArtifact, "pub.pltf.Modustro_platform.builder.runtime")) {
            Pattern locCanonicalDependency = Pattern.compile(
                    "(?m)^\\s*- GroupId: " + Pattern.quote(locGroup) +
                    "\\s*\\R\\s*ArtifactId: " + Pattern.quote(locDependency) +
                    "\\s*\\R\\s*Usages: \\[product_api\\]");
            Assert.assertTrue(locCanonicalDependency.matcher(locDescriptor).find(),
                    "Expected product_api dependency: " + locDependency);
            String locProjectPath = locDependency.equals(locArtifact)
                    ? ":platform:builder:core:intf" : ":platform:builder:runtime";
            Assert.assertTrue(locStandalone.contains("api(project(\"" + locProjectPath + "\"))")
                    && locStandalone.contains("api(\"" + locGroup + ":" + locDependency + ":"),
                    "The standalone build must expose the same API dependency.");
        }
        Assert.assertTrue(locStandalone.contains("from(components[\"java\"])"),
                "The standalone Maven publication must expose the Java component dependency metadata.");
    }
}
