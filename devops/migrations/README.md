# Builder Core migration (2026-11-17)

The archive contains the refactored working tree. To preserve a Git rename in an
existing checkout, run `20261117-builder-core-native-bridge.sh` **before** overlaying
its changed files. The script deliberately does not commit or stage other changes.

Removed source files are ordinary deletions (use `git add -u` after overlay):
obsolete built-in dependency technology handlers, their old native mapping plan
model and regression test, and the canonical schema for that removed plan.
The version translation utility is preserved under the Gradle integration.

This is **only the first refactoring step**. The target CPDiscovery-based native
translators, declarative expansion, executable usages and tool metadata registry
are not yet wired into the descriptor parser or Gradle task scheduler.


### November 17 schema layout/ID migration

This revision leaves the 17 historical descriptor YAML schemas and the entire
`builder/model/*` schema hierarchy unchanged. It creates new descriptor schemas and
moves only the newly introduced Usage schemas to `usage/model/`.

Select exactly **one** script depending on your current checkout:

* `20261117-usage-model-layout-from-usage.sh` for the `pub.pltf.Modustro-Usage-20261117.tgz` baseline.
* `20261117-usage-model-layout-from-usage-schemas.sh` for the `pub.pltf.Modustro-Usage-Schemas-20261117.tgz` baseline.

Use the script and then overlay the complete TGZ, **or** apply the corresponding unified
patch directly with `patch -p1`. Never use both on the same checkout.

The new `descriptor/model` definitions are new files, not moves: their legacy
sources intentionally remain present and untouched.
