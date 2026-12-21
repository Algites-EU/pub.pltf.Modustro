"""Portable Usage alternatives in the new Builder descriptor (not legacy bootstrap)."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from jsonschema import Draft202012Validator

PRODUCT = Path(__file__).resolve().parents[2] / 'product'
DESCRIPTOR = 'eu/algites/pltf/modustro/builder/descriptor/model'
XML = '{http://www.w3.org/2001/XMLSchema}'


@pytest.fixture(params=['jsondef', 'yamldef'])
def usage_validator(request):
    suffix = request.param
    path = PRODUCT / (suffix + 's') / DESCRIPTOR / f'dependencies_1.{suffix}.schema.json'
    schema = json.loads(path.read_text())
    Draft202012Validator.check_schema(schema)
    assert schema['$defs']['Usage']['x-algites-defscodegen-choice'] is True
    assert schema['$defs']['Usages']['items'] == {'$ref': '#/$defs/Usage'}
    return Draft202012Validator({**schema, '$ref': '#/$defs/Usages'})


@pytest.mark.parametrize('value', [
    [{'BindingUsage': 'bind:custom_kind'}],
    [{'BindingUsage': 'product_api'}],
    [{'TechnologyEnvironmentUsage': 'techenv:java:kotlin_compilation'}],
    [{'ExecutableUsage': {'UsageId': 'execute:custom_kind',
                          'BuildExecutions': [{'BuildExecutionId': 'generate', 'Phase': 'PREPARE',
                                               'Configuration': {'ToolSpecific': True},
                                               'NeedsBuildExecutions': ['prepare', 'validate'],
                                               'MustRunAfterNotSkippedExecutions': ['other'],
                                               'PreferRunAfterNotSkippedExecutions': ['extra']}]}}],
    [{'BindingUsage': 'bind:product_api'},
     {'ExecutableUsage': {'UsageId': 'execute:unit_test', 'BuildExecutions': []}}],
])
def test_valid_usage_alternatives(usage_validator, value):
    usage_validator.validate(value)


@pytest.mark.parametrize('value', [
    [{'TechnologyEnvironmentUsage': 'java:kotlin_compilation'}],
    [{'TechnologyEnvironmentUsage': 'techenv:java:INVALID'}],
    [{'TechnologyEnvironmentUsage': 'techenv:java:kotlin_compilation',
      'BindingUsage': 'product_api'}],
    [], ['product_api'], [{'execute:unit_test': []}], [{}],
    [{'BindingUsage': 'execute:unit_test'}],
    [{'ExecutableUsage': {'UsageId': 'bind:product_api', 'BuildExecutions': []}}],
    [{'BindingUsage': 'bind:product_api',
      'ExecutableUsage': {'UsageId': 'execute:unit_test', 'BuildExecutions': []}}],
    [{'ExecutableUsage': {'UsageId': 'execute:unit_test', 'BuildExecutions': [{}]}}],
    [{'ExecutableUsage': {'UsageId': 'execute:unit_test'}}],
    [{'ExecutableUsage': {'UsageId': 'execute:unit_test', 'BuildExecutions': [
        {'BuildExecutionId': 'test', 'Phase': 'INVALID'}]}}],
])
def test_invalid_usage_alternatives(usage_validator, value):
    assert not usage_validator.is_valid(value)


def test_xml_uses_one_shared_nominal_choice():
    folder = PRODUCT / 'xmldefs' / DESCRIPTOR
    dependency = ET.parse(folder / 'dependencies_1.xsd').getroot()
    choice = dependency.find(XML + 'complexType[@name="Usage"]/' + XML + 'choice')
    assert {item.get('name') for item in choice.findall(XML + 'element')} == {
        'BindingUsage', 'ExecutableUsage', 'TechnologyEnvironmentUsage'}
    namespace = dependency.get('targetNamespace')
    for name in ('dependencies', 'artifact', 'artifact-set', 'source-repository'):
        path = folder / (name + '_1.xsd')
        prefixes = dict(value for _, value in ET.iterparse(path, events=('start-ns',)))
        root = ET.parse(path).getroot()
        members = root.findall('.//' + XML + 'element[@name="Usage"]')
        assert members, f'Missing shared Usage reference in {path}'
        for item in members:
            prefix, _, local = item.get('type').rpartition(':')
            assert local == 'Usage' and prefixes[prefix] == namespace
            assert item.find(XML + 'complexType') is None

def test_execution_order_fields_have_one_list_contract():
    schema = ET.parse(PRODUCT / 'xmldefs' / DESCRIPTOR / 'dependencies_1.xsd').getroot()
    execution = schema.find(XML + 'complexType[@name="BuildExecution"]/' + XML + 'sequence')
    for name in ('NeedsBuildExecutions', 'MustRunAfterNotSkippedExecutions',
                 'PreferRunAfterNotSkippedExecutions'):
        field = execution.find(XML + f'element[@name="{name}"]')
        assert field.get('minOccurs') == '0'
        assert field.get('maxOccurs') == 'unbounded'
        assert field.find(XML + 'complexType') is None
        for kind, suffix in (('jsondefs', 'jsondef'), ('yamldefs', 'yamldef')):
            source = json.loads((PRODUCT / kind / DESCRIPTOR /
                                 f'dependencies_1.{suffix}.schema.json').read_text())
            declaration = source['$defs']['BuildExecution']['properties'][name]
            assert declaration['type'] == 'array'
            assert declaration['items']['type'] == 'string'
