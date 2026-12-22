# Screenshot Namer — Implementation Plan

This document is the handoff specification for implementing Screenshot Namer. Follow the confirmed requirements below. Do not broaden scope without asking the project owner.

## 1. Product goal

Build a Windows 11 desktop utility that runs in the system tray, watches one user-selected screenshot folder (no subfolders), and renames newly saved screenshots locally. The user should not need to interact with the app for each screenshot.

The app must make no network connections. Screenshots, OCR output, settings, and window history remain on the user's computer. Do not add telemetry, crash uploads, update checks, cloud services, or external AI APIs.

## 2. Confirmed product requirements

- Platform: Windows 11.
- Capture flows: Win+PrtSc and Snipping Tool automatic-save flow. Treat the resulting saved image as the input; editing and later manual-save flows are out of scope.
- Input: PNG for V1. Watch exactly one configured directory, not recursively.
- Process only new files detected after monitoring starts. Do not scan existing files on startup or folder selection.
- Ask the user to choose a screenshot folder during initial setup. Allow changing it later in settings.
- Start automatically at Windows sign-in after setup/configuration. Provide an in-app setting to control this if practical.
- Run local OCR. Keep OCR text only when a quality filter considers it useful; omit weak/generic OCR text. Start with a clear, testable heuristic and make the filter easy to tune.
- Naming components: include every available useful component in this order: application name, window title, useful OCR text, date. The date is always included in generated names.
- App name means the active program's recognizable name (for example, Chrome); window title means the title of that active window.
- If OCR is weak or empty but app name or title is available, still rename using the available app/title plus date.
- If neither application name nor window title is available, leave the original filename unchanged, even if OCR found text.
- Sanitize invalid Windows filename characters, trim whitespace/trailing periods, keep filenames to a sensible bounded length, and never overwrite. Resolve collisions with a numeric suffix such as `(1)`, `(2)`.
- Process only recognized default screenshot filenames. Do not rename files with user-created meaningful names.
- If a screenshot is moved or renamed while OCR is running, cancel processing and preserve the user's change. Check again after OCR and immediately before the final rename.
- No per-app ignored-title list in V1; omit it to keep implementation simple.
- System tray menu: enable/disable automatic renaming, open settings, select/change folder, show status, exit.
- Public sharing target: GitHub. Aim to publish public source plus a ready-to-run Windows release artifact. No license preference has been selected; choose and document a suitable license before public source release.
- No promised user support commitment.

## 3. Decisions to verify during implementation

These details were not specified, so the implementation session should verify them with the owner or investigate the Windows behavior before locking the design:

1. Exact default filename patterns produced by Windows 11 Win+PrtSc and Snipping Tool automatic save. Build positive matching rules from observed examples. Never use a loose rule such as “any PNG with a date.”
2. Timestamp source and formatting. The date must always be included, but the owner has not specified whether it should use file creation/save time or capture time, nor a preferred format. For V1, explain the available Windows timestamp behavior and ask the owner to choose if it affects the implementation.
3. OCR engine and packaging trade-off. Evaluate local Windows OCR and RapidOCR for Windows 11 installability, language support, offline behavior, executable size, and reliability; recommend the simplest dependable option and record the choice. Do not silently add network-dependent model downloads at runtime.
4. Name separator and maximum length. Pick a readable default (for example, `-`) and a conservative length that works with Windows paths; expose constants and document the choice.
5. “Useful OCR” threshold. Begin with deterministic heuristics (discard empty/very short output, repeated UI boilerplate, and low-information text; normalize whitespace). Keep this isolated so it can be improved without changing the pipeline. Do not claim semantic accuracy from a heuristic.

## 4. Recommended implementation stack

Use Python 3.11+ and a small module structure. Confirm current package compatibility during implementation because packaging and OCR integrations can change.

- File events: `watchdog`, configured non-recursively.
- Windows foreground window tracking: Win32 APIs through `pywin32` and/or `ctypes`; use event hooks if practical and a timestamped recent-window history.
- Process metadata: `psutil` only where needed; avoid unnecessary dependencies.
- Queueing: standard-library `queue` and worker thread(s).
- Settings: JSON stored in the user's application data directory, not beside the installed executable.
- Tray: `pystray` with an icon asset and a settings dialog appropriate for a small Windows utility.
- OCR: select after the evaluation in section 3. All OCR inference must run locally.
- Packaging: PyInstaller; build on Windows. Publish a GitHub repository and release artifact when ready.

Use the fewest dependencies that satisfy the requirements. Avoid a large GUI framework unless the chosen settings UI requires it.

## 5. Suggested repository layout

```text
app/
  main.py
  config/
    settings.py
  core/
    watcher.py
    job_manager.py
    window_tracker.py
    capture_context.py
    processor.py
    renamer.py
  ocr/
    engine.py
  naming/
    keywords.py
    namer.py
  ui/
    tray.py
    settings_dialog.py
assets/
  tray icon files
tests/
requirements.txt
README.md
LICENSE                 # add after owner chooses or accepts a license
IMPLEMENTATION_PLAN.md
```

Keep the watcher callback fast: it should validate basic extension/name eligibility and enqueue a job, not perform OCR.

## 6. Processing design

1. Watch the configured folder non-recursively for created PNG files. Handle editor/capture software patterns that create a temporary file then move it into place; deduplicate duplicate events.
2. Accept only recognized default screenshot names. Initially ignore unrelated image files and files that already have custom names.
3. Queue a job containing original path, original name, event time, and available file identity/stat metadata. Do not block the watcher.
4. Wait for file stability (for example, repeated unchanged size/mtime checks with a bounded timeout). Skip files that disappear or never stabilize.
5. Associate the screenshot with a likely active app using timestamped foreground-window history. Ignore Snipping Tool and other capture UI as context. For Snipping Tool, use the most recent valid foreground app immediately before the capture UI became active. For Win+PrtSc, use the relevant recent foreground app at capture time. Use a confidence window; omit app context when ambiguous.
6. Track file rename/move events while the job is processing. If the source is renamed or moved before processing completes, cancel the job. Also verify after OCR that the original path/name and identity are still valid. A path-only check is insufficient if it can be avoided; use Windows file identity or equivalent metadata to distinguish replacement files.
7. Run local OCR on a worker. Extract and rank candidate text using deterministic, documented rules. Exclude generic UI labels, low-information output, and unusably short results. Never send the image or extracted text over the network.
8. Build a name from available app name, window title, useful OCR text, and mandatory date, in that order. If app and title are both unavailable, skip renaming and preserve the original filename.
9. Sanitize the proposed name for Windows. Keep `.png`. Before final rename, verify again that the source still exists, has not moved/changed, and still has its original recognized default filename. Choose a non-existing destination using numeric suffixes. Use a non-overwriting/atomic rename operation where possible and handle races by trying the next suffix.
10. Record an in-memory status/result for tray status and debugging. Do not persist screenshot contents or OCR text unless the owner later asks for a history feature (out of V1 scope).

### Safety and cancellation details

The agreed behavior is to monitor for a rename/move during OCR and cancel when detected, then check after OCR and immediately before renaming. Preserve user changes. Do not rely on Windows file history/journaling as the primary mechanism. Watcher events can be delayed or missed, so retain the post-OCR and pre-rename checks. Never overwrite an existing file.

There is a small race between the final check and rename; use a safe filesystem operation and collision handling to minimize it. If file identity cannot be established reliably, prefer skipping the rename over risking a user's changed or replacement file.

## 7. Settings and tray behavior

Persist at least:

- selected screenshot folder;
- automatic renaming enabled/disabled;
- launch at Windows sign-in enabled/disabled (enabled by default after setup).

On first launch, show a setup flow to choose a folder and configure startup. Do not monitor or process existing files as part of setup. Tray status should distinguish at least: watching, disabled, folder unavailable, and processing/idle. Exit should stop the observer and workers cleanly.

## 8. Staged delivery

### Phase 1 — Repository and capture/file behavior

- Inspect existing repository and follow any applicable `AGENTS.md` instructions.
- Verify Windows 11 default filename examples for both supported capture flows.
- Build a small watcher/queue prototype and confirm non-recursive detection, file stability checks, and event deduplication.
- Build foreground-window tracking and validate the context rules, especially Chrome → Snipping Tool → saved screenshot.

### Phase 2 — OCR and name quality

- Compare OCR engine options and packaging implications.
- Implement local OCR behind a small interface.
- Add text normalization and usefulness filtering.
- Validate output on representative screenshots and tune the heuristic without changing privacy guarantees.

### Phase 3 — Safe name generation and rename

- Implement availability-ordered naming, mandatory date, Windows sanitization, length limits, and numeric collision suffixes.
- Implement recognized-default-name eligibility.
- Implement cancellation/verification around OCR and final non-overwriting rename.

### Phase 4 — User-facing app

- Add first-run setup, settings persistence, tray menu/status, startup-at-login configuration, and clean shutdown.
- Make startup opt-in/clear in setup and reflect the confirmed default (enabled after setup).
- Ensure folder changes stop the old watcher and start a watcher on the new folder without scanning existing files.

### Phase 5 — Packaging and sharing

- Package a Windows 11 build with PyInstaller and verify it works on a clean Windows 11 machine without Python installed.
- Document installation, setup, supported capture flows, local-only privacy, limitations, and removal steps.
- Add license after owner decision.
- Publish source and release artifact to GitHub only when the owner is ready to publish.

## 9. Completion criteria

- New eligible Win+PrtSc and Snipping Tool auto-saved PNGs are detected in the configured top-level folder and processed asynchronously.
- Existing files and nested subfolders are not processed.
- App/window context is included only when sufficiently reliable; capture UI is not mistaken for the source app.
- Good OCR text appears in a generated name; poor/empty OCR is omitted while app/title and date still work.
- If both app and title are unavailable, original name remains unchanged.
- Custom-named files remain unchanged.
- A user move/rename during OCR cancels the job; post-OCR and pre-rename checks prevent stale work from changing a file.
- Name collisions never overwrite and receive numeric suffixes.
- Tray/settings/startup behavior works and is understandable to a Windows 11 user.
- No network access is made by the application.
- The packaged release runs without a separately installed Python runtime.

## 10. Instructions to the implementation chat

Start by inspecting the repository and its local instructions. Then report the unresolved decisions from section 3 and ask the owner only for choices needed before coding. Keep the implementation local and staged. Do not publish to GitHub, choose a license on the owner's behalf, or introduce network behavior without explicit owner direction. Do not add tests unless the owner requests testing; when they do, verify the safety and file-race cases as well as normal flows.
