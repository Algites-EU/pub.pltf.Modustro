package eu.algites.pltf.modustro.builder;

/**
 * Stable provider identifiers used by built-in Modustro Builder CPDiscovery implementations.
 * Provider IDs identify implementations, never Usage IDs or build-tool artifact coordinates.
 */
public final class AIsBuilderProviderIds {
    /** The optional fallback provider bundled with Modustro Builder Core. */
    public static final String ALGITES_DEFAULT = "algites-default";

    /** Prevents instantiation of the constants namespace. */
    private AIsBuilderProviderIds() {
    }
}
