package eu.algites.pltf.modustro.builder.usage;

import eu.algites.lib.factory.cpdiscovery.AIaCategoryProviderFactory;
import eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderRegistry;
import eu.algites.lib.factory.cpdiscovery.AIsCategoryProviderDiscovery;
import eu.algites.pltf.modustro.builder.AIsBuilderProviderIds;
import java.io.InputStream;
import eu.algites.pltf.modustro.builder.schema.model.AInSchemaDataFormat;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;
import org.testng.Assert;
import org.testng.annotations.Test;

/** Product regression for bundled Modustro Usage contracts and CPDiscovery. */
public final class AItcUsageProviderFactoryTest {
    /**
     * Runs catalog, schema, cache, category metadata and fallback checks.
     * @throws Exception if a bundled schema cannot be read
     */
    @Test
    public void testUsageProviderFactory() throws Exception {
        AIcDefaultUsageProviderFactory locFactory = new AIcDefaultUsageProviderFactory();
        AIaCategoryProviderFactory locAnn = locFactory.getClass().getAnnotation(AIaCategoryProviderFactory.class);
        check(AIsBuilderProviderIds.ALGITES_DEFAULT.equals(locAnn.providerId()), "provider identifier mismatch");
        Set<String> locDeclared = Arrays.stream(locAnn.categories()).collect(Collectors.toSet());
        check(locDeclared.equals(AIcUsageContractCatalog.getBuiltinUsageIds()), "annotation/catalog drift");
        Set<String> locEnvironmentIds = eu.algites.pltf.modustro.builder.catalog.AIcBuiltinTechnologyKindDefinitions
                .javaDefinition().environmentCapabilityDefinitions().stream()
                .map(definition -> definition.id()).collect(Collectors.toSet());
        check(locEnvironmentIds.equals(locDeclared.stream().filter(id -> id.startsWith("techenv:"))
                .collect(Collectors.toSet())), "technology environment catalog drift");
        for (String locId : locDeclared) {
            AIiUsageProvider locProvider = locFactory.createInstance(locId, null);
            check(locId.equals(locProvider.getDefinition().usageId()), "resolved wrong Usage ID: " + locId);
            check(locProvider == locFactory.createInstance(locId, null), "missing instance caching");
            try (InputStream locStream = locProvider.openPayloadSchema()) {
                String locSchema = new String(locStream.readAllBytes(), java.nio.charset.StandardCharsets.UTF_8);
                check(locSchema.contains(locProvider.getDefinition().payloadSchemaId()), "missing schema $id");
            }
            for (AInSchemaDataFormat locFormat : AInSchemaDataFormat.values()) {
                check(locProvider.getPayloadSchemaId(locFormat) != null,
                        "missing " + locFormat + " Usage payload schema: " + locId);
                try (InputStream locStream = locProvider.openPayloadSchema(locFormat)) {
                    check(locStream.read() >= 0, "empty Usage schema for " + locId + " in " + locFormat);
                }
                if (locProvider.getDefinition().configurationSchemaId() != null) {
                    check(locProvider.getConfigurationSchemaId(locFormat) != null,
                            "missing " + locFormat + " Configuration schema: " + locId);
                    try (InputStream locStream = locProvider.openConfigurationSchema(locFormat).orElseThrow()) {
                        check(locStream.read() >= 0, "empty Configuration schema: " + locId);
                    }
                }
            }
            if (locProvider.getDefinition().configurationSchemaId() != null) {
                try (InputStream locStream = locProvider.openConfigurationSchema().orElseThrow()) {
                    String locSchema = new String(locStream.readAllBytes(), java.nio.charset.StandardCharsets.UTF_8);
                    check(locSchema.contains(locProvider.getDefinition().configurationSchemaId()),
                            "missing Configuration schema $id");
                }
            }
        }
        check("VERIFY_COMPILATION".equals(locFactory.createInstance("execute:unit_test", null)
                .getDefinition().defaultPhase()), "wrong unit-test default phase");
        check(locFactory.createInstance("bind:product_api", null).getDefinition().defaultPhase() == null,
                "binding has an execution phase");
        AIiCategoryProviderRegistry locRegistry = AIsCategoryProviderDiscovery.getRegistry();
        check(locRegistry.hasProvider(AIiUsageProviderFactory.class, "execute:source_generation",
                AIsBuilderProviderIds.ALGITES_DEFAULT), "usage not registered via ServiceLoader");
        AIcUsageResolver locResolver = new AIcUsageResolver();
        AIiUsageProvider locFound = locResolver.find("execute:source_generation", List.of("missing"), true, null);
        check(locFound != null && "PREPARE".equals(locFound.getDefinition().defaultPhase()),
                "failed preferred provider fallback");
        check(locResolver.find("not:registered", List.of("missing"), true, null) == null,
                "unknown Usage unexpectedly resolved");
        check(locResolver.find("execute:source_generation", List.of("missing"), false, null) == null,
                "disabled fallback unexpectedly selected another provider");
    }

    private static void check(boolean aCondition, String aMessage) {
        Assert.assertTrue(aCondition, aMessage);
    }
}
