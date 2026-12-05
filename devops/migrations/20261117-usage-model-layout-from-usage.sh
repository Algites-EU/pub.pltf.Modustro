#!/usr/bin/env bash
set -euo pipefail

# Git moves for previously generated Usage-20261117 state (without Usage-Schemas).
# Run this script in an ORIGINAL Git checkout BEFORE extracting the new TGZ.
# Do not combine this script with a unified patch: use one migration method.
cd "$(git rev-parse --show-toplevel)"

test -f "platform/builder/core/impl/src/product/resources/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory" || { echo "Missing expected source: platform/builder/core/impl/src/product/resources/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/config/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory" || { echo "Destination exists: platform/builder/core/impl/src/product/config/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/usage-contracts-v1.json" || { echo "Missing expected source: platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/usage-contracts-v1.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/config/META-INF/modustro/builder/usage/usage-contracts-v1.json" || { echo "Destination exists: platform/builder/core/impl/src/product/config/META-INF/modustro/builder/usage/usage-contracts-v1.json" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/binding-scalar-v1.schema.json" || { echo "Missing expected source: platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/binding-scalar-v1.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/execution-list-v1.schema.json" || { echo "Missing expected source: platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/execution-list-v1.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json" >&2; exit 1; }
test -f "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/configuration-object-v1.schema.json" || { echo "Missing expected source: platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/configuration-object-v1.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json" >&2; exit 1; }

mkdir -p "$(dirname "platform/builder/core/impl/src/product/config/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory")"
git mv -- "platform/builder/core/impl/src/product/resources/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory" "platform/builder/core/impl/src/product/config/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/config/META-INF/modustro/builder/usage/usage-contracts-v1.json")"
git mv -- "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/usage-contracts-v1.json" "platform/builder/core/impl/src/product/config/META-INF/modustro/builder/usage/usage-contracts-v1.json"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/binding-scalar-v1.schema.json" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/binding-scalar_1.jsondef.schema.json"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/execution-list-v1.schema.json" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/execution-list_1.jsondef.schema.json"

mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/configuration-object-v1.schema.json" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/model/configuration-object_1.jsondef.schema.json"

echo "Completed Git moves. Overlay the new full archive, then verify git status."
