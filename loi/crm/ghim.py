"""Luật của danh sách menu ghim, dùng chung cho dự án (api_ghim.py) và Trung tâm (trung_tam/ghim.py nạp qua noi.nap_loi) nên không nhập gì từ nơi khác.
Danh sách chỉ là thứ tự hiện: màn nào mở được vẫn do quyền quyết, mã lạ hoặc màn đã mất quyền thì trang tự bỏ qua."""
import json
import re

TOI_DA = 6
_MA = re.compile(r'[a-z0-9][a-z0-9-]{0,39}\Z')


def sai(ds):
    """Câu báo khi danh sách không dùng được, '' là đúng."""
    if not isinstance(ds, list) or any(not isinstance(i, str) or not _MA.match(i) for i in ds) or len(set(ds)) != len(ds):
        return 'Danh sách menu ghim chưa đúng'
    return f'Ghim nhiều nhất {TOI_DA} menu' if len(ds) > TOI_DA else ''


def doc(chu):
    """Đọc JSON đã lưu; hỏng thì coi như chưa ghim."""
    try:
        d = json.loads(chu or '{}')
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}
