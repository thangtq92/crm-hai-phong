"""Mục Hiệu năng, chịu tải ở màn Sức khỏe hệ thống: số thật của 7 ngày qua, đặt cạnh kết quả thử tải trên bản sao (thu-tai.json, đi kèm mã như thu-tan-cong.json).
Không tự bắn tải vào máy chủ đang dùng."""
import json
import os

from . import su_dung, suc_khoe
from .nen import bay_gio, lui_ngay, route

TEP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'thu-tai.json')
NGAY = 7


def thu():
    """Kết quả thử tải gần nhất, None nếu chưa có."""
    try:
        with open(TEP, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def dong_nhat(cac):
    """(số người cùng lúc nhiều nhất, lúc đó) từ các lượt dùng [(người, từ, đến)]. Một người mở hai máy chỉ tính một."""
    moc = sorted([(tu, 1, ai) for ai, tu, den in cac] + [(den, 0, ai) for ai, tu, den in cac], key=lambda m: (m[0], -m[1]))
    dang, nhieu, luc = {}, 0, ''
    for t, vao, ai in moc:
        dang[ai] = dang.get(ai, 0) + (1 if vao else -1)
        if not dang[ai]:
            del dang[ai]
        if len(dang) > nhieu:
            nhieu, luc = len(dang), t
    return nhieu, luc


@route('GET', '/tt/api/hieu-nang', vai=('chu', 'lanh_dao'))
def xem(x):
    tu = lui_ngay(NGAY)
    c = suc_khoe.mo()
    try:
        suc_khoe.ghi(c)
        t = suc_khoe._toc(c, tu[:13])
        tong = [0] * (len(suc_khoe.MOC) + 1)
        for r in c.execute("SELECT o FROM duong WHERE gio>=? AND duong NOT LIKE '%Tệp giao diện%'", (tu[:13],)):
            tong = suc_khoe._cong_o(tong, json.loads(r[0]))
    finally:
        c.close()
    d = su_dung.mo()
    try:
        cung, luc = dong_nhat([tuple(r) for r in d.execute('SELECT tk_id,dau,cuoi FROM phien WHERE cuoi>=? ORDER BY dau LIMIT 20000', (tu,))])
    finally:
        d.close()
    lau = max((v['lau'] for v in t['theo_ma'].values()), default=0)
    dinh = max(t['theo_gio'].items(), key=lambda k: k[1]['lan'], default=('', {'lan': 0, 'p95': 0}))
    return {'luc': bay_gio(), 'ngay': NGAY, 'lan': t['lan'], 'hong': t['hong'], 'p50': suc_khoe.phan_vi(tong, 50, lau), 'p95': suc_khoe.phan_vi(tong, 95, lau), 'lau': lau,
            'cung': cung, 'cung_luc': luc, 'dinh': {'gio': dinh[0], 'lan': dinh[1]['lan'], 'p95': dinh[1]['p95']}, 'thu': thu()}
