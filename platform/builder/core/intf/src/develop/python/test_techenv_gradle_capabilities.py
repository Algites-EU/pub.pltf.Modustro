"""Gradle environment capabilities use both aggregate and fine-grained declarations."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from jsonschema import Draft202012Validator

PRODUCT = Path(__file__).resolve().parents[2] / 'product'
MODEL = Path('eu/algites/pltf/modustro/builder')
CAPABILITIES = {'techenv:java:' + suffix for suffix in (
    'kotlin_compilation', 'gradle_plugin_development', 'gradle_api',
    'gradle_testkit', 'gradle_local_groovy', 'gradle_plugin_test_metadata',
)}


def test_catalogue_and_dependency_schema_allow_same_capabilities():
    for kind, suffix in (('jsondefs', 'jsondef'), ('yamldefs', 'yamldef')):
        capability = PRODUCT / kind / MODEL / 'technology/model' / f'technology-kind-java-capabilities_1.{suffix}.schema.json'
        assert set(json.loads(capability.read_text())['enum']) == CAPABILITIES
        dependency = PRODUCT / kind / MODEL / 'descriptor/model' / f'dependencies_1.{suffix}.schema.json'
        _check_dependency(dependency, legacy=False)
    legacy = PRODUCT / 'yamldefs/eu/algites/tool/build/yamldefs/algites-dependencies_1.yamldef.schema.json'
    _check_dependency(legacy, legacy=True)
    xsd = PRODUCT / 'xmldefs' / MODEL / 'technology/model/technology-kind-java-capabilities_1.xsd'
    namespace = '{http://www.w3.org/2001/XMLSchema}'
    assert {node.get('value') for node in ET.parse(xsd).iter(namespace + 'enumeration')} == CAPABILITIES


def _check_dependency(path, legacy):
    item = json.loads(path.read_text())['$defs']['TechnologyEnvironmentDependencyItem']
    validator = Draft202012Validator(item)
    for capability in CAPABILITIES:
        assert validator.is_valid({'ArtifactId': capability, 'Usages': [{'TechnologyEnvironmentUsage': capability}]})
        if legacy:
            assert validator.is_valid({'ArtifactId': capability, 'Usages': [capability]})
        for other in (CAPABILITIES - {capability}) | {'techenv:java:unknown'}:
            assert not validator.is_valid({'ArtifactId': capability, 'Usages': [{'TechnologyEnvironmentUsage': other}]})
            if legacy:
                assert not validator.is_valid({'ArtifactId': capability, 'Usages': [other]})
