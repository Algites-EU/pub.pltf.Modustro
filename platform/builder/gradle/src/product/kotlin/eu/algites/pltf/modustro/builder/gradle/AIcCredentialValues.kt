package eu.algites.pltf.modustro.builder.gradle

import eu.algites.tool.security.credentials.gradle.AIcGradleCredentialDocumentResolver
import java.io.File
import java.nio.file.Path
import org.gradle.api.provider.ProviderFactory
import org.gradle.kotlin.dsl.*

internal class AIcCredentialValues(private val providers: ProviderFactory) {
    val locAlgitesCredentialPreflight = System.getenv("_TMP_ALGITES_CREDENTIAL_PREFLIGHT")
        ?.equals("true", ignoreCase = true) == true
    val locAlgitesCredentialCi = System.getenv("CI")
        ?.equals("true", ignoreCase = true) == true

    fun AIcModustroFindExecutable(aExecutable: String): String? {
        val locExecutable = aExecutable.trim()
        if (locExecutable.isBlank()) return null

        val locDirectFile = File(locExecutable)
        if (locDirectFile.isAbsolute || locExecutable.contains('/') || locExecutable.contains('\\')) {
            return locDirectFile.takeIf { it.isFile }?.absolutePath
        }

        val locPath = System.getenv("PATH")?.takeIf { it.isNotBlank() } ?: return null
        val locIsWindows = System.getProperty("os.name").lowercase().contains("win")
        val locExtensions = if (locIsWindows) {
            val locPathExt = System.getenv("PATHEXT")
                ?.split(';')
                ?.map { it.trim() }
                ?.filter { it.isNotBlank() }
                .orEmpty()
            listOf("") + locPathExt
        } else {
            listOf("")
        }

        locPath.split(File.pathSeparatorChar).forEach { locDirectory ->
            if (locDirectory.isBlank()) return@forEach
            locExtensions.forEach { locExtension ->
                val locCandidate = File(locDirectory, locExecutable + locExtension)
                if (locCandidate.isFile) return locCandidate.absolutePath
            }
        }
        return null
    }

    val locAlgitesReadCredentialCliOutput = fun(aArguments: List<String>): String? {
        val locConfiguredExecutable = System.getenv("ALGITES_CREDENTIAL_CLI")
            ?.trim()
            ?.takeIf { it.isNotBlank() }
            ?: "algites-credentials"
        val locExecutable = AIcModustroFindExecutable(locConfiguredExecutable) ?: return null
        val locCommand = mutableListOf(locExecutable)
        locCommand.addAll(aArguments.toList())
        val locOutput = try {
            providers.exec {
                commandLine(locCommand)
                isIgnoreExitValue = true
            }
        } catch (_: Exception) {
            return null
        }
        val locResult = try {
            locOutput.result.get()
        } catch (_: Exception) {
            return null
        }
        if (locResult.exitValue != 0) return null
        return try {
            locOutput.standardOutput.asText.get()
        } catch (_: Exception) {
            null
        }
    }

    val locAlgitesCredentialDocumentRaw = System.getenv("ALGITES_DEVOPS_BUILD_REPOSITORY_CREDENTIALS")
        ?.takeIf { it.isNotBlank() }
        ?: if (locAlgitesCredentialPreflight || locAlgitesCredentialCi) {
            null
        } else {
            locAlgitesReadCredentialCliOutput(listOf("bootstrap-document"))
        }

    /** The Security Gradle adapter owns document parsing and all value-source semantics.
     * Keep only the bootstrap document transport and a per-base-directory resolver cache here.
     */
    private val locSecurityResolvers = java.util.concurrent.ConcurrentHashMap<Path, AIcGradleCredentialDocumentResolver>()

    private fun AIcSecurityResolver(aBaseDirectory: File): AIcGradleCredentialDocumentResolver? {
        val locDocument = locAlgitesCredentialDocumentRaw?.takeIf { it.isNotBlank() } ?: return null
        val locPath = aBaseDirectory.toPath().toAbsolutePath().normalize()
        return locSecurityResolvers.computeIfAbsent(locPath) {
            AIcGradleCredentialDocumentResolver(locDocument, System.getenv(), it, locAlgitesCredentialPreflight)
        }
    }

    val locAlgitesResolveCredentialValue = fun(
        aProfileId: String,
        aCredentialType: String,
        aField: String,
        aBaseDirectory: File
    ): String? = AIcSecurityResolver(aBaseDirectory)?.resolveValue(aProfileId, aCredentialType, aField)

    val documentAvailable: Boolean
        get() = AIcSecurityResolver(File(System.getProperty("user.dir")))?.isAvailable() == true
}
