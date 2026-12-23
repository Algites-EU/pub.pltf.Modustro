#!/usr/bin/env python3
"""Repository-neutral bootstrap self-hosting policy and seed promotion.

Policies are stored by repository ID in the Builder. An absent
configuration means an ordinary repository without compiler-ABI exceptions.
Generated sources are never modified by hand: promotion copies only generated
output after the prescribed generation/build stages have completed.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import shutil
import tarfile
import tempfile
import json
import sys

import yaml

def policies(repository: Path) -> dict:
    """Load and validate the repository-specific bootstrap exceptions."""
    identifier = yaml.safe_load((repository / 'modustro-source-repository.yml').read_text(encoding='utf-8'))['SourceRepository']['Id']
    path = Path(__file__).with_name('policies') / (identifier + '.yml')
    if not path.is_file():
        return {}
    document = yaml.safe_load(path.read_text(encoding='utf-8')) or {}
    if not isinstance(document, dict):
        raise ValueError(f'Bootstrap specializations must be a mapping: {path}')
    return document


def tree_files(root: Path) -> dict[str, bytes]:
    """Validate a complete regular-file tree without interpreting source names."""
    if root.resolve() != root.absolute() or not root.is_dir():
        raise ValueError(f'Missing or unsafe source root: {root}')
    result = {}
    for path in root.rglob('*'):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError(f'Unsafe source path: {path}')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = path.read_bytes()
    if not result and not (root.name.endswith('.gen.boot')
                           and os.environ.get('MODUSTRO_BOOTSTRAP_IGNORE_EMPTY_SOURCE_GEN_BOOT_FOLDERS') == '1'):
        raise ValueError(f'Empty source root: {root}')
    return result


def source_directories(artifact: Path, artifact_id: str, language: str, repository: Path) -> tuple[str, ...]:
    base = 'src/product/' + language
    snapshot = artifact / (base + '.gen.boot')
    seed = (os.environ.get('MODUSTRO_BOOTSTRAP_SOURCE_PHASE') == 'seed'
            or os.environ.get('MODUSTRO_BOOTSTRAP_SDO_ABI_SEED') == '1')
    if seed and (snapshot.exists() or snapshot.is_symlink()):
        tree_files(snapshot)
        return base, base + '.extgen', base + '.gen.boot'
    if snapshot.exists() or snapshot.is_symlink():
        tree_files(artifact / (base + '.gen'))
    return base, base + '.extgen', base + '.gen'


def snapshots(repository: Path, root: Path):
    raw = os.environ.get('MODUSTRO_BOOTSTRAP_SESSION_ARTIFACT_PATHS')
    chosen = None
    if raw is not None:
        names = json.loads(raw)
        if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
            raise ValueError('Invalid session artifact selection')
        chosen = set()
        for name in names:
            path = repository / name
            if (Path(name).is_absolute() or '..' in Path(name).parts or path.resolve() != path
                    or not path.is_relative_to(root) or not (path / 'modustro-artifact.yml').is_file()):
                raise ValueError(f'Invalid session artifact path: {name}')
            chosen.add(path)
        if len(chosen) != len(names):
            raise ValueError('Duplicate session artifact path')
    ignored = {'.git', 'build', '.gradle', '.venv', 'node_modules', '__pycache__', '.pytest_cache'}
    for current, dirs, files in os.walk(root, followlinks=False):
        artifact = Path(current)
        dirs[:] = [d for d in dirs if d not in ignored and d != 'src'
                   and not (artifact / d).is_symlink()]
        if 'modustro-artifact.yml' not in files or (chosen is not None and artifact not in chosen):
            continue
        product = artifact / 'src/product'
        if not product.is_dir():
            continue
        for snapshot in sorted(product.glob('*.gen.boot')):
            yield snapshot.with_name(snapshot.name[:-5]), snapshot


def refresh(pairs, work: Path, workspace: Path):
    """Archive all original trees before modifying any of them."""
    pairs = sorted(set(pairs))
    if not pairs:
        return
    for source, target in pairs:
        tree_files(target)
        tree_files(source)
        target.relative_to(workspace)
    work.mkdir(parents=True, exist_ok=True)
    backup = work / 'bootstrap-sources-backup.tar.gz'
    with tarfile.open(backup, 'x:gz') as archive:
        for _, target in pairs:
            archive.add(target, arcname=target.relative_to(workspace).as_posix())
    for _, target in pairs:
        print(f'Backed up bootstrap sources: {target}', flush=True)
    print(f'Bootstrap sources backup: {backup.resolve()}', flush=True)
    try:
        for _, target in pairs:
            shutil.rmtree(target)
        for source, target in pairs:
            shutil.copytree(source, target)
            if tree_files(target) != tree_files(source):
                raise ValueError(f'Bootstrap source copy differs: {target}')
    except BaseException as error:
        try:
            for _, target in pairs:
                if target.exists():
                    shutil.rmtree(target)
            with tarfile.open(backup, 'r:gz') as archive:
                archive.extractall(workspace, filter='data')
            print(f'Restored bootstrap sources from {backup}', file=sys.stderr, flush=True)
        except BaseException as restore_error:
            print(f'Bootstrap source restoration failed: {restore_error}; backup: {backup}',
                  file=sys.stderr, flush=True)
            error.add_note(f'Restoration failed: {restore_error}; backup: {backup}')
        raise
    print(f'Bootstrap sources updated; backup retained: {backup}', flush=True)


def promote(repository: Path, root: Path):
    pairs = list(snapshots(repository, root))
    if pairs:
        parent = repository / 'build/run/bootstrap-sources'
        parent.mkdir(parents=True, exist_ok=True)
        refresh(pairs, Path(tempfile.mkdtemp(prefix='promotion-', dir=parent)), repository.parent)


def run_phase(repository: Path, root: Path, phase: str) -> None:
    if not root.is_relative_to(repository):
        raise ValueError(f'Selected root is outside repository: {root}')
    if phase in ('check-seed', 'before-generation'):
        for _, target in snapshots(repository, root):
            tree_files(target)
    elif phase == 'after-bootstrap' and os.environ.get('MODUSTRO_BOOTSTRAP_SDO_ABI_SEED') != '1' and os.environ.get('MODUSTRO_BOOTSTRAP_SESSION_ARTIFACT_PATHS') is None:
        promote(repository, root)
    elif phase == 'update-bootstrap-sources':
        promote(repository, root)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('phase',))
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--root', type=Path)
    parser.add_argument('--phase', choices=('check-seed', 'before-generation', 'after-sdo-java', 'after-build', 'after-bootstrap', 'after-session', 'update-bootstrap-sources'))
    args = parser.parse_args()
    repo = args.repository.resolve(strict=True)
    if args.root is None or not args.phase:
        parser.error('phase requires --root and --phase')
    run_phase(repo, args.root.resolve(strict=True), args.phase)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, yaml.YAMLError, subprocess.CalledProcessError) as error:
        print(f'Bootstrap specialization failed: {error}', file=sys.stderr)
        raise SystemExit(2) from error
