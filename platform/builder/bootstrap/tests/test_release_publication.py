"""Regression tests for local release immutability and ABI seed finalization."""
import hashlib
from contextlib import redirect_stdout
from io import StringIO
import importlib.util
import json
import os
import sys
from types import SimpleNamespace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile


HERE = Path(__file__).resolve().parents[1]
FORCE = 'MODUSTRO_BOOTSTRAP_FORCE_RELEASE_OVERWRITE'
FINALIZE = 'MODUSTRO_BOOTSTRAP_SESSION_FINALIZE_SEED'


def load(filename):
    spec = importlib.util.spec_from_file_location(filename, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


maven = load('bootstrap-maven-stage.py')
python = load('modustro-local-python-repo.py')


class TestReleasePublication(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        env = patch.dict(os.environ, {FORCE: '0', FINALIZE: ''})
        env.start()
        self.addCleanup(env.stop)

    def maven_manifest(self, artifact, version, payload):
        stage = self.root / 'maven-staging' / artifact / version
        stage.mkdir(parents=True, exist_ok=True)
        files = []
        for suffix, content in (
            ('.jar', payload),
            ('.pom', f'<project><groupId>test</groupId><artifactId>{artifact}</artifactId>'
                     f'<version>{version}</version></project>'),
            ('.module', '{"variants":[]}'),
            ('-sources.jar', payload),
        ):
            path = stage / f'{artifact}-{version}{suffix}'
            path.write_text(content)
            files.append(path)
        manifest = self.root / 'maven.json'
        manifest.write_text(json.dumps([{'group': 'test', 'artifact': artifact, 'version': version,
                                         'files': list(map(str, files)),
                                         'sha256': [maven.digest(p) for p in files]}]))
        return manifest

    def python_manifest(self, name, version, payload):
        stage = self.root / 'python-staging'
        stage.mkdir(exist_ok=True)
        wheel = stage / f'{name}-{version}-py3-none-any.whl'
        sdist = stage / f'{name}-{version}.tar.gz'
        with zipfile.ZipFile(wheel, 'w') as archive:
            archive.writestr(f'{name}-{version}.dist-info/METADATA',
                             f'Name: {name}\nVersion: {version}\n')
            archive.writestr('module.py', payload)
        sdist.write_text(payload)
        manifest = stage / 'python-packages.tsv'
        manifest.write_text(f'{wheel}\t{sdist}\n')
        (stage / 'artifacts.json').write_text(json.dumps([
            {'artifactId': 'model', 'python': True, 'pythonName': name}]))
        (stage / 'python-release.txt').write_text(version)
        return manifest, wheel, sdist

    def test_java_release(self):
        local = self.root / 'maven'
        output = self.root / 'published.tsv'
        manifest = self.maven_manifest('model', '1.1', 'old')
        maven.promote(manifest, local, output)
        maven.promote(manifest, local, output)
        target = local / 'test/model/1.1/model-1.1.jar'
        manifest = self.maven_manifest('model', '1.1', 'new')
        with self.assertRaisesRegex(ValueError, 'force-release-overwrite'):
            maven.promote(manifest, local, output)
        self.assertEqual(target.read_text(), 'old')
        with patch.dict(os.environ, {FORCE: '1'}):
            maven.promote(manifest, local, output)
        self.assertEqual(target.read_text(), 'new')
        # A scoped seed replacement needs no force flag.
        manifest = self.maven_manifest('model', '1.1', 'final')
        with patch.dict(os.environ, {FINALIZE: 'other'}):
            with self.assertRaisesRegex(ValueError, 'selected Maven artifact'):
                maven.promote(manifest, local, output)
        with patch.dict(os.environ, {FINALIZE: 'model'}):
            maven.promote(manifest, local, output)
        self.assertEqual(target.read_text(), 'final')
        # Force/finalization do not leak into a later normal release.
        manifest = self.maven_manifest('model', '1.1', 'later')
        with self.assertRaises(ValueError):
            maven.promote(manifest, local, output)
        self.assertEqual(target.read_text(), 'final')

    def test_java_snapshot(self):
        local = self.root / 'maven'
        output = self.root / 'published.tsv'
        maven.promote(self.maven_manifest('model', '1.1-SNAPSHOT', 'old'), local, output)
        maven.promote(self.maven_manifest('model', '1.1-SNAPSHOT', 'new'), local, output)
        self.assertEqual((local / 'test/model/1.1-SNAPSHOT/model-1.1-SNAPSHOT.jar').read_text(), 'new')

    def test_python_release(self):
        local = self.root / 'python'
        manifest, wheel, sdist = self.python_manifest('model_dist', '1.1', 'old')
        python.publish(manifest, local)
        python.publish(manifest, local)
        target = local / 'packages' / wheel.name
        target_sdist = local / 'packages' / sdist.name
        index = local / 'simple/model-dist/index.html'
        prior = target.read_bytes()
        prior_index = index.read_bytes()
        manifest, wheel, sdist = self.python_manifest('model_dist', '1.1', 'new')
        with self.assertRaisesRegex(ValueError, 'force-release-overwrite'):
            python.publish(manifest, local)
        self.assertEqual(target.read_bytes(), prior)
        self.assertEqual(index.read_bytes(), prior_index)
        self.assertEqual(target_sdist.read_text(), 'old')
        with patch.dict(os.environ, {FORCE: '1'}):
            python.publish(manifest, local)
        self.assertEqual(target.read_bytes(), wheel.read_bytes())
        self.assertEqual(target_sdist.read_text(), 'new')
        self.assertIn(hashlib.sha256(wheel.read_bytes()).hexdigest(), index.read_text())
        self.assertIn(hashlib.sha256(sdist.read_bytes()).hexdigest(), index.read_text())
        manifest, wheel, sdist = self.python_manifest('model_dist', '1.1', 'final')
        with patch.dict(os.environ, {FINALIZE: 'other'}):
            with self.assertRaisesRegex(ValueError, 'selected Python artifact'):
                python.publish(manifest, local)
        with patch.dict(os.environ, {FINALIZE: 'model'}):
            python.publish(manifest, local)
        self.assertEqual(target.read_bytes(), wheel.read_bytes())
        self.assertEqual(target_sdist.read_text(), 'final')
        manifest, _, _ = self.python_manifest('model_dist', '1.1', 'later')
        with self.assertRaises(ValueError):
            python.publish(manifest, local)
        self.assertEqual(target_sdist.read_text(), 'final')

    def test_python_snapshot_remains_immutable(self):
        local = self.root / 'python'
        manifest, _, sdist = self.python_manifest('model_dist', '1.1.dev123', 'old')
        python.publish(manifest, local)
        manifest, _, _ = self.python_manifest('model_dist', '1.1.dev123', 'new')
        with patch.dict(os.environ, {FORCE: '1'}):
            with self.assertRaises(ValueError):
                python.publish(manifest, local)
        self.assertEqual((local / 'packages' / sdist.name).read_text(), 'old')

    def test_workspace_scope(self):
        session = load('workspace-session.py')
        repo = self.root / 'repository'
        repo.mkdir()
        work = self.root / 'work'
        work.mkdir()
        available = {name: SimpleNamespace(repository=repo, relative=Path(name), group='test')
                     for name in ('model', 'compiler', 'consumer')}
        batches = [session.Batch(repo, ('model',), True),
                   session.Batch(repo, ('compiler',)),
                   session.Batch(repo, ('model',)),
                   session.Batch(repo, ('consumer',))]
        states = []

        def run(command, *, env, cwd):
            if Path(command[1]).name == 'bootstrap.sh':
                states.append((env.get(FORCE), env.get(FINALIZE)))

        with patch.object(session, 'run', run), \
                patch.object(session.graph, 'compiler_bootstraps', return_value=()), \
                patch.object(session, 'promote_batches'):
            session.execute(batches, available, [repo], work, False, skip_tests=True,
                            force_release_overwrite=True)
        self.assertEqual(states, [('1', None), ('1', None), ('1', 'model'), ('1', None)])

    def test_java_sha_logging_and_preflight(self):
        local = self.root / 'maven'
        output = self.root / 'published.tsv'
        manifest = self.maven_manifest('model', '1.1', 'old')
        maven.promote(manifest, local, output, check_only=True)
        self.assertFalse(local.exists())
        self.assertFalse(output.exists())
        with redirect_stdout(StringIO()) as log:
            maven.promote(manifest, local, output)
        self.assertIn('published=4, skipped=0, overwritten=0', log.getvalue())
        target = local / 'test/model/1.1/model-1.1.jar'
        modified = target.stat().st_mtime_ns
        with redirect_stdout(StringIO()) as log, patch.dict(os.environ, {FORCE: '1'}):
            maven.promote(manifest, local, output)
        self.assertIn('Maven SKIPPED (identical SHA-256)', log.getvalue())
        self.assertIn('published=0, skipped=4, overwritten=0', log.getvalue())
        self.assertEqual(target.stat().st_mtime_ns, modified)
        manifest = self.maven_manifest('model', '1.1', 'new')
        with self.assertRaises(ValueError):
            maven.promote(manifest, local, output, check_only=True)
        with patch.dict(os.environ, {FORCE: '1'}):
            maven.promote(manifest, local, output, check_only=True)
            self.assertEqual(target.read_text(), 'old')
            with redirect_stdout(StringIO()) as log:
                maven.promote(manifest, local, output)
        self.assertIn('Maven OVERWRITTEN (different SHA-256)', log.getvalue())
        self.assertIn('published=0, skipped=2, overwritten=2', log.getvalue())
        self.assertEqual(target.read_text(), 'new')

    def test_python_sha_logging_and_preflight(self):
        local = self.root / 'python'
        manifest, wheel, sdist = self.python_manifest('model_dist', '1.1', 'old')
        python.publish(manifest, local, check_only=True)
        self.assertFalse((local / 'packages').exists())
        self.assertFalse((local / 'simple').exists())
        with redirect_stdout(StringIO()) as log:
            python.publish(manifest, local)
        self.assertIn('published=2, skipped=0, overwritten=0', log.getvalue())
        target = local / 'packages' / wheel.name
        index = local / 'simple/model-dist/index.html'
        prior_index = index.read_bytes()
        modified = target.stat().st_mtime_ns
        with redirect_stdout(StringIO()) as log, patch.dict(os.environ, {FORCE: '1'}):
            python.publish(manifest, local)
        self.assertIn('Python SKIPPED (identical SHA-256)', log.getvalue())
        self.assertIn('published=0, skipped=2, overwritten=0', log.getvalue())
        self.assertEqual(target.stat().st_mtime_ns, modified)
        manifest, wheel, sdist = self.python_manifest('model_dist', '1.1', 'new')
        with self.assertRaises(ValueError):
            python.publish(manifest, local, check_only=True)
        with patch.dict(os.environ, {FORCE: '1'}):
            python.publish(manifest, local, check_only=True)
            self.assertEqual(index.read_bytes(), prior_index)
            self.assertEqual((local / 'packages' / sdist.name).read_text(), 'old')
            with redirect_stdout(StringIO()) as log:
                python.publish(manifest, local)
        self.assertIn('Python OVERWRITTEN (different SHA-256)', log.getvalue())
        self.assertIn('published=0, skipped=0, overwritten=2', log.getvalue())
        self.assertEqual(target.read_bytes(), wheel.read_bytes())
