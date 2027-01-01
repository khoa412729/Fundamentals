# Portable private project snapshots

Use **Production**, `art produce FILE SHA256` or `zenny_art_produce`. Save native
edits first. For live databases use a standalone saved copy after the editor
has finished writing. Include every authorized project file and required sidecar,
such as textures, font notices, audio clips and model references. Preserve their
relative layout. Include earlier revisions and evidence files when useful.
Pack external Blender dependencies in a copy before taking its digest.

Use operation `archive` with explicit inputs. Keys are project-relative paths
using forward slashes. Each value supplies the absolute local path and its
lowercase SHA-256. Optional project, metadata, role, source, author and license
fields are descriptive. For example, fill in the placeholders before running.

```json
{
  "operation": "archive",
  "project": "Harbor",
  "metadata": {"revision": 4, "preserve": "Lettering and light direction"},
  "inputs": {
    "design/poster.svg": {
      "path": "C:\\Art\\design\\poster.svg",
      "sha256": "<poster digest>",
      "role": "editable",
      "author": "<creator>",
      "license": "<verified terms>"
    },
    "design/proof.png": {
      "path": "C:\\Art\\design\\proof.png",
      "sha256": "<proof digest>"
    }
  }
}
```

The new edits directory contains project.zip and inventory.json. The ZIP stores
the same inventory plus project/ files. Keep archiveSha256 from the verified
handoff separately. Input paths are omitted from the generated inventory.
Supplied metadata and the original files themselves can still contain private
information. A ZIP is unencrypted. Keep recipe.json and local receipts private.
Permissions to redistribute must be checked for every dependency.

Use operation `restore` with only `inputs.archive`, pinning the full ZIP using
its path and the retained SHA-256. The worker verifies the inventory against
every restored file before publishing a fresh project/ beside inventory.json.
Repeated restores are independent branches. Preserve the original snapshot,
make edits on a branch, then archive the newly saved bytes under a new digest.
Use the appropriate editor to inspect the restored project. Application import
caches and previews may change as soon as a project opens.

Only the Zenny stored ZIP layout is accepted. Stored entries avoid decompression
amplification and permit streaming large files. Nested archives remain opaque.
The reader rejects links, unsafe names, inconsistent metadata, case collisions
and unlisted payloads. It never invokes content. The manifest checks bytes
and selection only. It cannot guarantee authorship, discover unlisted external
dependencies, or prove that an editor will accept the project.
