"""Đề xuất tự động: máy so từng nhóm với phần còn lại, chỗ nào lệch rõ thì nói ra kèm số, việc nên làm và nút mở báo cáo.

Chỉ nói khi đủ đơn và chênh lệch vượt mức ngẫu nhiên (Z, xem _lech). Đây là chỗ đáng xem, không phải kết luận nguyên nhân: hai nhóm có thể khác nhau vì hàng, vùng, thời điểm.
Tiền "ước tính" là phần tăng thêm nếu nhóm đó đạt mức của phần còn lại."""
from . import hang
from .bc_chung import Ky
from .bc_tuy_chinh import CHIEU, LAI, QUYEN, Ten, _duoc, _nap, _so, _treo, gom
from .core import cong_ngay, hom_nay, route, tien
from .doanh_so import CHUA_LEN, TRONG

Z = 2.6              # chênh lệch cỡ này do ngẫu nhiên thì dưới 1 phần trăm
IT_NHAT_NGAY = 14    # kỳ ngắn hơn thì xem 30 ngày, vài ngày không đủ đơn để so
DU_LEN, DU_XONG = 30, 25
MUC = {'gap': 0, 'nen': 1, 'co_hoi': 2}


def _lech(a, n, b, m):
    """Tỷ lệ a/n so với b/m: (chênh điểm phần trăm, z)."""
    if not n or not m:
        return 0, 0
    p, q, r = a / n, b / m, (a + b) / (n + m)
    s = (r * (1 - r) * (1 / n + 1 / m)) ** .5
    return (p - q) * 100, (p - q) / s if s else 0


def _pt(a, n):
    return f'{a / n * 100:.1f}'.replace('.', ',').replace(',0', '') + '%' if n else '–'


def _tien_gon(n):
    return tien(round(n / 1000) * 1000)


HUY = {  # chiều: (nhóm, câu dẫn, việc nên làm)
    'nguon': ('Marketing', 'Nguồn {}', 'Nghe lại vài cuộc gọi của nguồn này, xem lời quảng cáo có khác giá, hàng thật không. Chưa rõ thì chưa tăng ngân sách.'),
    'tai_khoan': ('Marketing', 'Tài khoản {}', 'So nhóm khách và mẫu quảng cáo của tài khoản này với tài khoản khác. Giảm phần ra nhiều lượt đặt mà không chốt được.'),
    'noi_dung': ('Marketing', 'Nội dung {}', 'Xem mẫu quảng cáo này có hứa quá, hoặc dễ bấm nhầm không, rồi thay mẫu.'),
    'san_pham': ('Kinh doanh', 'Sản phẩm {}', 'Hỏi lý do khi khách hủy: giá, phí giao hay chưa rõ hàng. Sửa trang bán theo lý do hay gặp nhất.'),
    'nguoi_ban': ('Quản trị', 'Đơn của {}', 'Nghe lại cuộc gọi xác nhận, kèm người đang chốt tốt. Xem cả nguồn đơn được chia, vì nguồn khó cũng làm tỷ lệ thấp.'),
    'buoi': ('Kinh doanh', 'Đơn lên {}', 'Xếp người gọi lại sớm cho khung giờ này. Khách chờ lâu dễ đổi ý.'),
}
HOAN = {
    'tinh': ('Giao hàng', '{}', 'Gọi xác nhận lại trước khi gửi, ghi rõ địa chỉ, giờ nhận. Đơn giá trị cao thì xin cọc hoặc chuyển khoản trước.'),
    'hang_vc': ('Giao hàng', 'Hãng {}', 'Xem từng tỉnh trước khi đổi hãng, vì hai hãng có thể nhận đơn khác vùng. Tỉnh nào hãng này yếu thì chuyển sang hãng kia.'),
    'san_pham': ('Kinh doanh', 'Sản phẩm {}', 'Xem ảnh, mô tả có đúng hàng thật không, kiểm hàng trước khi đóng gói.'),
    'nguon': ('Marketing', 'Nguồn {}', 'Đơn nhiều mà hoàn cao thì lãi không như bảng quảng cáo báo. Xét ngân sách theo lãi, không theo số đơn.'),
    'nguoi_ban': ('Quản trị', 'Đơn của {}', 'Kiểm bước đọc lại địa chỉ, số tiền, ngày nhận trước khi chốt.'),
    'xu_ly': ('Giao hàng', 'Đơn {}', 'Gửi hàng trong ngày. Đơn chờ lâu thì gọi báo khách trước khi gửi.'),
}


def _nho(s):
    return s[:1].lower() + s[1:]


def _so_nhom(ds, von, chieu, ten):
    o, tong = gom(ds, von, chieu)
    return [(k, ten(chieu, k), _so(v)) for (k, _), v in o.items()], _so(tong)


def _ch(dong, so, o='', loc=None, cot='', kieu=''):
    return dict(dong=dong, cot=cot, so=so.split(), o=o, loc=loc or {}, moc='len', kieu=kieu)


def _tim_lech(nhom, chieu, kieu, tb):
    """Các nhóm xấu hơn hẳn phần còn lại. kieu 'huy' hoặc 'hoan'. tb: tiền trung bình một đơn."""
    tu, mau = (lambda g: g['huy'] - g['huy_trung'], lambda g: g['tao'] - g['huy_trung']) if kieu == 'huy' else (lambda g: g['hoan'], lambda g: g['hoan'] + g['giao_het'])
    du, diem, bang = (DU_LEN, 8, HUY) if kieu == 'huy' else (DU_XONG, 4, HOAN)
    A, N = sum(tu(g) for _, _, g in nhom), sum(mau(g) for _, _, g in nhom)
    kq = []
    for k, ten, g in nhom:
        a, n = tu(g), mau(g)
        if not k or n < du or N - n < du:
            continue
        d, z = _lech(a, n, A - a, N - n)
        if d < diem or z < Z:
            continue
        thua = a - n * (A - a) / (N - n)  # số đơn mất thêm so với mức của phần còn lại
        nhom_, dan, lam = bang[chieu]
        ten = _nho(ten) if chieu in ('buoi', 'xu_ly') else ten
        kq.append(dict(nhom=nhom_, muc='gap' if d >= 15 else 'nen', tieu=f"{dan.format(ten)}: {'mất' if kieu == 'huy' else 'hoàn'} {_pt(a, n)}{' đơn' if kieu == 'huy' else ''}, nơi khác {_pt(A - a, N - n)}",
                       vi=f"{a} trên {n} đơn {'đã lên, không tính đơn đặt trùng' if kieu == 'huy' else 'đã có kết quả'}.", lam=lam, tien=round(thua * tb), chac=2 if z >= 4 else 1,
                       ch=_ch(chieu, 'tao trung mat tl_mat tl_chot tien_huy' if kieu == 'huy' else 'gui giao hoan tl_hoan tien_hoan', 'tl_mat' if kieu == 'huy' else 'tl_hoan') if chieu != 'hang_vc'
                       else _ch('tinh', 'tl_hoan gui hoan', 'tl_hoan', cot='hang_vc'), loai=kieu, khoa=(chieu, k)))
    return kq


def _doi_nhieu(nay, truoc, chieu, dan):
    """Nhóm tăng hoặc giảm mạnh số đơn so với kỳ trước."""
    cu, kq = {k: g for k, _, g in truoc}, []
    for k, ten, g in nay + [(k, t, None) for k, t, _ in truoc if k not in {i for i, _, _ in nay}]:
        a, b = g['so_don'] if g else 0, cu[k]['so_don'] if k in cu else 0
        if not k or max(a, b) < 15 or abs(a - b) < .3 * max(b, 1) or abs(a - b) / (a + b) ** .5 < Z:
            continue
        chenh = (g['tien'] if g else 0) - (cu[k]['tien'] if k in cu else 0)
        len_ = a > b
        kq.append(dict(nhom='Kinh doanh' if chieu == 'san_pham' else 'Marketing', muc='co_hoi' if len_ else 'nen', tieu=f"{dan} {ten}: đơn {'tăng' if len_ else 'giảm'} từ {b} {'lên' if len_ else 'còn'} {a}",
                       vi=f"Doanh số {'thêm' if chenh >= 0 else 'hụt'} {_tien_gon(abs(chenh))} so với kỳ trước.", tien=chenh, chac=2 if abs(a - b) / (a + b) ** .5 >= 4 else 1,
                       lam='Kiểm hàng còn đủ bán và người gọi kịp đơn trước khi đẩy thêm.' if len_ else 'Xem còn chạy quảng cáo, còn hàng, đổi giá hay không. Chủ động dừng thì bỏ qua.',
                       ch=_ch('tuan', 'so_don tien tl_chot', 'so_don', {chieu: [k]}, kieu='duong'), loai='doi', khoa=(chieu, k)))
    return kq


@route('GET', '/api/bao_cao/tuy_chinh/de_xuat', quyen=QUYEN, nho_ca=True)
def de_xuat(x):
    kq = tim(x)
    return {**kq, 'ds': [{i: v for i, v in d.items() if i not in ('khoa', 'loai')} for d in kq['ds']]}


def tim(x):
    """Như de_xuat, mỗi mục kèm thêm loai, khoa để nơi khác biết hai mục có nói cùng một chuyện không (viec_sang.py)."""
    doi = 0
    k = Ky(x)
    if k.so_ngay < IT_NHAT_NGAY:
        x.q = {**x.q, 'tu': cong_ngay(k.den, -29), 'den': k.den}
        k, doi = Ky(x), 1
    von, ten, coi_lai = hang.von_that(x.db), Ten(x.db), _duoc(x, LAI)
    ds, ds0 = _nap(x, k), _nap(x, k, True)
    kq, t = [], _so(gom(ds, von, '')[1])
    tb = t['tien'] / t['so_don'] if t['so_don'] else 0
    dau = x.db.execute(f'SELECT MIN(o.created) FROM orders o WHERE {TRONG}').fetchone()[0] or '9'
    du_truoc = sum(not d['r']['de_so'] for d in ds0) >= DU_LEN and dau[:10] <= k.truoc[0]  # chưa có đủ đơn của kỳ trước thì mọi thứ đều "tăng" giả
    duoc = lambda c: _duoc(x, CHIEU[c][3])
    nhom = {c: _so_nhom(ds, von, c, ten)[0] for c in {*HUY, *HOAN, 'so_mon', 'gio'} if duoc(c)}
    for c in HUY:
        if c in nhom:
            kq += _tim_lech(nhom[c], c, 'huy', tb)
    for c in HOAN:
        if c in nhom:
            kq += _tim_lech([n for n in nhom[c] if c != 'xu_ly' or n[0] != '3'], c, 'hoan', tb)
    for c, dan in (('san_pham', 'Sản phẩm'), ('nguon', 'Nguồn')):
        if c in nhom and du_truoc:
            kq += _doi_nhieu(nhom[c], _so_nhom(ds0, von, c, ten)[0], c, dan)

    # Cả cửa hàng
    mat, len_ = t['huy'] - t['huy_trung'], t['tao'] - t['huy_trung']
    if len_ >= DU_LEN and mat / len_ >= .15:
        t0 = _so(gom(ds0, von, '')[1])
        m0, l0 = t0['huy'] - t0['huy_trung'], t0['tao'] - t0['huy_trung']
        kq.append(dict(nhom='Quản trị', muc='gap', tieu=f"Cứ 100 đơn lên thì mất {round(mat / len_ * 100)} đơn", chac=2, loai='chung', khoa=('huy', ''),
                       vi=f"{mat} đơn hủy thật." + (f" Còn {t['huy_trung']} đơn hủy khác là khách đặt trùng rồi vẫn mua." if t['huy_trung'] else '') + (f' Kỳ trước mất {_pt(m0, l0)}.' if l0 >= DU_LEN else ''), tien=round(mat * .1 * tb),
                       tien_chu='nếu giữ lại được 1 trên 10 đơn mất', lam='Bắt buộc ghi lý do khi hủy trên POS Cake. Có lý do rồi mới biết sửa ở giá, hàng hay cách gọi.',
                       ch=_ch('nguon', 'tao trung mat tl_mat tl_chot', 'mat')))
    so_moi = t['de_so'] - (t['trung'] - t['huy_trung'])
    if so_moi >= 20:
        kq.append(dict(nhom='Kinh doanh', muc='nen', tieu=f"{so_moi} lượt để lại số mà chưa mua", chac=2, loai='chung', khoa=('de_so', ''),
                       vi=f"Trong {t['de_so']} lượt để lại số ở kỳ này.", tien=round(so_moi * .1 * tb), tien_chu='nếu chốt được 1 trên 10 người',
                       lam='Gọi lại trong 15 phút đầu. Ai chưa nghe máy thì nhắn Zalo và gọi thêm hai lần ở khung giờ khác.', ch=_ch('nguon', 'de_so tao tl_chot', 'de_so')))

    # Lãi theo nguồn, sản phẩm
    if coi_lai and t['tao'] >= DU_LEN:
        lai = lambda g: g['tien'] - g['von'] - g['phi']
        chung = 0 if t['don_thieu'] else lai(t) / (t['tao'] + t['de_so'])  # còn đơn thiếu món, thiếu giá vốn thì chưa có mức chung để so
        for c, dan in (('nguon', 'Nguồn'), ('san_pham', 'Sản phẩm')):
            for ma, t_, g in nhom.get(c, []):
                n = g['tao'] + g['de_so']
                if not ma or n < DU_LEN or g['don_thieu']:
                    continue
                if lai(g) <= 0:
                    kq.append(dict(nhom='Marketing' if c == 'nguon' else 'Kinh doanh', muc='gap', tieu=f'{dan} {t_}: lỗ ngay cả khi chưa tính quảng cáo', chac=2, loai='lai', khoa=(c, ma), tien=-round(lai(g)),
                                   vi=f"{g['so_don']} đơn, doanh số {_tien_gon(g['tien'])}, giá vốn và phí hãng {_tien_gon(g['von'] + g['phi'])}.", lam='Tăng giá, bán theo combo hoặc thu phí giao. Chưa sửa được thì dừng quảng cáo.',
                                   ch=_ch(c, 'so_don tien von phi lai tl_lai', 'lai')))
                elif c == 'nguon' and chung > 0 and lai(g) / n >= 1.3 * chung:
                    kq.append(dict(nhom='Marketing', muc='co_hoi', tieu=f'{dan} {t_}: mỗi lượt đặt lãi {_tien_gon(lai(g) / n)}, cao hơn mức chung', chac=1, loai='lai', khoa=(c, ma), tien=0,
                                   vi=f'Mức chung là {_tien_gon(chung)}. Đây là lãi trước quảng cáo, đã tính cả đơn hủy, hoàn.', lam=f'Còn chi dưới {_tien_gon(lai(g) / n)} mỗi lượt đặt thì còn lãi. Tăng ngân sách từng bước, theo dõi tỷ lệ chốt.',
                                   ch=_ch(c, 'tao tl_chot so_don tien tl_hoan lai tran_qc', 'tran_qc')))

    # Bán kèm
    mot, nhieu = [next((g for m, _, g in nhom['so_mon'] if m == '1'), None)], [g for m, _, g in nhom['so_mon'] if m in '234']
    n1, n2 = mot[0]['so_don'] if mot[0] else 0, sum(g['so_don'] for g in nhieu)
    if n1 >= 50 and n2 >= 15 and n1 / (n1 + n2) >= .6:
        g1, g2 = mot[0]['tien'] / n1, sum(g['tien'] for g in nhieu) / n2
        if g2 > g1 * 1.2:
            kq.append(dict(nhom='Kinh doanh', muc='co_hoi', tieu=f'{_pt(n1, n1 + n2)} đơn chỉ mua một món', chac=1, loai='chung', khoa=('mot_mon', ''), vi=f'Đơn từ hai món trung bình {_tien_gon(g2)}, đơn một món {_tien_gon(g1)}.',
                           tien=round(n1 * .1 * (g2 - g1)), tien_chu='nếu 1 trên 10 đơn mua thêm món', lam='Đặt combo hai món lên đầu trang bán, và để người gọi xác nhận mời thêm món kèm. Phí giao gần như không đổi.', ch=_ch('so_mon', 'so_don tien gt_don tl_mat tl_hoan lai', 'so_don', kieu='cot')))

    # Giờ đông
    gio = {int(m): g['tao'] + g['de_so'] for m, _, g in nhom['gio']}
    n = sum(gio.values())
    if n >= 200:
        dau = max(range(24), key=lambda h: sum(gio.get((h + i) % 24, 0) for i in range(4)))
        c4 = sum(gio.get((dau + i) % 24, 0) for i in range(4))
        if c4 / n >= .25:
            kq.append(dict(nhom='Quản trị', muc='co_hoi', tieu=f'{_pt(c4, n)} lượt đặt rơi vào {dau}h–{(dau + 4) % 24}h', chac=2, loai='chung', khoa=('gio', ''), vi=f'{c4} trên {n} lượt đặt trong kỳ.', tien=0,
                           lam='Xếp đủ người gọi xác nhận trong khung này và một giờ sau đó.', ch=_ch('gio', 'tao tl_chot tien', 'tao', cot='thu')))

    # Đơn để lâu: xét mọi đơn đang mở, không theo kỳ
    x.q = {**x.q, 'tu': cong_ngay(hom_nay(), -364), 'den': hom_nay()}
    treo, k1 = {'cho': [0, 0], 'giao': [0, 0]}, Ky(x)
    s, a = k1.cua('o.user_id')
    for r in x.db.execute(f"SELECT o.status tt, o.created, o.total, p.gui_luc, {CHUA_LEN} de_so FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id WHERE {TRONG} AND o.status IN('Chờ giao','Đang giao') AND o.created>=?{s}", [k1.tu, *a]):
        loai = _treo({'r': r}, hom_nay())
        if loai:
            treo[loai][0] += 1
            treo[loai][1] += r['total']
    for loai, chu, lam in (('cho', 'lên hơn 2 ngày chưa gửi', 'Gọi khách trong hôm nay: còn mua thì gửi ngay, không mua thì hủy trên POS Cake để số báo cáo đúng.'),
                           ('giao', 'gửi hơn 7 ngày chưa có kết quả', 'Tra mã vận đơn, hỏi hãng. Khách chưa nhận thì gọi hẹn giao lại trước khi bị hoàn.')):
        so, t_ = treo[loai]
        if so:
            kq.append(dict(nhom='Giao hàng', muc='gap', tieu=f'{so} đơn {chu}', chac=2, loai='treo', khoa=('treo', loai), vi=f'Trị giá {_tien_gon(t_)}.', tien=t_, tien_chu='đang nằm chờ', lam=lam, treo=loai, ch=None))

    # Một nguồn hay một tài khoản, chiến dịch thường chỉ là một: giữ cái nói rõ nhất, tránh nhắc hai lần cùng một chuyện
    kq.sort(key=lambda d: (MUC[d['muc']], -abs(d['tien']), d['tieu']))
    ra, dem = [], {}
    for d in kq:
        loai = (d['loai'], d['khoa'][0])
        dem[loai] = dem.get(loai, 0) + 1
        if d['loai'] == 'treo' or dem[loai] <= 3:
            ra.append(d)
    return {'tu': k.tu, 'den': k.den, 'doi': doi, 'don': t['tao'] + t['de_so'], 'ds': ra, 'du': int(t['tao'] >= DU_LEN)}
