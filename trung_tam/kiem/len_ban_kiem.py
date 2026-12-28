"""Kiểm phần duyệt đưa bản mới lên: ai được thấy, ai được duyệt, mã phải đúng bản đang thấy, mật khẩu, không gửi trùng.
Chạy: python -X utf8 -B trung_tam/kiem/len_ban_kiem.py"""
import datetime as dt
import json
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_t = tempfile.TemporaryDirectory(prefix='len-ban-')
TT = os.path.join(_t.name, 'tinh-trang.json')
yc = os.path.join(_t.name, 'len-ban')
os.environ.update(HP_LEN_TT=TT, HP_LEN_YC=yc)  # phải đặt trước khi mở máy thử
from ns_chung import May  # noqa: E402

D, A, B, C = '/tt/api/len-ban', 'a' * 40, 'b' * 40, 'c' * 40


def may_ghi(**k):
    d = {'dang': A, 'truoc': C, 'moi': {'ma': B, 'so': '9.1', 'tom': 'Thử', 'ghi': '**Cập nhật**\n- x', 'sua': ['x'], 'bo': 60, 'phep': 9000, 'kiem_luc': '', 'bi_mat': 'x'}, **k}
    with open(TT, 'w', encoding='utf-8') as f:
        json.dump(d, f)


with May(8743) as m:
    kt = m.kt
    chu = m.nguoi('chu')
    kt('nhân viên, giám đốc, nhân sự không gọi được', [(m.nguoi(t).get(D)[0], m.nguoi(t).post(D, {})[0]) for t in ('a', 'gd', 'hr')] == [(403, 403)] * 3)
    may_ghi()
    kt('Chủ hệ thống khác không thấy gì, không duyệt được', chu.get(D)[1] == {'duoc': False} and chu.post(D, dict(viec='len', ma=B, cu=A, mat_khau=m.mk))[0] == 403, chu.get(D))
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    c.commit()
    q = m.nguoi('quyetthang')
    os.remove(TT)
    kt('máy chủ chưa cài: nói rõ, không duyệt được', q.get(D)[1] == {'duoc': True, 'co': False} and q.post(D, dict(viec='len', ma=B, cu=A, mat_khau=m.mk))[0] == 409, q.get(D))
    may_ghi()
    r = q.get(D)[1]
    kt('thấy bản chờ duyệt, không lộ trường lạ', r['moi']['so'] == '9.1' and 'bi_mat' not in r['moi'] and not r['lam']['dang'], r)
    gui = lambda **k: q.post(D, {**dict(viec='len', ma=B, cu=A, mat_khau=m.mk), **k})
    sai = [gui(ma=C), gui(cu=B), gui(viec='quay'), gui(viec='xoa'), gui(ma=None), gui(ma=[B]), gui(mat_khau='sai-mat-khau'), gui(mat_khau='')]
    kt('mã khác bản đang thấy, việc lạ, sai mật khẩu: từ chối, không ghi yêu cầu', all(s[0] in (400, 409) for s in sai) and not (os.path.isdir(yc) and os.listdir(yc)), [s[:2] for s in sai])
    r = gui()
    ds = os.listdir(yc) if os.path.isdir(yc) else []
    y = json.load(open(os.path.join(yc, ds[0]), encoding='utf-8')) if len(ds) == 1 else {}
    kt('duyệt đúng: một tệp yêu cầu, không có mật khẩu trong đó', r[0] == 200 and {k: y.get(k) for k in ('viec', 'ma', 'cu')} == {'viec': 'len', 'ma': B, 'cu': A} and set(y) == {'yc', 'viec', 'ma', 'cu'}, (r, ds, y))
    kt('bấm lần nữa khi máy chủ chưa nhận: từ chối', gui()[0] == 409 and len(os.listdir(yc)) == 1 and q.get(D)[1]['lam']['dang'])
    for f in ds:
        os.remove(os.path.join(yc, f))
    may_ghi(chay='dang', viec='len', bat_dau=dt.datetime.now().isoformat())
    kt('máy chủ đang đổi bản: không nhận thêm', gui()[0] == 409 and q.get(D)[1]['lam']['dang'])
    may_ghi(chay='dang', viec='len', bat_dau='2026-01-01T00:00:00')
    kt('đứt ngang từ lâu thì không khóa nút mãi', not q.get(D)[1]['lam']['dang'])
    may_ghi(chay='hong', ket='Không lên được', moi=None)
    kt('lần trước hỏng: màn nhận được lý do', q.get(D)[1]['lam']['ket'] == 'Không lên được')
    kt('quay lại: đúng bản đang cất thì nhận', gui(viec='quay', ma=B)[0] == 409 and gui(viec='quay', ma=C)[0] == 200)
    kt('có ghi nhật ký người duyệt', [r[0] for r in c.execute("SELECT viec FROM nhat_ky WHERE viec IN('Duyệt đưa bản mới lên','Quay lại bản trước') ORDER BY id")] == ['Duyệt đưa bản mới lên', 'Quay lại bản trước'])
    c.close()
