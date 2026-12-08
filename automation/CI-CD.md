# Apps Script CI/CD — operational guide

CI runs without Google credentials. CD targets only the existing bound project 1AIV9mrDS4aVcRz1PmyAqjVz6S-WI6pqSmwii9X_8v9zmMwDjAoIE5Hfs; no new project, trigger or web deployment. The release pointer is [release.json](release.json). Initial release is the already accepted v0.2.0; first run in verify mode must not write. Promotion requires a baseline match; the worker's existing manifest and filename are preserved. Source-only synchronization is not runtime acceptance.

## One-time owner steps (Windows)
1. At https://script.google.com/home/usersettings enable Google Apps Script API.
2. In Google Cloud Console create a dedicated project, enable Apps Script API, configure Google Auth Platform consent and create a Desktop OAuth client. Download the client JSON locally. Use your own OAuth client, not the clasp default. For External/Testing add your own Google account as a test user. Testing refresh tokens generally expire after seven days; consider Production for sustained personal use subject to Google's consent/verification requirements. Never post credentials in chat or commit them.
3. Install Node.js 22 LTS or newer supported version. In PowerShell, use an isolated scratch folder and the following commands (replace the path to your downloaded OAuth client JSON):
```powershell
$creds = (Resolve-Path "$HOME\Downloads\client_secret.json").Path
$dir = Join-Path $env:TEMP ("acc-auth-" + [guid]::NewGuid())
New-Item -ItemType Directory $dir | Out-Null
Push-Location $dir
'{"scriptId":"1AIV9mrDS4aVcRz1PmyAqjVz6S-WI6pqSmwii9X_8v9zmMwDjAoIE5Hfs"}' | Set-Content -Encoding ascii .clasp.json
'{"timeZone":"Asia/Ho_Chi_Minh","oauthScopes":["https://www.googleapis.com/auth/script.projects","https://www.googleapis.com/auth/userinfo.email","https://www.googleapis.com/auth/userinfo.profile"]}' | Set-Content -Encoding ascii appsscript.json
npx --yes --package=@google/clasp@3.4.1 clasp --auth "$dir\auth.json" login --creds "$creds" --use-project-scopes
if ($LASTEXITCODE -ne 0 -or !(Test-Path "$dir\auth.json")) { throw "Login not confirmed. Stop and troubleshoot." }
Get-Content -Raw "$dir\auth.json" | Set-Clipboard
Pop-Location
```
The scratch manifest is only for requesting OAuth scopes; never push it. The script.projects scope can manage all Apps Script projects accessible to the authenticated Google account, not only this project. The workflow restricts its target in code; protect the repository and its Actions credentials. If the consent screen asks for unexpected scopes, cancel.
4. Open https://github.com/khoa412729/Fundamentals/settings/secrets/actions → New repository secret. Name: APPS_SCRIPT_CLASPRC. Paste from clipboard directly into the secret field; do not paste into chat, terminal output, a file in the repository or an issue. Clear clipboard afterward (`Set-Clipboard -Value ' '`), securely remove scratch folder after verification. If auth file was not created at the explicit location, do not copy your entire existing global credential store; troubleshoot.
5. Open https://github.com/khoa412729/Fundamentals/actions/workflows/apps-script-cd.yml → Run workflow → branch main → mode verify. Check both jobs pass and message "Verified target 0.2.0; no write needed." A source mismatch blocks; never force around it.
6. After verify passes, create repository Actions variable APPS_SCRIPT_CD_ENABLED=true in Settings → Secrets and variables → Actions → Variables. Future intentional changes to release.json on main promote after CI. Other source edits do not trigger CD. No PR receives Google credentials. If credentials expire or consent changes, reauthorize directly.

## Release protocol
- Candidate files are version-specific under apps-script; keep prior source immutable. Run CI and review code before changing release.json. Use its exact Git blob hash; bump revision; previousSource/previousBlob refer to actually verified deployed source. Release source must declare the fixed bound sheet ID and pass selfTest. Do not introduce new OAuth scopes without owner approval. Commit release pointer on main only after review; deployment job tests before syncing.
- CD clones remote into a clean temporary directory, requires exactly one JS/GS source and appsscript.json, compares source with target/expected baseline, checks remote again, writes only existing source, pushes via clasp, then clones and verifies source and manifest. Unexpected remote edits or extra files stop deployment. There is no atomic remote compare-and-swap; do not edit Apps Script during releases. A successful push changes trigger HEAD; verify with fresh SYSTEM_HEALTH/PING queue rows and read actual results.
- Rollback: disable automatic CD if necessary, set release pointer to last accepted version with current remote as previous baseline, promote through the same checks. Never delete or recreate the existing trigger. In a failed post-push verification inspect remote before retry; rollback is explicit, not blind.
- Stop: set APPS_SCRIPT_CD_ENABLED=false and delete secret/revoke dedicated OAuth grant if needed. GitHub CI continues. Neither secrets nor downloaded client files are stored in repo.
- Historical bootstrap: CI/CD v0.2.1 was accepted and subsequent releases deployed automatically. See versioned acceptance reports; do not repeat initial authentication unless access is lost.

References: https://developers.google.com/apps-script/api/how-tos/enable ; https://github.com/google/clasp ; https://developers.google.com/identity/protocols/oauth2


## v0.6 guarded release protocol (revision >= 6)
1. Stop new submissions and read all Commands rows. Require zero PENDING/other rows; retain historical records. Set Ops!B2 to PAUSE and confirm worker acknowledges PAUSED where the deployed version supports it. Prior v0.5 ignores Ops, so submission freeze is essential.
2. Observe live queue and control state and record release.json preflight: workbookId, pending=0, other=0, queueRows, maintenanceMode=PAUSE, observedAtUtc (canonical ISO UTC). Use a fresh observation. Set previousVersion, previousSource and previousBlob to verified remote baseline, intent=promote or rollback, increment revision. Keep source immutable. CD validates attestation fields, direction, age <=15 minutes, and remote baseline; it does not independently read live Sheets with existing OAuth scope.
3. Confirm actual CD source and manifest readback. On failure inspect remote before any new release. Do not overlap deployments or manual source edits.
4. Once target source verified, set Ops!B2 RUN when target supports Ops and run fresh smoke tests. Active v0.6 schema-2 checkpoints cannot be resumed by older source. Drain before rollback. Source rollback alone does not prove runtime rollback.
5. Actual v0.6 drill: revision 6 promote, revision 7 rollback to v0.5, revision 8 re-promote v0.6, all source readbacks verified. See [acceptance report](acceptance-v0.6.0.json); runtime acceptance is tracked separately.
