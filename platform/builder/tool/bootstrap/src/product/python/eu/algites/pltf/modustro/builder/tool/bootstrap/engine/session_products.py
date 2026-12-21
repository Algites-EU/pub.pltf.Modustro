"""Private per-build product manifests. Never look up a product in a prior run."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from filelock import FileLock


def stores(root):
    return dict(MODUSTRO_LOCAL_MAVEN_REPOSITORY=str(root / 'maven'),
                MODUSTRO_LOCAL_PYTHON_REPOSITORY=str(root / 'python'))


def _digest(path):
    digest = sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _rows(path):
    return [line for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def _products(output, requested):
    native = Path((output / 'native-build-root.txt').read_text().strip()).resolve(strict=True)
    records = json.loads((native / 'artifacts.json').read_text())
    if sorted(r['artifactId'] for r in records) != sorted(requested):
        raise ValueError(f'Product selection mismatch: {native}')
    staged = native / 'staged-publications.json'
    entries = json.loads(staged.read_text()) if staged.exists() else []
    maven = _rows(output / 'packages.tsv')
    if len(entries) != len(maven):
        raise ValueError(f'Incomplete Maven publication: {native}')
    java = {e['artifact']: (e, row) for e, row in zip(entries, maven)}
    if len(java) != len(entries) or set(java) != {r['artifactId'] for r in records if r['java']}:
        raise ValueError(f'Unexpected Java products: {native}')
    # package_python emits exactly one row per Python record, in record order.
    wheels = iter(_rows(output / 'python-packages.tsv'))
    result = {}
    for record in records:
        identifier = record['artifactId']
        entry, row = java.get(identifier, (None, ''))
        wheel = next(wheels, '') if record['python'] else ''
        if (record['java'] and (len(row.split('\t')) != 4 or not all(row.split('\t')[:3]))) or (record['python'] and (len(wheel.split('\t')) != 2 or not all(wheel.split('\t')))):
            raise ValueError(f'Incomplete product: {identifier}')
        files = [p for line in (row, wheel) for p in line.split('\t') if p]
        result[identifier] = dict(record=record, native=str(native), stage=entry,
                                  java=row, python=wheel, hashes={p: _digest(p) for p in files})
    if next(wheels, None) is not None:
        raise ValueError(f'Unexpected wheel: {native}')
    return result


def _save(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='w', encoding='utf-8') as stream:
        tmp = Path(stream.name)
        try:
            json.dump(value, stream, sort_keys=True)
        except BaseException:
            stream.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _combine(output, products):
    # Recreate the existing manifest protocol without copying or rebuilding binaries.
    native = output / 'registered-products'
    native.mkdir(exist_ok=True)
    _save(native / 'artifacts.json', [p['record'] for p in products])
    _save(native / 'staged-publications.json', [p['stage'] for p in products if p['stage']])
    for key, name in [('java', 'packages.tsv'), ('python', 'python-packages.tsv')]:
        (output / name).write_text(''.join(p[key] + '\n' for p in products if p[key]), encoding='utf-8')
    (output / 'native-build-root.txt').write_text(str(native) + '\n', encoding='utf-8')


def _key(artifact):
    identity = [str(artifact.repository.resolve()), artifact.relative.as_posix(),
                artifact.group, artifact.identifier, artifact.version]
    return sha256(json.dumps(identity).encode()).hexdigest()


def verify_registered(root, artifacts, output):
    """Reject changed archives and redirected manifests on --verify-session."""
    products = _products(output, [a.identifier for a in artifacts])
    for artifact in artifacts:
        path = root / (_key(artifact) + '.final.json')
        saved = json.loads(path.read_text(encoding='utf-8'))
        actual = products[artifact.identifier]
        for field in ('record', 'java', 'python', 'hashes', 'stage'):
            if saved[field] != actual[field]:
                raise ValueError(f'Session product changed: {artifact.identifier} ({field})')


def ensure(root, artifacts, seed, output, build):
    """Lock before cleanup/generation. Different artifact sets can progress independently."""
    root.mkdir(parents=True, exist_ok=True)
    identifiers = [a.identifier for a in artifacts]
    if not identifiers or len(set(identifiers)) != len(identifiers):
        raise ValueError('Expected distinct session products')
    keys = {a.identifier: _key(a) for a in artifacts}
    phase = 'seed' if seed else 'final'
    with ExitStack() as stack:
        for key in sorted(keys.values()):
            stack.enter_context(FileLock(str(root / (key + '.lock'))))
        ready = {}
        for identifier, key in keys.items():
            path = root / f'{key}.{phase}.json'
            if seed and (root / f'{key}.final.json').exists():
                # Never overwrite a completed product with an ABI seed.
                path = root / f'{key}.final.json'
            if path.exists():
                product = json.loads(path.read_text(encoding='utf-8'))
                if product['record']['artifactId'] != identifier:
                    raise ValueError(f'Wrong session product: {identifier}')
                if all(Path(p).is_file() and _digest(p) == h for p, h in product['hashes'].items()):
                    ready[identifier] = product
                    print(f'Reusing session product {identifier} from {product["native"]}', flush=True)
                else:
                    # Do not replace a publication that other completed products
                    # in this build may already have consumed.
                    raise ValueError(f'Damaged session product: {identifier}')
        missing = [i for i in identifiers if i not in ready]
        if missing:
            build(tuple(missing))
            products = _products(output, missing)
            for identifier, product in products.items():
                _save(root / f'{keys[identifier]}.{phase}.json', product)
            ready.update(products)
        if len(missing) != len(identifiers):
            _combine(output, [ready[i] for i in identifiers])
