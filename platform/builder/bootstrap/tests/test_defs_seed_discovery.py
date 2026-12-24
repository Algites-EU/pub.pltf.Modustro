"""Regression tests for the shared bootstrap, independent of Codegen installation."""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_sources import _applicable_artifacts, generate
from clean_generated import clean


def _artifact(root, name, seed=True):
    artifact = root / name
    source = artifact / 'src/product'
    (source / 'jsondefs').mkdir(parents=True)
    (source / 'jsondefs/test.json').write_text('{}')
    (artifact / 'modustro-artifact.yml').write_text(
        'Artifact:\n  TechnologyKinds:\n    Items:\n    - TechnologyKind: java\n    - TechnologyKind: python\n')
    if seed:
        (source / 'java.gen.boot').mkdir()
        (source / 'java.gen.boot/Seed.java').write_text('seed')
    return artifact


def test_clean_checkout(tmp_path, monkeypatch):
    monkeypatch.delenv('MODUSTRO_BOOTSTRAP_SESSION_ARTIFACT_PATHS', raising=False)
    artifact = _artifact(tmp_path, 'model')
    _artifact(tmp_path, 'validation', False)
    assert _applicable_artifacts(tmp_path, tmp_path) == {
        (artifact, 'product'): (['java', 'python'], ['jsondefs'])}
    source = artifact / 'src/product'
    assert (source / 'java.gen').is_dir()
    assert (source / 'python.gen').is_dir()
    clean(tmp_path, tmp_path)
    assert (source / 'java.gen.boot/Seed.java').read_text() == 'seed'


def test_session_selection(tmp_path, monkeypatch):
    artifact = _artifact(tmp_path, 'selected')
    other = _artifact(tmp_path, 'other')
    monkeypatch.setenv('MODUSTRO_BOOTSTRAP_SESSION_ARTIFACT_PATHS', json.dumps(['selected']))
    assert set(_applicable_artifacts(tmp_path, tmp_path)) == {(artifact, 'product')}
    assert not (other / 'src/product/java.gen').exists()


def test_missing_seeded_output_fails(tmp_path, monkeypatch):
    import generate_sources as module
    monkeypatch.delenv('MODUSTRO_BOOTSTRAP_SESSION_ARTIFACT_PATHS', raising=False)
    _artifact(tmp_path, 'model')
    monkeypatch.setattr(module, '_load_codegen', lambda *args: lambda args: 0)
    monkeypatch.setattr(module, '_native_settings_owner', lambda *args: tmp_path)
    monkeypatch.setattr(module, '_qualified_defs_arguments', lambda *args: [])
    with pytest.raises(RuntimeError, match='seeded output'):
        generate(tmp_path, tmp_path, tmp_path / 'output')


def test_python_contract_discovery_recognizes_decorated_defs(tmp_path):
    from generate_sources import _python_contract_source

    contract = tmp_path / 'contract.py'
    contract.write_text(
        '@AIcdDataObject(description="Example")\n'
        'class Contract(AIiDataObject):\n'
        '    pass\n')
    assert _python_contract_source(contract)
    contract.write_text(
        'class Contract(AIiDataObject):\n'
        '    __data_object__ = AIcdDataObject()\n')
    assert _python_contract_source(contract)
    contract.write_text(
        '"""Generated mutable contract for Example."""\n'
        '@AIcdDataObject()\n'
        'class Mutable(Contract):\n'
        '    pass\n')
    assert not _python_contract_source(contract)
    contract.write_text('class Unrelated:\n    pass\n')
    assert not _python_contract_source(contract)


@pytest.mark.parametrize('seed_phase', ['0', '1'])
def test_python_source_selection_is_artifact_local(tmp_path, monkeypatch, seed_phase):
    from generate_sources import _add_source_paths
    import importlib

    monkeypatch.setattr(sys, 'path', list(sys.path))
    monkeypatch.setenv('MODUSTRO_BOOTSTRAP_SDO_ABI_SEED', seed_phase)
    for artifact, module in [('compiler', 'bootstrap_test_compiler'),
                             ('diagnostics', 'bootstrap_test_diagnostics')]:
        for suffix, value in [('python.gen', 'final'), ('python.gen.boot', 'seed')]:
            source = tmp_path / artifact / 'src/product' / suffix
            source.mkdir(parents=True)
            (source / (module + '.py')).write_text(f'origin = {value!r}\n')
    try:
        # Initially both artifacts must use the seed, even during a final batch.
        monkeypatch.setenv('MODUSTRO_BOOTSTRAP_SESSION_FINAL_ARTIFACT_PATHS', '[]')
        for artifact in (tmp_path / 'compiler', tmp_path / 'diagnostics'):
            _add_source_paths(artifact)
        assert importlib.import_module('bootstrap_test_compiler').origin == 'seed'
        assert importlib.import_module('bootstrap_test_diagnostics').origin == 'seed'
        # Simulate the new process for a later batch.
        sys.modules.pop('bootstrap_test_compiler')
        sys.modules.pop('bootstrap_test_diagnostics')
        sys.path[:] = [path for path in sys.path if not path.startswith(str(tmp_path))]
        monkeypatch.setenv('MODUSTRO_BOOTSTRAP_SESSION_FINAL_ARTIFACT_PATHS',
                           json.dumps([str(tmp_path / 'diagnostics')]))
        for artifact in (tmp_path / 'compiler', tmp_path / 'diagnostics'):
            _add_source_paths(artifact)
        assert importlib.import_module('bootstrap_test_compiler').origin == 'seed'
        assert importlib.import_module('bootstrap_test_diagnostics').origin == 'final'
        assert str(tmp_path / 'compiler/src/product/python.gen') not in sys.path
        assert str(tmp_path / 'diagnostics/src/product/python.gen.boot') not in sys.path
    finally:
        sys.modules.pop('bootstrap_test_compiler', None)
        sys.modules.pop('bootstrap_test_diagnostics', None)


def test_session_final_state_excludes_seeds(tmp_path, monkeypatch):
    import importlib.util
    from types import SimpleNamespace

    path = Path(__file__).resolve().parents[1] / 'workspace-session.py'
    spec = importlib.util.spec_from_file_location('bootstrap_test_session', path)
    session = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, session)
    spec.loader.exec_module(session)
    repo = tmp_path / 'repository'
    repo.mkdir()
    work = tmp_path / 'work'
    work.mkdir()
    available = {name: SimpleNamespace(repository=repo, relative=Path(name), group='group')
                 for name in ('compiler', 'diagnostics')}
    batches = [session.Batch(repo, ('compiler',), True),
               session.Batch(repo, ('diagnostics',)),
               session.Batch(repo, ('compiler',))]
    states = []

    def run(command, *, env, cwd):
        if Path(command[1]).name == 'bootstrap.sh':
            states.append(json.loads(env['MODUSTRO_BOOTSTRAP_SESSION_FINAL_ARTIFACT_PATHS']))

    monkeypatch.setenv('MODUSTRO_BOOTSTRAP_SESSION_FINAL_ARTIFACT_PATHS', '["stale"]')
    monkeypatch.setattr(session, 'run', run)
    monkeypatch.setattr(session.graph, 'compiler_bootstraps', lambda available: ())
    session.execute(batches, available, [repo], work, False, skip_tests=True)
    assert states == [[], [], [str(repo / 'diagnostics')]]


def test_runtime_source_paths_exclude_unrelated_artifacts(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from generate_sources import _runtime_source_artifacts, _add_source_paths, _CODEGEN_MODULE
    import importlib.util

    monkeypatch.setattr(sys, 'path', list(sys.path))
    root_id = 'pub.tool.General_generators.code.defscodegen.cli'
    available = {}
    for identifier, relative, dependencies in [(root_id, 'compiler', [('dependency', '', {})]),
                                                ('dependency', 'dependency', []),
                                                ('unrelated', 'unrelated', [])]:
        available[identifier] = SimpleNamespace(repository=tmp_path, relative=Path(relative),
                                                dependencies=dependencies)
        source = tmp_path / relative / 'src/product/config'
        source.mkdir(parents=True)
        (source / f'bootstrap_isolation_{relative}.py').write_text('value = 1')
    for item in _runtime_source_artifacts(available, _CODEGEN_MODULE):
        _add_source_paths(item.repository / item.relative)
    assert importlib.util.find_spec('bootstrap_isolation_compiler') is not None
    assert importlib.util.find_spec('bootstrap_isolation_dependency') is not None
    assert importlib.util.find_spec('bootstrap_isolation_unrelated') is None


def test_sdo_dependency_paths_include_current_contract_types(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from generate_sources import _sdo_dependency_paths
    import importlib.util

    monkeypatch.setenv('MODUSTRO_BOOTSTRAP_SESSION_FINAL_ARTIFACT_PATHS', '[]')
    monkeypatch.setattr(sys, 'path', list(sys.path))
    owner = tmp_path / 'owner'
    dependency = tmp_path / 'dependency'
    available = {
        'owner': SimpleNamespace(identifier='owner', repository=tmp_path,
                                 relative=Path('owner'), dependencies=[('dependency', '', {})]),
        'dependency': SimpleNamespace(identifier='dependency', repository=tmp_path,
                                      relative=Path('dependency'), dependencies=[]),
    }
    for artifact in (owner, dependency):
        for kind in ('python', 'python.extgen', 'python.gen', 'python.gen.boot', 'config'):
            source = artifact / 'src/product' / kind
            source.mkdir(parents=True)
            (source / ('b43_' + artifact.name + '_' + kind.replace('.', '_') + '.py')).write_text('value = 1')
    for path in _sdo_dependency_paths(available, owner):
        sys.path.insert(0, str(path))
    for kind in ('python', 'python_extgen', 'python_gen'):
        assert importlib.util.find_spec('b43_owner_' + kind) is not None
    assert importlib.util.find_spec('b43_owner_python_gen_boot') is None
    assert importlib.util.find_spec('b43_owner_config') is None
    assert importlib.util.find_spec('b43_dependency_python_gen_boot') is not None
    assert importlib.util.find_spec('b43_dependency_python_gen') is None


def test_dynamic_abi_seed_plan(tmp_path, monkeypatch):
    import importlib.util

    path = Path(__file__).resolve().parents[1] / 'workspace-session.py'
    spec = importlib.util.spec_from_file_location('bootstrap_dynamic_seed_session', path)
    session = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, session)
    spec.loader.exec_module(session)
    graph = session.graph
    repo = tmp_path / 'repository'
    repo.mkdir()
    policy = tmp_path / 'policy.yml'
    policy.write_text('SourceCompilerBootstraps:\n- CliArtifactId: compiler\n'
                      '  RuntimeArtifactIds: [runtime]\n')
    monkeypatch.setattr(graph, 'policy_path', lambda repository: policy)

    available = {}
    for name, dependencies in (
        ('java-seed', ()),
        ('python-seed', ('java-seed',)),
        ('file-not-seed', ()),
        ('develop-not-seed', ()),
        ('compiler', ('python-seed', 'file-not-seed', 'develop-not-seed')),
        ('runtime', ('runtime-seed',)),
        ('runtime-seed', ()),
        ('unrelated', ()),
    ):
        artifact = _artifact(repo, name, False)
        available[name] = graph.Artifact(
            repo, artifact.relative_to(repo), name, 'test', '1.1',
            frozenset({'java', 'python'}),
            tuple((dep, 'test', {}) for dep in dependencies))
    for name, relative in (
        ('java-seed', 'src/product/java.gen.boot'),
        ('runtime-seed', 'src/product/java.gen.boot'),
        ('unrelated', 'src/product/python.gen.boot'),
        ('develop-not-seed', 'src/develop/java.gen.boot'),
    ):
        (repo / name / relative).mkdir(parents=True)
    (repo / 'file-not-seed/src/product/java.gen.boot').touch()

    def builds():
        batches = session.plan([repo], available)
        return [(identifier, batch.seed) for batch in batches for identifier in batch.artifacts]

    assert {name for name, seed in builds() if seed} == {'java-seed', 'runtime-seed'}
    (repo / 'python-seed/src/product/python.gen.boot').mkdir()
    entries = builds()
    assert {name for name, seed in entries if seed} == {
        'java-seed', 'python-seed', 'runtime-seed'}
    assert entries.index(('java-seed', True)) < entries.index(('python-seed', True))
    assert entries.index(('python-seed', True)) < entries.index(('compiler', False))
    assert entries.index(('compiler', False)) < entries.index(('python-seed', False))
    assert entries.index(('java-seed', False)) < entries.index(('python-seed', False))
    assert entries.index(('runtime', False)) < entries.index(('runtime-seed', False))
    assert sorted(name for name, seed in entries if not seed) == sorted(available)

    # The standalone resolver also rebuilds only the ABI seeds actually used.
    calls = []
    monkeypatch.setattr(graph, 'build_prerequisite',
                        lambda artifact, **flags: calls.append((artifact.identifier, flags)))
    program, = graph.compiler_bootstraps(available)
    final, seeds = graph.prepare_compiler(program, available)
    assert not seeds
    assert final == {'java-seed', 'python-seed', 'file-not-seed', 'develop-not-seed', 'compiler'}
    assert [(name, flags) for name, flags in calls if flags.get('finalize_seed')] == [
        ('java-seed', {'finalize_seed': True}), ('python-seed', {'finalize_seed': True})]
