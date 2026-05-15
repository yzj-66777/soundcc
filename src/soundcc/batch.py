from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
import time

from soundcc.msc_tts import speak_with_msc, _is_transient_msc_error
from soundcc.spreadsheet import SpeechRecord
from soundcc.tts import speak_to_wav
from soundcc.validation import make_unique_filename


@dataclass(frozen=True)
class BatchFailure:
    row_number: int
    filename: str
    message: str


@dataclass(frozen=True)
class BatchResult:
    generated: int
    failed: int
    skipped_existing: int
    failures: list[BatchFailure]


GeneratedCallback = Callable[[int, SpeechRecord, Path], None]
FailedCallback = Callable[[int, SpeechRecord, Path, Exception], None]
SkippedExistingCallback = Callable[[int, SpeechRecord, Path], None]
SapiSpeaker = Callable[[str, str | Path, int | None, int, int], None]
MscSpeaker = Callable[[str, str | Path, str, int, int, int, int], None]
Sleeper = Callable[[float], None]


def generate_batch(
    records: Iterable[SpeechRecord],
    output_dir: str | Path,
    engine: str,
    selected_voice: str | int,
    rate: int,
    volume: int,
    *,
    sapi_speaker: SapiSpeaker = speak_to_wav,
    msc_speaker: MscSpeaker = speak_with_msc,
    on_generated: GeneratedCallback | None = None,
    on_failed: FailedCallback | None = None,
    on_skipped_existing: SkippedExistingCallback | None = None,
    msc_pitch: int = 50,
    msc_tail_silence_ms: int = 500,
    retry_delays: tuple[float, ...] = (30.0, 60.0, 120.0),
    sleeper: Sleeper = time.sleep,
) -> BatchResult:
    destination_dir = Path(output_dir)
    existing_names = {path.name.lower() for path in destination_dir.glob("*.wav")}
    used_names = set(existing_names)
    processed = 0
    generated = 0
    skipped_existing = 0
    failures: list[BatchFailure] = []

    for record in records:
        processed += 1
        preferred_filename = _preferred_wav_filename(record.filename)
        if preferred_filename.lower() in existing_names:
            skipped_existing += 1
            output_path = destination_dir / preferred_filename
            if on_skipped_existing:
                on_skipped_existing(processed, record, output_path)
            continue

        filename = make_unique_filename(record.filename, used_names)
        output_path = destination_dir / filename
        try:
            _speak_record(
                record,
                output_path,
                engine,
                selected_voice,
                rate,
                volume,
                sapi_speaker,
                msc_speaker,
                msc_pitch,
                msc_tail_silence_ms,
                retry_delays,
                sleeper,
            )
        except Exception as exc:
            failures.append(BatchFailure(record.row_number, output_path.name, str(exc)))
            if on_failed:
                on_failed(processed, record, output_path, exc)
            continue

        generated += 1
        if on_generated:
            on_generated(processed, record, output_path)

    return BatchResult(
        generated=generated,
        failed=len(failures),
        skipped_existing=skipped_existing,
        failures=failures,
    )


def _speak_record(
    record: SpeechRecord,
    output_path: Path,
    engine: str,
    selected_voice: str | int,
    rate: int,
    volume: int,
    sapi_speaker: SapiSpeaker,
    msc_speaker: MscSpeaker,
    msc_pitch: int,
    msc_tail_silence_ms: int,
    retry_delays: tuple[float, ...],
    sleeper: Sleeper,
) -> None:
    attempts = len(retry_delays) + 1 if engine == "msc" else 1
    for attempt in range(attempts):
        try:
            if engine == "msc":
                msc_speaker(
                    record.text,
                    output_path,
                    str(selected_voice),
                    _sapi_rate_to_msc_speed(rate),
                    volume,
                    msc_pitch,
                    msc_tail_silence_ms,
                )
            else:
                sapi_speaker(record.text, output_path, int(selected_voice), rate, volume)
            return
        except Exception as exc:
            if engine != "msc" or attempt >= len(retry_delays) or not _is_transient_msc_error(str(exc)):
                raise
            if output_path.exists() and output_path.stat().st_size <= 44:
                output_path.unlink()
            sleeper(retry_delays[attempt])


def _sapi_rate_to_msc_speed(rate: int) -> int:
    return max(0, min(100, 50 + int(rate) * 5))


def _preferred_wav_filename(base_name: str) -> str:
    path = Path(base_name)
    if path.suffix.lower() == ".wav":
        return path.name
    return f"{base_name}.wav"
