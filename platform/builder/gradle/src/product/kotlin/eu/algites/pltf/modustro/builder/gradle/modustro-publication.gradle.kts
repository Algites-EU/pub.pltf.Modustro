/*
 * Modustro Builder shared publication-plan bridge.
 *
 * Publication targets come exclusively from the effective OutputPublications model.
 * InputSubscriptions are an independent input-resolution concern.
 */
/** Resolve a bundled Modustro script from the explicitly selected local script directory. */
fun modustroProductScript(aName: String): java.io.File {
    val locDirectory = rootProject.findProperty("modustro.scriptDirectory")?.toString()
        ?: System.getenv("MODUSTRO_SCRIPT_DIRECTORY")
        ?: "platform/builder/gradle/src/product/kotlin/eu/algites/pltf/modustro/builder/gradle"
    val locScript = rootProject.file(locDirectory).resolve(aName)
    require(locScript.isFile) { "Missing Modustro product script: ${locScript.absolutePath}. Set modustro.scriptDirectory to the local Modustro script directory." }
    return locScript
}



if (!rootProject.extra.has("modustroResolvedArtifactDirectoryMetadata")) {
    rootProject.pluginManager.apply("eu.algites.pltf.modustro.builder.repository")
}

if (!rootProject.extra.has("modustroEffectivePublicationPlan")) {
    apply(from = modustroProductScript("modustro-publication-overrides.gradle.kts"))
}

/* Applied scripts may be included through multiple output publication entry points. */
if (!rootProject.extra.has("modustroResolvePublicationPlan")) {
fun AIcPublicationDestinationIds(aValue: String?): List<String> = aValue
    ?.split(',')
    ?.map(String::trim)
    ?.filter(String::isNotBlank)
    ?: emptyList()

@Suppress("UNCHECKED_CAST")
val locEffectivePublicationPlanResolver = rootProject.extra["modustroEffectivePublicationPlan"] as (
    Map<String, Any?>,
    String,
    String
) -> Map<String, Any?>

val locResolvePublicationPlan = fun(
    aMetadata: Map<String, Any?>,
    aOutputKind: String,
    aStability: String,
    aPublicationDestinationIds: List<String>
): Map<String, Any?> {
    val locTypedMetadata = if (aOutputKind in setOf("modustro_docs_site", "schema_site")) {
        aMetadata + ("publicationTechnologyKind" to "modustro")
    } else aMetadata
    val locPlan = locEffectivePublicationPlanResolver(locTypedMetadata, aOutputKind, aStability)
    val locEnabled = locPlan["publicationEnabled"] as? Boolean ?: false
    val locAllEndpoints = (locPlan["publicationEndpoints"] as? List<Map<String, Any?>>).orEmpty()
    val locEnabledEndpoints = if (locEnabled) {
        locAllEndpoints.filter { locEndpoint -> locEndpoint["executionEnabled"] as? Boolean ?: true }
    } else {
        emptyList()
    }
    val locSelectedEndpoints = if (aPublicationDestinationIds.isEmpty()) {
        locEnabledEndpoints
    } else {
        val locById = locEnabledEndpoints.associateBy { locEndpoint -> locEndpoint["id"]?.toString().orEmpty() }
        val locUnknown = aPublicationDestinationIds.filter { locId -> locId !in locById }
        if (locUnknown.isNotEmpty()) {
            throw GradleException(
                "Publication destination id(s) ${locUnknown.joinToString(", ")} do not identify enabled " +
                    "$aOutputKind/$aStability PublicationEndpoints."
            )
        }
        aPublicationDestinationIds.map { locId -> locById.getValue(locId) }
    }
    return locPlan + linkedMapOf(
        "publicationEnabled" to locEnabled,
        "publicationEndpoints" to locSelectedEndpoints,
        "publicationEndpointRegistry" to (locPlan["publicationEndpointRegistry"] ?: emptyList<Map<String, Any?>>())
    )
}

rootProject.extra["modustroResolvePublicationPlan"] = locResolvePublicationPlan
rootProject.extra["modustroPublicationDestinationIds"] = { aValue: String? -> AIcPublicationDestinationIds(aValue) }
}
