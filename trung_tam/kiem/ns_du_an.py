"""Trung tâm thử có bốn dự án giả (du_an_gia.py) trả số cho Tổng quan 360 đúng như ghi trong toan-canh.json. Dùng ở toan_canh_kiem.py, muc_tieu_kiem.py."""
import json
import os
import sqlite3

from ns_chung import May

DAY = os.path.dirname(os.path.abspath(__file__))
GIA = f"""import json, os, sys, time
sys.path.insert(0, {DAY!r})
import datetime as dt
import du_an_gia as g
T = os.path.join(os.path.dirname(os.environ['CRM_DB']), 'toan-canh.json')
cu = g.H.lam
def so_ngay(tu, den):
    nay, dau = dt.date.today(), max(dt.date.fromisoformat(tu), dt.date.today() - dt.timedelta(90))
    return {{'ngay': {{(dau + dt.timedelta(i)).isoformat(): {{'don_moi': 10, 'doanh_so': 10_000_000}} for i in range((min(nay, dt.date.fromisoformat(den)) - dau).days + 1)}}, 'nay': {{}}, 'ghi_chu': {{}}, 'tu_nguon': 'thử'}}
def lam(self, than):
    o = self.ai()
    if o and o.get('nb') and self.path.startswith('/noi-bo/toan-canh?'):
        if not os.path.exists(T):
            return self.json({{'loi': 'Không có'}}, 404)
        with open(T, encoding='utf-8') as f:
            d = json.load(f)
        time.sleep(d.pop('cho', 0))
        with open(T + '.dem', 'a') as f:
            f.write('x')
        return self.json(d, 400 if 'loi' in d else 200)
    return cu(self, than)
g.so_ngay, g.H.lam = so_ngay, lam
s = g.ThreadingHTTPServer(('127.0.0.1', int(os.environ['CRM_PORT'])), g.H)
s.daemon_threads = True
s.serve_forever()
"""
DU_AN = (('mot', 'Dự án Một'), ('hai', 'Dự án Hai'), ('ba', 'Dự án Ba'), ('bon', 'Dự án Bốn'))


def ky(**k):
    return {'don': 100, 'tien': 50_000_000, 'da_giao': 40_000_000, 'da_thu': 1, 'hoan': 5, 'huy': 3, 'ads': None, 'hoa_hong': None} | k


def ng(id_, ten, **k):
    return {'id': id_, 'ten': ten, 'tien': 0, 'don': 0, 'tien_truoc': 0, 'lai': 0, 'khach': 0, 'lien_he': 0, 'viec_nay': 0, 'qua_han': 0, 'sap': 0, 'xong': 0} | k


def goi(nguoi, **k):
    return {'nay': ky(), 'truoc': ky(), 'nguoi': nguoi, 'chua_gan': {'don': 1, 'tien': 5, 'viec': 0}, 'khach': None, 'ton': None, 'ads_nguon': '', 'pos': None} | k


class May360(May):
    def gio(self, s):  # chạy lần đầu trước khi máy chủ mở: đặt sẵn các dự án
        super().gio(s)
        os.environ['HP_MAY_DU_AN'] = tep = os.path.join(self.tam, 'gia.py')
        with open(tep, 'w', encoding='utf-8') as f:
            f.write(GIA)
        for ma, ten in DU_AN:
            t = os.path.join(self.tam, 'du_an', ma)
            if not os.path.exists(t):
                os.makedirs(t)
                with open(os.path.join(t, 'du_an.json'), 'w', encoding='utf-8') as f:
                    json.dump({'ma': ma, 'ten': ten}, f)

    def ghi_so(self, ma, d):
        os.makedirs(os.path.join(self.tam, ma), exist_ok=True)
        with open(os.path.join(self.tam, ma, 'toan-canh.json'), 'w', encoding='utf-8') as f:
            json.dump(d, f)

    def crm(self, lenh, *a):
        c = sqlite3.connect(os.path.join(self.tam, 'trung-tam', 'crm.db'), timeout=10)
        try:
            kq = c.execute(lenh, a).fetchall()
            c.commit()
            return kq
        finally:
            c.close()
