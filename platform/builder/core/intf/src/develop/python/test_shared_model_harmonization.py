"""Schema-level invariants independent of bootstrap and publication."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

PRODUCT = Path(__file__).resolve().parents[2] / 'product'
BUILDER = 'eu/algites/pltf/modustro/builder'
XS = '{http://www.w3.org/2001/XMLSchema}'


def _json(family, area, name):
    suffix = {'jsondefs': 'jsondef', 'yamldefs': 'yamldef'}[family]
    return json.loads((PRODUCT / family / BUILDER / area / 'model' /
                       f'{name}_1.{suffix}.schema.json').read_text())


def _xml(area, name):
    return ET.parse(PRODUCT / 'xmldefs' / BUILDER / area / 'model' /
                    f'{name}_1.xsd').getroot()


def test_technology_selection_uses_one_shared_complex_contract():
    for family in ('jsondefs', 'yamldefs'):
        kinds = _json(family, 'technology', 'technology-kinds')
        for name, key in [('artifact', 'Artifact'), ('artifact-set', 'ArtifactSet')]:
            descriptor = _json(family, 'descriptor', name)
            props = descriptor['$defs']['DocumentContent']['properties'][key]['properties']
            assert props['TechnologyKinds'] == {'$ref': kinds['$id']}
            assert props['TechnologyKindIds'] == kinds['$defs']['TechnologyKindIds']
    for name in ('artifact', 'artifact-set'):
        descriptor = _xml('descriptor', name)
        group = descriptor.find(f'{XS}group[@name="TechnologyKindsSelection"]')
        assert group.find(f'{XS}choice/{XS}element[@name="TechnologyKinds"]').get('type') == 'tech:TechnologyKinds'


def test_finalization_actions_are_recursively_referenced_not_copied():
    root = _xml('descriptor', 'publications')
    actions = root.findall(f'{XS}complexType[@name="FinalizationAction"]')
    assert len(actions) == 1
    item = actions[0].find(f'.//{XS}element[@name="FinalizationActions"]')
    assert item.get('type') == 'FinalizationAction'
    assert item.get('maxOccurs') == 'unbounded'
    assert item.find(XS + 'complexType') is None
    for family in ('jsondefs', 'yamldefs'):
        props = _json(family, 'descriptor', 'publications')['$defs']['FinalizationAction']['properties']
        assert props['FinalizationActions']['items']['$ref'] == '#/$defs/FinalizationAction'


def test_deploy_content_hash_is_required_in_every_format():
    root = _xml('publication', 'global-publication-deploy-metadata')
    value = root.find(f'.//{XS}element[@name="ContentSha256"]')
    assert value is not None
    assert value.get('minOccurs', '1') == '1'
    assert value.find(f'{XS}simpleType/{XS}restriction/{XS}pattern') is not None
    for family in ('jsondefs', 'yamldefs'):
        content = _json(family, 'publication', 'global-publication-deploy-metadata')['$defs']['DocumentContent']
        assert "ContentSha256" in content["required"]


def test_endpoint_uri_and_numeric_limits_are_aligned_in_xsd():
    for locSchema, locType, locUri in (
            ('publications', 'PublicationEndpoint', 'PublicationUri'),
            ('input-subscriptions', 'Subscription', 'SubscriptionUri')):
        locXml = _xml('descriptor', locSchema).find(f'{XS}complexType[@name="{locType}"]')
        locFields = _json('jsondefs', 'descriptor', locSchema)['$defs'][locType]['properties']
        locRestriction = locXml.find(f'.//{XS}element[@name="{locUri}"]/{XS}simpleType/{XS}restriction')
        assert locRestriction.get('base') == 'xs:anyURI'
        assert locRestriction.find(XS + 'pattern') is not None
        for locName, locField in locFields.items():
            if locField.get('type') != 'integer' or 'minimum' not in locField:
                continue
            locMin = locXml.find(f'.//{XS}element[@name="{locName}"]/{XS}simpleType/{XS}restriction/{XS}minInclusive')
            assert locMin is not None and int(locMin.get('value')) == locField['minimum']


def test_embedded_definition_names_match_xsd_without_changing_anchor():
    for locArea, locSchema, locType in (
            ('capability', 'capability-definition', 'CapabilityDefinitionType'),
            ('output', 'build-output-type-definition', 'BuildOutputTypeDefinitionType')):
        assert _xml(locArea, locSchema).find(f'{XS}complexType[@name="{locType}"]') is not None
        for locFamily in ('jsondefs', 'yamldefs'):
            locDefinitions = _json(locFamily, locArea, locSchema)['$defs']
            assert locDefinitions[locType]['$anchor'] == 'EmbeddedContent'
            assert locDefinitions[locType]['allOf'] == [{'$ref': '#/$defs/DocumentContent'}]
    for locFamily in ('jsondefs', 'yamldefs'):
        locDefinitions = _json(locFamily, 'publication', 'global-publication-deploy-metadata')['$defs']
        assert locDefinitions['DocumentContent']['properties']['PublicationState']['$ref'] == '#/$defs/PublicationStateType'
        assert locDefinitions['PublicationStateType']['enum'] == ['draft', 'release']
