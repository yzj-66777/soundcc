from soundcc.app import _sapi_rate_to_msc_speed
from soundcc.msc_tts import MSC_VOICES, msc_voice_label_to_id


def test_msc_voice_labels_map_to_ids():
    assert [voice.voice_id for voice in MSC_VOICES] == ["xiaoyan", "xiaoyu"]
    assert msc_voice_label_to_id("小妍（女声，G盘语音软件）") == "xiaoyan"
    assert msc_voice_label_to_id("小宇（男声，G盘语音软件）") == "xiaoyu"


def test_sapi_rate_maps_to_msc_speed_range():
    assert _sapi_rate_to_msc_speed(-10) == 0
    assert _sapi_rate_to_msc_speed(0) == 50
    assert _sapi_rate_to_msc_speed(10) == 100
