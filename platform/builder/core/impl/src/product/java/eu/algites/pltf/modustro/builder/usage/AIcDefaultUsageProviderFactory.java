package eu.algites.pltf.modustro.builder.usage;

import eu.algites.lib.factory.cpdiscovery.AIaCategoryProviderFactory;
import eu.algites.lib.factory.cpdiscovery.AIcCachingCategoryProviderFactory;
import eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderResolutionContext;
import eu.algites.pltf.modustro.builder.AIsBuilderProviderIds;

/**
 * CPDiscovery factory serving Modustro built-in portable Usage contracts from a versioned config catalog and parallel XML/YAML/JSON definitions.
 * Its category annotation is intentionally explicit for the ServiceLoader registry; a test
 * verifies that it remains identical to the independently versioned bundled catalog.
 * Tool-specific configuration and backend mapping are deliberately outside this factory.
 */
@AIaCategoryProviderFactory(providerId = AIsBuilderProviderIds.ALGITES_DEFAULT,
    categories = {"bind:product_api",
        "bind:product_implementation",
        "bind:product_compile_only",
        "bind:product_compile_only_api",
        "bind:product_runtime_only",
        "bind:product_annotation_processor",
        "bind:develop_implementation",
        "bind:develop_compile_only",
        "bind:develop_runtime_only",
        "bind:develop_annotation_processor",
        "execute:source_generation",
        "execute:unit_test",
        "execute:integration_test",
        "techenv:java:kotlin_compilation",
        "techenv:java:gradle_plugin_development",
        "techenv:java:gradle_api",
        "techenv:java:gradle_testkit",
        "techenv:java:gradle_local_groovy",
        "techenv:java:gradle_plugin_test_metadata"})
public final class AIcDefaultUsageProviderFactory
        extends AIcCachingCategoryProviderFactory<AIiUsageProvider, AIiCategoryProviderResolutionContext>
        implements AIiUsageProviderFactory {
    /** Public zero-argument constructor required by Java ServiceLoader. */
    public AIcDefaultUsageProviderFactory() {
    }

    /** {@inheritDoc} */
    @Override public Class<AIiUsageProvider> getImplementationInterfaceType() {
        return AIiUsageProvider.class;
    }

    /** {@inheritDoc} */
    @Override public Class<AIiCategoryProviderResolutionContext> getContextInterfaceType() {
        return AIiCategoryProviderResolutionContext.class;
    }

    /** {@inheritDoc} */
    @Override protected AIiUsageProvider createUncachedInstance(
            String aCategory, AIiCategoryProviderResolutionContext aContext) {
        AIiUsageProvider locProvider = AIcUsageContractCatalog.find(aCategory);
        if (locProvider == null) {
            throw new IllegalArgumentException("Unsupported built-in Usage ID: " + aCategory);
        }
        return locProvider;
    }
}
