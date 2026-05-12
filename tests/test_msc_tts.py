from soundcc.app import _sapi_rate_to_msc_speed
from soundcc import msc_tts
from soundcc.msc_tts import MSC_VOICES, msc_voice_label_to_id, speak_with_msc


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
