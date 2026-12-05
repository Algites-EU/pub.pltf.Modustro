package eu.algites.pltf.modustro.builder.usage;

import eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory;
import eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderResolutionContext;

/**
 * Typed CPDiscovery factory for portable Modustro Usage definitions and schemas.
 * The CPDiscovery category is the full Usage ID ({@code bind:...} or {@code execute:...});
 * the independent provider ID selects the implementation supplying its contract.
 * A single factory may serve many Usage IDs. A null context is permitted by the
 * built-in provider; additional providers may use a typed resolution context.
 */
public interface AIiUsageProviderFactory
        extends AIiCategoryProviderFactory<AIiUsageProvider, AIiCategoryProviderResolutionContext> {
}
