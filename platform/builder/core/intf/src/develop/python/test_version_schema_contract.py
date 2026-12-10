"""The version value has one shape and one shared XSD type."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from jsonschema import Draft202012Validator

PRODUCT = Path(__file__).resolve().parents[2] / 'product'
DESCRIPTOR = 'eu/algites/pltf/modustro/builder/descriptor/model'
XS = '{http://www.w3.org/2001/XMLSchema}'
NS = 'https://defs.dev.algites.eu/ns/eu/algites/pltf/modustro/builder/descriptor/version/1'


@pytest.fixture(params=[
    'jsondefs/' + DESCRIPTOR + '/version_1.jsondef.schema.json',
    'yamldefs/' + DESCRIPTOR + '/version_1.yamldef.schema.json',
    'yamldefs/eu/algites/tool/build/yamldefs/algites-version_1.yamldef.schema.json',
])
def validator(request):
    schema = json.loads((PRODUCT / request.param).read_text())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


@pytest.mark.parametrize('value', [
    {'ReleaseLineVersion': '1'},
    {'ReleaseLineVersion': '1.02', 'Revision': 0},
    {'ReleaseLineVersion': '01.002.0003', 'Revision': 123, 'QualifierKind': 'snapshot'},
])
def test_accepted(validator, value):
    validator.validate(value)


@pytest.mark.parametrize('value', [
    {}, {'ReleaseLineVersion': ''}, {'ReleaseLineVersion': '1..2'},
    {'ReleaseLineVersion': '1.2.'}, {'ReleaseLineVersion': 'v1.2'},
    {'ReleaseLineVersion': '1.2-SNAPSHOT'}, {'ReleaseLineVersion': 1.2},
    {'ReleaseLineVersion': '1.2', 'Revision': -1},
    {'ReleaseLineVersion': '1.2', 'Revision': '01'},
    {'ReleaseLineVersion': '1.2', 'Revision': 1.5},
    {'ReleaseLineVersion': '1.2', 'Revision': True},
    {'ReleaseLineVersion': '1.2', 'Revision': None},
    {'ReleaseLineVersion': '1.2', 'Revision': {}},
    {'ReleaseLineVersion': '1.2', 'QualifierKind': 'release'},
])
def test_rejected(validator, value):
    assert not validator.is_valid(value)


def test_xml_shared_version_type():
    base = PRODUCT / 'xmldefs' / DESCRIPTOR
    root = ET.parse(base / 'version_1.xsd').getroot()
    assert root.get('targetNamespace') == NS
    assert root.find(XS + 'element[@name="Version"]').get('type') == 'Version'
    fields = root.find(XS + 'complexType[@name="Version"]/' + XS + 'all')
    revision = fields.find(XS + 'element[@name="Revision"]')
    assert revision.get('minOccurs') == '0'
    restriction = revision.find(XS + 'simpleType/' + XS + 'restriction')
    assert restriction.get('base') == 'xs:nonNegativeInteger'
    assert restriction.find(XS + 'minInclusive').get('value') == '0'
    assert fields.find('.//' + XS + 'pattern').get('value') == r'[0-9]+(\.[0-9]+)*'
    for name, count in [('artifact', 2), ('artifact-set', 2), ('source-repository', 1)]:
        path = base / f'{name}_1.xsd'
        root = ET.parse(path).getroot()
        namespaces = dict(item for _, item in ET.iterparse(path, events=['start-ns']))
        assert root.find(XS + f'import[@namespace="{NS}"]') is not None
        assert not root.findall('.//' + XS + 'element[@name="ReleaseLineVersion"]')
        versions = root.findall('.//' + XS + 'element[@name="Version"]')
        # Other Version elements (dependency bounds) are not descriptor versions.
        references = [x for x in versions if x.get('type') == 'version:Version']
        assert len(references) == count
        assert namespaces['version'] == NS
        assert all(x.get('minOccurs') == '0' and len(x) == 0 for x in references)
