from soundcc.tts import VoiceInfo, sort_voices


def test_sort_voices_puts_chinese_voices_first():
    english = VoiceInfo(index=0, name="Microsoft David", description="English", language="409")
    chinese = VoiceInfo(index=1, name="Microsoft Huihui", description="Chinese", language="804")

    assert sort_voices([english, chinese]) == [chinese, english]

