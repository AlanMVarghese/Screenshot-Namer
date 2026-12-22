# Screenshot Namer

A Windows 11 tray utility that renames newly saved screenshots in one selected folder. It processes PNG files directly in that folder only; it does not scan existing files or subfolders.

## Local privacy

OCR runs locally with RapidOCR and ONNX Runtime. Screenshot pixels and OCR text are not uploaded or saved by this app. The application contains no telemetry, update check, cloud service, or network client. The OCR package supplies its inference models, so runtime model downloads are not used.

## Supported files

The initial strict filename rules accept `Screenshot (1).png` (Win+PrtSc sequence names) and `Screenshot 2026-12-22 123456.png` (dated Snipping Tool automatic saves). Windows versions and configurations can differ; other naming patterns are ignored. Editing and later manual-save flows are outside V1.

Generated names include available foreground application, window title, useful OCR text, then local file modification date/time. Components are separated by one ` - ` delimiter and the generated stem is capped at 150 characters. When a component has letters or numbers, punctuation/symbols are removed; symbol-only components retain symbols that Windows allows. Duplicate words are removed case-insensitively across app, title, and OCR text, keeping the first occurrence. OCR keeps at most two lines, ranked by detected text height, estimated ink density (a rough boldness signal), then OCR confidence. URLs and email addresses are removed. Numeric-only lines are considered only when no usable word text remains. This is a visual heuristic: RapidOCR does not report font weight, and dark backgrounds can affect the density estimate. If foreground app/title metadata is absent, the source name is left alone.

The app keeps a short in-memory foreground-window history and ignores Snipping Tool itself, so a save shortly after the capture UI can use the preceding app. Association can still be ambiguous when saves are delayed. OCR has no semantic accuracy guarantee.

## Setup and use

Run `ScreenshotNamer.exe`, choose the screenshot folder, and choose whether to launch at sign-in (on by default). The tray menu toggles renaming, opens settings, changes folder, shows status, and exits. Settings are stored in `%APPDATA%\ScreenshotNamer\settings.json`; startup uses the current-user Windows Run key.

For a source checkout, use Python 3.11+ on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Build a single-file Windows executable with `pyinstaller ScreenshotNamer.spec`. Build and verify the artifact on Windows; no release artifact is checked in. Uninstall by exiting the app, removing its startup entry in settings, and deleting the executable. User settings can be removed from `%APPDATA%\ScreenshotNamer`.

## Implementation choices and limitations

- Capture timestamps are not consistently available from saved files. V1 uses local file modification time as the save-time proxy.
- RapidOCR's packaged ONNX models were selected for offline inference. This adds package size but avoids runtime model downloads.
- Filename eligibility/date format are constants in `app/naming/namer.py`; OCR filtering is isolated in `app/naming/keywords.py`.
- V1 retains a short in-memory foreground-window history to associate the app before Snipping Tool activation.
- A license has not been selected. Add one before publishing public source.
