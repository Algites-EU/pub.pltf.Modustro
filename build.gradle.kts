/* Use the local Modustro product scripts, not external governance sources. */
val locScriptDirectory = findProperty("modustro.scriptDirectory")?.toString()
    ?: System.getenv("MODUSTRO_SCRIPT_DIRECTORY")
    ?: "platform/builder/gradle/src/product/kotlin/eu/algites/pltf/modustro/builder/gradle"
val locRootBuildScript = file(locScriptDirectory).resolve("modustro-root-build.gradle.kts")
require(locRootBuildScript.isFile) { "Missing Modustro product script: ${locRootBuildScript.absolutePath}" }
apply(from = locRootBuildScript)
