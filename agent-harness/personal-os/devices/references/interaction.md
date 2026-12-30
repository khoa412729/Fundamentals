# Interaction vocabulary and techniques
| Intent | Windows keyboard / pointer | Android touch / keyboard |
|---|---|---|
| Activate | Enter, Space, click, double-click when appropriate | tap |
| Context | Shift+F10 or right click | long press |
| Move focus | Tab / Shift+Tab, arrow keys | tap visible field or keyboard navigation when supported |
| Select text | Ctrl+A in field; Shift+arrows; Ctrl+Shift+arrows | long press and selection handles, select all |
| Edit | Ctrl+C/X/V/Z; Backspace/Delete | IME, selection toolbar, clipboard when supported |
| Multi-select | Ctrl+click, Shift+click range | long press then tap additional items |
| Scroll | wheel, PageUp/PageDown, scrollbar, two-finger touchpad equivalent | swipe inside scroll container; fling for long lists |
| Drag | pointer down, move, up | long press and move |
| Zoom | Ctrl+wheel or supported pinch | pinch where supported |
| Navigate | Alt+Tab, Alt+Left, Ctrl+L, Esc as app appropriate | Back, Home, Recents, app toolbar |
| Window | Win+arrow, resize, minimize | app switch and split screen when supported |

Touchpad gestures are intents, not proof of an adapter's multi-finger injection. Use equivalent supported action when unavailable. Gesture semantics: content down means reveal lower rows; on touch this usually moves finger upward. Match coordinates to current capture dimensions and orientation. Distinguish physical screen, client rectangle and scaling. Avoid absolute coordinate reuse after geometry changes.

For batch reading, take overlapping snapshots; retain exact text where needed; deduplicate repeated headers and rows by stable identity, not arbitrary substring. For long lists, detect bottom, unchanged viewport or cycles and inspect alternate container/search/filter. For multi-item tasks track completed identities, not just count. Preserve user-supplied order.

## Explicit pointer and touch intent selection
The optional advisory `inputPlan` helper recognizes tap, double_click, context (right-click / long-press), scroll, drag, gesture, zoom, key and type. Pass `foreground:true` if the user has requested foreground operation, or `isolated:true` for the existing isolated session. Supply the adapter's actually available methods. An empty suggestion means there is no matching abstract method in the supplied list; discover capabilities or use a supported equivalent. It is not a refusal or runtime admission decision. For touchpad, pointer click and scroll equivalents do not establish two-finger or multi-finger gesture delivery. Record the actual delivered mechanism and effect, and distinguish fixture verification from real device gesture injection.

## Adapter route grounding — existing runtime interfaces
`adapterActions({adapter,intent,available,fixture})` maps actual reported operation names to advisory candidates. No execution or admission is performed. Caller-provided availability is necessary; source code alone does not prove current availability. The returned scope and mechanism are explanatory, not new enforcement.

| Existing interface | Actual route | Meaning |
|---|---|---|
| Zenny child | app_invoke / app_native_click | Semantic invocation vs native pointer; existing enrollment and target identity apply |
| Zenny child | navigate_uia / navigate | Semantic vs adaptive navigation; inspect receipt for actual delivery |
| Zenny child | app_scroll | UIA scroll, not physical wheel or touchpad |
| POCO generic act | click / long_click | Accessibility activation |
| POCO generic act | tap_xy / long_xy / swipe_xy | Current-window coordinate gesture |
| POCO generic act | scroll_forward / scroll_backward | Semantic scroll |
| POCO legacy fixture | swipe / pinch | Fixture-specific native gesture implementation, not generic app support |

Swipe does not establish drag-and-drop. Simultaneous stationary two-pointer touch does not establish pinch. Callback completion alone does not prove viewport movement, drop result or zoom. Verify the application state with the existing observation and receipt path. Use the current adapter's normal authorization and capability discovery rather than translating an unsupported operation into a raw command. If the app window is unavailable, distinguish that state from a driver limitation.


## Input and observation refinements

Use these techniques when the actual task or defect makes them useful, through the current adapter.

- For text delivery problems, compare the exact observed field with intended text. If the receiving application is lagging, adapt batching/pacing to the observed response and keep Unicode surrogate pairs intact. A successful injection call is not proof of text delivery. Preserve known partial progress and reconcile before retrying; do not adopt the source project's fixed timing or length budgets.
- For scrolling or transitions, distinguish pre-existing animation from change following the action. Observe until the relevant state is readable or stable when necessary; a failed capture leaves the effect unknown, not a reason by itself to repeat the input.
- For child-session viewers, use the active session's dimensions and actual client viewport/letterbox offsets when mapping pointer coordinates. Separate connection recovery from task replay. A recovered session does not imply that an earlier action failed.
- For switching windows, identify the real target window/process and verify the resulting focus if focus matters. For OCR, use a relevant region, language and output layout (line/table/prose) where supported, and compare with visible evidence when accuracy matters.

These notes are advisory, not a new driver, admission rule, hardcoded retry policy or proof of added hardware capability. See PROVENANCE.md for sources.
