import csv

from openpyxl import Workbook

from soundcc.spreadsheet import read_records


def test_read_csv_records(tmp_path):
    path = tmp_path / "input.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["文件名", "文本内容"])
        writer.writeheader()
        writer.writerow({"文件名": "欢迎语", "文本内容": "欢迎使用本系统"})

    records = read_records(path)

    assert len(records.valid) == 1
    assert records.valid[0].filename == "欢迎语"
    assert records.valid[0].text == "欢迎使用本系统"


def test_read_gbk_csv_records(tmp_path):
    path = tmp_path / "input-gbk.csv"
    path.write_text("文件名,文本内容\n欢迎语,欢迎使用本系统\n", encoding="gbk")

    records = read_records(path)

    assert len(records.valid) == 1
    assert records.valid[0].filename == "欢迎语"
    assert records.valid[0].text == "欢迎使用本系统"


def test_read_xlsx_records(tmp_path):
    path = tmp_path / "input.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["文件名", "文本内容"])
    sheet.append(["提示音1", "请稍候"])
    workbook.save(path)

    records = read_records(path)

    assert len(records.valid) == 1
    assert records.valid[0].filename == "提示音1"
    assert records.valid[0].text == "请稍候"


def test_missing_columns_raises_clear_error(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("名称,内容\nA,B\n", encoding="utf-8")

    try:
        read_records(path)
    except ValueError as exc:
        assert "缺少必要列" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_invalid_rows_are_reported_not_returned_as_valid(tmp_path):
    path = tmp_path / "input.csv"
    path.write_text("文件名,文本内容\n,你好\n空文本,\n正常,可以生成\n", encoding="utf-8-sig")

    records = read_records(path)

    assert [record.filename for record in records.valid] == ["正常"]
    assert len(records.invalid) == 2
    assert records.invalid[0].message == "文件名为空"
    assert records.invalid[1].message == "文本内容为空"
