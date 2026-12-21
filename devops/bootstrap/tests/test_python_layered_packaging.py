"""Exercise the actual native bootstrap staging and distribution pipeline."""
import importlib.util
from pathlib import Path
import sys
import tomllib

import pytest


locSpec = importlib.util.spec_from_file_location(
    'modustro_bootstrap_prepare', Path(__file__).resolve().parents[1] / 'prepare.py')
locPrepare = importlib.util.module_from_spec(locSpec)
locSpec.loader.exec_module(locPrepare)


@pytest.fixture
def layered_product(tmp_path, monkeypatch):
    monkeypatch.setenv('MODUSTRO_BOOTSTRAP_REPOSITORY', str(tmp_path))
    monkeypatch.setenv('MODUSTRO_BOOTSTRAP_SOURCE_PHASE', 'generated')
    monkeypatch.delenv('MODUSTRO_BOOTSTRAP_SDO_ABI_SEED', raising=False)
    locArtifact = tmp_path / 'artifact'
    locFiles = {
        'python/example/manual.py': 'value = 1\n',
        'python.gen/example/generated.py': 'value = 2\n',
        'config.python/example/data.json': '{}\n',
        'config/example/shared.json': '{}\n',
    }
    for locName, locContent in locFiles.items():
        locFile = locArtifact / 'src/product' / locName
        locFile.parent.mkdir(parents=True, exist_ok=True)
        locFile.write_text(locContent)
    locRecord = {'artifactId': 'example.fixture', 'path': 'artifact',
                 'pythonName': 'example-fixture', 'description': 'Fixture',
                 'pythonRequires': '>=3.10', 'pythonDependencies': [],
                 'technologyKinds': ['python'], 'python': True}
    return tmp_path, locArtifact, locRecord


def test_stage_layers_and_resources(layered_product):
    locRepository, locArtifact, locRecord = layered_product
    locPackage = locPrepare.stage_one_python(locRepository, locRepository / 'work', locRecord, '1.0')
    locSource = locPackage / 'src/example'
    assert (locSource / 'manual.py').read_text() == 'value = 1\n'
    assert (locSource / 'generated.py').read_text() == 'value = 2\n'
    assert (locSource / 'data.json').read_text() == '{}\n'
    assert (locSource / 'shared.json').read_text() == '{}\n'
    assert tomllib.loads((locPackage / 'pyproject.toml').read_text())['tool']['setuptools']['packages']['find']['where'] == ['src']


def test_conflicting_layers_are_rejected(layered_product):
    locRepository, locArtifact, locRecord = layered_product
    (locArtifact / 'src/product/python.gen/example/manual.py').write_text('value = 99\n')
    with pytest.raises(ValueError, match='Conflicting resource'):
        locPrepare.stage_one_python(locRepository, locRepository / 'work', locRecord, '1.0')


def test_wheel_and_sdist_preserve_layers(layered_product):
    locRepository, locArtifact, locRecord = layered_product
    locWork = locRepository / 'work'
    locPrepare.package_python(locRepository, locWork, [locRecord], '1.0', sys.executable)
    locWheel, locSdist = (locWork / 'python-packages.tsv').read_text().strip().split('\t')
    # package_python verifies the identity and every staged product file in both archives.
    assert Path(locWheel).is_file()
    assert Path(locSdist).is_file()
