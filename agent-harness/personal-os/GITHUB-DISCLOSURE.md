# GitHub pull request disclosure and recovery

For an authorized same-repository PR, use the existing host text binding via
[github-disclosure.mjs](github-disclosure.mjs). This adapter opens a PR for
an **already pushed** branch. It cannot cover a Git push, fork, issue, mail,
a grant change, the merge itself or an independent client. Inspect the actual
commit and public exposure before pushing. A PR can trigger workflows.

In the trusted Node host, supply immutable strings for taskId, account (login),
repository (owner/name), visibility (public or private), head and base branch
names, source and target (their verified full commit IDs), title and body.
Supply accountId and repositoryId as numeric GitHub IDs from a trusted record.
Use a private, stable, per-owner local directory outside any checkout for all
attempts. Preserve the same taskId across sessions. Keep the credential in
the host. Never include a token in the plan, a command line or the journal.

```js
import {pullRequest, incident} from './github-disclosure.mjs';
const delivery = pullRequest(plan, {directory, credential, active});
const result = await delivery.execute();
const evidence = incident(directory, plan.taskId);
```

Only expose the bound execute and cancel functions. Supply an active(taskId)
callback that synchronously checks current authority. Use the same approved
task record after client interruption. The host calls GitHub with a single
credential, disables redirects and compares the actor, repository ID,
visibility and both refs before sending the exact screened JSON. GitHub
accepts branch names at creation. It has no atomic expected-SHA or visibility
condition on this endpoint. Coordinate writers. Readback detects some races
**after** disclosure. Stop and inspect any discrepancy.

## Contain only the affected job

1. Cancel the scoped handle before dispatch. A durable exclusive claim retires
   this task even after a restart. A simultaneous attempt may have won. On
   RECONCILE, inspect actual effects and leave unrelated jobs running.
2. Inspect incident events locally. Observed means verified preflight, selected
   means exact payload prepared, attempted means transmission is possible,
   sent means GitHub returned a creation ID and committed means matching readback.
   A missing later event does not prove non-delivery. A local receipt does
   not authenticate a sender. Treat an incomplete or restored store as uncertain.
3. From the trusted host call `await delivery.reconcile()`. This checks
   the current account and local evidence, then reads a recorded PR ID or
   looks up the exact head owner, branch and base across all states. It only
   follows a single candidate and checks the entire PR identity again.
   An empty, ambiguous or failed lookup leaves the result unresolved. If an
   independent trusted record provides a specific ID, use that ID instead.
   Call await delivery.reconcile(number) with the original plan to verify the
   service record. With a lost creation ID, MATCHING_EFFECT means a matching
   resource exists. The creating attempt is unknown. Ref movement, a body edit,
   altered credentials or missing evidence may prevent reconciliation. Never
   resend to discover what happened.
4. Restore the reviewed task context and compare current effects. Keep claims
   and earlier receipts when reverting the adapter. Only a distinct, authorized
   action gets a fresh ID. Account-level revocation, closing a PR and reverting
   a merge are separate effects. No local rollback recalls copies or notifications.

This protocol assumes a trusted host, trusted network transport and a durable
private directory with atomic exclusive creation. Same-user tampering, lost
storage, power-loss durability of directory entries, different stores and
arbitrary direct sends are outside its guarantee. Run the
[fixture suite](github-disclosure-test.mjs) with node --test for cancellation,
handoff, parallel jobs, failed acknowledgement and service changes.

## Publishing a fresh branch

For a single reviewed ordinary commit on the verified base, the trusted host can
first call [branchPublication](github-branch.mjs). Use the same GitHub identity
fields and pins as the PR, plus a trusted checkout, an independently reviewed
author identity in Git name and angle-bracket email format, and the private
host directory, credential and active callback. The author is also the committer.
Keep the credential out of commands and the receipt store.

```js
const branch = branchPublication(plan, {checkout, author, directory, credential, active});
const result = await branch.execute();
```

This path checks the parent, commit message, selected ref and complete changed
regular files from Git objects. It refuses extra parents, unsupported commit
headers, symlinks, gitlinks, opaque files and flagged content. Review missing
coverage separately. Use a trusted Git configuration, environment, helper tools
and hooks. The transport expects the canonical GitHub HTTPS origin and GitHub CLI.
The explicit empty expected value in the lease allows only a new ref. A verified
branch and the PR have separate claims. After ambiguity, call branch.reconcile()
with the original plan to check the current remote ref without pushing again.
The branch may already have been deleted after a merge. Inspect the PR and main
history separately. A failed readback cannot recall published content.

The host rechecks account and repository at PR readback. Neither Git nor the REST
API atomically freezes visibility or account membership for this operation.
This adapter does not intercept other Git clients, release workflows or hooks.
