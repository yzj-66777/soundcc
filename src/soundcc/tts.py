from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


SSFM_CREATE_FOR_WRITE = 3
SAFT_44KHZ_16BIT_MONO = 22
CHINESE_LANGUAGE_CODES = {"804", "0804", "404", "0404", "c04", "0c04", "1404"}


@dataclass(frozen=True)
class VoiceInfo:
    index: int
    name: str
    description: str
    language: str

    @property
    def label(self) -> str:
        return self.name if self.name == self.description else f"{self.name} - {self.description}"


def sort_voices(voices: list[VoiceInfo]) -> list[VoiceInfo]:
    return sorted(voices, key=lambda voice: (not _is_chinese_voice(voice), voice.name.lower()))


def list_voices() -> list[VoiceInfo]:
    win32com = _require_win32com()
    speaker = win32com.Dispatch("SAPI.SpVoice")
    voices = []

    for index, voice in enumerate(speaker.GetVoices()):
        name = _get_voice_attribute(voice, "Name") or voice.GetDescription()
        language = _get_voice_attribute(voice, "Language")
        voices.append(
            VoiceInfo(
                index=index,
                name=name,
                description=voice.GetDescription(),
                language=language,
            )
        )

    return sort_voices(voices)


def speak_to_wav(
    text: str,
    output_path: str | Path,
    voice_index: int | None = None,
    rate: int = 0,
    volume: int = 100,
) -> None:
    win32com = _require_win32com()
    pythoncom = _require_pythoncom()
    pythoncom.CoInitialize()
    try:
        _speak_to_wav_initialized(win32com, text, output_path, voice_index, rate, volume)
    finally:
        pythoncom.CoUninitialize()


def _speak_to_wav_initialized(win32com, text: str, output_path: str | Path, voice_index: int | None, rate: int, volume: int) -> None:
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    speaker = win32com.Dispatch("SAPI.SpVoice")
    voices = list(speaker.GetVoices())
    if not voices:
        raise RuntimeError("没有找到可用的 Windows SAPI 语音。")

    if voice_index is not None:
        if voice_index < 0 or voice_index >= len(voices):
            raise ValueError("选择的语音不存在。")
        speaker.Voice = voices[voice_index]

    speaker.Rate = int(rate)
    speaker.Volume = int(volume)

    stream = win32com.Dispatch("SAPI.SpFileStream")
    audio_format = win32com.Dispatch("SAPI.SpAudioFormat")
    audio_format.Type = SAFT_44KHZ_16BIT_MONO
    stream.Format = audio_format

    try:
        stream.Open(str(destination), SSFM_CREATE_FOR_WRITE)
        speaker.AudioOutputStream = stream
        speaker.Speak(str(text))
    finally:
        stream.Close()


def _require_win32com():
    try:
        import win32com.client
    except ImportError as exc:
        raise RuntimeError("缺少 pywin32，无法调用 Windows SAPI。请安装 requirements.txt。") from exc
    return win32com.client


def _require_pythoncom():
    try:
        import pythoncom
    except ImportError as exc:
        raise RuntimeError("缺少 pywin32，无法初始化 Windows COM。请安装 requirements.txt。") from exc
    return pythoncom


def _get_voice_attribute(voice, name: str) -> str:
    try:
        return str(voice.GetAttribute(name))
    except Exception:
        return ""


def _is_chinese_voice(voice: VoiceInfo) -> bool:
    language = voice.language.lower()
    if any(code in language for code in CHINESE_LANGUAGE_CODES):
        return True

    searchable = f"{voice.name} {voice.description}".lower()
    return "chinese" in searchable or "huihui" in searchable or "yaoyao" in searchable or "hanhan" in searchable
