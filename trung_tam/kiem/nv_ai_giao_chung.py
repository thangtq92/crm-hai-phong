"""Phần dựng chung cho các bài kiểm việc nhóm đội AI giao cho người thật: máy thử, dự án giả ở kho tạm, chạy một lượt giao. Không phải bài kiểm."""
import json
import os
import sqlite3
import subprocess
import sys
import time

if os.name != 'nt':
    os.environ['TZ'] = 'Asia/Ho_Chi_Minh'
    time.tzset()
from ns_chung import GOC, May

HOM = time.strftime('%Y-%m-%d')
NHAN, PT = '/tt/api/doi-ai/nhan', '/tt/api/doi-ai/phu-trach'
# Dự án trong bài này chỉ có dòng ở kho tạm, câu trả lời quyền là giả: TRA[mã] = câu trả lời, thiếu mã là dự án không trả lời
DAU = f'''import sys, json, datetime as dt
sys.path[:0] = [{GOC!r}, {os.path.join(GOC, 'huong-dan')!r}]
import doc_ma
from trung_tam import du_an, huong_dan_quyen as HQ, nen, nv_ai, nv_ai_ca as CA, nv_ai_chat as CHAT, nv_ai_diem as DV, nv_ai_giao as GV, nv_ai_nghe as NG, nv_ai_nhan as NH, nv_ai_nhom as N, nv_ai_noi as NOI, nv_ai_phong as PH, nv_ai_phu_trach as PT
BANG = {{'man': doc_ma.quyen_man({GOC!r}), 'bai': {{}}}}
HQ.bang = lambda: BANG
TRA = {{m: {{'loai': 'bl', 'tat': [], 'vai': {{'1': 'x', '5': 'x', '6': 'x', '7': 'khong'}}, 'quyen': {{'x': sorted({{q for v in BANG['man'].values() for q in v.get('bl') or ()}}), 'khong': []}}}} for m in ('da-mot', 'da-hai')}}
def goi(ma, *a, **k):
    assert not nen.db().in_transaction, 'hỏi dự án khi đang giữ khóa ghi'
    if ma not in TRA:
        raise nen.Loi('Dự án đang tắt')
    return TRA[ma]
du_an.goi = goi
du_an.danh_sach = lambda: [{{'ma': m, 'ten': t, 'loai': 'ban_le', 'trang_thai': 'chay', 'bat': 1, 'chat': False, 'mau': '', 'logo': '', 'mo_ta': '', 'loi': '', 'cong': 0, 'thu_tu': 1, 'id': i}} for i, m, t in ((1, 'da-mot', 'Dự án Một'), (2, 'da-hai', 'Dự án Hai'))]
CA.nha = lambda: None
'''


def v(khoa, so=1, ten='camp đáng tăng tiền', da='da-mot', **k):
    return {'khoa': khoa, 'ma': 'qc-nhan-ban', 'so': so, 'dem': True, 'ten': f'{so} {ten}', 'cach': 'Tăng từng bước, xem trần chi trước', 'dich': f'/{da}/#mkt-quang-cao' if da else '/admin#so-yeu-cau', 'gap': 0, 'da': da, 'luc': HOM + 'T07:30:00'} | k


CHU, A, B, C, LA = 1, 5, 6, 7, 8


class Kho:
    """Kho tạm của một máy thử, hai dự án, Người a, b, c ở cả hai."""
    def __init__(self, m):
        self.m, self.c = m, sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
        self.c.row_factory = sqlite3.Row
        self.c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
        self.c.executemany('INSERT INTO du_an(id,ma,ten) VALUES(?,?,?)', [(1, 'da-mot', 'Dự án Một'), (2, 'da-hai', 'Dự án Hai')])
        self.c.executemany('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) VALUES(?,?,?)', [(t, d, t) for t in (A, B, C) for d in (1, 2)])

    def so(self, s, *t):
        return self.c.execute(s, t).fetchone()[0]

    def mot(self, s, *t):
        return dict(self.c.execute(s, t).fetchone() or {})

    def tin(self, p):
        return [dict(r) for r in self.c.execute("SELECT id,tk_id,nd,goc_id,ca_nhom,chuyen FROM tc_tin WHERE phong_id=? AND kieu='tin' ORDER BY id", (p,))]

    def viec(self, k):
        return self.mot('SELECT * FROM ai_ca WHERE khoa=? ORDER BY id DESC LIMIT 1', k)

    def chuong(self, tk, loai):
        return [dict(r) for r in self.c.execute('SELECT tieu,nd,duong FROM tb_tin WHERE tai_khoan_id=? AND loai=? ORDER BY id', (tk, loai))]

    def chay(self, lenh):
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', DAU + lenh], env={**os.environ, 'HP_DU_LIEU': self.m.tam, 'HP_DU_AN': os.path.join(self.m.tam, 'du_an')}, capture_output=True, text=True, encoding='utf-8', timeout=90)
        if r.returncode:
            self.m.kt('chạy không lỗi', False, r.stderr[-380:])
            return None
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else None

    def luot(self, *ds, truoc='', doi='qc'):
        self.chay(f'{truoc}\nCA.do = lambda d: {list(ds)!r}\nGV.mot_luot({doi!r})')

    def chon(self, da, tk, doi='qc'):
        return self.chay(f"try:\n    PT.dat(1, {doi!r}, {da!r}, {tk!r}); print('\"\"')\nexcept nen.Loi as e: print(json.dumps(e.msg))")

    def nhom(self, d):
        return int(self.so('SELECT gia_tri FROM rieng WHERE khoa=?', 'ai_nhom_' + d))
