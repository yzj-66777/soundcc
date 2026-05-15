from argparse import Namespace
from pathlib import Path
import struct

from tools.msc_tts_helper import (
    BITS_PER_SAMPLE,
    CHANNELS,
    SAMPLE_RATE,
    _init_params,
    _session_params,
    write_wav,
)


def test_classic_session_params_use_requested_speed_and_volume():
    args = Namespace(param_profile="classic", voice="xiaoyan", speed=32, volume=80, pitch=61, text_encoding="GB2312")

    params = _session_params(args)

    assert "spd=medium" in params
    assert "vol=x-loud" in params
    assert "pit=" not in params
    assert "tte=" not in params


def test_default_init_params_do_not_force_online_reconnects():
    params = _init_params()

    assert "appid=" in params
    assert "server_url=" not in params


def test_write_wav_appends_tail_silence(tmp_path):
    path = tmp_path / "out.wav"
    pcm = b"\x01\x02" * 10

    write_wav(path, pcm, tail_silence_ms=500)

    data = path.read_bytes()
    data_size = struct.unpack("<I", data[40:44])[0]
    bytes_per_ms = SAMPLE_RATE * CHANNELS * BITS_PER_SAMPLE // 8 // 1000
    expected_silence = bytes_per_ms * 500
    if expected_silence % 2:
        expected_silence += 1
    assert data_size == len(pcm) + expected_silence
    assert data.endswith(b"\x00" * expected_silence)
