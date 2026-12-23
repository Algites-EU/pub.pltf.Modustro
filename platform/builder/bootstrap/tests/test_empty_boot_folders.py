"""Empty bootstrap folders are allowed only with the explicit run option."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from selfhosting import refresh, run_phase, source_directories, tree_files


@pytest.mark.parametrize('language', ['java', 'python'])
def test_empty_boot_folder(tmp_path, monkeypatch, language):
    option = 'MODUSTRO_BOOTSTRAP_IGNORE_EMPTY_SOURCE_GEN_BOOT_FOLDERS'
    monkeypatch.delenv(option, raising=False)
    monkeypatch.delenv('MODUSTRO_BOOTSTRAP_SESSION_ARTIFACT_PATHS', raising=False)
    monkeypatch.setenv('MODUSTRO_BOOTSTRAP_SOURCE_PHASE', 'seed')
    artifact = tmp_path / 'model'
    boot = artifact / 'src/product' / (language + '.gen.boot')
    boot.mkdir(parents=True)
    (artifact / 'modustro-artifact.yml').touch()
    with pytest.raises(ValueError, match='Empty source root'):
        run_phase(tmp_path, tmp_path, 'before-generation')
    monkeypatch.setenv(option, '1')
    run_phase(tmp_path, tmp_path, 'before-generation')
    run_phase(tmp_path, tmp_path, 'check-seed')
    assert source_directories(artifact, 'model', language, tmp_path)[-1].endswith('.gen.boot')
    generated = boot.with_name(language + '.gen')
    generated.mkdir()
    with pytest.raises(ValueError, match='Empty source root'):
        refresh([(generated, boot)], tmp_path / "backup", tmp_path)
    (generated / 'contract').write_text('generated')
    refresh([(generated, boot)], tmp_path / "backup", tmp_path)
    assert tree_files(boot) == {'contract': b'generated'}
    with pytest.raises(ValueError, match='Missing or unsafe'):
        tree_files(boot.with_name('missing.gen.boot'))
