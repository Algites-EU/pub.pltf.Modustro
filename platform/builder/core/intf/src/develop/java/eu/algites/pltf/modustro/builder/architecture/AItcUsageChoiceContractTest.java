package eu.algites.pltf.modustro.builder.architecture;

import java.io.StringReader;
import java.nio.file.Path;
import javax.xml.XMLConstants;
import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.transform.stream.StreamSource;
import javax.xml.validation.Schema;
import javax.xml.validation.SchemaFactory;
import org.testng.Assert;
import org.testng.annotations.DataProvider;
import org.testng.annotations.Test;
import org.w3c.dom.Element;
import org.w3c.dom.ls.DOMImplementationLS;
import org.xml.sax.SAXException;

/** Validates the new portable Usage XML choice and the shared declaration boundary. */
public class AItcUsageChoiceContractTest {
    private static final Path PRODUCT = Path.of(System.getProperty("user.dir"), "src", "product");
    private static final Path BASE = PRODUCT.resolve("xmldefs/eu/algites/pltf/modustro/builder");
    private static final Path DESCRIPTOR = BASE.resolve("descriptor/model");
    private static final String NS = "https://defs.dev.algites.eu/ns/eu/algites/pltf/modustro/builder/descriptor/dependencies/1";

    private static Schema schema() throws Exception {
        var locFactory = SchemaFactory.newInstance(XMLConstants.W3C_XML_SCHEMA_NS_URI);
        locFactory.setProperty(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "");
        locFactory.setProperty(XMLConstants.ACCESS_EXTERNAL_DTD, "");
        var locDom = (DOMImplementationLS) DocumentBuilderFactory.newInstance()
                .newDocumentBuilder().getDOMImplementation().getFeature("LS", "3.0");
        locFactory.setResourceResolver((aType, aNamespace, aPublicId, aSystemId, aBaseUri) -> {
            Path locSchema;
            if (AIsMergeStrategyTestSchema.NAMESPACE.equals(aNamespace)) {
                var locInput = locDom.createLSInput();
                locInput.setStringData(AIsMergeStrategyTestSchema.xml());
                return locInput;
            }
            if ("https://defs.dev.algites.eu/ns/eu/algites/pltf/modustro/builder/descriptor/version-requirement/1".equals(aNamespace))
                locSchema = DESCRIPTOR.resolve("version-requirement_1.xsd");
            else return null;
            var locInput = locDom.createLSInput();
            try {
                locInput.setStringData(java.nio.file.Files.readString(locSchema));
            } catch (java.io.IOException aException) {
                throw new java.io.UncheckedIOException(aException);
            }
            return locInput;
        });
        return locFactory.newSchema(DESCRIPTOR.resolve("dependencies_1.xsd").toFile());
    }

    private static StreamSource document(String aContent) {
        return new StreamSource(new StringReader("""
            <DependencyModel xmlns="%s">
              <Dependencies><Dependency><DependencyKind>modustro</DependencyKind>
                <Items><Item><ArtifactId>example</ArtifactId><Usages><Usage>%s</Usage></Usages></Item></Items>
              </Dependency></Dependencies>
            </DependencyModel>
            """.formatted(NS, aContent)));
    }

    @DataProvider
    public Object[][] accepted() {
        return new Object[][] {
            {"<BindingUsage>bind:custom_kind</BindingUsage>"},
            {"<BindingUsage>product_api</BindingUsage>"},
            {"<TechnologyEnvironmentUsage>techenv:java:kotlin_compilation</TechnologyEnvironmentUsage>"},
            {"<ExecutableUsage><UsageId>execute:custom_kind</UsageId><BuildExecutions>"
                + "<BuildExecutionId>generate</BuildExecutionId><Phase>PREPARE</Phase>"
                + "<NeedsBuildExecutions>prepare</NeedsBuildExecutions><NeedsBuildExecutions>validate</NeedsBuildExecutions>"
                + "<MustRunAfterNotSkippedExecutions>other</MustRunAfterNotSkippedExecutions>"
                + "<PreferRunAfterNotSkippedExecutions>extra</PreferRunAfterNotSkippedExecutions>"
                + "</BuildExecutions></ExecutableUsage>"},
            {"<ExecutableUsage><UsageId>execute:unit_test</UsageId></ExecutableUsage>"}
        };
    }

    @Test(dataProvider = "accepted")
    public void testValidUsage(String aContent) throws Exception {
        schema().newValidator().validate(document(aContent));
    }

    @DataProvider
    public Object[][] rejected() {
        return new Object[][] {
            {""},
            {"<BindingUsage>execute:unit_test</BindingUsage>"},
            {"<TechnologyEnvironmentUsage>java:kotlin_compilation</TechnologyEnvironmentUsage>"},
            {"<TechnologyEnvironmentUsage>techenv:java:INVALID</TechnologyEnvironmentUsage>"},
            {"<TechnologyEnvironmentUsage>techenv:java:kotlin_compilation</TechnologyEnvironmentUsage>"
                + "<BindingUsage>product_api</BindingUsage>"},
            {"<BindingUsage>bind:product_api</BindingUsage><ExecutableUsage>"
                + "<UsageId>execute:unit_test</UsageId><BuildExecutions/></ExecutableUsage>"},
            {"<ExecutableUsage><UsageId>bind:product_api</UsageId><BuildExecutions/></ExecutableUsage>"},
            {"<ExecutableUsage><UsageId>execute:unit_test</UsageId><BuildExecutions/></ExecutableUsage>"},
            {"<ExecutableUsage><UsageId>execute:unit_test</UsageId><BuildExecutions>"
                + "<BuildExecutionId>test</BuildExecutionId><Phase>INVALID</Phase>"
                + "</BuildExecutions></ExecutableUsage>"}
        };
    }

    @Test(dataProvider = "rejected")
    public void testInvalidUsage(String aContent) throws Exception {
        var locValidator = schema().newValidator();
        Assert.expectThrows(SAXException.class, () -> locValidator.validate(document(aContent)));
    }

    @Test
    public void testDescriptorReferencesSharedUsage() throws Exception {
        var locFactory = DocumentBuilderFactory.newInstance();
        locFactory.setNamespaceAware(true);
        locFactory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
        for (String locName : new String[]{"dependencies", "artifact", "artifact-set", "source-repository"}) {
            var locDocument = locFactory.newDocumentBuilder().parse(DESCRIPTOR.resolve(locName + "_1.xsd").toFile());
            var locElements = locDocument.getElementsByTagNameNS(XMLConstants.W3C_XML_SCHEMA_NS_URI, "element");
            int locCount = 0;
            for (int locIndex = 0; locIndex < locElements.getLength(); locIndex++) {
                var locMember = (Element) locElements.item(locIndex);
                if (!"Usage".equals(locMember.getAttribute("name"))) continue;
                String locType = locMember.getAttribute("type");
                int locColon = locType.indexOf(':');
                Assert.assertEquals(locType.substring(locColon + 1), "Usage");
                Assert.assertEquals(locMember.lookupNamespaceURI(locColon < 0 ? null : locType.substring(0, locColon)), NS);
                Assert.assertEquals(locMember.getElementsByTagNameNS(XMLConstants.W3C_XML_SCHEMA_NS_URI, "complexType").getLength(), 0);
                locCount++;
            }
            Assert.assertTrue(locCount > 0, "Missing shared Usage reference in " + locName);
        }
    }
}
