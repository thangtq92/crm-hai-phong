"""Bộ đếm lượt gọi sang hệ thống khác và tình trạng kết nối. Không gọi ra ngoài: dùng opener giả."""
import datetime as dt
import io
import json
import os
import tempfile
import urllib.error

from kiem.toan_canh import goi


class _Gia:
    def __init__(self, loi=None):
        self.loi = loi

    def open(self, *a, **k):
        if self.loi:
            raise self.loi
        return 'tra loi'


def kiem(t):
    from crm import core, ket_noi_api as kn
    from crm.nguon import nhip_api as n
    cu, nho = core.DB_PATH, dict(n._tep_nho)
    with tempfile.TemporaryDirectory() as tam:
        core.DB_PATH = os.path.join(tam, 'crm.db')
        try:
            c = n.Cua('thu', _Gia())
            t.ok('Cửa đếm trả nguyên câu trả lời', c.open('x', timeout=3) == 'tra loi')
            for loi in (urllib.error.HTTPError('https://a/?khoa=BIMAT', 401, 'x', {}, io.BytesIO(b'')), urllib.error.URLError('mat mang'), TimeoutError()):
                try:
                    n.Cua('thu', _Gia(loi)).open('x')
                    con = False
                except Exception as e:
                    con = e is loi
                t.ok(f'Lỗi {type(loi).__name__} vẫn ném nguyên ra cho nơi gọi', con)
            r = n.xem('thu')
            t.ok('Đếm đủ lượt gọi, lượt hỏng, 24 cột giờ', (r['lan'], r['hong'], r['tong'], len(r['cot']), r['cot'][-1]) == (4, 3, 4, 24, [4, 3]), r)
            t.ok('Không ghi đường dẫn, khóa', 'BIMAT' not in json.dumps(n._so, ensure_ascii=False) and r['xau']['chu'] == 'Không kết nối được', r)
            n._tep_nho['ghi'] = 0
            n.ghi('thu', 100)
            n._tep_nho['nap'] = ''
            r = n.xem('thu')
            t.ok('Mở lại máy vẫn còn số 24 giờ, lượt từ khi mở máy về 0', (r['lan'], r['tong']) == (5, 0), r)
            n._so['thu']['gio']['2020-01-01T01'] = [9, 9, 9]
            t.ok('Giờ cũ không tính vào 24 giờ', n.xem('thu')['lan'] == 5)
            n._tep_nho['nap'] = ''
            with open(n._tep(), 'w', encoding='utf-8') as f:
                f.write('{hong')
            t.ok('Tệp đếm hỏng thì đếm lại từ đầu', n.xem('thu')['lan'] == 0)
        finally:
            core.DB_PATH = cu
            n._so.clear()
            n._tep_nho.update(nho, nap='')
    nay = core.bay_gio()
    muc = lambda **k: kn.mot('thu', 'Thử', '', '', True, **k)['muc']  # noqa: E731
    t.ok('Mức: bình thường, trễ, quá lâu, hỏng một lượt, đã dừng', [muc(luc=nay), muc(luc=(dt.datetime.now() - dt.timedelta(hours=2)).isoformat(timespec='seconds')), muc(luc='2020-01-01T00:00:00'), muc(luc=nay, loi='x'), muc(luc=nay, dung='x')] == ['tot', 'canh', 'nguy', 'canh', 'nguy'])
    k = kn.mot('thu', 'Thử', '', '', False, luc=nay, loi='x')
    t.ok('Chưa nối thì không báo lỗi, không có số', (k['muc'], k['luc'], k['ct'], k['noi']) == ('tat', '', '', False), k)
    t.ok('Không vào đường nội bộ bằng đường thường', t.ql.goi('GET', '/noi-bo/ket-noi')[0] in (403, 404))
    ds = goi(t, ['/noi-bo/ket-noi', {}])[0]['ds']
    t.ok('Mỗi kết nối đủ trường, không trùng tên', len({k['ma'] for k in ds}) == len(ds) and all({'ma', 'ten', 'muc', 'noi', 'luc', 'dong', 'goi', 'man'} <= set(k) for k in ds), ds)
    t.ok('Dự án mới chưa nối gì thì không báo đỏ', all(k['muc'] == 'tat' for k in ds), [(k['ma'], k['muc']) for k in ds])
