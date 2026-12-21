"""A product belongs to one build, phase and checkout."""
from concurrent.futures import ProcessPoolExecutor
import json
from multiprocessing import get_context
from pathlib import Path
from types import SimpleNamespace
import sys
import time

import eu.algites.pltf.modustro.builder.tool.bootstrap as bootstrap


def _request(work, run, names, seed=False, fail=False):
    sys.path.insert(0, str(Path(bootstrap.__file__).parent / 'engine'))
    import session_products
    output = work / run
    output.mkdir()
    built = []
    artifacts = [SimpleNamespace(repository=work, relative=Path(name),
                  identifier=name, group='group', version='1-SNAPSHOT') for name in names]

    def build(ids):
        if fail:
            raise RuntimeError('interrupted')
        time.sleep(.05)
        built.extend(ids)
        (output / 'native-build-root.txt').write_text(str(output))
        (output / 'artifacts.json').write_text(json.dumps([
            dict(artifactId=name, java=False, python=True) for name in ids]))
        (output / 'packages.tsv').touch()
        rows = []
        for name in ids:
            files = [output / (name + suffix) for suffix in ('.whl', '.tar.gz')]
            for file in files:
                file.write_text(run)
            rows.append('\t'.join(map(str, files)))
        (output / 'python-packages.tsv').write_text('\n'.join(rows) + '\n')

    session_products.ensure(work / 'products', artifacts, seed, output, build)
    return built, (output / 'python-packages.tsv').read_text()


def test_concurrent_product_requests(tmp_path):
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context('spawn')) as pool:
        futures = [pool.submit(_request, tmp_path, name, ['same']) for name in ('one', 'two')]
        first, second = [job.result(timeout=30) for job in futures]
    assert first[0] + second[0] == ['same']
    assert first[1] == second[1]
    built, rows = _request(tmp_path, 'three', ['same', 'other'])
    assert built == ['other'] and rows.startswith(first[1])


def test_failure_phase_and_corruption(tmp_path):
    import pytest
    with pytest.raises(RuntimeError):
        _request(tmp_path, 'failed', ['x'], fail=True)
    assert not list((tmp_path / 'products').glob('*.json'))
    assert _request(tmp_path, 'seed', ['x'], True)[0] == ['x']
    assert _request(tmp_path, 'final', ['x'])[0] == ['x']
    assert _request(tmp_path, 'again', ['x'])[0] == []
    (tmp_path / 'final/x.whl').write_text('changed')
    with pytest.raises(ValueError, match='Damaged session product'):
        _request(tmp_path, 'repaired', ['x'])
    other = tmp_path / 'new-session'
    other.mkdir()
    assert _request(other, 'final', ['x'])[0] == ['x']


def test_private_snapshot_and_resume(tmp_path, monkeypatch):
    import runpy
    import pytest
    engine = Path(bootstrap.__file__).parent / 'engine'
    monkeypatch.syspath_prepend(str(engine))
    import session_products
    session = runpy.run_path(str(engine / 'workspace-session.py'))
    stage = runpy.run_path(str(engine / 'bootstrap-maven-stage.py'))
    root = tmp_path / 'products'
    output = tmp_path / '001-repo'
    output.mkdir()
    artifact = SimpleNamespace(repository=tmp_path / 'repo', relative=Path('x'),
                               identifier='x', group='group', version='1-SNAPSHOT')
    batch = session['Batch'](artifact.repository, ('x',))
    def build(ids):
        (output / 'native-build-root.txt').write_text(str(output))
        (output / 'artifacts.json').write_text(json.dumps([
            dict(artifactId='x', java=True, python=False)]))
        (output / 'python-packages.tsv').touch()
        jar, pom, module = [output / ('x-1' + s) for s in ('.jar', '.pom', '.module')]
        jar.write_bytes(b'product')
        pom.write_text('<project><groupId>group</groupId><artifactId>x</artifactId>'
                       '<version>1-SNAPSHOT</version></project>')
        module.write_text('{}')
        source = output / 'stage.tsv'
        source.write_text(f'{jar}\t{pom}\t{module}\t\n')
        manifest = output / 'staged-publications.json'
        stage['collect_tsv'](source, manifest)
        stage['promote'](manifest, root / 'maven', output / 'packages.tsv')

    session_products.ensure(root, [artifact], False, output, build)
    monkeypatch.setenv('MODUSTRO_LOCAL_MAVEN_REPOSITORY', str(tmp_path / 'other'))
    verify = session['existing_manifests']
    assert verify([batch], {'x': artifact}, tmp_path) == [(batch, output)]
    jar = Path((output / 'packages.tsv').read_text().split('\t')[0])
    jar.write_bytes(b'changed')
    with pytest.raises(ValueError, match='changed'):
        verify([batch], {'x': artifact}, tmp_path)
