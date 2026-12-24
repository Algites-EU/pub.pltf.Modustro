"""Verify upload order and shared authentication without contacting Cloudsmith."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile


HERE = Path(__file__).resolve().parents[1]


def load_session():
    spec = importlib.util.spec_from_file_location('bootstrap_upload_session_test', HERE / 'workspace-session.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class TestCloudsmithUpload(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.log = self.root / 'calls.jsonl'
        executable = self.root / 'algites-cloudsmith'
        executable.write_text(f'#!{sys.executable}\n' + '''
import json, os, sys
args = sys.argv[1:]
with open(os.environ['TEST_UPLOAD_LOG'], 'a') as log:
    log.write(json.dumps(args) + '\\n')
if args[:2] == ['--session', '--']:
    os.environ['ALGITES_CLOUDSMITH_SESSION'] = '1'
    os.execvp(args[2], args[2:])
if os.environ.get('ALGITES_CLOUDSMITH_SESSION') != '1':
    sys.exit(3)
''')
        executable.chmod(0o755)
        self.env = dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ['PATH'],
                        TEST_UPLOAD_LOG=str(self.log), ALGITES_PYTHON_EXECUTABLE=sys.executable)
        self.env.pop('ALGITES_CLOUDSMITH_SESSION', None)

    def publication(self, repo_name, records):
        repo = self.root / repo_name
        repo.mkdir()
        output = repo / 'upload'
        output.mkdir()
        java, python = [], []
        for record in records:
            name = record['artifactId']
            if record['java']:
                paths = []
                for suffix in ('.jar', '.pom', '.module', '-sources.jar'):
                    file = output / (name + '-1.1' + suffix)
                    file.write_text(f'<project><groupId>{record["groupId"]}</groupId>'
                                    f'<artifactId>{name}</artifactId><version>1.1</version></project>'
                                    if suffix == '.pom' else 'content')
                    paths.append(str(file))
                java.append('\t'.join(paths))
            if record['python']:
                name = record['pythonName'].replace('-', '_')
                wheel = output / f'{name}-1.1-py3-none-any.whl'
                sdist = output / f'{name}-1.1.tar.gz'
                with zipfile.ZipFile(wheel, 'w') as archive:
                    archive.writestr(f'{name}-1.1.dist-info/METADATA',
                                     f'Name: {name}\nVersion: 1.1\n')
                sdist.write_text('content')
                python.append(f'{wheel}\t{sdist}')
        # The technology manifests need not have the same order as the records.
        (output / 'packages.tsv').write_text('\n'.join(reversed(java)) + '\n')
        (output / 'python-packages.tsv').write_text('\n'.join(reversed(python)) + '\n')
        (output / 'artifacts.json').write_text(json.dumps(records))
        return repo, output

    def records(self, name, java=True, python=True):
        return {'artifactId': name, 'groupId': 'example', 'java': java,
                'python': python, 'pythonName': 'different-prefix-' + name}

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_artifact_order_and_one_workspace_session(self):
        session = load_session()
        first = self.publication('first', [self.records('a'), self.records('b', python=False),
                                           self.records('c', java=False)])
        second = self.publication('second', [self.records('d')])
        session.upload_repositories([first, second], self.env)
        calls = self.calls()
        self.assertEqual(sum(call[:2] == ['--session', '--'] for call in calls), 1)
        self.assertEqual([(call[1], Path(call[3]).name) for call in calls[1:]], [
            ('maven', 'a-1.1.jar'),
            ('python', 'different_prefix_a-1.1-py3-none-any.whl'),
            ('python', 'different_prefix_a-1.1.tar.gz'),
            ('maven', 'b-1.1.jar'),
            ('python', 'different_prefix_c-1.1-py3-none-any.whl'),
            ('python', 'different_prefix_c-1.1.tar.gz'),
            ('maven', 'd-1.1.jar'),
            ('python', 'different_prefix_d-1.1-py3-none-any.whl'),
            ('python', 'different_prefix_d-1.1.tar.gz'),
        ])

    def test_later_repository_validation_prevents_all_pushes(self):
        session = load_session()
        first = self.publication('first', [self.records('a')])
        second = self.publication('second', [self.records('b')])
        (second[1] / 'python-packages.tsv').write_text('')
        with self.assertRaises(subprocess.CalledProcessError):
            session.upload_repositories([first, second], self.env)
        self.assertEqual(len(self.calls()), 1)
        self.assertEqual(self.calls()[0][:2], ['--session', '--'])

    def test_prepared_selection_precedes_shared_upload(self):
        session = load_session()
        repos = [self.root / name for name in ('first', 'second')]
        for repo, revision in zip(repos, (1, 2)):
            repo.mkdir()
            (repo / 'modustro-source-repository.yml').write_text(
                f'Version:\n  ReleaseLineVersion: 1\n  Revision: {revision}\n  QualifierKind: release\n')
        calls = []
        work = self.root / 'work'
        work.mkdir()
        with patch.object(session, 'run', side_effect=lambda command, **kwargs: calls.append(command)), \
                patch.object(session, 'upload_repositories') as upload:
            session.upload_prepared(repos, work, self.env)
        self.assertEqual([command[-1] for command in calls], ['1.1', '1.2'])
        self.assertTrue(all(Path(command[1]).name == 'upload-prepared.py' for command in calls))
        upload.assert_called_once_with([(repo, work / ('upload-' + repo.name)) for repo in repos], self.env)
