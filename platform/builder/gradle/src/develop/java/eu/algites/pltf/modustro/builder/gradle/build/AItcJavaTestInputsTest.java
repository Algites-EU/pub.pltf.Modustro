package eu.algites.pltf.modustro.builder.gradle.build;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import org.gradle.api.Project;
import org.gradle.api.publish.PublishingExtension;
import org.gradle.api.publish.maven.MavenPublication;
import org.gradle.api.publish.maven.tasks.GenerateMavenPom;
import org.gradle.testfixtures.ProjectBuilder;
import org.testng.Assert;
import org.testng.annotations.Test;

/** Verifies generic test inputs without artifact-local build scripts. */
public final class AItcJavaTestInputsTest {
    @Test
    public void lateJavaPluginSuppliesRuntimeInputsWithoutAPublicationOrAnArtifactScript() throws Exception {
        Path locDirectory = Files.createTempDirectory("modustro-java-test-inputs-");
        Project locProject = ProjectBuilder.builder().withProjectDir(locDirectory.toFile()).build();
        AIsJavaTestInputs.configure(locProject);
        locProject.getPluginManager().apply("java-library");
        File locRuntimeJar = Files.createFile(locDirectory.resolve("product.jar")).toFile();
        File locTestOnlyJar = Files.createFile(locDirectory.resolve("test-only.jar")).toFile();
        locProject.getDependencies().add("runtimeOnly", locProject.files(locRuntimeJar));
        locProject.getDependencies().add("testRuntimeOnly", locProject.files(locTestOnlyJar));
        var locTest = (org.gradle.api.tasks.testing.Test) locProject.getTasks().getByName("test");
        Assert.assertTrue(locTest.getInputs().getFiles().getFiles().contains(locRuntimeJar));
        locTest.getActions().get(0).execute(locTest);
        Assert.assertEquals(locTest.getSystemProperties().get("modustro.test.runtimeArtifacts"),
                locRuntimeJar.getAbsolutePath());
        Assert.assertFalse(locProject.getPluginManager().hasPlugin("maven-publish"));
        Assert.assertFalse(Files.exists(locDirectory.resolve("build.gradle.kts")));
        Assert.assertFalse(Files.exists(locDirectory.resolve("build.gradle")));
    }

    @Test
    public void nativeScopesKeepApiRuntimeAndTestDependenciesSeparate() {
        Project locProject = ProjectBuilder.builder().build();
        Project locTarget = ProjectBuilder.builder().withName("implementation").withParent(locProject).build();
        locProject.getPluginManager().apply("java-library");
        locTarget.getPluginManager().apply("java-library");
        locTarget.getPluginManager().apply("maven-publish");
        var locPublishing = locTarget.getExtensions().getByType(PublishingExtension.class);
        locPublishing.getPublications().create("mavenJava", MavenPublication.class, aPublication -> {
            aPublication.from(locTarget.getComponents().getByName("java"));
            aPublication.setArtifactId("logical-implementation");
        });
        locProject.getDependencies().add("api", "example:public-api:1");
        locProject.getDependencies().add("implementation", locProject.project(":implementation"));
        locProject.getDependencies().add("testImplementation", "org.testng:testng:7.10.2");
        Assert.assertEquals(AIsJavaTestInputs.dependencyNames(locProject, "apiElements"), "public-api");
        Assert.assertEquals(AIsJavaTestInputs.dependencyNames(locProject, "runtimeElements"),
                "logical-implementation,public-api");
    }

    @Test
    public void javaTestsDoNotDependOnPomGenerationWhenPublishingIsAvailable() {
        Project locProject = ProjectBuilder.builder().build();
        locProject.getPluginManager().apply("java-library");
        locProject.getPluginManager().apply("maven-publish");
        locProject.getExtensions().getByType(PublishingExtension.class).getPublications()
                .create("mavenJava", MavenPublication.class,
                        aPublication -> aPublication.from(locProject.getComponents().getByName("java")));
        AIsJavaTestInputs.configure(locProject);
        var locTest = (org.gradle.api.tasks.testing.Test) locProject.getTasks().getByName("test");
        Assert.assertFalse(locTest.getTaskDependencies().getDependencies(locTest).stream()
                .anyMatch(GenerateMavenPom.class::isInstance));
        locTest.getActions().get(0).execute(locTest);
        Assert.assertEquals(locTest.getSystemProperties().get("modustro.test.apiDependencies"), "");
        Assert.assertEquals(locTest.getSystemProperties().get("modustro.test.runtimeDependencies"), "");
        Assert.assertEquals(locTest.getSystemProperties().get("modustro.test.runtimeArtifacts"), "");
    }
}
