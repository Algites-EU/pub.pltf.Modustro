package eu.algites.pltf.modustro.builder.inheritance;

import eu.algites.pltf.modustro.builder.inheritance.model.AIcInheritedItems;
import eu.algites.pltf.modustro.builder.inheritance.model.AIcInheritedValue;
import eu.algites.pltf.modustro.builder.inheritance.model.AIiInheritanceResolver;
import eu.algites.pltf.modustro.builder.inheritance.model.AIiItemIdentity;
import eu.algites.pltf.modustro.builder.inheritance.model.AIiItemMerger;
import eu.algites.pltf.modustro.builder.inheritance.model.AInInheritedValueState;
import eu.algites.lib.common.object.merging.AIngListMergeStrategy_1;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * Default Gradle-independent implementation of Modustro hierarchical inheritance.
 */
public final class AIcDefaultInheritanceResolver implements AIiInheritanceResolver {

    /**
     * Creates the default inheritance resolver.
     */
    public AIcDefaultInheritanceResolver() {
    }

    /**
     * Resolves a local tri-state scalar contribution against its inherited value.
     *
     * @param aInheritedValue inherited scalar contribution
     * @param aLocalValue local scalar contribution
     * @return effective scalar contribution
     */
    @Override
    public <T> AIcInheritedValue<T> resolveScalar(AIcInheritedValue<T> aInheritedValue, AIcInheritedValue<T> aLocalValue) {
        Objects.requireNonNull(aInheritedValue, "inheritedValue");
        Objects.requireNonNull(aLocalValue, "localValue");
        if (aLocalValue.state() == AInInheritedValueState.ABSENT) {
            return aInheritedValue;
        }
        return aLocalValue;
    }

    /**
     * Resolves keyed local items against inherited items according to the local inheritance policy.
     *
     * @param aInheritedItems inherited items
     * @param aLocalItems local item contribution
     * @param aIdentity dependency or item identity
     * @param aMerger same-identity item merger
     * @return immutable effective item list
     */
    @Override
    public <T, K> List<T> resolveItems(
        List<T> aInheritedItems,
        AIcInheritedItems<T> aLocalItems,
        AIiItemIdentity<T, K> aIdentity,
        AIiItemMerger<T> aMerger
    ) {
        Objects.requireNonNull(aInheritedItems, "inheritedItems");
        Objects.requireNonNull(aLocalItems, "localItems");
        Objects.requireNonNull(aIdentity, "identity");
        Objects.requireNonNull(aMerger, "merger");
        if (!aLocalItems.defined()) {
            return List.copyOf(aInheritedItems);
        }

        Map<K, T> locInheritedById = indexed(aInheritedItems, aIdentity, "inherited");
        Map<K, T> locLocalById = indexed(aLocalItems.items(), aIdentity, "local");
        LinkedHashMap<K, T> locResolved = new LinkedHashMap<>();

        if (aLocalItems.policy() == AIngListMergeStrategy_1.MERGE_ITEMS_MATCHING_KEY_ONLY_WITHOUT_APPEND
                || aLocalItems.policy() == AIngListMergeStrategy_1.REMOVE_MATCHING_ITEMS_BY_KEY
                || aLocalItems.policy() == AIngListMergeStrategy_1.RETAIN_MATCHING_ITEMS_BY_KEY) {
            locInheritedById.forEach((locId, locItem) -> {
                boolean locMatches = locLocalById.containsKey(locId);
                switch (aLocalItems.policy()) {
                    case MERGE_ITEMS_MATCHING_KEY_ONLY_WITHOUT_APPEND ->
                        locResolved.put(locId, locMatches ? aMerger.merge(locItem, locLocalById.get(locId)) : locItem);
                    case REMOVE_MATCHING_ITEMS_BY_KEY -> { if (!locMatches) locResolved.put(locId, locItem); }
                    case RETAIN_MATCHING_ITEMS_BY_KEY -> { if (locMatches) locResolved.put(locId, locItem); }
                    default -> throw new IllegalStateException("Unexpected policy");
                }
            });
            return List.copyOf(locResolved.values());
        }

        locLocalById.forEach((locId, locLocalItem) -> {
            T locInheritedItem = locInheritedById.get(locId);
            locResolved.put(locId, locInheritedItem == null ? locLocalItem : aMerger.merge(locInheritedItem, locLocalItem));
        });

        if (aLocalItems.policy() == AIngListMergeStrategy_1.MERGE_ITEMS_MATCHING_KEY_PRESERVE_MISSING) {
            locInheritedById.forEach(locResolved::putIfAbsent);
        }

        return List.copyOf(locResolved.values());
    }

    /**
     * Merges keyed local items into inherited items without removing missing inherited entries.
     *
     * @param aInheritedItems inherited items
     * @param aLocalItems local item contribution
     * @param aIdentity dependency or item identity
     * @return immutable merged item list
     */
    @Override
    public <T, K> List<T> mergeOnlyItems(List<T> aInheritedItems, List<T> aLocalItems, AIiItemIdentity<T, K> aIdentity) {
        Objects.requireNonNull(aInheritedItems, "inheritedItems");
        Objects.requireNonNull(aLocalItems, "localItems");
        Objects.requireNonNull(aIdentity, "identity");
        LinkedHashMap<K, T> locResolved = new LinkedHashMap<>(indexed(aInheritedItems, aIdentity, "inherited"));
        indexed(aLocalItems, aIdentity, "local").forEach(locResolved::put);
        return List.copyOf(locResolved.values());
    }

    private static <T, K> Map<K, T> indexed(List<T> aItems, AIiItemIdentity<T, K> aIdentity, String aSource) {
        LinkedHashMap<K, T> locResult = new LinkedHashMap<>();
        for (T locItem : aItems) {
            K locId = Objects.requireNonNull(aIdentity.identityOf(locItem), "item identity");
            if (locResult.putIfAbsent(locId, locItem) != null) {
                throw new IllegalArgumentException("Duplicate " + aSource + " item identity '" + locId + "'.");
            }
        }
        return locResult;
    }
}
