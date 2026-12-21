#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
export PYTHONPATH="$here/src/product/python${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${ALGITES_PYTHON_EXECUTABLE:-python3}" -m eu.algites.pltf.modustro.builder.tool.bootstrap "$@"
