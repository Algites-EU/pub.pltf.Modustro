#!/usr/bin/env bash
set -euo pipefail

# Keep one authenticated wrapper for the complete artifact-centric upload.
locBootstrapDirectory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
exec "${ALGITES_PYTHON_EXECUTABLE:-python3}" "$locBootstrapDirectory/upload-cloudsmith.py" "$@"
