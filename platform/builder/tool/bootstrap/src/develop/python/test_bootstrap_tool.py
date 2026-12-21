import os
from pathlib import Path
import subprocess
import sys

import eu.algites.pltf.modustro.builder.tool.bootstrap as bootstrap


def test_packaged_engine():
    engine = Path(bootstrap.__file__).parent / 'engine'
    for name in ('entry.py', 'orchestrate.py', 'prepare.py', 'workspace-session.py',
                 'sdo-java.gradle', 'SdoJavaInputs.java'):
        assert (engine / name).is_file()


def test_help(tmp_path):
    (tmp_path / 'modustro-source-repository.yml').touch()
    result = subprocess.run([sys.executable, '-m', bootstrap.__name__,
                             '--repository', str(tmp_path), '--help'],
                            capture_output=True, text=True, env=os.environ.copy())
    assert result.returncode == 0, result.stderr
    assert '--plan-only' in result.stdout


def test_session_forwards_repository_arguments(tmp_path, monkeypatch):
    from eu.algites.pltf.modustro.builder.tool.bootstrap import __main__ as launcher

    repository = tmp_path / 'root'
    repository.mkdir()
    (repository / 'modustro-source-repository.yml').touch()
    repos = [str(tmp_path / name) for name in ('first', 'second')]
    forwarded = ['--repo', repos[0], '--repo', repos[1], '--plan-only']
    monkeypatch.setattr(sys, 'argv', [bootstrap.__name__, '--repository',
                                     str(repository), '--session', *forwarded])
    calls = []

    def call(command, **kwargs):
        calls.append((command, kwargs))
        return 0

    monkeypatch.setattr(subprocess, 'call', call)
    assert launcher.main() == 0
    assert len(calls) == 1
    command, kwargs = calls[0]
    assert Path(command[1]).name == 'workspace-session.py'
    assert command[2:] == forwarded
    assert kwargs['cwd'] == repository.resolve()


def test_invalid_mode(tmp_path):
    (tmp_path / 'modustro-source-repository.yml').touch()
    result = subprocess.run([sys.executable, '-m', bootstrap.__name__,
                             '--repository', str(tmp_path), '--plan-only'],
                            capture_output=True, text=True,
                            env=dict(os.environ, MODUSTRO_BOOTSTRAP_DEPENDENCY_MODE='invalid'))
    assert result.returncode == 2
    assert 'Invalid dependency mode' in result.stderr


def test_upload_validates_entire_manifest(tmp_path, monkeypatch):
    import runpy
    import pytest
    engine = Path(bootstrap.__file__).parent / 'engine'
    uploader = runpy.run_path(str(engine / 'upload_cloudsmith.py'))
    maven = tmp_path / 'maven.tsv'
    wheels = tmp_path / 'python.tsv'
    maven.write_text('')
    wheel = tmp_path / 'valid.whl'
    sdist = tmp_path / 'valid.tar.gz'
    wheel.write_bytes(b'wheel')
    sdist.write_bytes(b'sdist')
    wheels.write_text(f'{wheel}\t{sdist}\nmissing.whl\tmissing.tar.gz\n')
    monkeypatch.setenv('ALGITES_CLOUDSMITH_SESSION', '1')
    calls = []
    monkeypatch.setattr(subprocess, 'run', lambda *args, **kwargs: calls.append(args))
    with pytest.raises(ValueError):
        uploader['main']('owner/maven', maven, 'owner/python', wheels)
    assert not calls


def _build_typed_python_distribution(tmp_path, monkeypatch):
    import runpy
    import tarfile
    import zipfile
    engine = Path(bootstrap.__file__).parent / 'engine'
    prepare = runpy.run_path(str(engine / 'prepare.py'))
    repository = tmp_path / 'repository'
    artifact = repository / 'fixture'
    files = {
        'python/fixture_ns/owned/api.py': 'def value() -> int: return 1\n',
        'python.gen/fixture_ns/generated/model.py': 'value: int = 2\n',
        'python/fixture_ns/stubs/api.pyi': 'def value() -> int: ...\n',
        'python/fixture_ns/explicit/api.py': 'value: int = 3\n',
        'python/fixture_ns/explicit/py.typed': 'partial\n',
        'python/fixture_ns/owned/resources/data.json': '{}',
        'python/standalone.py': 'value = 4\n',
    }
    for relative, content in files.items():
        path = artifact / 'src/product' / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
    monkeypatch.setitem(prepare['stage_one_python'].__globals__, 'python_source_dirs',
                        lambda *_: ('src/product/python', 'src/product/python.gen'))
    record = dict(artifactId='typed-fixture', path='fixture', python=True,
                  pythonName='typed-fixture', description='Typed fixture',
                  pythonRequires='>=3.11', pythonDependencies=[])
    work = tmp_path / 'work'
    prepare['package_python'](repository, work, [record], '1.0', sys.executable)
    wheel, sdist = map(Path, (work / 'python-packages.tsv').read_text().strip().split('\t'))
    expected = {f'fixture_ns/{name}/py.typed' for name in
                ('owned', 'generated', 'stubs', 'explicit')}
    with zipfile.ZipFile(wheel) as archive:
        assert {name for name in archive.namelist() if name.endswith('py.typed')} == expected
        assert archive.read('fixture_ns/explicit/py.typed') == b'partial\n'
    with tarfile.open(sdist) as archive:
        assert {name.split('/src/', 1)[1] for name in archive.getnames()
                if name.endswith('/py.typed')} == expected
    assert list(artifact.rglob('py.typed')) == [artifact / 'src/product/python/fixture_ns/explicit/py.typed']
    return wheel


def test_typed_python_distribution(tmp_path, monkeypatch):
    _build_typed_python_distribution(tmp_path, monkeypatch)


def test_mypy_installed_typed_distribution(tmp_path, monkeypatch):
    import importlib.util
    import pytest
    if importlib.util.find_spec('mypy') is None:
        pytest.skip('mypy is not installed')
    wheel = _build_typed_python_distribution(tmp_path, monkeypatch)
    # Install into an isolated environment, then let mypy discover the wheel
    # through that interpreter's site-packages, not through MYPYPATH.
    environment = tmp_path / 'venv'
    subprocess.run([sys.executable, '-m', 'venv', str(environment)], check=True)
    python = environment / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    subprocess.run([str(python), '-m', 'pip', 'install', '--no-index', '--no-deps', str(wheel)], check=True)
    consumer = tmp_path / 'consumer.py'
    consumer.write_text('from fixture_ns.owned.api import value\nresult: int = value()\n')
    env = dict(os.environ)
    env.pop('MYPYPATH', None)
    env.pop('PYTHONPATH', None)
    command = [sys.executable, '-m', 'mypy', '--no-incremental', '--python-executable', str(python), str(consumer)]
    good = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True)
    assert good.returncode == 0, good.stdout + good.stderr
    consumer.write_text('from fixture_ns.owned.api import value\nresult: str = value()\n')
    bad = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True)
    assert bad.returncode == 1, bad.stdout + bad.stderr
    assert '[assignment]' in bad.stdout


def test_gradle_parallel_policy(monkeypatch, tmp_path):
    import pytest
    engine = Path(bootstrap.__file__).parent / 'engine'
    monkeypatch.syspath_prepend(str(engine))
    from runtime import gradle_command, gradle_parallel_flags

    assert gradle_parallel_flags({}) == ['--parallel', '--max-workers', '8']
    env = {'MODUSTRO_BOOTSTRAP_GRADLE_PARALLEL': '0',
           'MODUSTRO_BOOTSTRAP_GRADLE_MAX_WORKERS': '12',
           'MODUSTRO_GRADLE_EXECUTABLE': 'custom-gradle'}
    assert gradle_command(tmp_path, env) == [
        'custom-gradle', '--no-parallel', '--max-workers', '12']
    for value in ('0', '-1', 'auto', ''):
        with pytest.raises(ValueError):
            gradle_parallel_flags({'MODUSTRO_BOOTSTRAP_GRADLE_MAX_WORKERS': value})
    with pytest.raises(ValueError):
        gradle_parallel_flags({'MODUSTRO_BOOTSTRAP_GRADLE_PARALLEL': 'yes'})


def test_resume_final_manifests(tmp_path, monkeypatch):
    import json
    import runpy
    import pytest
    from types import SimpleNamespace
    engine = Path(bootstrap.__file__).parent / 'engine'
    monkeypatch.syspath_prepend(str(engine))
    session = runpy.run_path(str(engine / 'workspace-session.py'))
    repo = tmp_path / 'repo'
    repo.mkdir()
    batch = session['Batch'](repo, ('fixture',))
    seed = session['Batch'](repo, ('fixture',), True)
    output = tmp_path / '002-repo'
    output.mkdir()
    native = tmp_path / 'native'
    native.mkdir()
    (output / 'native-build-root.txt').write_text(str(native))
    (native / 'artifacts.json').write_text(json.dumps([
        dict(artifactId='fixture', java=False, python=False)]))
    (output / 'packages.tsv').touch()
    (output / 'python-packages.tsv').touch()
    available = {'fixture': SimpleNamespace()}
    assert session['existing_manifests']([seed, batch], available, tmp_path) == [(batch, output)]
    (native / 'artifacts.json').write_text('[]')
    with pytest.raises(ValueError, match='plan differs'):
        session['existing_manifests']([seed, batch], available, tmp_path)
