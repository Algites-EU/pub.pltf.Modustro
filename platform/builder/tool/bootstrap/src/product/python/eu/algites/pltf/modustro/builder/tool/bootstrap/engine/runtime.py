"""Portable bootstrap orchestration primitives."""
import os
import sys
import subprocess
from pathlib import Path
from contextlib import contextmanager
from filelock import FileLock

HERE = Path(__file__).resolve().parent
PACKAGE = 'eu.algites.pltf.modustro.builder.tool.bootstrap'


def python():
    return os.environ.get('ALGITES_PYTHON_EXECUTABLE') or sys.executable


def helper(name, *args, capture=False, env=None):
    result = subprocess.run([python(), str(HERE / name), *map(str, args)],
                            check=True, env=env, text=True, stdout=subprocess.PIPE if capture else None)
    return result.stdout.strip() if capture else None


def bootstrap_command(repo, *args):
    return [python(), '-m', PACKAGE, '--repository', str(repo), *map(str, args)]


def gradle_parallel_flags(env):
    """Bound Gradle project parallelism for all standalone bootstrap builds."""
    parallel = env.get('MODUSTRO_BOOTSTRAP_GRADLE_PARALLEL', '1')
    workers = env.get('MODUSTRO_BOOTSTRAP_GRADLE_MAX_WORKERS', '8')
    if parallel not in ('0', '1'):
        raise ValueError('MODUSTRO_BOOTSTRAP_GRADLE_PARALLEL must be 0 or 1')
    if not workers.isascii() or not workers.isdecimal() or int(workers) < 1:
        raise ValueError('MODUSTRO_BOOTSTRAP_GRADLE_MAX_WORKERS must be a positive integer')
    return ['--parallel' if parallel == '1' else '--no-parallel',
            '--max-workers', str(int(workers))]


def gradle_command(repo, env=os.environ):
    return [env.get('MODUSTRO_GRADLE_EXECUTABLE') or str(Path(repo) / ('gradlew.bat' if os.name == 'nt' else 'gradlew')), *gradle_parallel_flags(env)]


@contextmanager
def index_lock(path):
    # Match Java FileChannel and the legacy Python lockf byte-range lock.
    with path.open('a+b') as stream:
        if os.name == 'nt':
            import msvcrt
            import time
            while True:
                stream.seek(0)
                try:
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError as exc:
                    if exc.errno not in (13, 36):
                        raise
                    time.sleep(.1)
            try:
                yield
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.lockf(stream, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.lockf(stream, fcntl.LOCK_UN)
