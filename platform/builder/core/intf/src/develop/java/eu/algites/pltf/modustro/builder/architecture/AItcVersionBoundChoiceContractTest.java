package eu.algites.pltf.modustro.builder.architecture;

import java.io.StringReader;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.xml.XMLConstants;
import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.transform.stream.StreamSource;
import javax.xml.validation.Schema;
import javax.xml.validation.SchemaFactory;
import org.testng.Assert;
import org.testng.annotations.DataProvider;
import org.testng.annotations.Test;
import org.w3c.dom.ls.DOMImplementationLS;
import org.xml.sax.SAXException;

/** XSD 1.0 structural choice validation for the new version-requirement descriptor. */
public class AItcVersionBoundChoiceContractTest {
    private static final Path BASE = Path.of(System.getProperty("user.dir"), "src", "product",
            "xmldefs", "eu", "algites", "pltf", "modustro", "builder");
    private static final String NS = "https://defs.dev.algites.eu/ns/eu/algites/pltf/modustro/builder/descriptor/version-requirement/1";

    private static Schema schema() throws Exception {
        var locFactory = SchemaFactory.newInstance(XMLConstants.W3C_XML_SCHEMA_NS_URI);
        locFactory.setProperty(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "");
        locFactory.setProperty(XMLConstants.ACCESS_EXTERNAL_DTD, "");
        var locDom = (DOMImplementationLS) DocumentBuilderFactory.newInstance()
                .newDocumentBuilder().getDOMImplementation().getFeature("LS", "3.0");
        locFactory.setResourceResolver((aType, aNamespace, aPublicId, aSystemId, aBaseUri) -> {
            if (!AIsMergeStrategyTestSchema.NAMESPACE.equals(aNamespace)) return null;
            var locInput = locDom.createLSInput();
            locInput.setStringData(AIsMergeStrategyTestSchema.xml());
            return locInput;
        });
        return locFactory.newSchema(BASE.resolve("descriptor/model/version-requirement_1.xsd").toFile());
    }

    private static StreamSource document(String aContent) {
        return new StreamSource(new StringReader("<VersionRequirement xmlns=\"" + NS
                + "\" xmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\">"
                + aContent + "</VersionRequirement>"));
    }

    @DataProvider
    public Object[][] accepted() {
        return new Object[][] {
            {"<Minimum><Version>1.2</Version><Inclusive>true</Inclusive></Minimum>"},
            {"<MinimumExpression>&gt;=1.2</MinimumExpression><MaximumExpression>&lt;2.0</MaximumExpression>"},
            {"<Minimum xsi:nil=\"true\"/><MaximumExpression xsi:nil=\"true\"/>"},
            {"<MinimumExpression>1.2&lt;=</MinimumExpression>"},
            {"<Maximum><Version>2.0</Version><Inclusive>false</Inclusive></Maximum><MaximumStrict>true</MaximumStrict>"},
        };
    }

    @DataProvider
    public Object[][] rejected() {
        return new Object[][] {
            {"<Minimum>&gt;=1.2</Minimum>"},
            {"<Minimum xsi:nil=\"true\"/><MinimumExpression>&gt;=1.2</MinimumExpression>"},
            {"<Maximum xsi:nil=\"true\"/><MaximumExpression xsi:nil=\"true\"/>"},
            {"<MinimumExpression>&lt;1.2</MinimumExpression>"},
            {"<MaximumExpression>&gt;2.0</MaximumExpression>"},
            {"<Minimum><Version>1.2</Version></Minimum>"},
        };
    }

    @Test(dataProvider = "accepted")
    public void testAccepted(String aContent) throws Exception {
        schema().newValidator().validate(document(aContent));
    }

    @Test(dataProvider = "rejected")
    public void testRejected(String aContent) throws Exception {
        var locValidator = schema().newValidator();
        Assert.expectThrows(SAXException.class, () -> locValidator.validate(document(aContent)));
    }
}
