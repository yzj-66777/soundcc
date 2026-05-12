from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from openpyxl import load_workbook

from soundcc.validation import RowValidation, validate_row


FILENAME_COLUMN = "文件名"
TEXT_COLUMN = "文本内容"
REQUIRED_COLUMNS = (FILENAME_COLUMN, TEXT_COLUMN)


@dataclass(frozen=True)
class SpeechRecord:
    row_number: int
    filename: str
    text: str


@dataclass(frozen=True)
class ReadResult:
    valid: list[SpeechRecord]
    invalid: list[RowValidation]


def read_records(path: str | Path) -> ReadResult:
    source = Path(path)
    suffix = source.suffix.lower()

    if suffix == ".csv":
        rows = _read_csv_rows(source)
    elif suffix == ".xlsx":
        rows = _read_xlsx_rows(source)
    else:
        raise ValueError("不支持的文件类型，请选择 .xlsx 或 .csv 文件。")

    return _rows_to_result(rows)


def _read_csv_rows(path: Path) -> list[dict[str, object]]:
    last_error: UnicodeDecodeError | None = None
    for encoding in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
        try:
            with path.open("r", encoding=encoding, newline="") as handle:
                reader = csv.DictReader(handle)
                _ensure_required_columns(reader.fieldnames or [])
                return [dict(row, __row_number__=index) for index, row in enumerate(reader, start=2)]
        except UnicodeDecodeError as exc:
            last_error = exc

    raise ValueError("无法读取 CSV 编码，请另存为 UTF-8、GBK 或 Excel .xlsx 文件。") from last_error


def _read_xlsx_rows(path: Path) -> list[dict[str, object]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        rows = sheet.iter_rows(values_only=True)
        try:
            headers = ["" if value is None else str(value).strip() for value in next(rows)]
        except StopIteration as exc:
            raise ValueError("表格为空，缺少表头。") from exc

        _ensure_required_columns(headers)
        records = []
        for row_number, values in enumerate(rows, start=2):
            row = {header: values[index] if index < len(values) else None for index, header in enumerate(headers)}
            row["__row_number__"] = row_number
            records.append(row)
        return records
    finally:
        workbook.close()


def _ensure_required_columns(headers: Iterable[str]) -> None:
    normalized = {str(header).strip() for header in headers}
    missing = [column for column in REQUIRED_COLUMNS if column not in normalized]
    if missing:
        raise ValueError(f"缺少必要列：{', '.join(missing)}")


def _rows_to_result(rows: Iterable[dict[str, object]]) -> ReadResult:
    valid: list[SpeechRecord] = []
    invalid: list[RowValidation] = []

    for row in rows:
        row_number = int(row.get("__row_number__", len(valid) + len(invalid) + 2))
        validation = validate_row(row_number, row.get(FILENAME_COLUMN), row.get(TEXT_COLUMN))
        if validation.is_valid:
            valid.append(SpeechRecord(row_number, validation.filename, validation.text))
        else:
            invalid.append(validation)

    return ReadResult(valid=valid, invalid=invalid)
