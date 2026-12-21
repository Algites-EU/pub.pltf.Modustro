"""Capabilities stay local to the build host and survive session staging."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

import yaml
import eu.algites.pltf.modustro.builder.tool.bootstrap as bootstrap

ENGINE = Path(bootstrap.__file__).parent / 'engine'
PREFIX = 'techenv:java:'
AGGREGATE = PREFIX + 'gradle_plugin_development'
KOTLIN = PREFIX + 'kotlin_compilation'
DETAILS = {PREFIX + name for name in (
    'gradle_api', 'gradle_testkit', 'gradle_local_groovy', 'gradle_plugin_test_metadata',
)}


def item(capability, scalar=False):
    return {'ArtifactId': capability, 'Usages': [capability if scalar else {
        'TechnologyEnvironmentUsage': capability}]}


def descriptor(*items):
    return {'Artifact': {'TechnologyKindIds': ['java']},
            'Dependencies': [{'DependencyKind': 'techenv', 'Items': list(items)}]}


def test_environment_capabilities():
    capabilities = runpy.run_path(str(ENGINE / 'prepare.py'))['environment_capabilities']
    assert capabilities({}, ['java']) == set()
    assert capabilities(descriptor(item(KOTLIN, True)), ['java']) == {KOTLIN}
    for detail in DETAILS:
        assert capabilities(descriptor(item(detail)), ['java']) == {detail}
    assert capabilities(descriptor(item(AGGREGATE), item(KOTLIN)), ['java']) == (
        DETAILS | {AGGREGATE, KOTLIN})
    assert capabilities(descriptor(item(AGGREGATE), *(item(x) for x in DETAILS)),
                        ['java']) == DETAILS | {AGGREGATE}
    invalid = [
        (descriptor(item(AGGREGATE), item(AGGREGATE)), ['java']),
        (descriptor(item(PREFIX + 'unknown')), ['java']),
        (descriptor(item(AGGREGATE)), ['python']),
        (descriptor(dict(item(AGGREGATE), GroupId='invalid')), ['java']),
        (descriptor(dict(item(AGGREGATE), Usages=[{'TechnologyEnvironmentUsage': KOTLIN}])), ['java']),
        (descriptor(dict(item(AGGREGATE), Usages=[{'TechnologyEnvironmentUsage': AGGREGATE, 'Invalid': True}])), ['java']),
        ({'DependencyConstraints': [{'DependencyKind': 'techenv', 'Items': [item(AGGREGATE)]}]}, ['java']),
        ({'Dependencies': [{'DependencyKind': 'java', 'Items': [item(AGGREGATE)]}]}, ['java']),
    ]
    for document, kinds in invalid:
        try:
            capabilities(document, kinds)
        except ValueError:
            pass
        else:
            raise AssertionError(f'Accepted invalid capability: {document}')


def test_native_and_verification_capabilities(tmp_path):
    prepare = runpy.run_path(str(ENGINE / 'prepare.py'))
    verification = runpy.run_path(str(ENGINE / 'workspace-verification.py'))
    repo = tmp_path / 'repo'
    repo.mkdir()
    (repo / 'modustro-source-repository.yml').write_text(
        'SourceRepository: {Id: pub.test}\nGroupId: eu.test\n')
    for name, dependencies in (
        ('aggregate', [item(AGGREGATE), item(KOTLIN)]),
        ('details', [item(PREFIX + 'gradle_api')]),
        ('ordinary', []),
    ):
        artifact = repo / name
        sources = artifact / 'src/develop/java'
        sources.mkdir(parents=True)
        (sources / 'Test.java').write_text('class Test {}')
        (artifact / 'modustro-artifact.yml').write_text(yaml.safe_dump(descriptor(*dependencies)))
    output = tmp_path / 'native'
    output.mkdir()
    records = prepare['module_records'](repo, '1.0', '1.0')
    expected = {'aggregate': DETAILS | {AGGREGATE, KOTLIN},
                'details': {PREFIX + 'gradle_api'}, 'ordinary': set()}
    assert {r['path']: set(r['technologyEnvironmentCapabilities']) for r in records} == expected
    assert all(not r['dependencies'] for r in records)
    prepare['stage_gradle'](repo, output, records, '1.0')
    native = json.loads((output / 'gradle/modules.json').read_text())
    assert {r['path']: set(r['technologyEnvironmentCapabilities']) for r in native} == expected
    build = (output / 'gradle/build.gradle').read_text()
    assert "if (gradlePluginDevelopment) {" in build
    assert "apply plugin: 'java-gradle-plugin'" in build
    assert "gradlePlugin.automatedPublishing = false" in build
    assert 'compileOnly gradleApi()' in build
    assert 'testImplementation gradleTestKit()' in build
    assert 'compileOnly localGroovy()' in build
    assert 'PluginUnderTestMetadata' in build

    # Exercise the actual final-session manifest -> verification config flow.
    (output / 'artifacts.json').write_text(json.dumps(records))
    (output / 'native-build-root.txt').write_text(str(output))
    (output / 'python-packages.tsv').touch()
    available = {r['artifactId']: SimpleNamespace(repository=repo, relative=Path(r['path']),
                 group=r['groupId'], version='1.0', identifier=r['artifactId'])
                 for r in records}
    batch = SimpleNamespace(artifacts=list(available))
    session = tmp_path / 'session'
    runtime = SimpleNamespace(gradle_command=lambda *_: ['gradle'])
    with patch.dict(sys.modules, {'runtime': runtime}), patch.object(
            subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as gradle:
        verification['verify']([(batch, output)], available, session, {})
        assert gradle.call_count == 1
    stage = session / 'verification' / repo.name
    configs = json.loads((stage / 'verification.json').read_text())
    assert {Path(c['directory']).name: set(c['technologyEnvironmentCapabilities'])
            for c in configs} == expected
    assert all(not c['javaDependencies'] for c in configs)
    test_build = (stage / 'build.gradle').read_text()
    assert "apply plugin: 'java-gradle-plugin'" not in test_build
    assert 'testImplementation gradleApi()' in test_build
    assert 'testImplementation gradleTestKit()' in test_build
    assert 'testImplementation localGroovy()' in test_build
    assert '[config.gav] + config.productRuntime' in test_build
    assert 'pluginClasspath.from(pluginRuntime)' in test_build
    assert 'sourceSets.test.runtimeClasspath += files(metadata)' in test_build
