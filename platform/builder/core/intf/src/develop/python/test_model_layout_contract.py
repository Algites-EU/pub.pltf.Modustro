"""The canonical Builder model is physically separated from service packages."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

PRODUCT = Path(__file__).resolve().parents[2] / 'product'
BUILDER = Path('eu/algites/pltf/modustro/builder')


def test_current_schema_sources_and_sidecars_end_in_model():
    for technology in ('xmldefs', 'jsondefs', 'yamldefs'):
        root = PRODUCT / technology / BUILDER
        for path in root.rglob('*'):
            if path.is_file():
                assert path.parent.name == 'model', path
                if not path.name.endswith('.meta.yml'):
                    assert path.with_name(path.name + '.meta.yml').is_file(), path


def test_model_source_location_is_independent_of_schema_identity():
    for technology, suffix in (('jsondefs', 'jsondef'), ('yamldefs', 'yamldef')):
        path = PRODUCT / technology / BUILDER / 'publication/model' / (
            'global-publication-user-metadata_1.' + suffix + '.schema.json')
        document = json.loads(path.read_text())
        assert document['$id'].endswith('/builder/publication/' + path.name)
        assert '/model/' not in document['$id']
    path = PRODUCT / 'xmldefs' / BUILDER / 'publication/model/global-publication-user-metadata_1.xsd'
    namespace = ET.parse(path).getroot().get('targetNamespace')
    assert '/model/' not in namespace


def test_superseded_dependency_definitions_are_not_discovered():
    for technology in ('xmldefs', 'jsondefs', 'yamldefs'):
        root = PRODUCT / technology / BUILDER
        for area in ('dependency/model', 'model/dependency'):
            assert not list((root / area).glob('*_1.*')), root / area
        assert list((root / 'descriptor/model').glob('dependencies_1.*'))
        assert list((root / 'descriptor/model').glob('version-requirement_1.*'))


def test_xml_environment_and_exclusions_use_shared_version_types():
    folder = PRODUCT / 'xmldefs' / BUILDER / 'descriptor/model'
    xs = '{http://www.w3.org/2001/XMLSchema}'
    environment = ET.parse(folder / 'environment-requirements_1.xsd').getroot()
    for name in ('Java', 'Python', 'Mps'):
        element = environment.find(f'.//{xs}element[@name="{name}"]')
        assert element.get('type') == 'version:VersionRequirement'
        assert element.find(xs + 'complexType') is None
    version = ET.parse(folder / 'version-requirement_1.xsd').getroot()
    items = version.find(f'{xs}complexType[@name="VersionList"]/{xs}sequence/{xs}element[@name="Items"]')
    assert items.get('maxOccurs') == 'unbounded'
    assert items.find(xs + 'complexType') is None
