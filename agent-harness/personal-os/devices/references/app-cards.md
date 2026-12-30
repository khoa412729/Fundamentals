# App cards

Hints from real runs, not promises: apps change. Each POCO card says when it was seen. Steps are those of `app_session.py` in the POCO runtime.

## POCO (Android 16, AI Connector 5.5.2)

Seen on 26 December 2026 on hidden displays, with the phone locked, unless a card says otherwise.

- **YouTube** `com.google.android.youtube`. Shortest search: `go "https://www.youtube.com/results?search_query=…"` with the words URL-encoded, then `wait "lượt xem"`. By hand: `tap "Tìm kiếm"`, `type - "…"`, `key enter`. Each result is one text: title, views, channel, age. A paused video of the owner stays in the small player with its own buttons (`#modern_miniplayer_…`); leave it. The search goes into the owner's history. The result list can start a preview with sound.
- **Chrome** `com.android.chrome`. `go https://…` opens a new tab; `text` returns the whole page at once. End with `key back` and then `close`: Back closes that tab, and without it the tab stays among the owner's.
- **Google Play** `com.android.vending`. `go "market://details?id=PACKAGE"`, `wait "Đã tải xuống"`, then `look` or `text`: rating, size, downloads. One session can visit several pages in turn.
- **Clock** `com.android.deskclock`. Tabs at the bottom: Báo thức, Đồng hồ thế giới, Bấm giờ, Hẹn giờ. `chain` between them took 1.5 s for four in the earlier observation; `text all` reads all alarms. **30 December, Android 16, POCO 6.0.1-poco/144:** the actual header `com.android.deskclock:id/action_bar_title_expand` distinguishes selected pages; tab labels themselves stay visible. For verified batch navigation use the existing `App.ask("job-run", plan=...)` with target label and post label + this observed title resource ID. Three distinct postconditions and final selected tab verified, then restored the original tab and closed. `look` selected evidence gave 5/5 exact on the real stopwatch task. [Measured receipt and recipe](../../../../agent-harness/resource/README.md#focused-gui-observation-and-verified-batching-on-poco).
- **Calculator** `com.miui.calculator`. The default size works; if a tab is cut off, open it with `1268x2756/520`. The old sum is still there: `tap 245,789` (`xóa`, `#btn_c_s`) clears it. The keys have Vietnamese names: `tap 1 2 8 nhân 3 "," 5 bằng`. The result is `#result`. Text put into the display is shown but not worked out.
- **Text files in Download.** The plan operation `open_text_file` opens the file in File Manager and checks its content: 4.8 s. To read a file, read `/mnt/shared` in Debian.
- **Settings** `com.android.settings`. Often open on the owner's screen, and then refused on a hidden display. Prefer `settings get`, `dumpsys` or `getprop`. Plan goals exist for About, Wi-Fi and Bluetooth (22 December).
- **Wild Rift** `com.riotgames.league.wildriftvn`. No readable items: work from pictures. Champions run of 17 December: 2756x1268 at 520 dpi, 230 images, sizes and names checked in Drive. The layout on a hidden display differs from the owner's screen at the same size. If the start page hangs at 100 %, close the session and open it again. It needs much memory; look at `available_ram_bytes` first.
- **Google Drive uploads** through the file picker (17 December). Open the exact folder link and check account and folder title. Pick files from a short folder of your own in Download. Read names cell by cell; OCR mixes up O and 0. Accepted is not uploaded: compare names and sizes in Drive, and never upload again because the confirmation was missed.
- **Messenger** `com.facebook.orca`. Rules from the retired workflow of December; it made drafts and never sent on record. Check the name in the conversation's header, not only the row. Do not overwrite a draft. Read the text back, find exactly one `Gửi` button, press it once, and look for the message in the conversation and an empty field. If that is not seen, report it and do not press again. Opening a conversation marks it as read. The owner has shelved the reply test through notifications.
- **Xiaomi's own apps** (Themes and others) can put an advertisement on the owner's screen from a hidden display (22 December). Do not open them to look around.

# General hypotheses (not live-accepted)
## Zalo Windows / Android
Search recipient by supplied name; disambiguate using visible identity if multiple matches. Inspect active conversation and compose field. Enter exact text; verify composition; execute requested send; verify outgoing item in the same conversation, reconciling uncertain sends before another attempt. For attachment use existing file picker and verify item/upload result.
## File Explorer / Android file manager
Confirm path, choose stable filename identities, use range or multi-select when appropriate; compare resulting names/count. When copying do not confuse move with copy.
## Google Drive
Inspect current folder and target parent. Create folders only when requested or needed for specified hierarchy; upload selected files; verify exact filenames and counts after completion. Reconcile already-present files before retry.
## Gallery / long game-description list
Inspect selected identity, capture text with overlapping viewport scrolls until end. For multiple items retain separate IDs and receipts, not a fixed count of screenshots. Do not infer a completed capture from a screenshot directory.
## Chrome
Use browser adapter if it represents the intended session; otherwise use existing desktop/mobile adapter. Use address bar/search, tab switching, page scrolling and UI-specific evidence.

The general cards are hypotheses. Extend any card only with observed version, device, outcome and evidence reference; never store secrets or private message bodies in this public repository.
