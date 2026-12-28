"""Phép kiểm Tiền và đơn, phần đơn đang đi: trễ hẹn, đứng yên, giao vướng, số hay hoàn, trùng, chưa gán người bán, tỷ lệ hoàn cao.
Điều kiện đơn trễ, giao vướng, số hay hoàn, nghi trùng, cách tính tỷ lệ hoàn đều lấy từ nơi đang dùng cho các màn, không viết lại."""
import json
from types import SimpleNamespace

from .. import don_pos
from ..core import bo_dau, cong_ngay, hom_nay, ngay_vn, rows, tien
from ..doanh_so import CHUA_LEN, CON_HIEU_LUC, DON
from ..nguon import pancake as pc
from . import phep
from ._don import dong, gon, lay, so_ngay


@phep('don_tre', 'Đơn trễ hẹn giao', 'tien', 'canh', vi_sao='Khách chờ quá hẹn dễ từ chối nhận, thành đơn hoàn.', cach_sua='Gọi hãng giao hoặc báo lại khách, sửa ngày giao dự kiến nếu đã hẹn lại.',
      man='don', duong='#don?loc=tre', theo_nguoi=True, nguong={'ngay': 3})
def don_tre(db, ng):
    from ..don_so import TRE
    ds = lay(db, f"{TRE} AND o.eta<>'' AND NOT {CHUA_LEN}", (cong_ngay(hom_nay(), -ng['ngay']),), ', o.eta, o.nguon', xep='o.eta, o.id')
    # Đơn POS Cake không có ngày hẹn, CRM tạm tính từ ngày lên đơn
    return gon([dong(r, f"{r['status']}, quá {'hẹn tạm tính' if r['nguon'] == pc.NGUON else 'hẹn'} {so_ngay(r['eta'])} ngày") for r in ds])


@phep('don_dung_yen', 'Đơn đứng yên một bước ở POS Cake', 'tien', 'canh', vi_sao='Đơn chưa gửi mà nằm im thường là quên xác nhận, thiếu hàng hoặc chưa đóng gói.', cach_sua='Xem đơn đang ở bước nào rồi giục đúng người ở bước đó.',
      man='don', duong='#don?status=Ch%E1%BB%9D%20giao', nguon='pancake', theo_nguoi=True, nguong={'ngay': don_pos.DUNG_LAU})
def don_dung_yen(db, ng):
    ds = lay(db, f"o.status=? AND NOT {CHUA_LEN} AND p.buoc_luc<>'' AND p.buoc_luc<?", (pc.CHO, cong_ngay(hom_nay(), 1 - ng['ngay'])), ', p.tt_goc, p.buoc_luc', 'JOIN don_pos p ON p.order_id=o.id', 'p.buoc_luc, o.id')
    return gon([dong(r, f"Ở bước {don_pos.BUOC.get(r['tt_goc'], 'khác')} {so_ngay(r['buoc_luc'])} ngày") for r in ds])


@phep('giao_vuong', 'Đơn giao vướng, sắp hoàn chưa ai gọi', 'tien', 'nguy', vi_sao='Gọi kịp thì còn giao lại được, để vài ngày là hãng chuyển hoàn, mất cả hàng đang đi lẫn phí giao.',
      cach_sua='Gọi khách, hẹn lại rồi báo hãng giao. Ghi kết quả gọi thì đơn thôi nằm ở đây.', man='pos-hoan', duong='#pos-hoan', nguon='pancake', theo_nguoi=True, nguong={'ngay': 1})
def giao_vuong(db, ng):
    # Đã gọi hay nhắn khách kể từ lúc vướng thì coi như có người lo
    moc = "MAX(p.hut_luc,p.loi_giao,p.ve_luc)"
    ds = lay(db, f"""{don_pos.GIAO_VUONG} AND substr({moc},1,10)<=? AND NOT EXISTS(SELECT 1 FROM activities a WHERE a.customer_id=o.customer_id AND a.type='lien_he' AND {moc}<>'' AND a.created>={moc})
        AND NOT EXISTS(SELECT 1 FROM don_xl x WHERE x.order_id=o.id AND {moc}<>'' AND x.goi_luc>={moc})""", (cong_ngay(hom_nay(), -ng['ngay']),), f', {moc} moc, p.tt_goc, p.lan_giao', 'JOIN don_pos p ON p.order_id=o.id')
    return gon([{**dong(r, ('Đang quay về kho' if r['tt_goc'] == 4 else 'Giao chưa được' + (f", đã thử {r['lan_giao']} lần" if r['lan_giao'] else '')) + (f", {so_ngay(r['moc'])} ngày chưa ai gọi" if r['moc'] else ', chưa ai gọi')),
                 'duong': '#pos-hoan?tab=ve' if r['tt_goc'] == 4 else '#pos-hoan'} for r in ds])


@phep('cho_giao_so_hoan', 'Đơn chờ giao của số hay hoàn', 'tien', 'canh', vi_sao='Số này từng hoàn nhiều hoặc bị POS Cake cảnh báo, gửi đi dễ hoàn nữa. Số dùng chung cả nhà thì có thể bị oan.', cach_sua='Gọi xác nhận trước khi gửi, cân nhắc xin cọc.',
      man='don', duong='#don?loc=so_hoan', nguon='pancake', theo_nguoi=True)
def cho_giao_so_hoan(db, ng):
    ds = lay(db, f'{don_pos.SO_HOAN} AND NOT {CHUA_LEN}', cot=', o.customer_id kh')
    khach = {r['kh'] for r in ds}
    tl = don_pos.ty_le(db, khach)
    crm = {r['kh']: r for r in rows(db.execute("""SELECT customer_id kh, SUM(status='Giao thành công') nhan, SUM(status='Hoàn hàng') hoan FROM orders
        WHERE loai<>'Đổi' AND customer_id IN(SELECT value FROM json_each(?)) GROUP BY customer_id""", (json.dumps(list(khach)),)))}

    def ct(kh):
        k = tl.get(kh) or {}
        goc = k if k.get('nhan', 0) + k.get('hoan', 0) else crm.get(kh) or {}  # POS Cake chưa biết số này thì nói theo đơn trong CRM
        chu = [f"Từng hoàn {goc['hoan']} trên {goc['nhan'] + goc['hoan']} đơn" + ('' if goc is k else ' ghi trong CRM')] if goc.get('hoan') else []
        return ', '.join(chu + ['POS Cake cảnh báo'] * bool(k.get('pos_canh'))) or 'Số có cảnh báo hoàn'
    return gon([dong(r, ct(r['kh'])) for r in ds])


@phep('don_trung', 'Đơn nghi trùng', 'tien', 'canh', vi_sao='Một đơn lên hai lần là gửi hai gói, đơn thứ hai gần như chắc hoàn, và doanh số bị tính đôi.', cach_sua='Hỏi khách. Trùng thì hủy một đơn, khách mua thêm thật thì bấm Đúng là vậy.',
      man='don', duong='#don', theo_nguoi=True, nguong={'ngay': 30})
def don_trung(db, ng):
    from ..nguon import pk_gop
    ds, cap = [], set()
    if don_pos.co():  # cặp lúc lấy đơn về đã thấy giống mà chưa chắc, chờ người chọn gộp hay giữ
        ds = rows(db.execute(f'SELECT o.id a, m.id b, m.total, (SELECT owner_id FROM customers c WHERE c.id=m.customer_id) chu, 1 pos {pk_gop.CON_NGHI} ORDER BY m.id DESC'))
        cap = {frozenset((r['a'], r['b'])) for r in ds}
    b = CON_HIEU_LUC
    ds += [r for r in rows(db.execute(f"""SELECT a.id a, b.id b, b.total, c.owner_id chu, 0 pos FROM orders a JOIN orders b ON b.customer_id=a.customer_id AND b.id>a.id AND b.total=a.total AND b.hang=a.hang
            JOIN customers c ON c.id=a.customer_id WHERE a.created>=? AND a.total>0 AND a.loai='Bán' AND b.loai='Bán' AND a.{b} AND b.{b} AND ABS(julianday(b.created)-julianday(a.created))<=1
            ORDER BY b.id DESC""", (cong_ngay(hom_nay(), -ng['ngay']),))) if frozenset((r['a'], r['b'])) not in cap]
    return gon([dict(khoa=f"trung:{r['a']}:{r['b']}", ten=f"Đơn #{r['a']} và #{r['b']}", ct='Đơn POS Cake giống một đơn có sẵn' if r['pos'] else f"Cùng khách, cùng món, cùng {tien(r['total'])}, cách nhau không quá một hôm",
                     tien=r['total'], chu=r['chu'], duong='#ket-noi?tab=trung' if r['pos'] else f"#don?q={r['b']}") for r in ds])


@phep('chua_gan_ban', 'Đơn chưa gán người bán', 'tien', 'canh', vi_sao='Doanh số từng người và hoa hồng thiếu đúng phần này. Thường do chưa nối nhân viên POS Cake với người trong CRM.',
      cach_sua='Vào Kết nối, mục Nhân viên, nối từng người.', man='ket-noi', duong='#ket-noi?tab=nv', theo_nguoi=True, nguong={'ngay': 60})
def chua_gan_ban(db, ng):
    return gon([dong(r, f"Lên ngày {ngay_vn(r['created'])}, {r['status'].lower()}") for r in lay(db, f'{DON} AND o.cu=0 AND o.user_id IS NULL AND o.created>=?', (cong_ngay(hom_nay(), -ng['ngay']),), xep='o.created DESC, o.id DESC')])


@phep('hoan_cao', 'Mã hàng, người bán có tỷ lệ hoàn cao khác thường', 'tien', 'canh', vi_sao='Hoàn cao tập trung ở một mã thường do hàng hoặc mô tả sai, ở một người thường do chốt ép hay không xác nhận.',
      cach_sua='Mở báo cáo hoàn, đọc lý do hoàn của mã hoặc người đó.', man='pos-hoan', duong='#pos-hoan', quyen=('xem_het', 'bc_doanh_so'), nguon='pancake', nguong={'ngay': 60, 'mau': 20, 'lan': 1.5, 'hoan': 5})
def hoan_cao(db, ng):
    from ..api_pos_hoan import bao_cao  # gọi đúng báo cáo hoàn: chỉ tính đơn đã có kết quả, theo ngày kết thúc
    bc = bao_cao(SimpleNamespace(db=db, user={'id': 0}, tung_nguoi=True, q={'tu': cong_ngay(hom_nay(), 1 - ng['ngay']), 'den': hom_nay()}, co=lambda *k: True))
    if not bc['tong']['hoan']:
        return []
    chung, ten = bc['tong']['hoan'] / bc['tong']['don'], {}
    for u in db.execute('SELECT id,name FROM users'):
        ten.setdefault(bo_dau(u['name']), []).append(u['id'])
    kq = []
    for loai, ds in (('ma', bc['san_pham']), ('nv', bc['nhan_vien'])):
        for r in ds:
            uid = ten.get(bo_dau(r['ten']), [])
            if r['don'] < ng['mau'] or r['hoan'] < ng['hoan'] or r['hoan'] / r['don'] < ng['lan'] * chung or loai == 'nv' and not uid:
                continue
            tl = r['hoan'] / r['don']
            kq.append((-tl, dict(khoa=f"ma:{r['ma']}" if loai == 'ma' else 'nv:' + '-'.join(map(str, uid)), ten=f"Mã {r['ma']}" if loai == 'ma' else f"Người bán {r['ten']}", tien=r.get('tien', 0), chu=None,
                                 ct=f"Hoàn {r['hoan']} trên {r['don']} đơn, {round(tl * 100)}%. Mức chung {round(chung * 100)}%", duong='#pos-hoan', dau=int(tl * 10))))  # sang nấc 10% khác mới báo lại
    return gon([d for _, d in sorted(kq, key=lambda x: x[0])])
