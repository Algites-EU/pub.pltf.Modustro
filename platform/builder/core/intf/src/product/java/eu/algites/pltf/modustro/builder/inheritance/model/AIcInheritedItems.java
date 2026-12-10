package eu.algites.pltf.modustro.builder.inheritance.model;

import eu.algites.lib.common.object.merging.AIngListMergeStrategy_1;

import java.util.List;
import java.util.Objects;

/**
 * A keyed collection contribution at one hierarchy level.
 *
 * @param <T> item type
 */
public final class AIcInheritedItems<T> {

    private final boolean defined;
    private final AIngListMergeStrategy_1 policy;
    private final List<T> items;

    private AIcInheritedItems(boolean aDefined, AIngListMergeStrategy_1 aPolicy, List<T> aItems) {
        defined = aDefined;
        policy = Objects.requireNonNull(aPolicy, "policy");
        if (policy != AIngListMergeStrategy_1.MERGE_ITEMS_MATCHING_KEY_PRESERVE_MISSING
                && policy != AIngListMergeStrategy_1.MERGE_ITEMS_MATCHING_KEY_REMOVE_MISSING
                && policy != AIngListMergeStrategy_1.MERGE_ITEMS_MATCHING_KEY_ONLY_WITHOUT_APPEND
                && policy != AIngListMergeStrategy_1.REMOVE_MATCHING_ITEMS_BY_KEY
                && policy != AIngListMergeStrategy_1.RETAIN_MATCHING_ITEMS_BY_KEY)
            throw new IllegalArgumentException("Keyed inheritance requires a keyed merge strategy: " + policy);
        items = List.copyOf(aItems);
    }

    /**
     * Creates an absent inheritance contribution.
 * @param <T> inherited value/item type
     * @return absent inheritance contribution
 */
    public static <T> AIcInheritedItems<T> absent() {
        return new AIcInheritedItems<>(false, AIngListMergeStrategy_1.MERGE_ITEMS_MATCHING_KEY_PRESERVE_MISSING, List.of());
    }

    /**
     * Creates an explicit inheritance contribution.
     *
 * @param <T> inherited value/item type
     * @param aItems items
     * @return inheritance contribution
 */
    public static <T> AIcInheritedItems<T> of(List<T> aItems) {
        return of(AIngListMergeStrategy_1.MERGE_ITEMS_MATCHING_KEY_PRESERVE_MISSING, aItems);
    }

    /**
     * Creates an explicit inheritance contribution.
     *
 * @param <T> inherited value/item type
     * @param aPolicy items inheritance policy
     * @param aItems items
     * @return inheritance contribution
 */
    public static <T> AIcInheritedItems<T> of(AIngListMergeStrategy_1 aPolicy, List<T> aItems) {
        return new AIcInheritedItems<>(true, aPolicy, Objects.requireNonNull(aItems, "items"));
    }

    /**
     * Returns whether the collection was explicitly defined at this hierarchy level.
     * @return whether the collection is defined
     */
    public boolean defined() {
        return defined;
    }

    /**
     * Returns the items inheritance policy.
     * @return items inheritance policy
     */
    public AIngListMergeStrategy_1 policy() {
        return policy;
    }

    /**
     * Returns the immutable item list.
     * @return immutable items
     */
    public List<T> items() {
        return items;
    }
}
