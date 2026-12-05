package eu.algites.pltf.modustro.builder.architecture;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Set;
import org.testng.Assert;
import org.testng.annotations.Test;

/** A Core artifact must remain independent of native Gradle dependency handling. */
public class AItcCoreImplementationDependencyBoundaryTest {
    private static final Set<String> OBSOLETE_NATIVE_TYPES = Set.of(
            "AIcBuiltinDependencyTechnologyHandlers.java",
            "AIcDependencyTechnologyHandlerSupport.java",
            "AIcJavaDependencyTechnologyHandler.java",
            "AIcPythonDependencyTechnologyHandler.java",
            "AIcDependencyVersionTechnologyBridge.java",
            "AIcDependencyTechnologyResolutionPlan.java",
            "AIcDependencyTechnologyPlanEntry.java",
            "AIiDependencyTechnologyHandler.java");

    @Test
    public void testCoreProductBoundary() throws Exception {
        Path locProduct = Path.of(System.getProperty("user.dir"), "src", "product");
        Assert.assertTrue(Files.isDirectory(locProduct), "Run this artifact's standard test task");
        try (var locFiles = Files.walk(locProduct)) {
            for (Path locFile : locFiles.filter(Files::isRegularFile).toList()) {
                String locRoot = locProduct.relativize(locFile).getName(0).toString();
                if (locRoot.endsWith(".gen.boot")) continue;
                String locName = locFile.getFileName().toString();
                Assert.assertFalse(OBSOLETE_NATIVE_TYPES.contains(locName), locFile.toString());
                Assert.assertFalse(locName.contains("dependency-resolution-plan")
                        || locName.contains("dependency_resolution_plan"), locFile.toString());
                if (locName.endsWith(".java") || locName.endsWith(".kt")) {
                    String locSource = Files.readString(locFile);
                    Assert.assertFalse(locSource.contains("import org.gradle."), locFile.toString());
                    Assert.assertFalse(locSource.contains("public static final String NO_OP"), locFile.toString());
                }
            }
        }
    }
}
