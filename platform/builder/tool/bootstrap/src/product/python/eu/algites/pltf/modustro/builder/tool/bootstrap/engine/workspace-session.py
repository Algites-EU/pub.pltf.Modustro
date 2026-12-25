#!/usr/bin/env python3
"""One source bootstrap session across selected Modustro source repositories.

Every product is selected for its final build exactly once. Explicit self-hosting
ABI seed publications are temporary and are never tested or remotely uploaded.
Product and development verification are separate phases; the latter can use
all finalized product/develop dependencies, including cycles in develop usage.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import session_products
from runtime import FileLock, bootstrap_command, python
from contextlib import ExitStack, contextmanager

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


graph = load_module(HERE / 'source-dependencies.py', 'modustro_session_dependencies')


@dataclass(frozen=True)
class Batch:
    repository: Path
    artifacts: tuple[str, ...]
    seed: bool = False


def plan(repositories: list[Path], available: dict) -> list[Batch]:
    """Build one product DAG, with an initial compiler ABI island when declared.

    Select all native artifacts in the requested repositories, plus their
    product/develop prerequisites. Only requested repositories are eligible
    for remote publication. Compiler bootstrap dependencies are declarative.
    """
    wanted = {a.identifier for a in available.values() if a.repository in repositories}
    if not wanted:
        raise ValueError('No native artifacts in the selected repositories')
    # Use the same version/group/cycle checks as the standalone source resolver.
    validated = set()

    def closure(identifier):
        artifact = available.get(identifier)
        if artifact is None:
            raise ValueError(f'Missing bootstrap source artifact: {identifier}')
        deps, _ = graph.resolve(artifact.repository, artifact.repository / artifact.relative, available)
        result = {identifier, *(d.identifier for d in deps)}
        validated.update(result)
        return result

    for identifier in sorted(wanted):
        closure(identifier)
    programs = graph.compiler_bootstraps(available)
    # The self-hosted tool and profile are build-source prerequisites of
    # the workspace session, even when not product dependencies of targets.
    for program in programs:
        closure(program.cli.identifier)
        rule = next(d for d in graph.read(program.cli.repository / 'devops/bootstrap/bootstrap-specializations.yml')
                    ['SourceCompilerBootstraps'] if d['CliArtifactId'] == program.cli.canonical_id)
        runtime = rule.get('RuntimeArtifactIds') or []
        if not isinstance(runtime, list) or not all(isinstance(i, str) for i in runtime):
            raise ValueError('RuntimeArtifactIds must contain artifact identifiers')
        for identifier in runtime:
            closure(graph.policy_artifact_id(available, identifier))
    # Develop usage is a later verification dependency, not an ordering edge
    # for product compiles. This preserves legitimate product/develop cycles.
    pending = list(validated)
    checked = set()
    while pending:
        identifier = pending.pop()
        if identifier in checked:
            continue
        checked.add(identifier)
        a = available[identifier]
        for block in graph.read(a.repository / a.relative / 'modustro-artifact.yml').get('Dependencies') or ():
            if block.get('DependencyKind') != 'modustro':
                continue
            for item in block.get('Items') or ():
                if not any(str(u).startswith('develop_') for u in item.get('Usages') or ()):
                    continue
                target = graph.dependency_target(available, item)
                if target is None:
                    raise ValueError(f'{identifier}: missing develop dependency {item["ArtifactId"]}')
                if item.get('GroupId') and item['GroupId'] != target.group:
                    raise ValueError(f'{identifier}: develop dependency GroupId mismatch for {target.identifier}')
                if not graph.compatible_version(target.version, item.get('VersionRequirement') or {}):
                    raise ValueError(f'{identifier}: develop dependency version mismatch for {target.identifier}')
                pending.extend(closure(target.identifier) - checked)

    batches: list[Batch] = []
    ready = set()
    final = set()

    def append(ids, seed=False):
        ids = tuple(ids)
        if not ids:
            return
        repo = available[ids[0]].repository
        if any(available[i].repository != repo for i in ids):
            raise ValueError('A bootstrap batch cannot span repositories')
        if seed and len(ids) != 1:
            raise ValueError('ABI seed batch must contain one artifact')
        if not seed and set(ids) & final:
            raise ValueError('Duplicate final build selection')
        batches.append(Batch(repo, ids, seed))
        ready.update(ids)
        if not seed:
            final.update(ids)

    # Product DAG topological order within a selected closure. Batching
    # contiguous same-owner artifacts is safe because native Gradle models
    # their internal project dependency edges.
    def build_set(ids, seed_ids=frozenset()):
        remaining = set(ids) - ready
        while remaining:
            # Maximal batch from one owner for which every external product
            # prerequisite is already available. Do not include ABI seeds in
            # a normal batch, since the seed flag is invocation-scoped.
            candidates = []
            for repo in sorted({available[i].repository for i in remaining}):
                group = {i for i in remaining if available[i].repository == repo and i not in seed_ids}
                while True:
                    blocked = {i for i in group if any(dep not in ready and dep not in group
                               for dep, _, _ in available[i].dependencies)}
                    if not blocked:
                        break
                    group -= blocked
                if group:
                    # Preserve dependency order inside the batch. Independent
                    # artifacts retain catalog order, not set iteration order.
                    ordered = []
                    pending_group = set(group)
                    while pending_group:
                        eligible = [i for i in available if i in pending_group and all(
                            dep not in pending_group for dep, _, _ in available[i].dependencies)]
                        if not eligible:
                            raise ValueError(f'Cycle inside bootstrap batch: {pending_group}')
                        ordered.extend(eligible)
                        pending_group.difference_update(eligible)
                    candidates.append((len(group), str(repo), tuple(ordered), False))
            for i in remaining & set(seed_ids):
                if all(dep in ready for dep, _, _ in available[i].dependencies):
                    candidates.append((1, str(available[i].repository), (i,), True))
            if not candidates:
                raise ValueError(f'Unresolved product prerequisites: {sorted(remaining)}')
            _, _, ids, seed = sorted(candidates, key=lambda e: (-e[0], e[1], e[2]))[0]
            append(ids, seed)
            remaining.difference_update(ids)

    # Run the single self-hosting compiler bootstrap before normal consumers.
    # Naming/SDO seeds are then finalized, not silently retained as products.
    for program in programs:
        policy = graph.read(program.cli.repository / 'devops/bootstrap/bootstrap-specializations.yml')
        rule = next(d for d in policy['SourceCompilerBootstraps']
                    if d['CliArtifactId'] == program.cli.canonical_id)
        runtime = rule.get('RuntimeArtifactIds') or []
        if not isinstance(runtime, list) or not all(isinstance(i, str) for i in runtime):
            raise ValueError('RuntimeArtifactIds must contain artifact identifiers')
        compiler = closure(program.cli.identifier)
        build_set(compiler, program.seed_ids)
        runtime_closure = set().union(*(closure(graph.policy_artifact_id(available, i)) for i in runtime)) if runtime else set()
        build_set(runtime_closure, program.seed_ids)
        remaining_seeds = set(program.seed_ids) & ready - final
        # Replace only seed publications. Their normal product dependencies
        # have been prepared, but prefer finalized seed dependencies first.
        while remaining_seeds:
            eligible = sorted(i for i in remaining_seeds if all(
                dep not in remaining_seeds for dep, _, _ in available[i].dependencies))
            if not eligible:
                raise ValueError('Cycle between compiler ABI seed artifacts')
            for i in eligible:
                append((i,))
                remaining_seeds.remove(i)

    build_set(validated)
    if final != validated:
        raise ValueError(f'Incomplete final artifact selection: {sorted(validated-final)}')
    return batches


def print_plan(batches, available):
    for number, batch in enumerate(batches, 1):
        print(f'{number:02d} {"ABI seed" if batch.seed else "Final"} {batch.repository.name} ({len(batch.artifacts)})')
        for identifier in batch.artifacts:
            print(f'    {identifier}')
    print(f'Bootstrap session: {len(batches)} batches, '
          f'{sum(len(b.artifacts) for b in batches if not b.seed)} unique final artifacts, '
          f'{sum(len(b.artifacts) for b in batches if b.seed)} ABI seeds', flush=True)


def clean_environment():
    env = dict(os.environ)
    for key in ('MODUSTRO_BOOTSTRAP_RUN_ID', 'MODUSTRO_BOOTSTRAP_ROOT', 'MODUSTRO_BOOTSTRAP_ROOT_RELATIVE',
                'MODUSTRO_BOOTSTRAP_SCHEMA_LOCATIONS_PROPERTY_FILE', 'MODUSTRO_BOOTSTRAP_SOURCE_PHASE',
                'MODUSTRO_BOOTSTRAP_SDO_ABI_SEED', 'MODUSTRO_BOOTSTRAP_OUTPUT_DIR',
                'MODUSTRO_BOOTSTRAP_SESSION_ARTIFACT_PATHS', 'MODUSTRO_BOOTSTRAP_PREPARE_ONLY',
                'MODUSTRO_BOOTSTRAP_PREPARED_ARTIFACTS', 'MODUSTRO_CODEGEN_CLEANUP_OUTPUT_FOLDER_BEFORE_GENERATION',
                'MODUSTRO_BOOTSTRAP_VERSION', 'MODUSTRO_BOOTSTRAP_PYTHON_VERSION',
                'MODUSTRO_BOOTSTRAP_SESSION_FINALIZE_SEED', 'MODUSTRO_BOOTSTRAP_PRODUCT_REGISTRY'):
        env.pop(key, None)
    return env


def run(command, *, env, cwd):
    subprocess.run([str(x) for x in command], env=env, cwd=cwd, check=True)


def execute(batches, available, repositories, work, upload, governance=None):
    env = clean_environment()
    env.update(session_products.stores(work / 'products'))
    env['MODUSTRO_BOOTSTRAP_PRODUCT_REGISTRY'] = str(work / 'products')
    env.update(MODUSTRO_BOOTSTRAP_DEPENDENCY_MODE='source',
               MODUSTRO_BOOTSTRAP_SOURCE_PREREQUISITES_READY='1',
               MODUSTRO_BOOTSTRAP_SOURCE_GROUPS=','.join(sorted({a.group for a in available.values()})),
               MODUSTRO_BOOTSTRAP_SOURCE_REPOSITORIES=os.pathsep.join(map(str, sorted(
                   {a.repository for a in available.values()}))),
               PYTHONDONTWRITEBYTECODE='1', ALGITES_PYTHON_EXECUTABLE=os.environ.get('ALGITES_PYTHON_EXECUTABLE', sys.executable))
    for program in graph.compiler_bootstraps(available):
        env['MODUSTRO_BOOTSTRAP_SDO_TOOL_VERSION'] = program.cli.version
    final_manifests = []
    candidates = []
    selfhosting = load_module(HERE / 'selfhosting.py', 'modustro_session_selfhosting')
    seed_ids = {i for batch in batches if batch.seed for i in batch.artifacts}
    for number, batch in enumerate(batches, 1):
        output = work / f'{number:03d}-{batch.repository.name}'
        output.mkdir()
        def build(identifiers):
            args = dict(env, MODUSTRO_BOOTSTRAP_OUTPUT_DIR=str(output),
                        MODUSTRO_BOOTSTRAP_SESSION_ARTIFACT_PATHS=json.dumps([
                            available[i].relative.as_posix() for i in identifiers]))
            bootstrap = HERE
            if not batch.seed and len(identifiers) == 1 and identifiers[0] in seed_ids:
                args['MODUSTRO_BOOTSTRAP_SESSION_FINALIZE_SEED'] = identifiers[0]
            if batch.seed:
                args['MODUSTRO_BOOTSTRAP_SDO_ABI_SEED'] = '1'
                run([sys.executable, bootstrap / 'selfhosting.py', 'phase', '--repository', batch.repository,
                     '--root', batch.repository / available[identifiers[0]].relative, '--phase', 'check-seed'],
                    env=args, cwd=batch.repository)
            print(f'=== Session build {number}/{len(batches)}: {batch.repository.name}; '
                  f'{len(identifiers)} artifact(s); {"seed" if batch.seed else "final"} ===', flush=True)
            run(bootstrap_command(batch.repository, '--prepare-only'), env=args, cwd=batch.repository)

        label = f'Build {number}/{len(batches)} {batch.repository.name} ({"seed" if batch.seed else "final"})'
        with summary_step(label):
            session_products.ensure(work / 'products', [available[i] for i in batch.artifacts],
                                    batch.seed, output, build)
        if not batch.seed:
            final_manifests.append((batch, output))
            # Capture only successful final builds, never ABI seed batches.
            for identifier in batch.artifacts:
                artifact = available[identifier]
                for source, target in selfhosting.snapshots(batch.repository,
                        batch.repository / artifact.relative, selection=[artifact.relative.as_posix()]):
                    candidates.append((source, target, selfhosting.tree_digest(source)))
    verification = load_module(HERE / 'workspace-verification.py', 'modustro_session_verification')
    verification.verify(final_manifests, available, work, env, report=summary_record)
    # Only complete, verified finals reach the user's shared repositories.
    # Consumers above resolve exclusively from this session, even for SNAPSHOTs.
    with summary_step("Local publication"), session_lock():
        maven = load_module(HERE / 'bootstrap-maven-stage.py', 'session_maven_publish')
        wheels = load_module(HERE / 'modustro-local-python-repo.py', 'session_python_publish')
        for _, output in final_manifests:
            native = Path((output / 'native-build-root.txt').read_text().strip())
            if (output / 'packages.tsv').read_text().strip():
                maven.promote(native / 'staged-publications.json', maven.modustro_local_maven(),
                              output / 'shared-packages.tsv')
        combined = work / 'final-wheels.tsv'
        combined.write_text(''.join((output / 'python-packages.tsv').read_text()
                                    for _, output in final_manifests), encoding='utf-8')
        if combined.stat().st_size:
            wheels.publish(combined, wheels.root())
    # Preserve governance's existing standalone plugin bootstrap as an
    # explicitly selected independent compatibility stage, not a new adapter.
    if governance is not None:
        # External legacy stage, not part of the portable engine.
        with summary_step("Governance bootstrap"):
            run(['bash', governance / 'devops/build/modustro/builder/builder-bootstrap.sh',
             '--upload' if upload else '--prepare-only'],
            env=dict(env, MODUSTRO_BOOTSTRAP_SOURCE_PREPARED='1'), cwd=governance)
    if upload:
        # Use exact final manifests from this session, never a guessed latest wheel.
        for repo in repositories:
            output = work / ('upload-' + repo.name)
            output.mkdir()
            for name in ('packages.tsv', 'python-packages.tsv'):
                (output / name).write_text(''.join((folder / name).read_text()
                    for batch, folder in final_manifests if batch.repository == repo), encoding='utf-8')
            settings = load_module(HERE / 'bootstrap-config.py', 'modustro_session_config').settings(repo)
            run(['algites-cloudsmith', '--session', '--', python(), HERE / 'upload_cloudsmith.py',
                 env.get('MODUSTRO_BOOTSTRAP_JAVA_CLOUDSMITH_REPO', settings['Publication.Maven']),
                 output / 'packages.tsv',
                 env.get('MODUSTRO_BOOTSTRAP_PYTHON_CLOUDSMITH_REPO', settings['Publication.Python']),
                 output / 'python-packages.tsv'], env=env, cwd=repo)

    # Commit once, after all verification and other fallible session stages.
    with summary_step("Promote verified snapshots"):
        selfhosting.promote_verified(candidates)


def existing_manifests(batches, available, session):
    """Recover completed final batches from the original session layout.

    Compare current local Maven binaries against the original staging hashes;
    never silently verify a newer publication with the same coordinates.
    """
    stage = load_module(HERE / 'bootstrap-maven-stage.py', 'modustro_resume_maven')
    repository = (session / 'products/maven' if (session / 'products').is_dir()
                  else stage.modustro_local_maven())
    manifests = []
    for number, batch in enumerate(batches, 1):
        if batch.seed:
            continue
        output = session / f'{number:03d}-{batch.repository.name}'
        native = Path((output / 'native-build-root.txt').read_text().strip())
        records = json.loads((native / 'artifacts.json').read_text())
        if {r['artifactId'] for r in records} != set(batch.artifacts):
            raise ValueError(f'Session plan differs from saved batch: {output}')
        rows = [line.split('\t') for line in (output / 'packages.tsv').read_text().splitlines() if line.strip()]
        entries = json.loads((native / 'staged-publications.json').read_text()) if rows else []
        expected = {(e['group'], e['artifact'], e['version']): e for e in entries}
        seen = set()
        for row in rows:
            if len(row) != 4:
                raise ValueError(f'Invalid Maven manifest: {output}')
            pom = stage.xml_fields(Path(row[1]))
            key = tuple(pom[k] for k in ('groupId', 'artifactId', 'version'))
            entry = expected.get(key)
            if entry is None or key in seen:
                raise ValueError(f'Unexpected Maven publication: {key}')
            seen.add(key)
            owner = available[key[1]]
            if key != (owner.group, owner.identifier, owner.version):
                raise ValueError(f'Current descriptor coordinates differ: {key}')
            for index, value in enumerate(row):
                if bool(value) != bool(entry['files'][index]):
                    raise ValueError(f'Maven manifest differs: {key}')
                if value:
                    path = Path(value)
                    suffix = ('.jar', '.pom', '.module', '-sources.jar')[index]
                    target = repository / key[0].replace('.', '/') / key[1] / key[2] / (key[1] + '-' + key[2] + suffix)
                    if path.resolve() != target.resolve():
                        raise ValueError(f'Session uses a different Maven repository: {path}')
                    if not path.is_file() or (index != 2 and stage.digest(path) != entry['sha256'][index]):
                        raise ValueError(f'Session Maven publication missing or changed: {path}')
                    if index == 2:
                        # Promotion can normalize module file URLs. Compare the
                        # remaining metadata against the original staging file.
                        def metadata(file):
                            data = json.loads('\n'.join(line for line in file.read_text().splitlines()
                                                       if not line.lstrip().startswith('//')))
                            for variant in data.get('variants', []):
                                for item in variant.get('files', []):
                                    for field in ('name', 'url'):
                                        item.pop(field, None)
                            return data
                        original = Path(entry['files'][index])
                        if stage.digest(original) != entry['sha256'][index] or metadata(path) != metadata(original):
                            raise ValueError(f'Session Maven metadata changed: {path}')
        java_ids = {r['artifactId'] for r in records if r['java']}
        if {key[1] for key in seen} != java_ids:
            raise ValueError(f'Incomplete Java products: {output}')
        if seen != set(expected):
            raise ValueError(f'Incomplete Maven manifest: {output}')
        python_names = set()
        verification = load_module(HERE / 'workspace-verification.py', 'modustro_resume_wheels')
        for line in (output / 'python-packages.tsv').read_text().splitlines():
            wheel, sdist = map(Path, line.split('\t'))
            if not wheel.is_file() or not sdist.is_file():
                raise ValueError(f'Session Python distribution missing: {line}')
            name = verification.normalized(verification.wheel_metadata(wheel)['Name'])
            if name in python_names:
                raise ValueError(f'Duplicate session wheel: {name}')
            python_names.add(name)
        if python_names != {verification.normalized(r['pythonName']) for r in records if r['python']}:
            raise ValueError(f'Incomplete Python products: {output}')
        if (session / 'products').is_dir():
            session_products.verify_registered(session / 'products',
                [available[i] for i in batch.artifacts], output)
        manifests.append((batch, output))
    return manifests


def verify_existing(batches, available, session, work, selected):
    manifests = existing_manifests(batches, available, session)
    final_ids = {i for batch, _ in manifests for i in batch.artifacts}
    if selected and not selected <= final_ids:
        raise ValueError(f'Unknown final verification artifacts: {sorted(selected - final_ids)}')
    env = clean_environment()
    if (session / 'products').is_dir():
        env.update(session_products.stores(session / 'products'))
    env.update(MODUSTRO_BOOTSTRAP_DEPENDENCY_MODE='source',
               MODUSTRO_BOOTSTRAP_SOURCE_GROUPS=','.join(sorted({a.group for a in available.values()})),
               MODUSTRO_BOOTSTRAP_SOURCE_REPOSITORIES=os.pathsep.join(map(str, sorted({a.repository for a in available.values()}))),
               PYTHONDONTWRITEBYTECODE='1', ALGITES_PYTHON_EXECUTABLE=os.environ.get('ALGITES_PYTHON_EXECUTABLE', sys.executable))
    verification = load_module(HERE / 'workspace-verification.py', 'modustro_session_verification')
    verification.verify(manifests, available, work, env, selected=selected, report=summary_record)


@contextmanager
def session_lock():
    # Concurrent sessions must not overwrite identical Maven snapshot coordinates
    # or reuse the same local Python package repository mid-verification.
    home = Path(os.environ.get('MODUSTRO_HOME') or Path.home() / '.modustro').expanduser()
    stores = {Path(os.environ.get('MODUSTRO_LOCAL_MAVEN_REPOSITORY') or home / 'artifact-repos/java/maven').resolve(),
              Path(os.environ.get('MODUSTRO_LOCAL_PYTHON_REPOSITORY') or home / 'artifact-repos/python').resolve()}
    with ExitStack() as stack:
        for store in sorted(stores):
            store.mkdir(parents=True, exist_ok=True)
            stack.enter_context(FileLock(str(store / '.workspace-bootstrap.lock')))
        yield


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', action='append', type=Path, required=True)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--plan-only', action='store_true')
    action.add_argument('--prepare-only', action='store_true')
    action.add_argument('--upload', action='store_true')
    action.add_argument('--verify-session', type=Path, help='Verify an existing completed product session without rebuilding')
    parser.add_argument('--verify-artifact', action='append', default=[], help='Restrict resumed verification to an artifact ID (repeatable)')
    parser.add_argument('--governance', type=Path, help='Additionally invoke the existing governance Builder bootstrap unchanged')
    parser.add_argument('--work-directory', type=Path, help='Parent for a fresh, non-reusable session directory')
    args = parser.parse_args()
    if args.verify_artifact and not args.verify_session:
        parser.error('--verify-artifact requires --verify-session')
    if args.verify_session and args.governance:
        parser.error('--verify-session cannot invoke governance')
    repositories = list(dict.fromkeys(p.resolve(strict=True) for p in args.repo))
    # Source siblings are candidates, not implicit remote publication targets.
    candidates = sorted(set(repositories).union(*(graph.checkouts(repo) for repo in repositories)))
    candidates = [p for p in candidates if (p / 'devops/bootstrap/modustro-bootstrap.yml').is_file()]
    available = graph.catalog(candidates)
    batches = plan(repositories, available)
    print_plan(batches, available)
    if args.governance and os.name == 'nt' and not args.plan_only:
        parser.error('The optional legacy governance stage is not supported on native Windows')
    if args.governance:
        print(f'Legacy governance stage: {args.governance.resolve()} (unchanged)')
    if args.plan_only:
        return "PLAN ONLY"
    parent = args.work_directory or repositories[0] / 'build/run/workspace-bootstrap'
    parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='session-', dir=parent.resolve()))
    print(f'Session work: {work}', flush=True)
    # Generated sources and gen.boot still belong to the checkout. Independent
    # checkouts may build concurrently, but writers of the same tree must wait.
    with ExitStack() as stack:
        for repo in sorted({available[i].repository for b in batches for i in b.artifacts}):
            (repo / 'build').mkdir(exist_ok=True)
            stack.enter_context(FileLock(str(repo / 'build/.workspace-checkout.lock')))
        if args.verify_session:
            session = args.verify_session
            if not session.is_absolute() and not session.is_dir():
                session = parent / session
            if not (session / 'products').is_dir():
                stack.enter_context(session_lock())
            verify_existing(batches, available, session.resolve(strict=True), work, set(args.verify_artifact))
            return "VERIFICATION ONLY"
        execute(batches, available, repositories, work, args.upload,
                args.governance.resolve(strict=True) if args.governance else None)


SUMMARY = []


def summary_record(label, status, elapsed):
    SUMMARY.append((label, status, elapsed))


@contextmanager
def summary_step(label):
    started = time.monotonic()
    try:
        yield
    except BaseException:
        summary_record(label, 'FAILED', time.monotonic() - started)
        raise
    else:
        summary_record(label, 'SUCCESS', time.monotonic() - started)


def print_summary(status, elapsed):
    print('\n=== BOOTSTRAP SESSION SUMMARY ===', flush=True)
    for label, result, duration in SUMMARY:
        print(f'{label}: {result} ({duration:.1f}s)', flush=True)
    print(f'BOOTSTRAP SESSION {status} ({elapsed:.1f}s)', flush=True)


if __name__ == '__main__':
    started = time.monotonic()
    status = 'FAILED'
    try:
        mode = main()
        status = f'SUCCESS ({mode})' if mode else 'SUCCESS'
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'Bootstrap session failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(2) from error
    except KeyboardInterrupt:
        status = 'INTERRUPTED'
        raise
    finally:
        print_summary(status, time.monotonic() - started)
