"""Validate complete manifests before uploading any publication."""
import os
from pathlib import Path
import subprocess
import sys


def records(manifest, suffixes):
    result = []
    for line in Path(manifest).read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        row = line.split('\t')
        if len(row) != len(suffixes) or not all(p.endswith(s) and Path(p).is_file() and Path(p).stat().st_size for p, s in zip(row, suffixes)):
            raise ValueError(f'Invalid publication record: {line}')
        result.append(row)
    return result


def main(maven_target, maven_manifest, python_target, python_manifest):
    if os.environ.get('ALGITES_CLOUDSMITH_SESSION') != '1':
        raise ValueError('Run through algites-cloudsmith --session --')
    maven = records(maven_manifest, ('.jar', '.pom', '.module', '-sources.jar'))
    wheels = records(python_manifest, ('.whl', '.tar.gz'))
    if not maven and not wheels:
        raise ValueError('Cannot upload empty publication set')
    for jar, pom, module, sources in maven:
        subprocess.run(['algites-cloudsmith', 'push', 'maven', maven_target, jar, '--pom-file', pom, '--extra-files', module, '--sources-file', sources], check=True)
    for row in wheels:
        for path in row:
            subprocess.run(['algites-cloudsmith', 'push', 'python', python_target, path], check=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
