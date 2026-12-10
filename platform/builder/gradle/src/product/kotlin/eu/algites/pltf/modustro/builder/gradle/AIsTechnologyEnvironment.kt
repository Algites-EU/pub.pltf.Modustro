package eu.algites.pltf.modustro.builder.gradle

import org.gradle.api.Project
import org.gradle.api.plugins.JavaPluginExtension
import org.jetbrains.kotlin.gradle.tasks.KotlinCompile
import org.gradle.api.tasks.testing.Test
import org.gradle.kotlin.dsl.*
import org.jetbrains.kotlin.gradle.dsl.KotlinJvmProjectExtension

/** Maps effective technology environment dependencies to native Gradle capabilities. */
object AIsTechnologyEnvironment {
    const val KOTLIN_COMPILATION = "techenv:java:kotlin_compilation"

    fun configure(aProject: Project, aMetadata: Map<String, Any?>) {
        val locDependencies = (aMetadata["dependencies"] as? Iterable<*> ?: emptyList<Any?>())
            .filterIsInstance<Map<*, *>>().filter { it["dependencyKind"] == "techenv" }
        if (locDependencies.isEmpty()) return
        require(locDependencies.size == 1 && locDependencies.all { it["artifactId"] == KOTLIN_COMPILATION &&
            (it["usages"] as? Iterable<*>)?.toList() == listOf(KOTLIN_COMPILATION) }) { "Unsupported technology environment dependency." }
        require("java" in (aMetadata["technologyKinds"] as? Iterable<*> ?: emptyList<Any?>())) {
            "Kotlin compilation requires Java TechnologyKind."
        }
        aProject.pluginManager.apply("java-library")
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
