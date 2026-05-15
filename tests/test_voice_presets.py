from soundcc.voice_presets import MSC_VOICE_PRESETS, msc_preset_label_to_settings


def test_voice_presets_offer_personalized_options():
    labels = [preset.label for preset in MSC_VOICE_PRESETS]

    assert len(labels) >= 10
    assert "温柔女声" in labels
    assert "低沉男声" in labels
    assert "高亮紧急告警" in labels


def test_voice_preset_maps_to_msc_settings():
    preset = msc_preset_label_to_settings("温柔女声")

    assert preset is not None
    assert preset.voice_id == "xiaoyan"
    assert preset.rate < 0
    assert preset.pitch > 50


def test_unknown_voice_preset_returns_none():
    assert msc_preset_label_to_settings("Microsoft Huihui Desktop") is None
