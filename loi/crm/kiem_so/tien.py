"""Phép kiểm Tiền và đơn, phần tiền: thu tiền, phép cộng trên đơn, giảm giá, đơn trống, ngày vô lý. Phần giao hàng, trùng, hoàn ở tien_don.py."""
from ..core import cai_dat, cong_ngay, hom_nay, ngay_vn, rows, tien
from ..doanh_so import CHUA_LEN, DON
from ..nguon import pancake as pc
from . import phep
from ._don import dong, gon, lay, so_ngay

LUC_CHO = "COALESCE(NULLIF(o.closed_at,''),NULLIF(o.delivered,''),o.created)"  # tuổi khoản chưa thu: từ lúc giao xong, chưa giao thì từ lúc lên đơn


# ---------- Thu tiền ----------
def _chua_thu(db, ng, pos):
    from ..api_don import CHUA_THU  # muộn: api_don kéo theo nhiều phần khác
    ds = lay(db, f"{CHUA_THU} AND o.total>0 AND o.nguon{'=' if pos else '<>'}? AND {LUC_CHO}<?", (pc.NGUON, cong_ngay(hom_nay(), -ng['ngay'])), f', o.pay, {LUC_CHO} luc')
    return gon([dong(r, f"Giao xong {so_ngay(r['luc'])} ngày, {r['pay']}" if r['status'] == pc.XONG else f"Chuyển khoản chưa vào, lên đơn {so_ngay(r['luc'])} ngày, {r['status'].lower()}") for r in ds])


@phep('chua_thu', 'Đơn đã giao lâu chưa ghi thu tiền', 'tien', 'nguy', vi_sao='Hàng đã ra khỏi kho mà chưa thấy tiền về, để càng lâu càng khó đòi hãng giao hay khách.',
      cach_sua='Đối chiếu bảng tiền thu hộ của hãng hoặc sao kê, có tiền rồi thì bấm Đã thu tiền trên đơn.', man='don', duong='#don?loc=chua_thu', theo_nguoi=True, nguong={'ngay': 7})
def chua_thu(db, ng):
    return _chua_thu(db, ng, False)


@phep('chua_thu_pos', 'Đơn POS Cake chưa báo đã thu tiền', 'tien', 'canh', vi_sao='POS Cake chỉ báo đã thu khi đơn được đối soát hoặc khách trả trước, nên có đơn đã có tiền mà vẫn nằm ở đây.',
      cach_sua='Đối soát với hãng rồi chuyển đơn sang Đã thu tiền ở POS Cake, CRM tự cập nhật.', man='don', duong='#don?loc=chua_thu', nguon='pancake', theo_nguoi=True, nguong={'ngay': 14})
def chua_thu_pos(db, ng):
    return _chua_thu(db, ng, True)


@phep('huy_da_thu', 'Đơn hủy, hoàn nhưng vẫn ghi đã thu tiền', 'tien', 'nguy', vi_sao='Tiền đã nhận của đơn không còn hiệu lực: hoặc chưa trả lại khách, hoặc ghi thu nhầm. CRM chưa có chỗ ghi việc trả lại tiền.',
      cach_sua='Trả lại tiền cho khách rồi bỏ ghi nhận thu tiền trên đơn. Đã trả mà muốn giữ ngày thu thì bấm Đúng là vậy, ghi rõ ngày trả.', man='don', duong='#don', theo_nguoi=True)
def huy_da_thu(db, ng):
    return gon([dong(r, f"{r['status']}, ghi thu ngày {ngay_vn(r['paid_at'])}") for r in lay(db, "o.status IN('Hủy đơn','Hoàn hàng') AND o.paid_at<>'' AND o.cu=0 AND o.total>0", cot=', o.paid_at')])


# ---------- Phép cộng trên đơn ----------
@phep('tong_lech', 'Tổng tiền đơn không khớp phép cộng', 'tien', 'nguy', vi_sao='Tổng phải bằng tiền hàng trừ giảm giá cộng phí giao. Lệch thì thu sai tiền của khách và sai doanh số.',
      cach_sua='Mở đơn, bấm Sửa đơn để CRM tính lại. Đơn đã giao thì báo người phụ trách phần mềm.', man='don', duong='#don', theo_nguoi=True)
def tong_lech(db, ng):
    ds = lay(db, "o.cu=0 AND o.nguon='' AND o.total<>o.subtotal-o.discount+o.ship", cot=', o.subtotal-o.discount+o.ship dung')
    return gon([dong(r, f"Ghi {tien(r['total'])}, cộng ra {tien(r['dung'])}", abs(r['total'] - r['dung'])) for r in ds])


@phep('mon_lech', 'Tiền hoặc số món không khớp tiền hàng', 'tien', 'canh', vi_sao='Cộng từng món không ra tiền hàng thì báo cáo theo sản phẩm và báo cáo doanh số nói hai số khác nhau.',
      cach_sua='Mở đơn xem lại từng món, giá và ưu đãi rồi bấm Sửa đơn.', man='don', duong='#don', theo_nguoi=True)
def mon_lech(db, ng):
    # Cộng ưu đãi từ uu_dai_ct: cột uu_dai gồm cả phần miễn phí giao
    ds = lay(db, "o.cu=0 AND o.nguon='' AND o.loai='Bán' AND (d.mon<>o.so_luong OR d.t<>o.subtotal+uu)", noi="JOIN (SELECT order_id, SUM(so_luong) mon, SUM(CASE WHEN tang=0 THEN so_luong*gia ELSE 0 END) t FROM don_dong GROUP BY order_id) d ON d.order_id=o.id",
             cot=", o.so_luong, d.mon, d.t, o.subtotal, COALESCE((SELECT SUM(json_extract(value,'$.tien')) FROM json_each(COALESCE(NULLIF(o.uu_dai_ct,''),'[]'))),0) uu")
    kq = []
    for r in ds:
        can, ct = r['subtotal'] + r['uu'], []
        if r['mon'] != r['so_luong']:
            ct.append(f"đơn ghi {r['so_luong']} món, cộng dòng ra {r['mon']}")
        if r['t'] != can:
            ct.append(f"tiền hàng trước ưu đãi {tien(can)}, cộng dòng ra {tien(r['t'])}")
        kq.append(dong(r, '; '.join(ct).capitalize(), abs(r['t'] - can)))
    return gon(kq)


# ---------- Giảm giá ----------
def _moc_giam(db):
    """Lần gần nhất đổi mức sale được giảm: đơn trước đó theo mức cũ, không xét lại."""
    from ..api_cai_dat import SO
    ten = SO['giam_toi_da_sale'][0]
    return db.execute("SELECT COALESCE(MAX(created),'') FROM nhat_ky WHERE viec='Đổi cài đặt' AND instr(chi_tiet,?)>0", (ten + ':',)).fetchone()[0]


@phep('giam_qua_muc', 'Giảm giá quá mức mà không có người duyệt', 'tien', 'nguy', vi_sao='CRM chặn việc này lúc lên đơn, nên đơn lọt qua là do sửa ở nơi khác hoặc có lỗi.',
      cach_sua='Hỏi lại người lên đơn, đúng chương trình thì bấm Đúng là vậy và ghi lý do.', man='don', duong='#don', theo_nguoi=True, nguong={'ngay': 60})
def giam_qua_muc(db, ng):
    from .. import don_pos
    # Cộng mọi đơn trong ngày của một khách, đúng như _kiem_giam lúc lên đơn. Đơn CRM đã sang POS Cake mang tên nơi đó nhưng vẫn là đơn của CRM
    cua_crm = "(o.nguon=''" + (' OR EXISTS(SELECT 1 FROM pos_day p WHERE p.order_id=o.id AND p.sinh=1)' if don_pos.co() else '') + ')'
    muc = int(cai_dat(db)['giam_toi_da_sale'])
    ds = rows(db.execute(f"""SELECT o.customer_id kh, substr(o.created,1,10) ngay, SUM(o.discount) giam, COUNT(*) so, c.owner_id chu FROM orders o JOIN customers c ON c.id=o.customer_id
        WHERE o.created>=? AND o.cu=0 AND o.discount>0 AND o.duyet_boi IS NULL AND o.status<>'Hủy đơn' AND {cua_crm} GROUP BY 1,2 HAVING SUM(o.discount)>? ORDER BY giam DESC""",
                         (max(_moc_giam(db), cong_ngay(hom_nay(), -ng['ngay'])), muc)))
    return gon([dict(khoa=f"giam:{r['kh']}:{r['ngay']}", ten=f"Khách #{r['kh']}, ngày {ngay_vn(r['ngay'])}", ct=f"Giảm {tien(r['giam'])} trên {r['so']} đơn, mức cho phép {tien(muc)}",
                     tien=r['giam'] - muc, chu=r['chu'], duong=f"#don?khach={r['kh']}") for r in ds])


@phep('xin_giam_treo', 'Phiếu xin giảm giá chờ duyệt quá lâu', 'tien', 'canh', vi_sao='Khách đang chờ câu trả lời, để qua ngày là dễ mất đơn.', cach_sua='Mở Việc hôm nay, duyệt hoặc từ chối phiếu.', man='viec', duong='#viec', theo_nguoi=True, nguong={'ngay': 1})
def xin_giam_treo(db, ng):
    ds = rows(db.execute("SELECT g.id, g.discount, g.created, c.owner_id chu FROM xin_giam g JOIN customers c ON c.id=g.customer_id WHERE g.status='cho' AND substr(g.created,1,10)<=? ORDER BY g.created", (cong_ngay(hom_nay(), -ng['ngay']),)))
    return gon([dict(khoa=f"xin:{r['id']}", ten=f"Phiếu xin giảm #{r['id']}", ct=f"Xin giảm {tien(r['discount'])}, chờ {so_ngay(r['created'])} ngày", tien=r['discount'], chu=r['chu'], duong='#viec') for r in ds])


# ---------- Đơn trống, ngày vô lý ----------
@phep('don_trong', 'Đơn bán 0 đồng hoặc không có món', 'tien', 'canh', vi_sao='Đơn vẫn được đếm vào số đơn nhưng thiếu tiền hoặc thiếu món, nên sai trung bình mỗi đơn và sai báo cáo sản phẩm.',
      cach_sua='Đơn quà, gửi bù thì bấm Đúng là vậy. Món POS Cake chưa khớp thì nối mã ở Kết nối, mục Sản phẩm.', man='don', duong='#don', theo_nguoi=True)
def don_trong(db, ng):
    # Đơn POS Cake chỉ gồm món cố ý không theo dõi thì không có dòng món là đúng. Còn nằm trong nguon_cho mới là món chưa khớp
    cho = "EXISTS(SELECT 1 FROM don_pos p JOIN nguon_cho n ON n.nguon=? AND n.shop=p.shop AND n.ma_ngoai=p.ma WHERE p.order_id=o.id)"
    khong = 'NOT EXISTS(SELECT 1 FROM don_dong d WHERE d.order_id=o.id)'
    ds = lay(db, f"{DON} AND o.cu=0 AND o.loai='Bán' AND (o.total=0 OR {khong} AND (o.nguon<>? OR {cho}))", (pc.NGUON, pc.NGUON), f', o.nguon, {khong} khong', xep='o.id DESC')
    kq = []
    for r in ds:
        d = dong(r, ', '.join(t for t, dk in (('tổng tiền 0đ', not r['total']), ('món chưa khớp mã sản phẩm' if r['nguon'] == pc.NGUON else 'không có món nào', r['khong'])) if dk).capitalize())
        kq.append({**d, 'duong': '#ket-noi?tab=sp'} if r['khong'] and r['total'] and r['nguon'] == pc.NGUON else d)
    return gon(kq)


_NGAY = (("substr(o.created,1,10)>:nay", 'ngày lên đơn ở tương lai'), ("o.closed_at<>'' AND substr(o.closed_at,1,10)<substr(o.created,1,10)", 'kết thúc trước ngày lên đơn'),
         ("o.paid_at<>'' AND substr(o.paid_at,1,10)<substr(o.created,1,10)", 'thu tiền trước ngày lên đơn'), ("COALESCE(o.delivered,'')<>'' AND o.delivered<substr(o.created,1,10)", 'khách nhận trước ngày lên đơn'),
         ("COALESCE(o.delivered,'')>:nay", 'ngày nhận ở tương lai'), ("o.status='Giao thành công' AND COALESCE(o.delivered,'')=''", 'giao thành công mà không có ngày nhận'))


@phep('ngay_vo_ly', 'Ngày tháng trên đơn vô lý', 'tien', 'canh', vi_sao='Ngày sai đẩy đơn sang nhầm kỳ báo cáo và làm sai lịch chăm sau khi nhận hàng.', cach_sua='Mở đơn sửa ngày nhận. Ngày lên đơn, ngày thu sai thì báo người phụ trách phần mềm.',
      man='don', duong='#don', theo_nguoi=True)
def ngay_vo_ly(db, ng):
    # So theo ngày, không theo giờ: đồng hồ hai máy lệch nhau vài phút là thường
    ds = lay(db, f"o.cu=0 AND NOT {CHUA_LEN} AND ({' OR '.join(f'({dk})' for dk, _ in _NGAY)})", {'nay': hom_nay()}, ''.join(f', ({dk}) l{i}' for i, (dk, _) in enumerate(_NGAY)), xep='o.id DESC')
    return gon([dong(r, ', '.join(t for i, (_, t) in enumerate(_NGAY) if r[f'l{i}']).capitalize()) for r in ds])
