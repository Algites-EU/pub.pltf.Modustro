#!/usr/bin/env python3
"""Upload verified publications, grouped by the owning Modustro artifact."""
from __future__ import annotations

import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
maven = runpy.run_path(str(HERE / 'bootstrap-maven-stage.py'))
python = runpy.run_path(str(HERE / 'modustro-local-python-repo.py'))


def manifest_rows(manifest: Path, suffixes: tuple[str, ...]):
    for line in manifest.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        fields = line.split('\t')
        if len(fields) != len(suffixes):
            raise ValueError(f'Malformed publication manifest record: {manifest}: {line}')
        paths = tuple(Path(field) for field in fields)
        if any(not field or not path.name.endswith(suffix)
               or not path.is_file() or not path.stat().st_size
               for field, path, suffix in zip(fields, paths, suffixes)):
            raise ValueError(f'Missing or unexpected publication file: {manifest}: {line}')
        yield paths


def prepare_upload(maven_target: str, maven_manifest: Path,
                   python_target: str, python_manifest: Path, records_file: Path):
    """Match both manifests to descriptor-derived identities before any push."""
    records = json.loads(records_file.read_text(encoding='utf-8'))
    java_rows = {}
    for paths in manifest_rows(maven_manifest, ('.jar', '.pom', '.module', '-sources.jar')):
        coordinates = maven['xml_fields'](paths[1])
        key = (coordinates.get('groupId'), coordinates.get('artifactId'))
        if not all(key) or not coordinates.get('version') or key in java_rows:
            raise ValueError(f'Missing or duplicate Maven coordinates: {paths[1]}')
        java_rows[key] = paths

    python_rows = {}
    for wheel, sdist in manifest_rows(python_manifest, ('.whl', '.tar.gz')):
        name, version = python['coordinates'](wheel)
        if (name, version) != python['coordinates'](sdist) or name in python_rows:
            raise ValueError(f'Mismatched or duplicate Python distribution: {wheel} / {sdist}')
        python_rows[name] = (wheel, sdist)

    result = []
    seen = set()
    for record in records:
        identifier = record['artifactId']
        if identifier in seen:
            raise ValueError(f'Duplicate artifact identity: {identifier}')
        seen.add(identifier)
        commands = []
        if record['java']:
            key = (record['groupId'], identifier)
            if key not in java_rows:
                raise ValueError(f'Missing Maven publication: {identifier}')
            jar, pom, module, sources = java_rows.pop(key)
            commands.append(['algites-cloudsmith', 'push', 'maven', maven_target, str(jar),
                             '--pom-file', str(pom), '--extra-files', str(module),
                             '--sources-file', str(sources)])
        if record['python']:
            key = python['normalize'](record['pythonName'])
            if key not in python_rows:
                raise ValueError(f'Missing Python publication: {identifier}')
            wheel, sdist = python_rows.pop(key)
            commands.extend(['algites-cloudsmith', 'push', 'python', python_target, str(path)]
                            for path in (wheel, sdist))
        if not commands:
            raise ValueError(f'No publication technologies for artifact: {identifier}')
        result.append((identifier, commands))
    if java_rows or python_rows:
        raise ValueError(f'Unexpected publications: Maven {list(java_rows)}, Python {list(python_rows)}')
    if not result:
        raise ValueError('Cannot upload empty publication set')
    return result


def main(args: list[str]) -> None:
    if os.environ.get('ALGITES_CLOUDSMITH_SESSION') != '1':
        raise ValueError('Run the uploader through algites-cloudsmith --session --')
    if not args or len(args) % 5:
        raise ValueError('Expected one or more MAVEN_TARGET MAVEN_MANIFEST '
                         'PYTHON_TARGET PYTHON_MANIFEST ARTIFACT_RECORDS groups')

    # Preflight every repository before the first remote mutation. Keep the
    # caller's repository order and each repository's artifact order.
    publications = []
    for index in range(0, len(args), 5):
        maven_target, maven_manifest, python_target, python_manifest, records = args[index:index + 5]
        publications.extend(prepare_upload(maven_target, Path(maven_manifest),
                                           python_target, Path(python_manifest), Path(records)))
    for identifier, commands in publications:
        print(f'Cloudsmith upload: {identifier}', flush=True)
        for command in commands:
            subprocess.run(command, check=True)
    print(f'Cloudsmith publications uploaded: {len(publications)} Modustro artifacts', flush=True)


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, KeyError, ET.ParseError, subprocess.CalledProcessError) as error:
        print(f'Cloudsmith upload failed: {error}', file=sys.stderr)
        raise SystemExit(2) from error
