import os
import subprocess
import sys
from pathlib import Path
from orchestrate import main

if __name__ == '__main__':
    try:
        main(Path(os.environ['MODUSTRO_BOOTSTRAP_TARGET_REPOSITORY']), sys.argv[1:])
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode if error.returncode > 0 else 128 - error.returncode)
    except (OSError, ValueError) as error:
        print(f'Bootstrap failed: {error}', file=sys.stderr)
        sys.exit(2)
