"""All collection inheritance policies use the single shared nominal enum."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

PRODUCT = Path(__file__).resolve().parents[2] / 'product'
COMMON = 'eu/algites/lib/common/object/merging/list-merge-strategy_1'
XML = '{http://www.w3.org/2001/XMLSchema}'


def members(value):
    if isinstance(value, dict):
        if 'ItemsInheritancePolicy' in value and isinstance(value['ItemsInheritancePolicy'], dict):
            yield value['ItemsInheritancePolicy']
        for nested in value.values():
            yield from members(nested)
    elif isinstance(value, list):
        for item in value:
            yield from members(item)


@pytest.mark.parametrize('kind,suffix', [('jsondefs', '.jsondef.schema.json'),
                                         ('yamldefs', '.yamldef.schema.json')])
def test_json_and_yaml_inheritance_policy_is_a_shared_reference(kind, suffix):
    source = PRODUCT / kind
    uri = f'https://defs.dev.algites.eu/api/{kind}/{COMMON}{suffix}'
    references = 0
    for path in (source / 'eu/algites/pltf').rglob('*' + suffix):
        for member in members(json.loads(path.read_text())):
            assert 'enum' not in member, path
            assert member.get('$ref') == uri, path
            references += 1
    assert references >= 10


def test_xml_inheritance_policy_is_a_shared_reference():
    source = PRODUCT / 'xmldefs'
    namespace = f'https://defs.dev.algites.eu/api/xmldefs/{COMMON}.xsd'
    references = 0
    for path in source.rglob('*.xsd'):
        prefixes = dict(decl for _, decl in ET.iterparse(path, events=('start-ns',)))
        schema = ET.parse(path).getroot()
        for member in schema.iter():
            if member.tag not in {XML + 'element', XML + 'attribute'} or member.get('name') != 'ItemsInheritancePolicy':
                continue
            assert member.find(XML + 'simpleType') is None, path
            prefix, _, local = member.get('type', '').rpartition(':')
            assert local == 'ListMergeStrategy', path
            assert prefixes.get(prefix) == namespace, path
            assert any(node.get('namespace') == namespace for node in schema.findall(XML + 'import')), path
            references += 1
    assert references >= 10
