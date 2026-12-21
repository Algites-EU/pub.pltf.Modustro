package eu.algites.pltf.modustro.builder.gradle;

import java.util.Arrays;
import java.util.List;
import java.util.Map;
import org.gradle.api.Project;
import org.gradle.testfixtures.ProjectBuilder;
import org.testng.Assert;
import org.testng.annotations.Test;

public final class AItcTechnologyEnvironmentTest {
    private static Map<String, Object> metadata(String technology, String... ids) {
        return Map.of("technologyKinds", List.of(technology), "dependencies",
            Arrays.stream(ids).map(id -> Map.of("dependencyKind", "techenv",
                "artifactId", id, "usages", List.of(id))).toList());
    }

    @Test
    public void aggregateAndDetailHaveSameDependencyEffects() {
        Project aggregate = ProjectBuilder.builder().build();
        Project details = ProjectBuilder.builder().build();
        AIsTechnologyEnvironment.INSTANCE.configure(aggregate, metadata("java",
            AIsTechnologyEnvironment.GRADLE_PLUGIN_DEVELOPMENT, AIsTechnologyEnvironment.GRADLE_API));
        AIsTechnologyEnvironment.INSTANCE.configure(details, metadata("java",
            AIsTechnologyEnvironment.GRADLE_API, AIsTechnologyEnvironment.GRADLE_TESTKIT,
            AIsTechnologyEnvironment.GRADLE_LOCAL_GROOVY, AIsTechnologyEnvironment.GRADLE_PLUGIN_TEST_METADATA));
        for (Project project : List.of(aggregate, details)) {
            var task = project.getTasks().named("test", org.gradle.api.tasks.testing.Test.class).get();
            Assert.assertTrue(task.getJvmArgs().contains("--add-opens=java.base/java.lang=ALL-UNNAMED"));
        }
        for (String configuration : List.of("implementation", "testImplementation")) {
            Assert.assertEquals(aggregate.getConfigurations().getByName(configuration).getDependencies().size(),
                details.getConfigurations().getByName(configuration).getDependencies().size());
        }
        Assert.assertTrue(aggregate.getConfigurations().getByName("implementation").getDependencies()
            .contains(aggregate.getDependencies().gradleApi()));
        Assert.assertTrue(aggregate.getConfigurations().getByName("testImplementation").getDependencies()
            .contains(aggregate.getDependencies().gradleTestKit()));
        Assert.assertTrue(aggregate.getConfigurations().getByName("implementation").getDependencies()
            .contains(aggregate.getDependencies().localGroovy()));
    }

    @Test
    public void noCapabilityDoesNotApplyJavaPlugin() {
        Project project = ProjectBuilder.builder().build();
        AIsTechnologyEnvironment.INSTANCE.configure(project, metadata("java"));
        Assert.assertFalse(project.getPluginManager().hasPlugin("java-library"));
    }

    @Test(expectedExceptions = IllegalArgumentException.class)
    public void rejectsNonJavaEnvironment() {
        AIsTechnologyEnvironment.INSTANCE.configure(ProjectBuilder.builder().build(),
            metadata("python", AIsTechnologyEnvironment.GRADLE_API));
    }

    @Test(expectedExceptions = IllegalArgumentException.class)
    public void rejectsUnknownCapability() {
        AIsTechnologyEnvironment.INSTANCE.configure(ProjectBuilder.builder().build(),
            metadata("java", "techenv:java:unknown"));
    }
}
