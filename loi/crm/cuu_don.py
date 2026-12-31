"""Cứu đơn giao hụt: xếp đơn nào gọi trước, soạn sẵn tin nhắn, giữ kết quả từng lần gọi, đo số đơn cứu được.

Điểm = tiền thu hộ x khả năng cứu. Khả năng lấy từ đơn từng giao hụt đã kết thúc trong SO_NGAY ngày, theo nhóm lý do; nhóm chưa đủ DU đơn thì dùng tỷ lệ chung.
CRM chỉ xếp và soạn, người gọi tự gửi. Kết quả gọi lấy ở don_goi (POST /api/don/goi), chỉ tính lần gọi sau lần hụt mới nhất; không đổi trạng thái đơn, không báo sang hãng.
"""
import re

from . import du_an
from .core import bo_dau, cong_ngay, hom_nay, one
from .nguon.pk_hanh_trinh import _BUU_TA, CUU

SO_NGAY, DU = 90, 30
TOI_DA = 500  # số đơn chưa ai liên hệ gửi Trung tâm mỗi lượt
# Xét lần lượt, không dấu. Từ chối đứng trước vì hãng hay ghi "khách không nghe máy, từ chối nhận"
NHOM = (('tu_choi', ('tu choi', 'khong nhan(?! (?:duoc )?(?:cuoc goi|dien thoai|may))', 'khong dat', 'huy', 'khong muon', 'doi y', 'boom')),
        ('dia_chi', ('dia chi', 'khong tim thay', 'sai duong', 'chuyen noi')),
        ('hen', ('hen', 'giao sau', 'doi ngay', 'di vang', 'khong co nha', 'ban viec')),
        ('may', ('nghe may', 'lien lac', 'lien he', 'thue bao', 'bat may', 'goi khong', 'khong nhan', 'so dien thoai', 'sdt')))
TIN = {'may': 'Bên giao hàng gọi mà chưa gặp được mình. Mình tiện nhận lúc mấy giờ để em nhắn bên giao gọi lại ạ?',
       'dia_chi': 'Bên giao hàng báo chưa tìm được địa chỉ. Mình gửi giúp em số nhà, tên đường, phường xã và một số điện thoại dễ gọi để em báo giao lại ạ.',
       'hen': 'Bên giao hàng báo mình hẹn nhận lúc khác. Mình tiện nhận ngày nào, giờ nào để em báo giao đúng lúc ạ?',
       'tu_choi': 'Bên giao hàng báo mình chưa muốn nhận đơn. Mình đang băn khoăn chỗ nào về hàng hay về giá, nói em biết để em hỗ trợ ạ.',
       '': 'Bên giao hàng báo chưa giao được đơn. Mình còn muốn nhận hàng không, và tiện nhận lúc nào để em báo giao lại ạ?'}

HUT = "COALESCE(NULLIF(d.hut_luc,''),d.loi_giao)"  # lần hụt đang xử lý: hụt thêm lần nữa thì phải gọi lại từ đầu
THU = 'CASE WHEN d.cod>=0 THEN d.cod ELSE o.total END'
# Kết quả gọi mới nhất của đúng lần hụt này
_GOI = f"(SELECT g.tt FROM don_goi g WHERE g.order_id=o.id AND g.luc>={HUT} ORDER BY g.id DESC LIMIT 1)"


def nhom(ly_do):
    t = bo_dau(_BUU_TA.sub(' ', ly_do or ''))  # bỏ tên, số bưu tá: tên Huy không phải là hủy
    return next((k for k, tu in NHOM if re.search(rf"\b({'|'.join(tu)})\b", t)), '')


def kha_nang(db):
    """{nhóm: phần đơn hụt mà rồi vẫn giao được}, khóa None là tỷ lệ chung. Chưa đủ đơn cả hai mức thì 0,5 như nhau: chỉ còn xếp theo tiền."""
    dem = {None: [0, 0]}
    for ly, xong, n in db.execute("""SELECT d.hut_ly_do, o.status='Giao thành công', COUNT(*) FROM orders o JOIN don_pos d ON d.order_id=o.id
            WHERE o.closed_at>=? AND o.status IN('Giao thành công','Hoàn hàng') AND d.loi_giao<>'' GROUP BY 1,2""", (cong_ngay(hom_nay(), -SO_NGAY),)):
        for k in (None, nhom(ly)):
            o = dem.setdefault(k, [0, 0])
            o[0] += n * xong
            o[1] += n
    chung = dem[None][0] / dem[None][1] if dem[None][1] >= DU else .5
    return {k: (a / b if b >= DU else chung) for k, (a, b) in dem.items()} | {None: chung}


def xep(db, bang, dk, a):
    """Mã đơn cần cứu theo thứ tự nên gọi: chưa gọi, chưa nghe máy, đã hẹn giao lại, khách hủy; trong mỗi nhóm thì tiền có khả năng cứu lớn trước."""
    kn = kha_nang(db)
    ds = db.execute(f"SELECT o.id, {THU} thu, d.hut_ly_do, d.lan_giao, {_GOI} kq {bang} WHERE {dk}", a).fetchall()
    bac = {None: 0, 'chua': 0, 'khong_nghe': 1, 'hen_lai': 1, 'da_xac_nhan': 2, 'khach_huy': 3}
    return [r[0] for r in sorted(ds, key=lambda r: (bac.get(r[4], 0), -r[1] * kn.get(nhom(r[2]), kn[None]), -r[3], r[0]))]


def them(db, ds):
    """Gắn vào từng dòng: nhóm lý do, tin soạn sẵn, lần gọi mới nhất."""
    for r in ds:
        r['nhom'] = nhom(r['hut_ly_do'])
        goi, ten = (r['xung_ho'] or 'anh chị').lower(), re.sub(r'^Khách \d{4}$', '', r['name'].strip())  # 'Khách 1234' là tên CRM tự đặt khi nơi bán không ghi tên
        ten = f"{goi} {ten[len(goi):].strip() if ten.lower().startswith(goi + ' ') else ten}".strip()
        cua = f" bên {r['cua_hang']}" if r['cua_hang'] else ''
        r['tin'] = f"Chào {ten}, em{cua} nhắn về đơn hàng của mình. {TIN[r['nhom']]}"
        hut = r['hut_luc'] or r['loi_giao']
        g = one(db.execute('SELECT g.tt, g.ghi, g.luc, u.name ai FROM don_goi g LEFT JOIN users u ON u.id=g.user_id WHERE g.order_id=? AND g.luc>=? ORDER BY g.id DESC LIMIT 1', (r['id'], hut)))
        r['goi'] = g if g and g['tt'] != 'chua' else None
    return ds


def chua_goi(db, ng):
    """Kèm trong GET /noi-bo/bao-tin: {sale, truong, ds: [[mã đơn, lúc giao hụt]]} những đơn cần cứu mà từ lúc hụt chưa ai liên hệ khách.
    Đã liên hệ: ghi kết quả gọi ở đơn (gọi không nghe máy cũng tính), ghi liên hệ ở khách, ghi ở màn riêng của dự án (luat.da_goi_cuu), hoặc người của cửa hàng đã nhắn trong Tin nhắn. Dự án không biết ca của ai nên giờ chờ do Trung tâm tính (trung_tam/cuu_don.py).
    ng: bao_tin.Nguoi. truong: người chia khách. Quản lý có đủ mọi quyền nhưng không phải người trực gọi nên không tính vào sale."""
    nhan = f" AND NOT EXISTS(SELECT 1 FROM chat_hoi h WHERE h.sdt<>'' AND h.sdt=c.phone AND h.shop_luc>={HUT})" if 'chat' in du_an.D['ket_noi'] else ''
    rieng = du_an.luat().da_goi_cuu(HUT)
    nhan += f' AND NOT {rieng}' if rieng else ''
    ds = db.execute(f"""SELECT o.id, {HUT} FROM don_pos d JOIN orders o ON o.id=d.order_id JOIN customers c ON c.id=o.customer_id WHERE {CUU} AND COALESCE({_GOI},'chua')='chua'
        AND NOT EXISTS(SELECT 1 FROM activities a WHERE a.customer_id=c.id AND a.type='lien_he' AND a.created>={HUT}){nhan} ORDER BY 2 DESC LIMIT ?""", (TOI_DA,)).fetchall()
    return {'sale': [i for i in ng.co('don', 'nhan_khach') if i not in ng.ql], 'truong': ng.co('don', 'khach_giao'), 'ds': [list(r) for r in ds]}


def ket_qua(db, bang, dk, a):
    """Tám tuần gần nhất, tuần cuối kết thúc hôm nay: đơn có người gọi cứu rồi mới kết thúc, giao được bao nhiêu, thu về bao nhiêu."""
    nay = hom_nay()
    tuan = {r[0]: r for r in db.execute(f"""SELECT CAST((julianday(?)-julianday(substr(o.closed_at,1,10)))/7 AS INTEGER) w, SUM(o.status='Giao thành công'), COUNT(*), SUM(CASE WHEN o.status='Giao thành công' THEN {THU} ELSE 0 END)
        {bang} WHERE o.status IN('Giao thành công','Hoàn hàng') AND o.closed_at>=? AND o.closed_at<? AND d.loi_giao<>'' AND (SELECT g.tt FROM don_goi g WHERE g.order_id=o.id AND g.luc>=d.loi_giao AND g.luc<=o.closed_at ORDER BY g.id DESC LIMIT 1)<>'chua' AND {dk} GROUP BY 1""",
                                            [nay, cong_ngay(nay, -55), cong_ngay(nay, 1), *a])}
    return [{'tu': cong_ngay(nay, -7 * w - 6), 'den': cong_ngay(nay, -7 * w), **dict(zip(('cuu', 'don', 'tien'), tuan[w][1:] if w in tuan else (0, 0, 0)))} for w in range(7, -1, -1)]
