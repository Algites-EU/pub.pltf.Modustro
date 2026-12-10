"""Legacy descriptor resources remain available without producing obsolete APIs."""
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'devops/bootstrap'))
from generate_sources import _defs_input_paths

def test_current_builder_schemas_only():
    artifact = ROOT / 'platform/builder/core/intf'
    paths = _defs_input_paths(ROOT, artifact, 'product', ['jsondefs', 'yamldefs', 'xmldefs'])
    assert paths == [
        'platform/builder/core/intf/src/product/jsondefs',
        'platform/builder/core/intf/src/product/xmldefs',
        'platform/builder/core/intf/src/product/yamldefs/eu/algites/pltf',
    ]
    legacy = artifact / 'src/product/yamldefs/eu/algites/tool/build/yamldefs'
    assert (legacy / 'algites-version-requirement_1.yamldef.schema.json').is_file()
    assert all(not legacy.is_relative_to(ROOT / path) for path in paths)

def test_default_and_invalid_generation_selection(tmp_path):
    artifact = tmp_path / 'artifact'
    (artifact / 'src/product/yamldefs').mkdir(parents=True)
    assert _defs_input_paths(tmp_path, artifact, 'product', ['yamldefs']) == [
        'artifact/src/product/yamldefs']
    configuration = tmp_path / 'devops/bootstrap/bootstrap-specializations.yml'
    configuration.parent.mkdir(parents=True)
    configuration.write_text('DefsInputPaths:\n  artifact/src/product: [../yamldefs]\n')
    with pytest.raises(ValueError, match='unsafe path'):
        _defs_input_paths(tmp_path, artifact, 'product', ['yamldefs'])
