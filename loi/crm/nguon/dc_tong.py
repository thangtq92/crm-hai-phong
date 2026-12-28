"""Đối chiếu POS, phần cộng: mọi con số trên màn cộng từ đúng một danh sách đơn của dc_so.so_het, nên bảng tổng, bảng ngày, cầu nối tiền, mã hàng và danh sách luôn khớp nhau.

Chỉ tính, không đọc CSDL. Bấm vào số nào thì loc() trả đúng các đơn tạo nên số đó."""
from collections import Counter

from ..core import bay_gio
from . import pancake as pc
from .dc_so import CHUA_RO, KEM, KHONG_TINH, LOAI, RIENG, lech, muc_so

DON_TT = (pc.CHO, pc.DANG, pc.XONG, pc.HUY, pc.HOAN, CHUA_RO)
COT = ('so_don', 'tien', 'ship', 'giao_tien', 'so_mon')
CAU = (('thieu_crm', 'Đơn có ở POS Cake, CRM chưa có'), ('thieu_pos', 'Đơn có ở CRM, POS Cake không còn'), ('chua_sang', 'Đơn CRM chưa sang POS Cake'), ('tt', 'Khác trạng thái nên một bên không tính tiền'),
       ('tien_hang', 'Khác tiền hàng'), ('giam', 'Khác giảm giá'), ('ship', 'Khác phí giao'), ('khac', 'Tổng tiền khác, ngoài tiền hàng, giảm giá, phí giao'),
       ('cho', 'Đơn vừa đổi, đang chờ đồng bộ'), ('giu', 'Đơn cũ CRM giữ số riêng'), ('chua_doc', 'Đơn chưa đọc được'))
XEM_RIENG = (*RIENG, 'thuan', 'khac_ngay')


def gia_tri(b, o):
    """Một phía của một đơn góp bao nhiêu vào ô o của bảng tổng. Tiền, phí giao, số món chỉ tính đơn không hủy, không hoàn."""
    if not b:
        return 0
    if o == 'so_don':
        return 1
    if o.startswith('tt:'):
        return int(b['tt'] == o[3:])
    if o == 'giao_tien':
        return b['tong'] if b['tt'] == pc.XONG else 0
    return 0 if b['tt'] in KHONG_TINH else b[{'tien': 'tong'}.get(o, o)]


def _cong(ds, ben):
    kq = {c: sum(gia_tri(r[ben], c) for r in ds) for c in COT}
    kq['tt'] = dict.fromkeys(DON_TT, 0)
    for r in ds:
        if r[ben]:
            kq['tt'][r[ben]['tt']] = kq['tt'].get(r[ben]['tt'], 0) + 1
    return kq


def cau_mot(r):
    """{nguyên nhân: tiền CRM hơn POS Cake} của một đơn. Cộng lại luôn đúng bằng phần chênh của đơn đó trong Tổng tiền đơn."""
    p, c = r['pos'], r['crm']
    chenh = gia_tri(c, 'tien') - gia_tri(p, 'tien')
    if not chenh:
        return {}
    dau = r['loai'][0]
    if dau in ('thieu_crm', 'thieu_pos', 'chua_sang', 'cho', 'giu', 'chua_doc'):
        return {dau: chenh}
    if not p or not c or (p['tt'] in KHONG_TINH) != (c['tt'] in KHONG_TINH):
        return {'tt': chenh}
    kq = {'ship': c['ship'] - p['ship']}
    if not r['goc']['n']['mo_tien']:
        kq |= {'tien_hang': c['tien_hang'] - p['tien_hang'], 'giam': p['giam'] - c['giam']}
    kq['khac'] = chenh - sum(kq.values())
    return {k: v for k, v in kq.items() if v}


def cau_noi(ds):
    """Từ số POS Cake sang số CRM, mỗi nguyên nhân một dòng."""
    kq = {k: [0, 0] for k, _ in CAU}
    for r in ds:
        for k, v in r['cau'].items():
            kq[k][0] += 1
            kq[k][1] += v
    return [dict(ma=k, ten=t, so_don=kq[k][0], tien=kq[k][1]) for k, t in CAU if kq[k][0]]


def _tinh_trang(r, k):
    if k in r['muc'] or k in r['luat']:
        return 'cho' if 'cho' in r['loai'] else 'lech' if k in r['muc'] else 'luat'
    return 'khong' if k in r['khong'] else 'khop'


def theo_muc(ds):
    """Từng mục so: bao nhiêu đơn khớp, lệch, khác đúng luật, đang chờ, không so được. Chỉ đếm đơn có ở cả hai bên."""
    hai, kq = [r for r in ds if r['hai']], []
    for k, ten, nhom in muc_so():
        dem = Counter(_tinh_trang(r, k) for r in hai)
        kq.append(dict(ma=k, ten=ten, nhom=nhom, **{t: dem[t] for t in ('khop', 'lech', 'luat', 'cho', 'khong')}))
    return kq


def theo_hang(ds, ten):
    """Số bán từng mã hàng ở hai bên, mã lệch nhiều nhất lên trước. don = số đơn làm mã đó lệch."""
    kq = {}
    for r in ds:
        for k, (p, c) in r['sp'].items():
            g = kq.setdefault(k, [0, 0, 0])
            g[0] += p
            g[1] += c
            g[2] += p != c
    ra = [dict(khoa='|'.join(k), ma=k[0] if k[0] not in ('', pc.KHONG_THEO) else '', ten=ten[k][1], loai=ten[k][2], pos=p, crm=c, lech=c - p, don=don, kieu={'': 'chua_ghep', pc.KHONG_THEO: 'khong_theo'}.get(k[0], ''))
          for k, (p, c, don) in kq.items()]
    return sorted(ra, key=lambda h: (not h['lech'], not h['don'], -abs(h['lech']), h['kieu'], h['ma'], h['loai'], h['ten']))


def _xep(r):
    return r['ngay'], r['ma_pos'].zfill(20), r['id'] or 0


def tong_hop(het, ten, doc, luc=''):
    """Kết quả đủ để vẽ màn. het: mọi dòng của so_het, kể cả đơn để riêng."""
    ds, rieng = sorted((r for r in het if not r['rieng']), key=_xep, reverse=True), sorted((r for r in het if r['rieng']), key=_xep, reverse=True)
    for r in ds:
        r['cau'] = cau_mot(r)
    ngay = {}
    for r in ds:
        ngay.setdefault(r['ngay'], []).append(r)
    dem = {k: sum(k in r['loai'] for r in ds) for k in (*LOAI, *KEM)}
    thuan, hang = [r for r in rieng if r['rieng'] == 'thuan'], theo_hang(ds, ten)
    return dict(luc=luc or bay_gio(), doc=doc, tong={b: _cong(ds, b) for b in ('pos', 'crm')}, dem=dem, so_lech=sum(map(lech, ds)), rieng={k: sum(r['rieng'] == k for r in rieng) for k in RIENG},
                ngay=[dict(ngay=d, **{b: {'so_don': sum(bool(r[b]) for r in v), 'tien': sum(gia_tri(r[b], 'tien') for r in v)} for b in ('pos', 'crm')}, lech=sum(map(lech, v))) for d, v in sorted(ngay.items(), reverse=True)],
                thuan=dict(so=len(thuan), tien=sum(gia_tri(r['crm'], 'tien') for r in thuan)), khac_ngay=sum(r['rieng'] == 'khac_ngay' for r in rieng) + sum(r['lech_ngay'] for r in ds),
                dem_them=dict(phu=sum('phu' in r['loai'] for r in ds), luat=sum(bool(r['luat']) for r in ds)), muc=theo_muc(ds), cau=cau_noi(ds),
                hang=dict(so=len(hang), lech=sum(bool(h['lech'] or h['don']) for h in hang), chua_ghep=sum(h['kieu'] == 'chua_ghep' for h in hang)),
                dong=ds, ds_rieng=rieng, ds_hang=hang, ten_hang=ten)


def thay(kq, khoa, r, ten):
    """Kết quả mới sau khi đọc lại đúng một đơn. r: dòng mới, None nếu đơn không còn trong khoảng."""
    het = [x for x in (*kq['dong'], *kq['ds_rieng']) if x['khoa'] != khoa and not (r and (x['khoa'] == r['khoa'] or x['id'] and x['id'] == r['id']))]
    return tong_hop([*het, *([r] if r else [])], {**kq['ten_hang'], **ten}, kq['doc'], kq['luc'])


def loc(kq, loai='', muc='', cau='', o='', rieng='', hang='', ngay=''):
    """Các đơn tạo nên một con số trên màn. Không chọn gì thì trả mọi đơn lệch."""
    ds = kq['dong']
    if rieng:
        ds = [r for r in kq['ds_rieng'] if r['rieng'] == rieng] + ([r for r in ds if r['lech_ngay']] if rieng == 'khac_ngay' else [])
    elif o:  # đơn làm số này chênh lên trước
        ds = sorted((r for r in ds if gia_tri(r['pos'], o) or gia_tri(r['crm'], o)), key=lambda r: gia_tri(r['pos'], o) == gia_tri(r['crm'], o))
    elif cau:
        ds = [r for r in ds if cau in r['cau']]
    elif muc:
        ds = sorted((r for r in ds if muc in r['muc'] or muc in r['luat']), key=lambda r: muc not in r['muc'])
    elif hang:
        k = next((k for k in kq['ten_hang'] if '|'.join(k) == hang), None)
        ds = sorted((r for r in ds if k in r['sp']), key=lambda r: r['sp'][k][0] == r['sp'][k][1])
    elif loai == 'luat':
        ds = [r for r in ds if r['luat']]
    elif loai:
        ds = [r for r in ds if loai in r['loai']]
    else:
        ds = [r for r in ds if lech(r)]
    return [r for r in ds if r['ngay'] == ngay] if ngay else ds
