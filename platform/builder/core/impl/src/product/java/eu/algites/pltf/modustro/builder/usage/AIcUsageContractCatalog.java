package eu.algites.pltf.modustro.builder.usage;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.io.InputStream;
import eu.algites.pltf.modustro.builder.model.schema.AInSchemaDataFormat;
import java.util.EnumMap;
import java.util.Optional;
import javax.xml.parsers.DocumentBuilderFactory;
import org.w3c.dom.Document;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Objects;
import java.util.Set;

/**
 * Reads the bundled declarative, versioned Modustro Usage catalog once.
 * It is a resource catalog, not an alternative to CPDiscovery: the latter remains responsible
 * for selecting providers, categories and provider IDs. This catalog only supplies data for
 * the built-in {@code algites-default} factory.
 */
public final class AIcUsageContractCatalog {
    /** Classpath path of the built-in Usage catalog. */
    public static final String CATALOG_RESOURCE = "META-INF/modustro/builder/usage/usage-contracts-v1.json";

    private static final ObjectMapper MAPPER = new ObjectMapper();
    private static final Map<String, AIcDefaultUsageProvider> DEFINITIONS = readCatalog();

    /** Prevents instantiating this catalog; initialization is safe and once-only. */
    private AIcUsageContractCatalog() {
    }

    /**
     * Finds an immutable, cached built-in provider for the supplied Usage ID.
     * @param aUsageId full Usage ID
     * @return provider or null if not bundled
     */
    public static AIcDefaultUsageProvider find(String aUsageId) {
        return DEFINITIONS.get(Objects.requireNonNull(aUsageId, "usageId"));
    }

    /**
     * Lists the built-in Usage IDs; this is not the full dynamically registered set.
     * @return immutable Usage ID set
     */
    public static Set<String> getBuiltinUsageIds() { return DEFINITIONS.keySet(); }

    private static Map<String, AIcDefaultUsageProvider> readCatalog() {
        try (InputStream locInput = AIcUsageContractCatalog.class.getClassLoader()
                .getResourceAsStream(CATALOG_RESOURCE)) {
            if (locInput == null) throw new IllegalStateException("Missing Usage catalog: " + CATALOG_RESOURCE);
            JsonNode locRoot = MAPPER.readTree(locInput);
            if (locRoot == null || !locRoot.path("usages").isArray()) {
                throw new IllegalStateException("Invalid Usage catalog: missing usages array");
            }
            Map<String, AIcDefaultUsageProvider> locMap = new LinkedHashMap<>();
            for (JsonNode locEntry : locRoot.path("usages")) {
                String locId = required(locEntry, "usageId");
                String locKind = required(locEntry, "kind");
                Map<AInSchemaDataFormat, AIcdUsageSchemaReference> locPayloadSchemas =
                        readSchemas(locEntry, "payloadSchemas", true);
                Map<AInSchemaDataFormat, AIcdUsageSchemaReference> locConfigurationSchemas =
                        readSchemas(locEntry, "configurationSchemas", false);
                String locPhase = locEntry.hasNonNull("defaultPhase")
                        ? required(locEntry, "defaultPhase") : null;
                AIcdUsageDefinition locDefinition = new AIcdUsageDefinition(locId, locKind,
                        locPayloadSchemas.get(AInSchemaDataFormat.JSON).schemaId(),
                        locConfigurationSchemas.containsKey(AInSchemaDataFormat.JSON)
                                ? locConfigurationSchemas.get(AInSchemaDataFormat.JSON).schemaId() : null,
                        locPhase);
                AIcDefaultUsageProvider locProvider = new AIcDefaultUsageProvider(
                        locDefinition, locPayloadSchemas, locConfigurationSchemas);
                for (AInSchemaDataFormat locFormat : AInSchemaDataFormat.values()) {
                    if (locProvider.getPayloadSchemaId(locFormat) != null) {
                        try (InputStream locStream = locProvider.openPayloadSchema(locFormat)) {
                            verifySchema(locStream, locFormat, locProvider.getPayloadSchemaId(locFormat), locId);
                        }
                    }
                    if (locProvider.getConfigurationSchemaId(locFormat) != null) {
                        try (InputStream locStream = locProvider.openConfigurationSchema(locFormat).orElseThrow()) {
                            verifySchema(locStream, locFormat, locProvider.getConfigurationSchemaId(locFormat), locId);
                        }
                    }
                }
                if (locMap.putIfAbsent(locId, locProvider) != null) {
                    throw new IllegalStateException("Duplicate built-in Usage ID: " + locId);
                }
            }
            return Collections.unmodifiableMap(locMap);
        } catch (IOException aException) {
            throw new IllegalStateException("Unable to read built-in Usage catalog", aException);
        }
    }

    /**
     * Resolves a format-indexed catalog object to immutable schema references.
     * @param aEntry Usage declaration
     * @param aField plural schema field name
     * @param aRequired whether a JSON schema must be present
     * @return an immutable map keyed by native serialization format
     */
    private static Map<AInSchemaDataFormat, AIcdUsageSchemaReference> readSchemas(
            JsonNode aEntry, String aField, boolean aRequired) {
        EnumMap<AInSchemaDataFormat, AIcdUsageSchemaReference> locRefs =
                new EnumMap<>(AInSchemaDataFormat.class);
        JsonNode locNode = aEntry.path(aField);
        if (!locNode.isMissingNode()) {
            if (!locNode.isObject()) throw new IllegalStateException("Invalid schema group: " + aField);
            locNode.fields().forEachRemaining(locEntry -> {
                AInSchemaDataFormat locFormat;
                try {
                    locFormat = AInSchemaDataFormat.valueOf(locEntry.getKey());
                } catch (IllegalArgumentException aException) {
                    throw new IllegalStateException("Unknown schema format: " + locEntry.getKey(), aException);
                }
                JsonNode locSchema = locEntry.getValue();
                AIcdUsageSchemaReference locRef = new AIcdUsageSchemaReference(
                        required(locSchema, "id"), required(locSchema, "resource"));
                if (locRefs.putIfAbsent(locFormat, locRef) != null) {
                    throw new IllegalStateException("Duplicate schema format: " + locFormat);
                }
            });
        }
        if (aRequired && !locRefs.containsKey(AInSchemaDataFormat.JSON)) {
            throw new IllegalStateException("Missing JSON schema for " + aEntry.path("usageId").asText());
        }
        return Map.copyOf(locRefs);
    }

    /**
     * Checks the claimed schema identity using the appropriate native schema representation.
     * XML uses its target namespace; YAMLDEFS and JSONDEFS are JSON Schema documents.
     *
     * @param aStream schema stream to verify
     * @param aFormat definition family
     * @param aExpectedId asserted canonical identity
     * @param aUsageId Usage requiring this schema
     * @throws IOException if the schema cannot be read
     */
    private static void verifySchema(InputStream aStream, AInSchemaDataFormat aFormat,
            String aExpectedId, String aUsageId) throws IOException {
        String locActual;
        if (aFormat == AInSchemaDataFormat.XML) {
            try {
                DocumentBuilderFactory locFactory = DocumentBuilderFactory.newInstance();
                locFactory.setNamespaceAware(true);
                locFactory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
                locFactory.setFeature("http://xml.org/sax/features/external-general-entities", false);
                locFactory.setFeature("http://xml.org/sax/features/external-parameter-entities", false);
                locFactory.setXIncludeAware(false);
                locFactory.setExpandEntityReferences(false);
                Document locDocument = locFactory.newDocumentBuilder().parse(aStream);
                locActual = locDocument.getDocumentElement().getAttribute("targetNamespace");
            } catch (Exception aException) {
                throw new IOException("Invalid XML Usage schema for " + aUsageId, aException);
            }
        } else {
            JsonNode locJson = MAPPER.readTree(aStream);
            locActual = locJson == null ? null : locJson.path("$id").asText();
        }
        if (!aExpectedId.equals(locActual)) {
            throw new IllegalStateException("Schema identity mismatch for " + aUsageId
                    + " (" + aFormat + "): expected " + aExpectedId + ", got " + locActual);
        }
    }

    private static String required(JsonNode aNode, String aField) {
        JsonNode locValue = aNode.get(aField);
        if (locValue == null || !locValue.isTextual() || locValue.asText().isBlank()) {
            throw new IllegalStateException("Invalid Usage catalog field: " + aField);
        }
        return locValue.asText();
    }
}
