# Chinese WAV TTS Batch Generator Design

## Goal

Build a Windows desktop application that converts multiple Chinese text entries into WAV audio files offline.

The first version targets a simple batch workflow: import a spreadsheet, choose an output folder, select an installed Windows Chinese voice, then generate one WAV file per row.

## Users And Workflow

The user prepares an `.xlsx` or `.csv` table with a header row. The required columns are:

- `文件名`
- `文本内容`

Example:

| 文件名 | 文本内容 |
| --- | --- |
| 欢迎语 | 欢迎使用本系统 |
| 提示音1 | 请稍候 |

The user opens the desktop app, chooses the table file, chooses an output directory, adjusts voice settings, and starts generation. The app writes files such as `欢迎语.wav` and `提示音1.wav` into the selected output directory.

## Scope

Included in version 1:

- Windows desktop GUI.
- Offline speech generation through Windows SAPI.
- Batch import from `.xlsx`.
- Batch import from `.csv`.
- WAV output.
- Voice selection from installed SAPI voices, with Chinese voices shown first when available.
- Speech rate and volume controls.
- Progress bar and generation log.
- Row-level validation and error reporting.

Not included in version 1:

- Cloud TTS services.
- Built-in neural voice models.
- Audio editing.
- MP3 export.
- Multi-speaker dialogue generation.
- Automatic installation of Windows language packs.

## Application Structure

The app will be implemented in Python.

Main components:

- `app.py`: application entry point and Tkinter GUI.
- `spreadsheet.py`: reads `.xlsx` and `.csv` files into normalized records.
- `tts.py`: wraps Windows SAPI voice discovery and WAV generation.
- `validation.py`: validates rows and sanitizes output file names.
- `requirements.txt`: Python dependencies.
- `README.md`: setup and usage instructions.

This keeps file parsing, validation, and speech generation separate from the GUI, so each part can be tested independently.

## GUI Design

The main window contains:

- Spreadsheet picker.
- Output folder picker.
- Voice dropdown.
- Rate control.
- Volume control.
- Start button.
- Progress bar.
- Log panel.

The app disables the Start button while generation is running. It logs successful files, skipped rows, and generation failures.

## Data Flow

1. User selects a spreadsheet file.
2. App detects `.xlsx` or `.csv`.
3. App reads rows and maps required columns.
4. App validates each row:
   - file name is present;
   - text content is present;
   - file name does not contain Windows-invalid path characters after sanitization;
   - duplicate output file names are handled predictably.
5. User chooses output folder and generation settings.
6. App generates each valid row as a WAV file through Windows SAPI.
7. App updates progress and logs results.

## Validation Rules

Invalid rows are skipped, not fatal.

Rules:

- Missing `文件名` skips the row.
- Missing `文本内容` skips the row.
- Invalid filename characters are replaced with `_`.
- Leading and trailing whitespace is removed.
- If a generated file name already exists within the same run, the app appends a numeric suffix such as `_2`.

## Error Handling

The app should show clear GUI messages for whole-task errors:

- unsupported file type;
- missing required columns;
- unreadable spreadsheet;
- missing output folder;
- no available SAPI voices.

Per-row errors are written to the log and do not stop the batch unless SAPI itself cannot generate audio at all.

## Testing

Manual verification:

- Load a valid `.xlsx` with multiple Chinese rows and generate WAV files.
- Load a valid `.csv` with multiple Chinese rows and generate WAV files.
- Confirm invalid rows are skipped and logged.
- Confirm duplicate file names receive suffixes.
- Confirm generated WAV files exist and are non-empty.

Automated tests should cover:

- filename sanitization;
- duplicate filename handling;
- `.csv` parsing;
- `.xlsx` parsing with required columns;
- missing-column validation.

## Packaging

Initial delivery can run from Python with:

```powershell
python app.py
```

After the app works, it can be packaged as a Windows `.exe` with PyInstaller in a later step.
