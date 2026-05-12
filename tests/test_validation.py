from soundcc.validation import make_unique_filename, sanitize_filename, validate_row


def test_sanitize_filename_replaces_windows_invalid_characters():
    assert sanitize_filename('欢迎<语>:1') == '欢迎_语__1'


def test_validate_row_requires_filename_and_text():
    assert validate_row(2, '', '你好').is_valid is False
    assert validate_row(3, 'a', '').is_valid is False
    assert validate_row(4, 'a', '你好').is_valid is True


def test_make_unique_filename_adds_suffix_for_duplicates():
    used = set()
    assert make_unique_filename('提示', used) == '提示.wav'
    assert make_unique_filename('提示', used) == '提示_2.wav'
    assert make_unique_filename('提示.wav', used) == '提示_3.wav'

