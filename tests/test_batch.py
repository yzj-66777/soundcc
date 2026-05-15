from pathlib import Path

from soundcc.batch import generate_batch
from soundcc.spreadsheet import SpeechRecord


def test_generate_batch_continues_after_one_record_fails(tmp_path):
    records = [
        SpeechRecord(2, "first", "one"),
        SpeechRecord(3, "second", "two"),
        SpeechRecord(4, "third", "three"),
    ]
    generated = []

    def fake_sapi(text, output_path, voice_index, rate, volume):
        if text == "two":
            raise RuntimeError("temporary engine failure")
        generated.append(Path(output_path).name)

    result = generate_batch(
        records,
        tmp_path,
        "sapi",
        0,
        rate=0,
        volume=100,
        sapi_speaker=fake_sapi,
    )

    assert generated == ["first.wav", "third.wav"]
    assert result.generated == 2
    assert result.failed == 1
    assert result.failures[0].row_number == 3


def test_generate_batch_retries_transient_msc_failures_after_cooldown(tmp_path):
    records = [SpeechRecord(2, "voice", "hello")]
    calls = []
    sleeps = []

    def fake_msc(text, output_path, voice_id, speed, volume, pitch, tail_silence_ms):
        calls.append(Path(output_path).name)
        if len(calls) == 1:
            raise RuntimeError("MSC 语音生成失败：QTTSTextPut 失败，错误码：10140")

    result = generate_batch(
        records,
        tmp_path,
        "msc",
        "xiaoyan",
        rate=0,
        volume=100,
        msc_speaker=fake_msc,
        retry_delays=(30,),
        sleeper=sleeps.append,
    )

    assert calls == ["voice.wav", "voice.wav"]
    assert sleeps == [30]
    assert result.generated == 1
    assert result.failed == 0


def test_generate_batch_skips_existing_exact_wav_for_resume(tmp_path):
    existing = tmp_path / "done.wav"
    existing.write_bytes(b"RIFF" + b"x" * 80)
    records = [
        SpeechRecord(2, "done", "already made"),
        SpeechRecord(3, "new", "needs work"),
    ]
    generated = []
    skipped = []

    def fake_sapi(text, output_path, voice_index, rate, volume):
        generated.append(Path(output_path).name)

    result = generate_batch(
        records,
        tmp_path,
        "sapi",
        0,
        rate=0,
        volume=100,
        sapi_speaker=fake_sapi,
        on_skipped_existing=lambda processed, record, output_path: skipped.append(Path(output_path).name),
    )

    assert skipped == ["done.wav"]
    assert generated == ["new.wav"]
    assert result.generated == 1
    assert result.skipped_existing == 1


def test_generate_batch_passes_msc_personality_settings(tmp_path):
    records = [SpeechRecord(2, "voice", "hello")]
    seen = {}

    def fake_msc(text, output_path, voice_id, speed, volume, pitch, tail_silence_ms):
        seen.update(
            {
                "voice_id": voice_id,
                "speed": speed,
                "volume": volume,
                "pitch": pitch,
                "tail_silence_ms": tail_silence_ms,
            }
        )

    result = generate_batch(
        records,
        tmp_path,
        "msc",
        "xiaoyu",
        rate=-4,
        volume=72,
        msc_pitch=35,
        msc_tail_silence_ms=800,
        msc_speaker=fake_msc,
    )

    assert result.generated == 1
    assert seen == {
        "voice_id": "xiaoyu",
        "speed": 30,
        "volume": 72,
        "pitch": 35,
        "tail_silence_ms": 800,
    }
