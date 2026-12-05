#!/usr/bin/env bash
set -euo pipefail

# Run in the ORIGINAL pub.pltf.Modustro Git worktree, before copying over the
# delivered archive. This stages the sole retained source move as a Git rename.
cd "$(git rev-parse --show-toplevel)"
old='platform/builder/core/impl/src/product/java/eu/algites/pltf/modustro/builder/dependency/AIcDependencyVersionTechnologyBridge.java'
new='platform/builder/gradle/src/product/java/eu/algites/pltf/modustro/builder/gradle/dependency/AIcDependencyVersionTechnologyBridge.java'
if [ -f "$old" ] && [ ! -e "$new" ]; then
    mkdir -p "$(dirname "$new")"
    git mv "$old" "$new"
elif [ -f "$new" ] && [ ! -e "$old" ]; then
    printf 'Already moved: %s\n' "$new"
else
    printf 'Cannot safely move: expected exactly one source/destination file.\n' >&2
    exit 1
fi
# After the move, overlay the delivered repository to apply package,
# dependency, documentation and obsolete-file changes. Review git diff.
