# SoundCC

SoundCC is a Windows desktop tool for generating Chinese WAV files in batches.

## Setup

Create the virtual environment inside this project so dependencies stay on the project drive:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

```powershell
.\.venv\Scripts\python.exe app.py
```

You can also double-click `run_soundcc.bat` after setup.

The app uses the Windows offline SAPI voices installed on the computer. For Chinese output, install a Chinese Windows voice pack if the voice dropdown does not show a Chinese voice.

The voice dropdown also supports the two voices from `G:\语音软件`:

- 小妍（女声，G盘语音软件）
- 小宇（男声，G盘语音软件）

These two voices use the 32-bit `msc.dll` from `G:\语音软件`, so the app launches `F:\Apps\Python313-32\python.exe` as a helper process when either one is selected.

## Spreadsheet Format

Use `.xlsx` or `.csv` with these columns:

```text
文件名,文本内容
欢迎语,欢迎使用本系统
提示音1,请稍候
```

Each valid row generates one `.wav` file in the selected output folder.

Rows with an empty `文件名` or `文本内容` are skipped and shown in the log. Windows-invalid filename characters are replaced with `_`, and duplicate names receive suffixes such as `_2`.

## Notes

- Keep the virtual environment in `.venv` so Python packages stay inside this project folder.
- Choose an output folder on a non-system drive if you want generated WAV files away from C drive.
- Some restricted sandboxes block Windows SAPI speech calls. Running the app normally on Windows allows SAPI to write WAV files.
