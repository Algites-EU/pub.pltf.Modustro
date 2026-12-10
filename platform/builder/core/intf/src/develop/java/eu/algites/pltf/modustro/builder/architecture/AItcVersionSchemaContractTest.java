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
import org.xml.sax.SAXException;

/** Validates the shared version type and its descriptor references. */
public class AItcVersionSchemaContractTest {
    private static final Path BASE = Path.of(System.getProperty("user.dir"), "src", "product",
            "xmldefs", "eu", "algites", "pltf", "modustro", "builder", "descriptor", "model");
    private static final String NS = "https://defs.dev.algites.eu/ns/eu/algites/pltf/modustro/builder/descriptor/version/1";
    private static final String XS = XMLConstants.W3C_XML_SCHEMA_NS_URI;

    private static Schema schema() throws SAXException {
        var locFactory = SchemaFactory.newInstance(XS);
        locFactory.setProperty(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "");
        locFactory.setProperty(XMLConstants.ACCESS_EXTERNAL_DTD, "");
        return locFactory.newSchema(BASE.resolve("version_1.xsd").toFile());
    }

    private static StreamSource document(String aContent) {
        return new StreamSource(new StringReader("<Version xmlns=\"" + NS + "\">"
                + aContent + "</Version>"));
    }

    @DataProvider
    public Object[][] accepted() {
        return new Object[][] {
            {"<ReleaseLineVersion>1</ReleaseLineVersion>"},
            {"<ReleaseLineVersion>1.02</ReleaseLineVersion><Revision>0</Revision>"},
            {"<ReleaseLineVersion>01.002.0003</ReleaseLineVersion><Revision>123</Revision><QualifierKind>snapshot</QualifierKind>"},
        };
    }

    @DataProvider
    public Object[][] rejected() {
        return new Object[][] {
            {""}, {"<ReleaseLineVersion/>"},
            {"<ReleaseLineVersion>1..2</ReleaseLineVersion>"},
            {"<ReleaseLineVersion>1.2.</ReleaseLineVersion>"},
            {"<ReleaseLineVersion>v1.2</ReleaseLineVersion>"},
            {"<ReleaseLineVersion>1.2-SNAPSHOT</ReleaseLineVersion>"},
            {"<ReleaseLineVersion>1.2</ReleaseLineVersion><Revision>-1</Revision>"},
            {"<ReleaseLineVersion>1.2</ReleaseLineVersion><Revision>1.5</Revision>"},
            {"<ReleaseLineVersion>1.2</ReleaseLineVersion><Revision>true</Revision>"},
            {"<ReleaseLineVersion>1.2</ReleaseLineVersion><Revision/>"},
            {"<ReleaseLineVersion>1.2</ReleaseLineVersion><Revision><Other/></Revision>"},
            {"<ReleaseLineVersion>1.2</ReleaseLineVersion><QualifierKind>release</QualifierKind>"},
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

    @DataProvider
    public Object[][] descriptors() {
        return new Object[][] {{"artifact", 2}, {"artifact-set", 2}, {"source-repository", 1}};
    }

    @Test(dataProvider = "descriptors")
    public void testSharedType(String aName, int aExpectedCount) throws Exception {
        var locFactory = DocumentBuilderFactory.newInstance();
        locFactory.setNamespaceAware(true);
        locFactory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
        var locRoot = locFactory.newDocumentBuilder().parse(BASE.resolve(aName + "_1.xsd").toFile());
        var locElements = locRoot.getElementsByTagNameNS(XS, "element");
        int locCount = 0;
        for (int locIndex = 0; locIndex < locElements.getLength(); locIndex++) {
            var locElement = (Element) locElements.item(locIndex);
            Assert.assertNotEquals(locElement.getAttribute("name"), "ReleaseLineVersion");
            if ("version:Version".equals(locElement.getAttribute("type"))) {
                Assert.assertEquals(locElement.lookupNamespaceURI("version"), NS);
                Assert.assertEquals(locElement.getAttribute("name"), "Version");
                Assert.assertEquals(locElement.getAttribute("minOccurs"), "0");
                locCount++;
            }
        }
        Assert.assertEquals(locCount, aExpectedCount);
    }
}
