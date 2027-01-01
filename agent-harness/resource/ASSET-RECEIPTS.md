# Asset receipts

Use [asset_receipt.py](asset_receipt.py) from a trusted checkout for an on-demand review. The commands use local Git objects, Python standard library and the same Node disclosure scanner as the runtime. Only inventory with `--github` makes network requests. It uses the current GitHub CLI identity and GET requests. No launch hooks, scheduler, uploads, visibility changes or license changes.

Run examples from the repository root with `REPO` set to the trusted checkout, `PIN` to a full commit independently read from GitHub, `SLUG` to its owner/repository and `PRIVATE` to an existing owner-only directory outside version control. Keep receipts, file arguments and shell history private. A local path or digest can identify material. Choose a new output for each operation except a refresh of the same GitHub inventory. Use a filesystem supporting hard links or Windows no-replace rename for atomic creation. On media without these features the exclusive file copy can be interrupted. Verify the result before use. Serialize refreshes to a shared file.

For a **private backup**, use the [offline recovery recipe](OFFLINE-RECOVERY.md). This writes a new unencrypted ZIP. It never uploads, activates or merges its contents.

## Exposure and observation · SS-18, SS-21

```sh
tool=agent-harness/resource/asset_receipt.py
python3 -B "$tool" inventory "$REPO" "$PIN" --github "$SLUG" --audience unknown --receipt "$PRIVATE/inventory.json"
```

Use a distinct inventory per repository. Supply `private`, `internal`, `mixed` or `public` when intended readership is known. Derive intent from the owner. Treat current visibility as an observation. Review a public mismatch, uncertain intent or `main_matches` other than true before drawing conclusions about main. Omitting `--github` restricts the review to local evidence.

* The local receipt counts current paths by approximate type, files influencing clients, candidate notices, reachable commits and removed paths absent at the pin. It reuses the copy manifest and instruction groups. Renames count as removals. This traversal misses old content under retained names, some merge-only changes, unmerged refs, and history outside shallow clones. It does not scan historical payloads for secrets.
* The authenticated snapshot records current visibility, GitHub license detection, fork count, visible release and asset counts, Actions artifact totals, and collaborator and team role counts separately. Role sets can overlap. Unknown or denied endpoints do not imply zero. Missing license detection does not settle rights. App access, cached downloads, hidden settings, snapshots elsewhere and off-platform copies remain unknown.
* Repeat the same command to refresh. Daily views, clones and grant snapshots use UTC days and a rolling 14-day window pruned on refresh. Later observations replace the same bucket. Check `traffic_access` before interpreting retained counts. Uniques can overlap across days. Traffic cannot establish who read material, AI usage or wrongdoing. Investigate an unexpected aggregate change against the original authorized source.

## Private history review · SS-14, SS-18

Add `--triage` to the history command below for private counts by signal, historical name category and format hint. It rechecks flagged and opaque content even on a cache hit. The highest applicable category can hide other matches. A file can have several names. The test-name indicator summarizes all observed aliases. Keep the trusted cache, repository, paths and results local. A hint does not establish readability, credential validity or permission to publish.

```sh
python3 -B "$tool" history "$REPO" "$PIN" --receipt "$PRIVATE/history.json" --cache "$PRIVATE/history-cache.json"
```

Use Python 3.10+, Node and a complete local checkout. The command walks the pinned commit's ancestry, including changes under retained names, deletions and merge-only additions. Git streams previously unseen blob bytes directly into the shared scanner. No checkout, extraction or execution of the scanned material occurs. The private report separates blobs present at the pin from blobs found only in history. Each distinct blob contributes once. A sensitive match under **any** historical filename takes precedence over unsupported formats and clean results. Review such signals locally before acting. A match can come from an inert example or an old name.

Use a fresh receipt path on each run. The optional, separate cache keeps only scanner revision, Git object IDs, path digests and verdicts. Keep it in a trusted owner-only directory and omit it to rescan after suspected tampering. Changed content or a new name gets checked independently. Changing the scanner invalidates both sets. Cached observations never authorize export. No historical path, matched bytes or line excerpts enter the report or cache.

Text detection has false negatives. Unsupported formats and binary data require separate review. A shallow checkout covers only available history. Symlink text and Git LFS pointers are scanned as stored. Linked targets, submodule repositories, other refs, commit messages, issue attachments and external copies remain outside scope. Memory scales with the largest blob plus history metadata. A failed traversal produces no successful report.

## Public export rehearsal · SS-19

```sh
python3 -B "$tool" preview "$REPO" "$PIN" README.md --receipt "$PRIVATE/candidate.json"
```

Select exact, reviewed, repository-relative paths. The command reads original Git blobs, ignores local edits, scans the selection in one Node subprocess and builds a temporary ZIP entirely in memory. It verifies the member list and contents on readback. Only the receipt persists. No history, current workspace metadata, source dates, user names from Git, executable modes or unselected files are copied. Symlinks, submodules, dot paths, colliding names, flagged content and unsupported formats fail the rehearsal. Names and bytes inside selected material remain intact. Review embedded metadata, attribution, license obligations, business logic and false positives separately. A successful rehearsal grants no publication authority and does not intercept native Git or releases.

Before any owner-directed migration, map prior clones, caches, forks, releases, mirrors and artifacts. Consider keeping a private source of truth and publishing selected snapshots with required notices to a separate destination. An alternative is to retain the existing public history and develop future sensitive work separately. Neither approach recalls old copies. For suspected secret exposure, contain the specific grant and reconcile dependent jobs before any history rewrite.

## Notices for owner review only · SS-20

**Draft rights notice.** “Copyright © [year] [rights holder] for original contributions where applicable. Existing licenses, third-party notices and applicable law govern use of each component. Preserve attribution and supply source or notices where required. This statement makes no additional grant and changes no existing permission.”

**Draft external AI guidance.** “Please use the published snapshot and retain its provenance. Please avoid submitting non-public contributions, credentials, personal data or private support records to external models. For optional bulk training or dataset reuse, we welcome prior contact. These voluntary requests do not limit rights under applicable law or licenses.”

Review component scope before adopting any text, including the Zenny third-party license files, POCO upstream license and bundled notices, and Rift Suite vendor notices. No repository-wide license is inferred. These drafts implement no crawler controls.

## Synthetic signals and matching · SS-22–24

```sh
python3 -B "$tool" decoy-lab
python3 -B "$tool" fingerprint "$REPO" "$PIN" "$RELEASE" "$ARTIFACT" "$EXPECTED_SHA256" --receipt "$PRIVATE/release.json"
python3 -B "$tool" compare "$PRIVATE/release.json" "$AUTHORIZED_SAMPLE" --receipt "$PRIVATE/comparison.json"
```

The lab generates a local temporary file with a synthetic marker. A simulated preview and scanner both trigger false positives. The labeled copy matches and an unrelated sample does not. No external tracking, callback or executable decoy.

Supply a release identifier and reviewed SHA-256 from an independent record. For a source file add `--source-path PATH` to compare the release bytes to a specific pinned Git blob. For builds verify workflow identity, source-to-artifact linkage and signatures separately. A receipt is local evidence and can be forged. Compare only locally held authorized public samples against a trusted receipt. The comparison also accepts a candidate receipt for the whole ZIP or individual members. Exact matches require human review. Common files can match, edits evade exact matching, and the result establishes neither authorship nor misuse. No automated search, attribution or takedown.

Run `python3 -B agent-harness/resource/asset_receipt_test.py` for local controls. Stop invoking the tool to roll back. Retain private evidence while needed, then remove only the corresponding local receipts.

## Review sharing and recovery dependencies offline

SS-29/32/33/44/54/56/57. Run from this directory on private JSON outside
Git. Use the SHA-256 of the exact input from a trusted observation. Keeping
a digest beside an untrusted file alone cannot establish provenance.

    python3 -B access_receipt.py sharing INPUT SHA256 --receipt NEW
    python3 -B access_receipt.py sharing NEXT SHA256 --prior PREVIOUS PREVIOUS_SHA256 --receipt NEWER
    python3 -B access_receipt.py recovery GRAPH SHA256 --receipt DRILL

Project provider metadata locally. Omit titles, IDs, links, email, content and
tokens. Keep a stable private pseudonym map for the same account and query.
Use a new scope if the map or selection changes. Set complete only when all
pages of that selection have been read. Include an unknown row when a lookup
fails. Match ancestors for investigation, never infer inherited rights from
equal roles. The summary cannot detect a named grantee swap within a role.
Missing evidence is not revocation. Recheck the provider before any decision.

```json
{"scope":"sample","complete":true,"items":{
 "a":{"kind":"folder","parents":[],"shared":true,"can_share":true,
      "roles":[{"type":"anyone","role":"reader","discover":false}]},
 "b":{"kind":"document","parents":["a"],"shared":true,"can_share":null,"roles":null}}}
```

For a loss exercise record available and unverified inputs separately.
Each listed path needs all its factors. An alternative path needs its own
evidence. Distinguish loss of a device from loss of a particular account or
session. Only model routes with meaningful dependencies.

```json
{"available":["phone","pc"],"unverified":["offline_copy"],
 "routes":{"local_report":[["pc"]],"data":[["phone","pc"],["offline_copy"]]},
 "losses":{"baseline":[],"phone_missing":["phone"],"both_missing":["pc","phone"]}}
```

A reachable route is a model result. Verify the actual fallback with benign
data and a clean destination. Neither command changes grants, connects to a
provider, resets a factor or attempts to use a credential.

### Compare account projections · SS-33 and SS-57

    python3 -B access_receipt.py accounts AFTER AFTER_SHA256 --prior BEFORE BEFORE_SHA256 --receipt NEW

Supply two **raw private snapshots** with independent pins and increasing
sequence numbers under one stable scope. Use aliases for principals, recovery
methods, applications, resources, rules and grants. Change the alias when a
rule destination, recovery method or grant identity changes. Never include
addresses, credential values, session identifiers or recovery codes.

~~~json
{"scope":"sample","sequence":1,"complete":true,"principals":{
  "p1":{"recovery":["r1"],"apps":["a1"],"forwarding":[],"grants":{
    "g1":{"app":"a1","resource":"d1","rights":["read"],
          "ui":"disconnected","session":"expired","grant":"active",
          "refresh":"available","read":"allowed","write":"denied"}}}}}
~~~

Record UI state (connected/disconnected), session (active/expired/closed),
grant (active/expired/revoked) and refresh (available/disabled) separately.
Use `unknown` when a state is unobserved. Use `null` for an unavailable list,
grant map or rights. Set `complete` false for a partial selection. Read and
write outcomes apply to that exact grant and resource. Record allowed,
denied, untested or unavailable from authorized evidence. Do not attempt
a write merely to populate a field.

The private output uses principal positions in AFTER, starting at 1.
Signals identify discrepancies for review. An item missing from view
does not prove removal. A denial can reflect account or resource policy.
The offline exercise in `access_receipt_test.py` checks independent synthetic
accounts and a replacement grant. It makes no provider changes or calls.
