# Chinese WAV TTS Batch Generator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Windows desktop app that imports Chinese text rows from `.xlsx` or `.csv` and generates one offline WAV file per row.

**Architecture:** Keep the GUI thin. Put spreadsheet reading, row validation, and Windows SAPI speech generation in separate modules under `src/soundcc`, with tests covering the non-GUI behavior.

**Tech Stack:** Python, Tkinter, Windows SAPI through `pywin32`, `.xlsx` parsing through `openpyxl`, tests through `pytest`.

---

## File Structure

- `src/soundcc/__init__.py`: package marker.
- `src/soundcc/validation.py`: filename sanitization, row validation, duplicate output naming.
- `src/soundcc/spreadsheet.py`: `.csv` and `.xlsx` import into typed records.
- `src/soundcc/tts.py`: Windows SAPI voice discovery and WAV generation.
- `src/soundcc/app.py`: Tkinter desktop application.
- `app.py`: root launcher for `soundcc.app`.
- `tests/test_validation.py`: validation unit tests.
- `tests/test_spreadsheet.py`: spreadsheet parser unit tests.
- `requirements.txt`: runtime dependencies.
- `requirements-dev.txt`: test dependencies.
- `README.md`: setup and usage instructions.
- `examples/sample.csv`: sample batch input.

## Task 1: Project Skeleton

**Files:**
- Create: `src/soundcc/__init__.py`
- Create: `app.py`
- Create: `requirements.txt`
- Create: `requirements-dev.txt`
- Create: `README.md`

- [ ] **Step 1: Add package marker**

Create `src/soundcc/__init__.py`:

```python
"""SoundCC Chinese WAV batch generator."""
```

- [ ] **Step 2: Add root launcher**

Create `app.py`:

```python
from soundcc.app import main


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Add dependencies**

Create `requirements.txt`:

```text
openpyxl>=3.1.2
pywin32>=306; platform_system == "Windows"
```

Create `requirements-dev.txt`:

```text
-r requirements.txt
pytest>=8.0.0
```

- [ ] **Step 4: Add initial README**

Create `README.md` with Windows setup, virtual environment, run command, and spreadsheet format.

- [ ] **Step 5: Commit**

Run:

```powershell
& 'F:\Apps\Git\cmd\git.exe' add src/soundcc/__init__.py app.py requirements.txt requirements-dev.txt README.md
& 'F:\Apps\Git\cmd\git.exe' commit -m "chore: add python project skeleton"
```

## Task 2: Validation

**Files:**
- Create: `src/soundcc/validation.py`
- Create: `tests/test_validation.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_validation.py`:

```python
from soundcc.validation import make_unique_filename, sanitize_filename, validate_row


def test_sanitize_filename_replaces_windows_invalid_characters():
    assert sanitize_filename('欢迎<语>:1') == '欢迎_语__1'


def test_validate_row_requires_filename_and_text():
    assert validate_row(2, '', '你好').is_valid is False
    assert validate_row(3, 'a', '').is_valid is False
    assert validate_row(4, 'a', '你好').is_valid is True


def test_make_unique_filename_adds_suffix_for_duplicates():
    used = set()
    assert make_unique_filename('提示', used) == '提示.wav'
    assert make_unique_filename('提示', used) == '提示_2.wav'
    assert make_unique_filename('提示.wav', used) == '提示_3.wav'
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
python -m pytest tests/test_validation.py -v
```

Expected: import failure because `soundcc.validation` does not exist.

- [ ] **Step 3: Implement validation**

Create `src/soundcc/validation.py` with:

```python
from dataclasses import dataclass
from pathlib import Path
import re


INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


@dataclass(frozen=True)
class RowValidation:
    row_number: int
    filename: str
    text: str
    is_valid: bool
    message: str = ""


def sanitize_filename(value: str) -> str:
    cleaned = INVALID_FILENAME_CHARS.sub("_", str(value).strip())
    cleaned = cleaned.rstrip(". ")
    return cleaned


def validate_row(row_number: int, filename: object, text: object) -> RowValidation:
    raw_filename = "" if filename is None else str(filename).strip()
    raw_text = "" if text is None else str(text).strip()
    if not raw_filename:
        return RowValidation(row_number, "", raw_text, False, "文件名为空")
    if not raw_text:
        return RowValidation(row_number, sanitize_filename(raw_filename), "", False, "文本内容为空")
    cleaned_filename = sanitize_filename(raw_filename)
    if not cleaned_filename:
        return RowValidation(row_number, "", raw_text, False, "文件名无效")
    return RowValidation(row_number, cleaned_filename, raw_text, True)


def make_unique_filename(base_name: str, used_names: set[str]) -> str:
    stem = Path(base_name).stem if Path(base_name).suffix.lower() == ".wav" else base_name
    candidate = f"{stem}.wav"
    index = 2
    while candidate.lower() in used_names:
        candidate = f"{stem}_{index}.wav"
        index += 1
    used_names.add(candidate.lower())
    return candidate
```

- [ ] **Step 4: Run tests to verify pass**

Run:

```powershell
python -m pytest tests/test_validation.py -v
```

Expected: all tests pass.

- [ ] **Step 5: Commit**

Run:

```powershell
& 'F:\Apps\Git\cmd\git.exe' add src/soundcc/validation.py tests/test_validation.py
& 'F:\Apps\Git\cmd\git.exe' commit -m "feat: add row validation"
```

## Task 3: Spreadsheet Import

**Files:**
- Create: `src/soundcc/spreadsheet.py`
- Create: `tests/test_spreadsheet.py`
- Create: `examples/sample.csv`

- [ ] **Step 1: Write parser tests**

Create `tests/test_spreadsheet.py`:

```python
import csv

from openpyxl import Workbook

from soundcc.spreadsheet import read_records


def test_read_csv_records(tmp_path):
    path = tmp_path / "input.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["文件名", "文本内容"])
        writer.writeheader()
        writer.writerow({"文件名": "欢迎语", "文本内容": "欢迎使用本系统"})

    records = read_records(path)

    assert len(records.valid) == 1
    assert records.valid[0].filename == "欢迎语"
    assert records.valid[0].text == "欢迎使用本系统"


def test_read_xlsx_records(tmp_path):
    path = tmp_path / "input.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["文件名", "文本内容"])
    sheet.append(["提示音1", "请稍候"])
    workbook.save(path)

    records = read_records(path)

    assert len(records.valid) == 1
    assert records.valid[0].filename == "提示音1"
    assert records.valid[0].text == "请稍候"


def test_missing_columns_raises_clear_error(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("名称,内容\nA,B\n", encoding="utf-8")

    try:
        read_records(path)
    except ValueError as exc:
        assert "缺少必要列" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
python -m pytest tests/test_spreadsheet.py -v
```

Expected: import failure because `soundcc.spreadsheet` does not exist.

- [ ] **Step 3: Implement parser**

Create `src/soundcc/spreadsheet.py` with `SpeechRecord`, `ReadResult`, `read_records`, CSV reader, XLSX reader, header validation, and row validation using `validate_row`.

- [ ] **Step 4: Add sample CSV**

Create `examples/sample.csv`:

```text
文件名,文本内容
欢迎语,欢迎使用本系统
提示音1,请稍候
```

- [ ] **Step 5: Run parser tests**

Run:

```powershell
python -m pytest tests/test_spreadsheet.py tests/test_validation.py -v
```

Expected: all tests pass.

- [ ] **Step 6: Commit**

Run:

```powershell
& 'F:\Apps\Git\cmd\git.exe' add src/soundcc/spreadsheet.py tests/test_spreadsheet.py examples/sample.csv
& 'F:\Apps\Git\cmd\git.exe' commit -m "feat: add spreadsheet import"
```

## Task 4: Windows SAPI TTS

**Files:**
- Create: `src/soundcc/tts.py`

- [ ] **Step 1: Implement SAPI wrapper**

Create `src/soundcc/tts.py` with:

```python
from dataclasses import dataclass
from pathlib import Path


SSFM_CREATE_FOR_WRITE = 3
SAFT_44KHZ_16BIT_MONO = 22


@dataclass(frozen=True)
class VoiceInfo:
    index: int
    name: str
    description: str
    language: str


def _require_win32com():
    try:
        import win32com.client
    except ImportError as exc:
        raise RuntimeError("缺少 pywin32，无法调用 Windows SAPI。请安装 requirements.txt。") from exc
    return win32com.client
```

Then add `list_voices()` and `speak_to_wav()` using `SAPI.SpVoice` and `SAPI.SpFileStream`.

- [ ] **Step 2: Manual smoke test command**

Run:

```powershell
python -c "from soundcc.tts import list_voices; print([v.name for v in list_voices()])"
```

Expected: prints installed voices or a clear error.

- [ ] **Step 3: Commit**

Run:

```powershell
& 'F:\Apps\Git\cmd\git.exe' add src/soundcc/tts.py
& 'F:\Apps\Git\cmd\git.exe' commit -m "feat: add windows sapi wav generation"
```

## Task 5: Tkinter GUI

**Files:**
- Create: `src/soundcc/app.py`
- Modify: `README.md`

- [ ] **Step 1: Implement GUI**

Create `src/soundcc/app.py` with a `SoundCCApp` class that builds file pickers, output picker, voice dropdown, rate scale, volume scale, start button, progress bar, and log panel.

- [ ] **Step 2: Wire generation**

Connect the Start button to read records, validate output folder, call `speak_to_wav` for each valid record, update progress, and log skipped rows.

- [ ] **Step 3: Run app manually**

Run:

```powershell
python app.py
```

Expected: the window opens, voice dropdown is populated or shows a clear message.

- [ ] **Step 4: Commit**

Run:

```powershell
& 'F:\Apps\Git\cmd\git.exe' add src/soundcc/app.py README.md
& 'F:\Apps\Git\cmd\git.exe' commit -m "feat: add batch wav gui"
```

## Task 6: Verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Run automated tests**

Run:

```powershell
python -m pytest -v
```

Expected: all tests pass.

- [ ] **Step 2: Run manual SAPI generation**

Use `examples/sample.csv`, choose a temporary output folder under `G:\codex\soundcc\output`, and generate WAV files.

Expected: `欢迎语.wav` and `提示音1.wav` exist and are non-empty.

- [ ] **Step 3: Document known Windows voice-pack dependency**

Update `README.md` to explain that Windows must have at least one installed Chinese SAPI voice for Chinese output.

- [ ] **Step 4: Final commit**

Run:

```powershell
& 'F:\Apps\Git\cmd\git.exe' add README.md
& 'F:\Apps\Git\cmd\git.exe' commit -m "docs: add verification notes"
```
