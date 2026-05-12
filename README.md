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

## Spreadsheet Format

Use `.xlsx` or `.csv` with these columns:

```text
文件名,文本内容
欢迎语,欢迎使用本系统
提示音1,请稍候
```

Each valid row generates one `.wav` file in the selected output folder.

