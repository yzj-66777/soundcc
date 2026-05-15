from __future__ import annotations

import argparse
import ctypes
from ctypes import byref, c_char_p, c_int, c_uint, c_void_p
import os
from pathlib import Path
import struct
import sys
import time


SAMPLE_RATE = 16000
BITS_PER_SAMPLE = 16
CHANNELS = 1
MSP_TTS_FLAG_DATA_END = 2
APP_ID = "4fa4ce7e"


class MscError(RuntimeError):
    pass


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice-dir", required=True)
    parser.add_argument("--voice", required=True, choices=["xiaoyan", "xiaoyu"])
    parser.add_argument("--text", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--speed", type=int, default=50)
    parser.add_argument("--volume", type=int, default=50)
    parser.add_argument("--pitch", type=int, default=50)
    parser.add_argument("--tail-silence-ms", type=int, default=500)
    parser.add_argument("--text-encoding", default="GB2312", choices=["UTF8", "GB2312", "GBK"])
    parser.add_argument("--param-profile", default="classic", choices=["legacy", "classic"])
    args = parser.parse_args()

    try:
        synthesize(args)
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


def synthesize(args: argparse.Namespace) -> None:
    voice_dir = Path(args.voice_dir)
    output_path = Path(args.output).resolve()
    msc_path = voice_dir / "msc.dll"
    if not msc_path.exists():
        raise MscError(f"msc.dll 不存在：{msc_path}")

    os.chdir(voice_dir)
    if hasattr(os, "add_dll_directory"):
        os.add_dll_directory(str(voice_dir))

    msc = ctypes.WinDLL(str(msc_path))
    _configure_signatures(msc)

    init_params = _init_params()
    ret = msc.QTTSInit(_bytes(init_params))
    if ret != 0:
        raise MscError(f"QTTSInit 失败，错误码：{ret}")

    session_id = None
    try:
        error_code = c_int(0)
        session_params = _session_params(args)
        session_id = msc.QTTSSessionBegin(_bytes(session_params), byref(error_code))
        if not session_id or error_code.value != 0:
            raise MscError(f"QTTSSessionBegin 失败，错误码：{error_code.value}")

        text_bytes = args.text.encode(_python_encoding(args.text_encoding))
        ret = msc.QTTSTextPut(session_id, text_bytes, len(text_bytes), b"")
        if ret != 0:
            raise MscError(f"QTTSTextPut 失败，错误码：{ret}")

        audio = bytearray()
        synth_status = c_int(0)
        while True:
            audio_len = c_uint(0)
            error_code = c_int(0)
            audio_ptr = msc.QTTSAudioGet(session_id, byref(audio_len), byref(synth_status), byref(error_code))
            if error_code.value != 0:
                raise MscError(f"QTTSAudioGet 失败，错误码：{error_code.value}")
            if audio_ptr and audio_len.value:
                audio.extend(ctypes.string_at(audio_ptr, audio_len.value))
            if synth_status.value == MSP_TTS_FLAG_DATA_END:
                break
            time.sleep(0.05)

        if not audio:
            raise MscError("MSC 没有返回音频数据。")

        write_wav(output_path, bytes(audio), tail_silence_ms=args.tail_silence_ms)
    finally:
        if session_id:
            msc.QTTSSessionEnd(session_id, b"normal")
        msc.QTTSFini()


def _configure_signatures(msc) -> None:
    msc.QTTSInit.argtypes = [c_char_p]
    msc.QTTSInit.restype = c_int
    msc.QTTSSessionBegin.argtypes = [c_char_p, ctypes.POINTER(c_int)]
    msc.QTTSSessionBegin.restype = c_char_p
    msc.QTTSTextPut.argtypes = [c_char_p, c_char_p, c_uint, c_char_p]
    msc.QTTSTextPut.restype = c_int
    msc.QTTSAudioGet.argtypes = [c_char_p, ctypes.POINTER(c_uint), ctypes.POINTER(c_int), ctypes.POINTER(c_int)]
    msc.QTTSAudioGet.restype = c_void_p
    msc.QTTSSessionEnd.argtypes = [c_char_p, c_char_p]
    msc.QTTSSessionEnd.restype = c_int
    msc.QTTSFini.argtypes = []
    msc.QTTSFini.restype = c_int


def _init_params() -> str:
    return f"appid={APP_ID},work_dir=.,max_text_size=2048,coding_libs=speex.dll"


def write_wav(path: Path, pcm: bytes, tail_silence_ms: int = 500) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    byte_rate = SAMPLE_RATE * CHANNELS * BITS_PER_SAMPLE // 8
    block_align = CHANNELS * BITS_PER_SAMPLE // 8
    tail_silence = _silence_bytes(tail_silence_ms)
    wav_pcm = pcm + tail_silence
    with path.open("wb") as handle:
        handle.write(b"RIFF")
        handle.write(struct.pack("<I", 36 + len(wav_pcm)))
        handle.write(b"WAVEfmt ")
        handle.write(struct.pack("<IHHIIHH", 16, 1, CHANNELS, SAMPLE_RATE, byte_rate, block_align, BITS_PER_SAMPLE))
        handle.write(b"data")
        handle.write(struct.pack("<I", len(wav_pcm)))
        handle.write(wav_pcm)


def _bytes(value: str) -> bytes:
    return value.encode("gbk")


def _clamp(value: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(maximum, int(value)))


def _silence_bytes(duration_ms: int) -> bytes:
    bytes_per_second = SAMPLE_RATE * CHANNELS * BITS_PER_SAMPLE // 8
    length = bytes_per_second * max(0, int(duration_ms)) // 1000
    if length % 2:
        length += 1
    return b"\x00" * length


def _python_encoding(msc_encoding: str) -> str:
    if msc_encoding in {"GB2312", "GBK"}:
        return "gbk"
    return "utf-8"


def _session_params(args: argparse.Namespace) -> str:
    if args.param_profile == "classic":
        return (
            "ssm=1,"
            "ent=sms16k,"
            f"vcn={args.voice},"
            "spd=medium,"
            "aue=raw,"
            "vol=x-loud,"
            "auf=audio/L16;rate=16000"
        )

    return (
        "ssm=1,"
        "auf=audio/L16;rate=16000,"
        "aue=raw,"
        "ent=intp65,"
        f"vcn={args.voice},"
        f"vol={_clamp(args.volume, 0, 100)},"
        f"spd={_clamp(args.speed, 0, 100)},"
        f"pit={_clamp(args.pitch, 0, 100)},"
        "ttp=text,"
        f"tte={args.text_encoding}"
    )


if __name__ == "__main__":
    raise SystemExit(main())
