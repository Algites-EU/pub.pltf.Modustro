#!/usr/bin/env bash
set -euo pipefail

# Run against the ORIGINAL pub.pltf.Modustro checkout, before overlay extraction.
# Do not combine with the unified patch; the patch already represents these moves.
cd "$(git rev-parse --show-toplevel)"

test -f "platform/builder/core/impl/src/product/resources/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory" || { echo "Missing source: platform/builder/core/impl/src/product/resources/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/config/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory" || { echo "Destination exists: platform/builder/core/impl/src/product/config/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory" >&2; exit 1; }
mkdir -p "$(dirname "platform/builder/core/impl/src/product/config/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory")"
git mv -- "platform/builder/core/impl/src/product/resources/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory" "platform/builder/core/impl/src/product/config/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory"

test -f "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/usage-contracts-v1.json" || { echo "Missing source: platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/usage-contracts-v1.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/config/META-INF/modustro/builder/usage/usage-contracts-v1.json" || { echo "Destination exists: platform/builder/core/impl/src/product/config/META-INF/modustro/builder/usage/usage-contracts-v1.json" >&2; exit 1; }
mkdir -p "$(dirname "platform/builder/core/impl/src/product/config/META-INF/modustro/builder/usage/usage-contracts-v1.json")"
git mv -- "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/usage-contracts-v1.json" "platform/builder/core/impl/src/product/config/META-INF/modustro/builder/usage/usage-contracts-v1.json"

test -f "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/binding-scalar-v1.schema.json" || { echo "Missing source: platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/binding-scalar-v1.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.jsondef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.jsondef.schema.json" >&2; exit 1; }
mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.jsondef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/binding-scalar-v1.schema.json" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/binding-scalar_1.jsondef.schema.json"

test -f "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/execution-list-v1.schema.json" || { echo "Missing source: platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/execution-list-v1.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.jsondef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.jsondef.schema.json" >&2; exit 1; }
mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.jsondef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/execution-list-v1.schema.json" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/execution-list_1.jsondef.schema.json"

test -f "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/configuration-object-v1.schema.json" || { echo "Missing source: platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/configuration-object-v1.schema.json" >&2; exit 1; }
test ! -e "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.jsondef.schema.json" || { echo "Destination exists: platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.jsondef.schema.json" >&2; exit 1; }
mkdir -p "$(dirname "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.jsondef.schema.json")"
git mv -- "platform/builder/core/impl/src/product/resources/META-INF/modustro/builder/usage/schemas/configuration-object-v1.schema.json" "platform/builder/core/impl/src/product/jsondefs/eu/algites/pltf/modustro/builder/usage/configuration-object_1.jsondef.schema.json"

echo "Usage configuration/schema files moved using git mv."
