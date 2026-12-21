package eu.algites.pltf.modustro.builder.gradle

import org.gradle.api.Project
import org.gradle.api.plugins.JavaPluginExtension
import org.jetbrains.kotlin.gradle.tasks.KotlinCompile
import org.gradle.api.tasks.testing.Test
import org.gradle.plugin.devel.tasks.PluginUnderTestMetadata
import org.gradle.kotlin.dsl.*
import org.jetbrains.kotlin.gradle.dsl.KotlinJvmProjectExtension

/** Maps effective technology environment dependencies to native Gradle capabilities. */
object AIsTechnologyEnvironment {
    const val KOTLIN_COMPILATION = "techenv:java:kotlin_compilation"

    const val GRADLE_PLUGIN_DEVELOPMENT = "techenv:java:gradle_plugin_development"
    const val GRADLE_API = "techenv:java:gradle_api"
    const val GRADLE_TESTKIT = "techenv:java:gradle_testkit"
    const val GRADLE_LOCAL_GROOVY = "techenv:java:gradle_local_groovy"
    const val GRADLE_PLUGIN_TEST_METADATA = "techenv:java:gradle_plugin_test_metadata"
    private val GRADLE_CAPABILITIES = setOf(GRADLE_API, GRADLE_TESTKIT,
        GRADLE_LOCAL_GROOVY, GRADLE_PLUGIN_TEST_METADATA)
    val SUPPORTED_CAPABILITIES = GRADLE_CAPABILITIES + GRADLE_PLUGIN_DEVELOPMENT + KOTLIN_COMPILATION

    fun configure(aProject: Project, aMetadata: Map<String, Any?>) {
        val locDependencies = (aMetadata["dependencies"] as? Iterable<*> ?: emptyList<Any?>())
            .filterIsInstance<Map<*, *>>().filter { it["dependencyKind"] == "techenv" }
        if (locDependencies.isEmpty()) return
        require(locDependencies.all { (it["artifactId"] as? String) in SUPPORTED_CAPABILITIES &&
            (it["usages"] as? Iterable<*>)?.toSet() == setOf(it["artifactId"]) }) { "Unsupported technology environment dependency." }
        require("java" in (aMetadata["technologyKinds"] as? Iterable<*> ?: emptyList<Any?>())) {
            "Java environment capabilities require Java TechnologyKind."
        }
        aProject.pluginManager.apply("java-library")
        val locCapabilities = locDependencies.map { it["artifactId"].toString() }.toMutableSet()
        if (GRADLE_PLUGIN_DEVELOPMENT in locCapabilities) locCapabilities.addAll(GRADLE_CAPABILITIES)
        val locDependenciesHandler = aProject.dependencies
        if (GRADLE_API in locCapabilities) {
            locDependenciesHandler.add("implementation", locDependenciesHandler.gradleApi())
            // ProjectBuilder uses private lookup in the forked test JVM.
            aProject.tasks.withType<Test>().configureEach {
                jvmArgs("--add-opens=java.base/java.lang=ALL-UNNAMED")
            }
        }
        if (GRADLE_TESTKIT in locCapabilities) locDependenciesHandler.add("testImplementation", locDependenciesHandler.gradleTestKit())
        if (GRADLE_LOCAL_GROOVY in locCapabilities) locDependenciesHandler.add("implementation", locDependenciesHandler.localGroovy())
        if (GRADLE_PLUGIN_TEST_METADATA in locCapabilities) {
            // Reuse the native task when the artifact applies java-gradle-plugin itself.
            aProject.afterEvaluate {
                if (!pluginManager.hasPlugin("java-gradle-plugin")) {
                    val locMain = extensions.getByType<JavaPluginExtension>().sourceSets.getByName("main")
                    val locMetadata = tasks.register<PluginUnderTestMetadata>("pluginUnderTestMetadata") {
                        pluginClasspath.from(locMain.runtimeClasspath)
                        outputDirectory.set(layout.buildDirectory.dir("pluginUnderTestMetadata"))
                    }
                    dependencies.add("testRuntimeOnly", files(locMetadata))
                }
            }
        }
        if (KOTLIN_COMPILATION !in locCapabilities) return
        aProject.pluginManager.apply("org.jetbrains.kotlin.jvm")
        val locKotlin = aProject.extensions.getByType<KotlinJvmProjectExtension>()
        locKotlin.sourceSets.getByName("main").kotlin.setSrcDirs(listOf("src/product/kotlin", "src/product/kotlin.gen"))
        locKotlin.sourceSets.getByName("test").kotlin.setSrcDirs(listOf("src/develop/kotlin", "src/develop/kotlin.gen"))
        // Keep the live Java source sets, including generated roots configured later
        // by the repository build adapter, visible to Kotlin's mixed compilation.
        val locJava = aProject.extensions.getByType<JavaPluginExtension>()
        aProject.tasks.named<KotlinCompile>("compileKotlin").configure {
            source(locJava.sourceSets.getByName("main").java)
        }
        aProject.tasks.named<KotlinCompile>("compileTestKotlin").configure {
            source(locJava.sourceSets.getByName("test").java)
        }
        // Kotlin JVM consumes the Java toolchain configured by the Java adapter.
        aProject.tasks.withType<Test>().configureEach { useTestNG() }
    }
}
