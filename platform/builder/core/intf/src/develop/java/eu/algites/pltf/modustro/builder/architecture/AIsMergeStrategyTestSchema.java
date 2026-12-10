package eu.algites.pltf.modustro.builder.architecture;

import eu.algites.lib.common.object.merging.AIngListMergeStrategy_1;

/** Local XSD fixture derived from the shared enum contract, not a duplicate lexical list. */
final class AIsMergeStrategyTestSchema {
    static final String NAMESPACE = "https://defs.dev.algites.eu/api/xmldefs/eu/algites/lib/common/object/merging/list-merge-strategy_1.xsd";

    private AIsMergeStrategyTestSchema() { }

    static String xml() {
        var locXml = new StringBuilder("<xs:schema xmlns:xs=\"http://www.w3.org/2001/XMLSchema\" targetNamespace=\"")
                .append(NAMESPACE).append("\"><xs:simpleType name=\"ListMergeStrategy\"><xs:restriction base=\"xs:string\">");
        for (var locItem : AIngListMergeStrategy_1.values())
            locXml.append("<xs:enumeration value=\"").append(locItem.code()).append("\"/>");
        return locXml.append("</xs:restriction></xs:simpleType></xs:schema>").toString();
    }
}
