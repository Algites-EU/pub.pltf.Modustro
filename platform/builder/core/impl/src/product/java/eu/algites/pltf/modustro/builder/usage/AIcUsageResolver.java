package eu.algites.pltf.modustro.builder.usage;

import eu.algites.lib.factory.cpdiscovery.AIsCategoryProviderDiscovery;
import eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory;
import eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderResolutionContext;
import eu.algites.pltf.modustro.builder.AIsBuilderProviderIds;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;

/**
 * Resolves Modustro Usage providers via the shared CPDiscovery registry, not a local
 * registration mechanism. The optional built-in fallback is tried after explicitly preferred
 * provider IDs. Unknown Usage IDs return null from find, allowing caller diagnostics.
 */
public final class AIcUsageResolver {
    /** Creates a stateless resolver using the current shared CPDiscovery registry. */
    public AIcUsageResolver() {
    }

    /**
     * Finds a provider according to ordered preferences and an optional built-in fallback.
     *
     * @param aUsageId full Usage ID, serving as CPDiscovery category
     * @param aProviderIds explicit priority-ordered provider IDs; may be null or empty
     * @param aUseDefaultFallback whether to append {@code algites-default} if not preferred
     * @param aContext context supplied to the selected factory, potentially null
     * @return provider or null when no factory advertises the Usage ID
     */
    public AIiUsageProvider find(String aUsageId, List<String> aProviderIds,
            boolean aUseDefaultFallback, AIiCategoryProviderResolutionContext aContext) {
        Objects.requireNonNull(aUsageId, "usageId");
        Set<String> locOrdered = new LinkedHashSet<>();
        if (aProviderIds != null) locOrdered.addAll(aProviderIds);
        if (aUseDefaultFallback) locOrdered.add(AIsBuilderProviderIds.ALGITES_DEFAULT);
        if (locOrdered.isEmpty()) return null;
        List<String> locPreferences = new ArrayList<>(locOrdered);
        AIiCategoryProviderFactory<AIiUsageProvider, AIiCategoryProviderResolutionContext> locFactory =
                AIsCategoryProviderDiscovery.findFactory(
                        AIiUsageProviderFactory.class, aUsageId, locPreferences);
        return locFactory == null ? null : locFactory.createInstance(aUsageId, aContext);
    }

    /**
     * Lists Usage IDs currently registered in CPDiscovery, including third-party contracts.
     * @return immutable registered category set
     */
    public Set<String> getAvailableUsageIds() {
        return AIsCategoryProviderDiscovery.getAvailableCategories(AIiUsageProviderFactory.class);
    }
}
