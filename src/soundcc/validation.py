from dataclasses import dataclass
from pathlib import Path
import re


INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


@dataclass(frozen=True)
class RowValidation:
    row_number: int
    filename: str
    text: str
    is_valid: bool
    message: str = ""


def sanitize_filename(value: str) -> str:
    cleaned = INVALID_FILENAME_CHARS.sub("_", str(value).strip())
    cleaned = cleaned.rstrip(". ")
    return cleaned


def validate_row(row_number: int, filename: object, text: object) -> RowValidation:
    raw_filename = "" if filename is None else str(filename).strip()
    raw_text = "" if text is None else str(text).strip()

    if not raw_filename:
        return RowValidation(row_number, "", raw_text, False, "文件名为空")
    if not raw_text:
        return RowValidation(row_number, sanitize_filename(raw_filename), "", False, "文本内容为空")

    cleaned_filename = sanitize_filename(raw_filename)
    if not cleaned_filename:
        return RowValidation(row_number, "", raw_text, False, "文件名无效")

    return RowValidation(row_number, cleaned_filename, raw_text, True)


def make_unique_filename(base_name: str, used_names: set[str]) -> str:
    path = Path(base_name)
    stem = path.stem if path.suffix.lower() == ".wav" else str(base_name)
    candidate = f"{stem}.wav"
    index = 2

    while candidate.lower() in used_names:
        candidate = f"{stem}_{index}.wav"
        index += 1

    used_names.add(candidate.lower())
    return candidate

