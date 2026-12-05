package eu.algites.pltf.modustro.builder.gradle.build;

import java.io.File;
import java.util.stream.Collectors;
import org.gradle.api.Project;
import org.gradle.api.artifacts.ModuleDependency;
import org.gradle.api.artifacts.ProjectDependency;
import org.gradle.api.publish.PublishingExtension;
import org.gradle.api.publish.maven.MavenPublication;
import org.gradle.api.tasks.testing.Test;

/** Supplies native dependency scopes and packaged product dependencies to Java tests. */
public final class AIsJavaTestInputs {
    private AIsJavaTestInputs() { }

    /** Installs the convention without requiring a build script in an artifact. */
    public static void configure(Project aProject) {
        aProject.getPluginManager().withPlugin("java", aPlugin -> {
            var locRuntime = aProject.getConfigurations().getByName("runtimeClasspath");
            aProject.getTasks().withType(Test.class).configureEach(aTest -> {
                aTest.getInputs().property("modustroApiDependencies",
                        (java.util.concurrent.Callable<String>) () -> dependencyNames(aProject, "apiElements"));
                aTest.getInputs().property("modustroRuntimeDependencies",
                        (java.util.concurrent.Callable<String>) () -> dependencyNames(aProject, "runtimeElements"));
                aTest.getInputs().files(locRuntime).withPropertyName("modustroRuntimeArtifacts");
                aTest.doFirst(aTask -> {
                    aTest.systemProperty("modustro.test.apiDependencies", dependencyNames(aProject, "apiElements"));
                    aTest.systemProperty("modustro.test.runtimeDependencies", dependencyNames(aProject, "runtimeElements"));
                    aTest.systemProperty("modustro.test.runtimeArtifacts", locRuntime.getFiles().stream()
                            .map(File::getAbsolutePath).sorted().collect(Collectors.joining(File.pathSeparator)));
                });
            });
        });
    }

    static String dependencyNames(Project aProject, String aConfiguration) {
        return aProject.getConfigurations().getByName(aConfiguration).getAllDependencies().stream()
                .filter(ModuleDependency.class::isInstance)
                .map(aDependency -> {
                    if (aDependency instanceof ProjectDependency locDependency) {
                        var locTarget = aProject.getRootProject().project(locDependency.getPath());
                        var locPublishing = locTarget.getExtensions().findByType(PublishingExtension.class);
                        if (locPublishing != null) {
                            var locPublications = locPublishing.getPublications().withType(MavenPublication.class);
                            if (!locPublications.isEmpty()) return locPublications.iterator().next().getArtifactId();
                        }
                    }
                    return aDependency.getName();
                }).distinct().sorted().collect(Collectors.joining(","));
    }
}
