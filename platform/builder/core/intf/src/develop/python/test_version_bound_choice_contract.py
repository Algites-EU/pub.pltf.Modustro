"""Version bounds are two independent, optional embedded choices."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

PRODUCT = Path(__file__).resolve().parents[2] / 'product'
DESCRIPTOR = 'eu/algites/pltf/modustro/builder/descriptor/model'
XML = '{http://www.w3.org/2001/XMLSchema}'


@pytest.fixture(params=['jsondef', 'yamldef'])
def validator(request):
    suffix = request.param
    root = PRODUCT / (suffix + 's')
    schema = json.loads((root / DESCRIPTOR / f'version-requirement_1.{suffix}.schema.json').read_text())
    from eu.algites.lib.common.object.merging.aing_list_merge_strategy_1 import AIngListMergeStrategy_1
    uri = schema['$defs']['VersionList']['properties']['ItemsInheritancePolicy']['$ref']
    inheritance = {'$id': uri, 'type': 'string', 'enum': [item.code() for item in AIngListMergeStrategy_1]}
    Draft202012Validator.check_schema(schema)
    registry = Registry().with_resource(uri, Resource.from_contents(inheritance, default_specification=DRAFT202012))
    return Draft202012Validator(schema, registry=registry)


BOUND = {'Version': '1.2', 'Inclusive': True}


@pytest.mark.parametrize('value', [
    {'Minimum': BOUND}, {'Maximum': BOUND}, {'MinimumExpression': '>=1.2'},
    {'MaximumExpression': '<2.0'}, {'MinimumExpression': '1.2<='},
    {'MaximumExpression': '2.0>'}, {'Minimum': BOUND, 'MaximumExpression': '<2.0', 'MaximumStrict': True},
    {'Minimum': None, 'MaximumExpression': None}, {'Exact': '1.2', 'MinimumExpression': None},
    {'Exclude': {'Items': ['1.5', '1.6']}}, {'Exact': '1.2'},
])
def test_valid_version_requirements(validator, value):
    validator.validate(value)


@pytest.mark.parametrize('value', [
    {}, {'Minimum': '>=1.2'}, {'Maximum': '<2.0'},
    {'Minimum': BOUND, 'MinimumExpression': '>=1.2'},
    {'Maximum': None, 'MaximumExpression': None},
    {'MinimumExpression': '<1.2'}, {'MaximumExpression': '>1.2'},
    {'Minimum': {'Version': '1.2'}}, {'Minimum': {'Version': '1.2', 'Inclusive': 'true'}},
    {'Exact': '1.2', 'MaximumExpression': '<2.0'}, {'Exclude': {'Items': ['1.5', '1.5']}},
])
def test_invalid_version_requirements(validator, value):
    assert not validator.is_valid(value)


def test_xml_uses_two_optional_named_groups_and_shared_boundary_type():
    root = ET.parse(PRODUCT / 'xmldefs' / DESCRIPTOR / 'version-requirement_1.xsd').getroot()
    sequence = root.find(XML + 'complexType[@name="VersionRequirement"]/' + XML + 'sequence')
    assert [(x.get('ref'), x.get('minOccurs')) for x in sequence.findall(XML + 'group')] == [
        ('MinimumSelection', '0'), ('MaximumSelection', '0')]
    for key in ('Minimum', 'Maximum'):
        choice = root.find(XML + f'group[@name="{key}Selection"]/' + XML + 'choice')
        members = choice.findall(XML + 'element')
        assert [x.get('name') for x in members] == [key, key + 'Expression']
        assert members[0].get('type') == 'VersionBound'
        assert all(x.get('nillable') == 'true' for x in members)
