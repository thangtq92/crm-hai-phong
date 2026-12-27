"""Gom tình trạng kết nối với hệ thống khác (POS Cake, Facebook Ads, Pancake, Claude, Google) của mọi dự án cho màn Sức khỏe hệ thống.

Hỏi từng dự án qua đường nội bộ, nhớ vài giây. Không gọi ra ngoài: mỗi dự án chỉ trả số nó đã tự đếm khi gọi."""
import threading
import time

from . import du_an, kho_sao
from .nen import Loi, lui_ngay

NHO, CHO = 8, 4  # giây nhớ kết quả; giây chờ mỗi dự án
BAC = {'nguy': 0, 'canh': 1, 'tot': 2, 'tat': 3}
_khoa, _luu = threading.Lock(), {'luc': 0.0, 'ds': []}


def _hoi_het():
    kq = {}

    def lam(ma):
        try:
            d = du_an.goi(ma, 'GET', '/noi-bo/ket-noi', cho=CHO)
            kq[ma] = d['ds'] if isinstance(d, dict) and isinstance(d.get('ds'), list) else []
        except Loi:
            pass  # đang mở, đang chậm: nút dự án đã báo, lượt sau hỏi lại
    cac = [m for m in list(du_an._khai) if du_an.dang_chay(m)]
    luong = [threading.Thread(target=lam, args=(m,), daemon=True) for m in cac]
    for t in luong:
        t.start()
    for t in luong:
        t.join(CHO + 1)
    return {m: kq[m] for m in cac if m in kq}


def _drive():
    """Google Drive nhận bản sao lưu, nối ở Trung tâm chứ không ở dự án. Chạy bằng lịch riêng nên không đếm được lượt gọi."""
    so, noi = kho_sao.doc(kho_sao.SO), kho_sao.san_sang()
    luc, loi, d = so.get('luc') or '', so.get('loi') or '', so.get('drive') or {}
    muc, chu = ('tat', 'Chưa nối') if not noi else ('canh', 'Chưa gửi bản nào') if not luc else ('nguy', 'Lâu chưa gửi') if luc < lui_ngay(3) else ('canh', 'Lượt gần nhất hỏng') if loi else ('canh', 'Gửi trễ') if luc < lui_ngay(1.25) else ('tot', '')
    return dict(ma='drive', ten='Google Drive', viec='Giữ bản sao lưu mã hóa', man='cai-dat-ht?muc=sl', the='', noi=noi, luc=luc if noi else '', muc=muc, chu=chu, ct=loi[:200] if noi else '',
                dong=[['Bản sao trên Drive', d.get('goi', 0)]] if noi else [], goi=None)


def _gop(cac):
    """cac: {mã nơi: [kết nối]} -> một dòng cho mỗi hệ thống, xấu nhất đứng trước, chưa nối đứng cuối."""
    he = {}
    for ma, ds in cac.items():
        for k in ds:
            he.setdefault(k['ma'], []).append({**k, 'noi_ma': ma, 'noi_ten': du_an._khai[ma]['ten'] if ma in du_an._khai else 'Trung tâm'})
    kq = []
    for ma, ds in he.items():
        noi = [d for d in ds if d['noi']]
        xau = min(noi, key=lambda d: BAC[d['muc']], default=None)
        goi = [d['goi'] for d in noi if d['goi']]
        lan, hong = sum(g['lan'] for g in goi), sum(g['hong'] for g in goi)
        loi = max((g['xau'] for g in goi if g['xau']), key=lambda x: x['luc'], default=None)
        kq.append(dict(ma=ma, ten=ds[0]['ten'], viec=ds[0]['viec'], noi=len(noi), tong_noi=len(ds), muc=xau['muc'] if xau else 'tat', chu=xau['chu'] if xau else 'Chưa nối', luc=max((d['luc'] for d in noi), default=''),
                       lan=lan, hong=hong, ms=round(sum(g['ms'] * g['lan'] for g in goi if g['lan']) / lan) if lan else None, cot=[[sum(g['cot'][i][j] for g in goi) for j in (0, 1)] for i in range(24)] if goi else [],
                       tong=sum(g['tong'] for g in goi), xau=loi, dem=bool(goi),
                       ds=[{**{c: d[c] for c in ('noi', 'muc', 'chu', 'ct', 'luc', 'dong')}, 'ma': d['noi_ma'], 'ten': d['noi_ten'], 'lan': (d['goi'] or {}).get('lan'), 'hong': (d['goi'] or {}).get('hong'),
                            'duong': ('#' if d['noi_ma'] == 'trung-tam' else f"/{d['noi_ma']}/#") + d['man'] + (f"?the={d['the']}" if d['the'] else '')} for d in ds]))
    return sorted(kq, key=lambda k: BAC[k['muc']])


def xem():
    """[hệ thống], nhớ NHO giây. Hai người hỏi cùng lúc thì một người đi lấy, người kia chờ rồi dùng chung."""
    with _khoa:
        if not _luu['luc'] or time.monotonic() - _luu['luc'] > NHO:
            _luu['ds'] = _gop({**_hoi_het(), 'trung-tam': [_drive()]})
            _luu['luc'] = time.monotonic()
        return _luu['ds']


def muc_kiem():
    """(mức, tên, chi tiết, cách làm) cho danh sách mục kiểm, chỉ các hệ thống đang nối."""
    kq = []
    for h in xem():
        if h['noi']:
            hong = [d for d in h['ds'] if d['noi'] and d['muc'] != 'tot']
            kq.append((h['muc'], f"Kết nối {h['ten']}", '. '.join(f"{d['ten']}: {(d['ct'] or d['chu']).rstrip('.')}" for d in hong) if hong else f"{h['noi']} nơi đang nối, đồng bộ bình thường",
                       'Mở khung Kết nối với hệ thống khác, bấm vào dự án đang báo để nối lại.' if h['muc'] == 'nguy' else 'CRM tự thử lại. Quá một giờ chưa hết thì mở dự án đó xem lý do.'))
    return kq
