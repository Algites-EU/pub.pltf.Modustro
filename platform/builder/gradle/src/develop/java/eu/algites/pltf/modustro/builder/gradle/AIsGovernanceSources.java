package eu.algites.pltf.modustro.builder.gradle;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

/** Locate the governance checkout independently of the plugin under test. */
final class AIsGovernanceSources {
    private AIsGovernanceSources() {}

    static Path root() throws IOException {
        String configured = System.getenv("MODUSTRO_TEST_GOVERNANCE_ROOT");
        if (configured != null && !configured.isBlank()) {
            Path root = Path.of(configured).toAbsolutePath().normalize();
            if (hasScripts(root)) return root;
            throw new IOException("Missing governance scripts in MODUSTRO_TEST_GOVERNANCE_ROOT=" + root);
        }
        Path start = Path.of(System.getProperty("user.dir")).toAbsolutePath();
        for (Path dir = start; dir != null; dir = dir.getParent()) {
            Path sibling = dir.resolve("pub.gov.Algites");
            if (hasScripts(sibling)) return sibling;
        }
        throw new IOException("Cannot locate pub.gov.Algites from " + start
                + ". Set MODUSTRO_TEST_GOVERNANCE_ROOT to its checkout directory.");
    }

    private static boolean hasScripts(Path root) {
        return Files.isRegularFile(root.resolve("gradle/tool/repository/modustro-root-build.gradle.kts"));
    }
}
