"""Verify workspace-wide backup and rollback of bootstrap sources."""
from pathlib import Path
import sys
import tarfile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import selfhosting


@pytest.mark.parametrize('fail', [False, True])
def test_promotion(tmp_path, monkeypatch, fail):
    pairs = []
    for name in ('repo-a', 'repo-b'):
        product = tmp_path / name / 'src/product'
        source = product / 'python.gen'
        target = product / 'python.gen.boot'
        source.mkdir(parents=True)
        target.mkdir()
        (source / 'new.py').write_text(name)
        (target / 'old.py').write_text(name)
        pairs.append((source, target))
    work = tmp_path / 'build'
    copy = selfhosting.shutil.copytree
    def copy_tree(source, target):
        if fail and source == pairs[1][0]:
            raise OSError('injected copy failure')
        return copy(source, target)
    monkeypatch.setattr(selfhosting.shutil, 'copytree', copy_tree)
    if fail:
        with pytest.raises(OSError, match='injected copy failure'):
            selfhosting.refresh(pairs, work, tmp_path)
    else:
        selfhosting.refresh(pairs, work, tmp_path)
    with tarfile.open(work / 'bootstrap-sources-backup.tar.gz') as archive:
        for source, target in pairs:
            assert archive.extractfile(str((target / 'old.py').relative_to(tmp_path))).read() == (source / 'new.py').read_bytes()
            assert selfhosting.tree_files(target) == ({'old.py': (source / 'new.py').read_bytes()} if fail else selfhosting.tree_files(source))


def test_session_child_does_not_promote(tmp_path, monkeypatch):
    monkeypatch.setenv('MODUSTRO_BOOTSTRAP_SESSION_ARTIFACT_PATHS', '["model"]')
    def unexpected(*args):
        pytest.fail('Session child attempted promotion')
    monkeypatch.setattr(selfhosting, 'promote', unexpected)
    selfhosting.run_phase(tmp_path, tmp_path, 'after-bootstrap')
