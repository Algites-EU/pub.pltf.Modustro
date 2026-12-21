"""Launch the extracted bootstrap engine against an explicit checkout."""
import argparse
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__, add_help=False, allow_abbrev=False)
    parser.add_argument('--repository', type=Path, default=Path.cwd())
    parser.add_argument('--session', action='store_true')
    options, arguments = parser.parse_known_args()
    repository = options.repository.resolve()
    if not (repository / 'modustro-source-repository.yml').is_file():
        parser.error(f'Not a Modustro source repository: {repository}')
    engine = Path(__file__).resolve().parent / 'engine'
    env = dict(os.environ, MODUSTRO_BOOTSTRAP_TARGET_REPOSITORY=str(repository),
               PYTHONDONTWRITEBYTECODE='1', MODUSTRO_BOOTSTRAP_ENGINE_DIRECTORY=str(engine))
    env.setdefault('ALGITES_PYTHON_EXECUTABLE', sys.executable)
    command = ([sys.executable, str(engine / 'workspace-session.py')] if options.session
               else [sys.executable, str(engine / 'entry.py')])
    try:
        return subprocess.call(command + arguments, cwd=repository, env=env)
    except OSError as error:
        print(f'Bootstrap launch failed: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
