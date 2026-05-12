from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess
import sys
import time
import os


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PYTHON32 = Path(r"F:\Apps\Python313-32\python.exe")
DEFAULT_VOICE_DIR = Path(r"G:\语音软件")
HELPER_SCRIPT = PROJECT_ROOT / "tools" / "msc_tts_helper.py"


@dataclass(frozen=True)
class MscVoice:
    voice_id: str
    label: str


MSC_VOICES = [
    MscVoice("xiaoyan", "小妍（女声，G盘语音软件）"),
    MscVoice("xiaoyu", "小宇（男声，G盘语音软件）"),
]


def msc_is_available(python32: Path = DEFAULT_PYTHON32, voice_dir: Path = DEFAULT_VOICE_DIR) -> bool:
    return python32.exists() and (voice_dir / "msc.dll").exists() and HELPER_SCRIPT.exists()


def speak_with_msc(
    text: str,
    output_path: str | Path,
    voice_id: str,
    speed: int = 50,
    volume: int = 50,
    python32: Path = DEFAULT_PYTHON32,
    voice_dir: Path = DEFAULT_VOICE_DIR,
) -> None:
    if voice_id not in {voice.voice_id for voice in MSC_VOICES}:
        raise ValueError("未知的 MSC 发音人。")
    if not python32.exists():
        raise RuntimeError(f"未找到 32 位 Python：{python32}")
    if not (voice_dir / "msc.dll").exists():
        raise RuntimeError(f"未找到 MSC 语音库：{voice_dir / 'msc.dll'}")

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    command = [
        str(python32),
        str(HELPER_SCRIPT),
        "--voice-dir",
        str(voice_dir),
        "--voice",
        voice_id,
        "--text",
        text,
        "--output",
        str(destination),
        "--speed",
        str(speed),
        "--volume",
        str(volume),
        "--param-profile",
        "classic",
        "--text-encoding",
        "GB2312",
    ]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    last_details = ""
    retry_delays = [1.0, 2.0, 4.0, 6.0]
    for attempt in range(1, len(retry_delays) + 2):
        completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if completed.returncode == 0:
            break

        last_details = completed.stderr.strip() or completed.stdout.strip()
        if attempt <= len(retry_delays) and _is_transient_msc_error(last_details):
            time.sleep(retry_delays[attempt - 1])
            continue
        raise RuntimeError(f"MSC 语音生成失败：{last_details}")
    else:
        raise RuntimeError(f"MSC 语音生成失败：{last_details}")

    if not destination.exists() or destination.stat().st_size <= 44:
        raise RuntimeError("MSC 语音生成失败：未生成有效 WAV 文件。")


def msc_voice_label_to_id(label: str) -> str | None:
    for voice in MSC_VOICES:
        if voice.label == label:
            return voice.voice_id
    return None


def python_executable_hint() -> str:
    return sys.executable


def _is_transient_msc_error(details: str) -> bool:
    return "10140" in details or "QTTSTextPut" in details or "timeout" in details.lower()
