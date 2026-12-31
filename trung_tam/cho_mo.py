"""Đếm riêng lượt gọi vào dự án đúng lúc dự án mở lại hay tắt theo lệnh (lên bản mới, đổi thiết lập, Chủ hệ thống tắt).
Người dùng nhận câu "đang mở lại, thử lại sau ít giây" và trang tự gọi lại, nên không tính là hỏng. Dự án tự chết, mở quá lâu, ngắt giữa chừng, lỗi 500, 502, 504 thì vẫn tính là hỏng."""
import threading
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS cho_mo(gio TEXT NOT NULL, ma TEXT NOT NULL, lan INTEGER NOT NULL, PRIMARY KEY(gio, ma)) WITHOUT ROWID;
"""
_khoa = threading.Lock()
_dem = {}  # (giờ, mã dự án) -> số lượt chưa ghi


def dem(ma):
    """Gọi sau mỗi lượt như vậy, chỉ cộng vào bộ nhớ."""
    k = (time.strftime('%Y-%m-%dT%H'), ma)
    with _khoa:
        _dem[k] = _dem.get(k, 0) + 1


def ghi(c):
    with _khoa:
        d = dict(_dem)
        _dem.clear()
    for k, n in d.items():
        c.execute('INSERT INTO cho_mo VALUES(?,?,?) ON CONFLICT DO UPDATE SET lan=lan+excluded.lan', (*k, n))


def cau(c, tu):
    """Câu nói thêm cạnh số lượt hỏng, để số bỏ ra không bị giấu. '' nếu không có lượt nào."""
    n = c.execute('SELECT COALESCE(SUM(lan),0) FROM cho_mo WHERE gio>=?', (tu,)).fetchone()[0]
    return f'. Ngoài ra {n} lượt gặp lúc dự án mở lại hoặc tắt theo lệnh, không tính là hỏng' if n else ''
