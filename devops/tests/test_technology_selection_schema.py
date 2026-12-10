"""Validate the flat technology selections against the actual published schemas."""
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / 'platform/builder/core/intf/src/product'
BUILDER = 'eu/algites/pltf/modustro/builder'


def validator(family, path):
    schemas = {}
    roots = (PRODUCT / family, ROOT.parent / 'pub.lib.General/common/util/src/product' / family)
    for resource in (file for root in roots for file in root.rglob('*.schema.json')):
        schema = json.loads(resource.read_text())
        if '$id' in schema:
            schemas[schema['$id']] = schema
    schema = json.loads(PRODUCT.joinpath(family, path).read_text())
    Draft202012Validator.check_schema(schema)
    registry = Registry().with_resources((uri, Resource(contents=value, specification=DRAFT202012))
                                          for uri, value in schemas.items())
    return Draft202012Validator(schema, registry=registry), schemas


@pytest.mark.parametrize('family,suffix', [('jsondefs', 'jsondef'), ('yamldefs', 'yamldef')])
@pytest.mark.parametrize('name,key,required', [('artifact', 'Artifact', True), ('artifact-set', 'ArtifactSet', False)])
def test_descriptor_choices(family, suffix, name, key, required):
    v, schemas = validator(family, f'{BUILDER}/descriptor/model/{name}_1.{suffix}.schema.json')
    complex_value = {'Items': [{'TechnologyKind': 'future-tech', 'BuildOutputTypes': {
        'Items': [{'BuildOutputType': 'future-output'}]}}]}
    assert v.is_valid({key: {'TechnologyKinds': complex_value}})
    assert v.is_valid({key: {'TechnologyKindIds': ['java', 'future-tech']}})
    assert v.is_valid({key: {'TechnologyKinds': {'Items': [{'TechnologyKind': 'future-tech',
        'BuildOutputTypeIds': ['future-output']}]}}})
    assert v.is_valid({key: {'TechnologyKinds': {'Items': [{'TechnologyKind': 'java',
        'BuildOutputTypeIds': []}]}}})
    assert not v.is_valid({key: {'TechnologyKinds': complex_value, 'TechnologyKindIds': ['java']}})
    assert not v.is_valid({key: {'TechnologyKinds': ['java']}})
    assert not v.is_valid({key: {'TechnologyKindIds': ['java', 'java']}})
    assert not v.is_valid({key: {'TechnologyKindIds': ['']}})
    assert not v.is_valid({key: {'TechnologyKindIds': []}})
    assert not v.is_valid({key: {'TechnologyKinds': {'Items': [{'TechnologyKind': 'java',
        'BuildOutputTypes': {'Items': []}, 'BuildOutputTypeIds': []}]}}})
    assert v.is_valid({key: {}}) == (not required)
    descriptor = v.schema['$defs']['DocumentContent']['properties'][key]
    assert descriptor['x-algites-defscodegen-choice']['TechnologyKindsSelection'] == ['TechnologyKinds', 'TechnologyKindIds']
    props = descriptor['properties']
    common = schemas[props['TechnologyKinds']['$ref']]
    tech = common['$defs']['TechnologyKindItem']['properties']
    assert tech['TechnologyKind'] == props['TechnologyKindIds']['items']
    assert props['TechnologyKindIds'] == common['$defs']['TechnologyKindIds']
    output_id = common['$defs']['BuildOutputTypeIds']['items']
    assert common['$defs']['BuildOutputTypeItem']['properties']['BuildOutputType'] == output_id
    for reference in (tech['TechnologyKind'], output_id):
        assert schemas[reference['$ref']]['type'] == 'string'
        assert 'enum' not in schemas[reference['$ref']]


@pytest.mark.parametrize('family,suffix', [('jsondefs', 'jsondef'), ('yamldefs', 'yamldef')])
def test_standalone_complex_technology_kinds(family, suffix):
    v, _ = validator(family, f'{BUILDER}/technology/model/technology-kinds_1.{suffix}.schema.json')
    assert v.is_valid({'Items': [{'TechnologyKind': 'future-tech', 'BuildOutputTypeIds': ['future-output']}]})
    assert v.is_valid({'Items': [{'TechnologyKind': 'future-tech', 'BuildOutputTypes': {'Items': []}}]})
    assert not v.is_valid({'Items': [{'TechnologyKind': 'future-tech', 'BuildOutputTypes': {'Items': []},
                                    'BuildOutputTypeIds': []}]})
    assert not v.is_valid(['java'])
