"""Variant inheritance, native coordinates and source dependency selection."""
from pathlib import Path
import runpy

import yaml
import eu.algites.pltf.modustro.builder.tool.bootstrap as bootstrap

ENGINE = Path(bootstrap.__file__).parent / 'engine'


def write(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(document))


def fixture(repo):
    write(repo / 'modustro-source-repository.yml', {
        'SourceRepository': {'Id': 'pub.test', 'VariantId': 'jvm17'},
        'GroupId': 'eu.test', 'Version': {'ReleaseLineVersion': '1', 'Revision': 1}})
    write(repo / 'nested/modustro-artifact-set.yml', {'ArtifactSet': {'VariantId': 'jvm21'}})
    write(repo / 'nested/clear/modustro-artifact-set.yml', {'ArtifactSet': {'VariantId': None}})
    for path, extra in [('api', {}), ('nested/api', {}), ('nested/clear/api', {}),
                        ('override', {'VariantId': 'android'}), ('client', {})]:
        write(repo / path / 'modustro-artifact.yml',
              {'Artifact': {'TechnologyKinds': ['java', 'python'], **extra}})
    write(repo / 'client/modustro-artifact.yml', {
        'Artifact': {'TechnologyKinds': ['java', 'python']},
        'Dependencies': [{'DependencyKind': 'modustro', 'Items': [
            {'ArtifactId': 'pub.test_api', 'VariantId': 'jvm17', 'Usages': ['product_api']},
            {'ArtifactId': 'pub.external_api', 'VariantId': 'jvm21', 'GroupId': 'org.example',
             'VersionRequirement': {'Exact': '2.0'}, 'Usages': ['product_api']}
        ]}]})


def test_native_variant_coordinates(tmp_path):
    fixture(tmp_path)
    prepare = runpy.run_path(str(ENGINE / 'prepare.py'))
    records = {r['path']: r for r in prepare['module_records'](tmp_path, '1.1', '1.1')}
    assert records['api']['artifactId'] == 'pub.test_api-jvm17'
    assert records['nested/api']['artifactId'] == 'pub.test_nested.api-jvm21'
    assert records['nested/clear/api']['artifactId'] == 'pub.test_nested.clear.api'
    assert records['override']['variantId'] == 'android'
    assert records['api']['pythonName'] == 'eu-test-pub-test-api-jvm17'
    client = records['client']
    assert client['dependencies'][0]['artifactId'] == 'pub.test_api-jvm17'
    assert client['dependencies'][1]['coordinate'] == 'org.example:pub.external_api-jvm21:2.0'
    assert 'org-example-pub-external-api-jvm21==2.0' in client['pythonDependencies']
    selected = prepare['restrict_to_selection']([client], '1.1', '1.1')
    assert selected[0]['dependencies'][0]['coordinate'] == 'eu.test:pub.test_api-jvm17:1.1'


def test_source_variant_resolution(tmp_path):
    fixture(tmp_path)
    external = tmp_path.parent / (tmp_path.name + '-external')
    write(external / 'modustro-source-repository.yml', {
        'SourceRepository': {'Id': 'pub.external', 'VariantId': 'jvm21'},
        'GroupId': 'org.example', 'Version': {'ReleaseLineVersion': '2', 'Revision': 0}})
    write(external / 'api/modustro-artifact.yml', {'Artifact': {'TechnologyKinds': ['java', 'python']}})
    graph = runpy.run_path(str(ENGINE / 'source-dependencies.py'))
    available = graph['catalog']([tmp_path, external])
    ordered, _ = graph['resolve'](tmp_path, tmp_path / 'client', available)
    assert {a.identifier for a in ordered} == {'pub.test_api-jvm17', 'pub.external_api-jvm21'}
    # Missing variant does not select the inherited variant.
    client = tmp_path / 'client/modustro-artifact.yml'
    doc = yaml.safe_load(client.read_text())
    del doc['Dependencies'][0]['Items'][0]['VariantId']
    write(client, doc)
    available = graph['catalog']([tmp_path, external])
    try:
        graph['resolve'](tmp_path, tmp_path / 'client', available)
    except ValueError as exc:
        assert 'missing Modustro source dependency' in str(exc)
    else:
        raise AssertionError('Accepted dependency without the required variant')


def test_native_variant_collision(tmp_path):
    fixture(tmp_path)
    write(tmp_path / 'api-jvm17/modustro-artifact.yml',
          {'Artifact': {'TechnologyKinds': ['java'], 'VariantId': None}})
    prepare = runpy.run_path(str(ENGINE / 'prepare.py'))
    try:
        prepare['module_records'](tmp_path, '1.1', '1.1')
    except ValueError as exc:
        assert 'collision' in str(exc)
    else:
        raise AssertionError('Accepted ambiguous native artifact coordinate')


def test_source_compiler_policy_uses_canonical_artifact_ids(tmp_path):
    fixture(tmp_path)
    write(tmp_path / 'devops/bootstrap/bootstrap-specializations.yml', {
        'SourceCompilerBootstraps': [{
            'CliArtifactId': 'pub.test_client',
            'SeedArtifactIds': ['pub.test_api'],
            'TriggerArtifactIds': ['pub.test_nested.api'],
            'RebuildAfterCliArtifactIds': ['pub.test_api'],
        }]})
    graph = runpy.run_path(str(ENGINE / 'source-dependencies.py'))
    available = graph['catalog']([tmp_path])
    program, = graph['compiler_bootstraps'](available)
    assert program.cli.identifier == 'pub.test_client-jvm17'
    assert program.seed_ids == {'pub.test_api-jvm17'}
    assert program.trigger_ids == {'pub.test_nested.api-jvm21'}
    assert program.rebuild_ids == ('pub.test_api-jvm17',)
