from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MscVoicePreset:
    label: str
    voice_id: str
    rate: int
    volume: int
    pitch: int
    tail_silence_ms: int = 700


MSC_VOICE_PRESETS = [
    MscVoicePreset("温柔女声", "xiaoyan", -4, 82, 58, 800),
    MscVoicePreset("甜美女声", "xiaoyan", -1, 88, 64, 700),
    MscVoicePreset("清晰慢速女声", "xiaoyan", -6, 90, 54, 900),
    MscVoicePreset("正式告警女声", "xiaoyan", -2, 96, 50, 700),
    MscVoicePreset("高亮紧急告警", "xiaoyan", 1, 100, 62, 800),
    MscVoicePreset("沉稳男声", "xiaoyu", -3, 88, 42, 800),
    MscVoicePreset("低沉男声", "xiaoyu", -5, 86, 34, 900),
    MscVoicePreset("广播男声", "xiaoyu", -1, 94, 46, 700),
    MscVoicePreset("快速提示男声", "xiaoyu", 2, 92, 48, 600),
    MscVoicePreset("慢速设备播报", "xiaoyu", -7, 90, 40, 1000),
]


def msc_preset_label_to_settings(label: str) -> MscVoicePreset | None:
    for preset in MSC_VOICE_PRESETS:
        if preset.label == label:
            return preset
    return None
