"""Repository bootstrap, generation and publication orchestration."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import uuid
import yaml
from runtime import HERE, helper, python, gradle_command, FileLock


def env_default(name, value):
    value = os.environ.get(name) or value
    os.environ[name] = str(value)
    return str(value)


def binary_flag(name, default):
    value = env_default(name, default)
    if value not in ('0', '1'):
        raise ValueError(f'Invalid {name}: {value}')
    return value == '1'


def safe_directory(path):
    for part in (path, *path.parents):
        if part.is_symlink():
            raise ValueError(f'Symlinked work directory: {part}')
    path.mkdir(parents=True, exist_ok=True)


def settings(repo):
    import runpy
    return runpy.run_path(str(HERE / 'bootstrap-config.py'))['settings'](repo)


def version(repo):
    data = yaml.safe_load((repo / 'modustro-source-repository.yml').read_text(encoding='utf-8'))['Version']
    kind = str(data.get('QualifierKind', 'release')).lower()
    if kind not in ('snapshot', 'release'):
        raise ValueError(f'Unsupported repository version qualifier: {kind}')
    return os.environ.get('MODUSTRO_BOOTSTRAP_VERSION') or f"{data['ReleaseLineVersion']}.{data['Revision']}" + ('-SNAPSHOT' if kind == 'snapshot' else '')


def upload(config, maven, wheels):
    subprocess.run(['algites-cloudsmith', '--session', '--', python(), str(HERE / 'upload_cloudsmith.py'),
                    os.environ.get('MODUSTRO_BOOTSTRAP_JAVA_CLOUDSMITH_REPO') or config['Publication.Maven'], str(maven),
                    os.environ.get('MODUSTRO_BOOTSTRAP_PYTHON_CLOUDSMITH_REPO') or config['Publication.Python'], str(wheels)], check=True)


def build(repo, root, action, run_id, config):
    os.environ['PYTEST_ADDOPTS'] = (os.environ.get('PYTEST_ADDOPTS', '') + ' -p no:cacheprovider').strip()
    env_default('MODUSTRO_BOOTSTRAP_JAVA_RELEASE', '17')
    env_default('MODUSTRO_BOOTSTRAP_PYTHON_REQUIRES', '>=3.11')
    env_default('MODUSTRO_BOOTSTRAP_REMOTE_MAVEN_URL', config['DependencyResolution.RemoteMavenUrl'])
    env_default('MODUSTRO_BOOTSTRAP_REMOTE_PYTHON_INDEX_URL', config['DependencyResolution.RemotePythonIndexUrl'])
    prepare = binary_flag('MODUSTRO_BOOTSTRAP_PREPARE_ONLY', '0') or action == '--prepare-only'
    refresh = binary_flag('MODUSTRO_BOOTSTRAP_REFRESH_DEPENDENCIES', '0')
    daemon = binary_flag('MODUSTRO_BOOTSTRAP_GRADLE_DAEMON', '1')
    ver = version(repo)
    output = repo / 'build/run/bootstrap' / run_id
    safe_directory(output)
    if any(output.iterdir()):
        raise ValueError(f'Bootstrap output already exists: {output}')
    args = ['--repository', repo, '--output', output, '--version', ver, '--root', root]
    if os.environ.get('MODUSTRO_BOOTSTRAP_PYTHON_VERSION'):
        args += ['--python-version', os.environ['MODUSTRO_BOOTSTRAP_PYTHON_VERSION']]
    helper('prepare.py', 'plan', *args)
    if action == '--plan-only':
        print(f'Bootstrap plan generated in {output}; no build and no upload performed.')
        return
    subprocess.run([python(), '-c', 'import setuptools, wheel'], check=True)
    gradle = gradle_command(repo) + ['--project-dir', str(output / 'gradle'), '--daemon' if daemon else '--no-daemon']
    if refresh:
        gradle.append('--refresh-dependencies')
    env = dict(os.environ, MODUSTRO_BOOTSTRAP_NATIVE_OUTPUT=str(output), MODUSTRO_BOOTSTRAP_NATIVE_VERSION=ver)
    if not json.loads((output / 'gradle/modules.json').read_text()):
        print('No Java modules selected; skipping Java generation and publication.')
    elif os.environ.get('MODUSTRO_BOOTSTRAP_SESSION_ARTIFACT_PATHS') and (output / 'gradle/sdo-legacy.txt').read_text().strip() == 'false':
        subprocess.run(gradle + ['bootstrapSdoJava', 'publishAllPublicationsToBootstrapRepository'], env=dict(env, MODUSTRO_BOOTSTRAP_SOURCE_PHASE='generated'), check=True)
    else:
        subprocess.run(gradle + ['bootstrapSdoJava'], env=dict(env, MODUSTRO_BOOTSTRAP_SOURCE_PHASE='seed'), check=True)
        phase = 'seed' if os.environ.get('MODUSTRO_BOOTSTRAP_SDO_ABI_SEED') == '1' else 'generated'
        subprocess.run(gradle + ['publishAllPublicationsToBootstrapRepository'], env=dict(env, MODUSTRO_BOOTSTRAP_SOURCE_PHASE=phase), check=True)
    helper('prepare.py', 'verify-maven', *args)
    helper('prepare.py', 'package-python', *args, '--python-executable', python())
    maven, wheels = output / 'packages.tsv', output / 'python-packages.tsv'
    local = output / 'local-packages.tsv'
    if maven.read_text().strip():
        manifest = output / 'staged-publications.json'
        helper('bootstrap-maven-stage.py', 'collect-tsv', '--tsv', maven, '--output', manifest)
        helper('bootstrap-maven-stage.py', 'promote', '--manifest', manifest, '--output', local)
        helper('bootstrap-maven-stage.py', 'verify-gradle', '--manifest', local, '--gradle', gradle[0], '--work', output / 'local-gradle-verification')
    else:
        local.touch()
    helper('modustro-local-python-repo.py', 'publish', '--manifest', wheels)
    destination = Path(os.environ.get('MODUSTRO_BOOTSTRAP_OUTPUT_DIR') or output)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'native-build-root.txt').write_text(str(output) + '\n', encoding='utf-8')
    for source, name in [(local, 'packages.tsv'), (wheels, 'python-packages.tsv'), (output / 'python-release.txt', 'python-release.txt')]:
        target = destination / name
        if source.resolve() != target.resolve():
            shutil.copyfile(source, target)
    if not prepare:
        upload(config, local, wheels)
    else:
        print('Preparation complete. No Cloudsmith upload performed.')


def main(repo, argv):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    for action in ('--plan-only', '--prepare-only', '--upload', '--upload-prepared'):
        actions.add_argument(action, dest='action', action='store_const', const=action)
    parser.set_defaults(action='--upload')
    parser.add_argument('--root', default='.')
    parser.add_argument('--codegen-validate-one-input-at-a-time-only', choices=['true', 'false'])
    args = parser.parse_args(argv)
    policy = args.codegen_validate_one_input_at_a_time_only or env_default('MODUSTRO_CODEGEN_VALIDATE_ONE_INPUT_AT_A_TIME_ONLY', 'false')
    if policy not in ('true', 'false'):
        raise ValueError('Invalid Codegen validation policy')
    mode = env_default('MODUSTRO_BOOTSTRAP_DEPENDENCY_MODE', 'remote')
    if mode not in ('source', 'local', 'remote'):
        raise ValueError(f'Invalid dependency mode: {mode}')
    root = Path(helper('clean_generated.py', 'validate', '--repository', repo, '--root', args.root, capture=True))
    run_id = str(uuid.uuid4())
    os.environ.update(MODUSTRO_BOOTSTRAP_REPOSITORY=str(repo), MODUSTRO_BOOTSTRAP_TARGET_REPOSITORY=str(repo), MODUSTRO_BOOTSTRAP_ROOT=str(root), MODUSTRO_BOOTSTRAP_ROOT_RELATIVE=root.relative_to(repo).as_posix(), MODUSTRO_BOOTSTRAP_ACTION=args.action, MODUSTRO_CODEGEN_VALIDATE_ONE_INPUT_AT_A_TIME_ONLY=policy)
    if args.action == '--prepare-only':
        os.environ['MODUSTRO_BOOTSTRAP_PREPARE_ONLY'] = '1'
    config = settings(repo)
    common = ['--repository', repo, '--root', root]
    print(f'Bootstrap repository: {repo}\nBootstrap root: {root}\nBootstrap action: {args.action}\nBootstrap run ID: {run_id}', flush=True)
    if args.action == '--upload-prepared':
        output = repo / 'build/run/upload-prepared' / run_id
        safe_directory(output)
        extra = ['--python-version', os.environ['MODUSTRO_BOOTSTRAP_PYTHON_VERSION']] if os.environ.get('MODUSTRO_BOOTSTRAP_PYTHON_VERSION') else []
        helper('upload-prepared.py', *common, '--output', output, '--version', version(repo), *extra)
        upload(config, output / 'packages.tsv', output / 'python-packages.tsv')
        return
    if args.action != '--plan-only':
        subprocess.run([python(), '-c', 'import setuptools, wheel'], check=True)
        schema = repo / 'build/run/schema-locations' / (run_id + '.properties')
        safe_directory(schema.parent)
        helper('schema-locations.py', *common, '--output', schema)
        os.environ['MODUSTRO_BOOTSTRAP_SCHEMA_LOCATIONS_PROPERTY_FILE'] = str(schema)
    if mode == 'source':
        if os.environ.get('MODUSTRO_BOOTSTRAP_SOURCE_PREREQUISITES_READY') != '1':
            helper('source-dependencies.py', 'plan' if args.action == '--plan-only' else 'prepare', *common)
        if not os.environ.get('MODUSTRO_BOOTSTRAP_SOURCE_GROUPS'):
            os.environ['MODUSTRO_BOOTSTRAP_SOURCE_GROUPS'] = helper('source-dependencies.py', 'groups', *common, capture=True)
    if args.action == '--plan-only':
        build(repo, root, args.action, run_id, config)
        return
    if mode == 'source':
        os.environ['MODUSTRO_BOOTSTRAP_PREPARED_ARTIFACTS'] = helper('source-dependencies.py', 'identifiers', *common, capture=True)
    safe_directory(repo / 'build')
    with FileLock(str(repo / 'build/.bootstrap.lock')):
        os.environ.update(MODUSTRO_BOOTSTRAP_RUN_ID=run_id, MODUSTRO_BOOTSTRAP_FRESH_GENERATION='1')
        work = repo / 'build/run/codegen' / run_id
        try:
            helper('clean_generated.py', 'clean', *common)
            helper('selfhosting.py', 'phase', *common, '--phase', 'before-generation')
            safe_directory(work)
            helper('generate_sources.py', *common, '--output', work)
            build(repo, root, args.action, run_id, config)
            helper('selfhosting.py', 'phase', *common, '--phase', 'after-bootstrap')
        finally:
            if work.is_dir():
                shutil.rmtree(work)
            for path in (repo / 'build').rglob(run_id):
                if path.parent.name == 'bootstrap-invocations' and path.is_dir() and not path.is_symlink():
                    shutil.rmtree(path)
