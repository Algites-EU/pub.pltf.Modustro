#!/usr/bin/env bash
set -euo pipefail

# Git moves for previously generated Usage-Schemas-20261117 state.
# Run this script in an ORIGINAL Git checkout BEFORE extracting the new TGZ.
# Do not combine this script with a unified patch: use one migration method.
cd "$(git rev-parse --show-toplevel)"

test -f "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.yamldef.schema.json" || { echo "Missing expected source: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.yamldef.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.yamldef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.yamldef.schema.json" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.yamldef.schema.json.meta.yml" || { echo "Missing expected source: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.yamldef.schema.json.meta.yml" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.yamldef.schema.json.meta.yml" || { echo "Destination exists: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.yamldef.schema.json.meta.yml" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.yamldef.schema.json" || { echo "Missing expected source: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.yamldef.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.yamldef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.yamldef.schema.json" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.yamldef.schema.json.meta.yml" || { echo "Missing expected source: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.yamldef.schema.json.meta.yml" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.yamldef.schema.json.meta.yml" || { echo "Destination exists: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.yamldef.schema.json.meta.yml" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.yamldef.schema.json" || { echo "Missing expected source: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.yamldef.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.yamldef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.yamldef.schema.json" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.yamldef.schema.json.meta.yml" || { echo "Missing expected source: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.yamldef.schema.json.meta.yml" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.yamldef.schema.json.meta.yml" || { echo "Destination exists: platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.yamldef.schema.json.meta.yml" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.jsondef.schema.json" || { echo "Missing expected source: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.jsondef.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.jsondef.schema.json.meta.yml" || { echo "Missing expected source: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.jsondef.schema.json.meta.yml" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json.meta.yml" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json.meta.yml" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.jsondef.schema.json" || { echo "Missing expected source: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.jsondef.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.jsondef.schema.json.meta.yml" || { echo "Missing expected source: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.jsondef.schema.json.meta.yml" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json.meta.yml" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json.meta.yml" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.jsondef.schema.json" || { echo "Missing expected source: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.jsondef.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.jsondef.schema.json.meta.yml" || { echo "Missing expected source: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.jsondef.schema.json.meta.yml" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json.meta.yml" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json.meta.yml" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.xsd" || { echo "Missing expected source: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.xsd" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.xsd" || { echo "Destination exists: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.xsd" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.xsd.meta.yml" || { echo "Missing expected source: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.xsd.meta.yml" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.xsd.meta.yml" || { echo "Destination exists: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.xsd.meta.yml" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.xsd" || { echo "Missing expected source: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.xsd" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.xsd" || { echo "Destination exists: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.xsd" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.xsd.meta.yml" || { echo "Missing expected source: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.xsd.meta.yml" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.xsd.meta.yml" || { echo "Destination exists: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.xsd.meta.yml" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.xsd" || { echo "Missing expected source: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.xsd" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.xsd" || { echo "Destination exists: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.xsd" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.xsd.meta.yml" || { echo "Missing expected source: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.xsd.meta.yml" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.xsd.meta.yml" || { echo "Destination exists: platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.xsd.meta.yml" >&2; exit 1; }

mkdir -p "$(dirname "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.yamldef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.yamldef.schema.json" "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.yamldef.schema.json"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.yamldef.schema.json.meta.yml")"
git mv -- "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.yamldef.schema.json.meta.yml" "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.yamldef.schema.json.meta.yml"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.yamldef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.yamldef.schema.json" "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.yamldef.schema.json"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.yamldef.schema.json.meta.yml")"
git mv -- "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.yamldef.schema.json.meta.yml" "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.yamldef.schema.json.meta.yml"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.yamldef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.yamldef.schema.json" "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.yamldef.schema.json"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.yamldef.schema.json.meta.yml")"
git mv -- "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.yamldef.schema.json.meta.yml" "platform/builder/core/impl/src/product/yamldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.yamldef.schema.json.meta.yml"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.jsondef.schema.json" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json.meta.yml")"
git mv -- "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.jsondef.schema.json.meta.yml" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json.meta.yml"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.jsondef.schema.json" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json.meta.yml")"
git mv -- "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.jsondef.schema.json.meta.yml" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json.meta.yml"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.jsondef.schema.json" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json.meta.yml")"
git mv -- "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.jsondef.schema.json.meta.yml" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json.meta.yml"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.xsd")"
git mv -- "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.xsd" "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.xsd"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.xsd.meta.yml")"
git mv -- "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.xsd.meta.yml" "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.xsd.meta.yml"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.xsd")"
git mv -- "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.xsd" "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.xsd"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.xsd.meta.yml")"
git mv -- "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.xsd.meta.yml" "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.xsd.meta.yml"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.xsd")"
git mv -- "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.xsd" "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.xsd"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.xsd.meta.yml")"
git mv -- "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.xsd.meta.yml" "platform/builder/core/impl/src/product/xmldefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.xsd.meta.yml"

echo "Completed Git moves. Overlay the new full archive, then verify git status."
