import subprocess

from soundcc.batch import _sapi_rate_to_msc_speed
from soundcc import msc_tts
from soundcc.msc_tts import MSC_VOICES, helper_script_path, msc_voice_label_to_id, speak_with_msc


def test_msc_voice_labels_map_to_ids():
    assert [voice.voice_id for voice in MSC_VOICES] == ["xiaoyan", "xiaoyu"]
    assert msc_voice_label_to_id("小妍（女声，G盘语音软件）") == "xiaoyan"
    assert msc_voice_label_to_id("小宇（男声，G盘语音软件）") == "xiaoyu"


def test_sapi_rate_maps_to_msc_speed_range():
    assert _sapi_rate_to_msc_speed(-10) == 0
    assert _sapi_rate_to_msc_speed(0) == 50
    assert _sapi_rate_to_msc_speed(10) == 100


def test_speak_with_msc_retries_transient_failures(tmp_path, monkeypatch):
    python32 = tmp_path / "python.exe"
    python32.write_text("", encoding="utf-8")
    voice_dir = tmp_path / "voice"
    voice_dir.mkdir()
    (voice_dir / "msc.dll").write_text("", encoding="utf-8")
    output = tmp_path / "out.wav"
    calls = []

    class Completed:
        def __init__(self, returncode, stderr=""):
            self.returncode = returncode
            self.stderr = stderr
            self.stdout = ""

    def fake_run(command, **kwargs):
        calls.append(command)
        if len(calls) == 1:
            return Completed(1, "QTTSTextPut 失败，错误码：10140")
        output.write_bytes(b"RIFF" + b"x" * 80)
        return Completed(0)

    monkeypatch.setattr(msc_tts.subprocess, "run", fake_run)
    monkeypatch.setattr(msc_tts.time, "sleep", lambda seconds: None)

    speak_with_msc("测试", output, "xiaoyan", python32=python32, voice_dir=voice_dir)

    assert len(calls) == 2
    assert output.stat().st_size > 44


def test_session_begin_failures_are_treated_as_transient():
    assert msc_tts._is_transient_msc_error("QTTSSessionBegin 失败，错误码：10214")
    assert msc_tts._is_transient_msc_error("QTTSSessionBegin 失败，错误码：10114")


def test_speak_with_msc_passes_pitch_and_tail_silence_to_helper(tmp_path, monkeypatch):
    python32 = tmp_path / "python.exe"
    python32.write_text("", encoding="utf-8")
    voice_dir = tmp_path / "voice"
    voice_dir.mkdir()
    (voice_dir / "msc.dll").write_text("", encoding="utf-8")
    output = tmp_path / "out.wav"
    seen = {}

    class Completed:
        returncode = 0
        stderr = ""
        stdout = ""

    def fake_run(command, **kwargs):
        seen["command"] = command
        output.write_bytes(b"RIFF" + b"x" * 80)
        return Completed()

    monkeypatch.setattr(msc_tts.subprocess, "run", fake_run)

    speak_with_msc(
        "测试",
        output,
        "xiaoyan",
        speed=42,
        volume=83,
        pitch=61,
        tail_silence_ms=900,
        python32=python32,
        voice_dir=voice_dir,
    )

    command = seen["command"]
    assert command[command.index("--pitch") + 1] == "61"
    assert command[command.index("--tail-silence-ms") + 1] == "900"


def test_speak_with_msc_hides_helper_console_on_windows(tmp_path, monkeypatch):
    python32 = tmp_path / "python.exe"
    python32.write_text("", encoding="utf-8")
    voice_dir = tmp_path / "voice"
    voice_dir.mkdir()
    (voice_dir / "msc.dll").write_text("", encoding="utf-8")
    output = tmp_path / "out.wav"
    seen = {}

    class Completed:
        returncode = 0
        stderr = ""
        stdout = ""

    def fake_run(command, **kwargs):
        seen.update(kwargs)
        output.write_bytes(b"RIFF" + b"x" * 80)
        return Completed()

    monkeypatch.setattr(msc_tts.subprocess, "run", fake_run)

    speak_with_msc("测试", output, "xiaoyan", python32=python32, voice_dir=voice_dir)

    assert seen["creationflags"] & subprocess.CREATE_NO_WINDOW
    assert seen["startupinfo"].dwFlags & subprocess.STARTF_USESHOWWINDOW
    assert seen["startupinfo"].wShowWindow == subprocess.SW_HIDE


def test_helper_script_path_uses_pyinstaller_temp_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(msc_tts.sys, "_MEIPASS", str(tmp_path), raising=False)

    assert helper_script_path() == tmp_path / "tools" / "msc_tts_helper.py"
