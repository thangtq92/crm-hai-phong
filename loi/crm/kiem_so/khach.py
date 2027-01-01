"""Phép kiểm khách và chăm sóc: bị gọi dù đã từ chối, đang rơi, lệch với đơn, sự cố để lâu.

Điều kiện lấy từ rules, khach_cu, doanh_so nên số ở đây khớp với màn Khách hàng, Chia khách, Quy trình chăm lại."""
from urllib.parse import quote

from . import TOI_DA, phep
from .. import khach_cu, rules
from ..core import bay_gio, cong_ngay, hom_nay, ngay_vn, rows
from ..doanh_so import CHUA_LEN, nhap

MO_SU_CO = "EXISTS(SELECT 1 FROM incidents i WHERE i.customer_id=c.id AND i.status='Đang xử lý')"
DUNG_HAN = ','.join(f"'{s}'" for s in rules.DUNG_HAN)


def _khach(cid):
    return f'#khach?mo={cid}'


def _lay(db, cot, tu, ts=(), xep='1'):
    """(tối đa TOI_DA dòng, tổng số). tu: phần FROM ... WHERE. Chưa đầy thì khỏi đếm lại."""
    ds = rows(db.execute(f'SELECT {cot} {tu} ORDER BY {xep} LIMIT {TOI_DA}', ts))
    return ds, len(ds) if len(ds) < TOI_DA else db.execute(f'SELECT COUNT(*) {tu}', ts).fetchone()[0]


# ---------- Khách đã từ chối ----------
@phep('tu_choi_con_viec', 'Khách đã từ chối mà vẫn còn lịch gọi', 'khach', 'nguy', man='khach', duong='#viec', theo_nguoi=True,
      vi_sao='Khách đã nói đừng liên hệ. Gọi tiếp là làm phiền, dễ bị khiếu nại và khóa số.', cach_sua='Mở khách, bỏ việc còn lại. Khách đổi ý thì mở lại liên hệ ở hồ sơ trước.')
def tu_choi_con_viec(db, ng):
    ds, so = _lay(db, 't.id,t.customer_id,t.title,t.due,COALESCE(t.owner_id,c.owner_id) chu',
                  f"FROM tasks t JOIN customers c ON c.id=t.customer_id WHERE c.dnc=1 AND t.status IN('cho','tam_dung') AND t.kind IN({khach_cu.LIEN_HE})", xep='t.due,t.id')
    return [dict(khoa=f"viec:{r['id']}", ten=f"Khách #{r['customer_id']}", ct=f"{r['title']}, hẹn {ngay_vn(r['due'])}", chu=r['chu'], duong=_khach(r['customer_id'])) for r in ds], so, 0


@phep('chan_so_con_goi', 'Số nằm trong danh sách không liên hệ mà khách vẫn mở', 'khach', 'nguy', man='khach', duong='#khach', theo_nguoi=True,
      vi_sao='Số này từng từ chối, nhưng hồ sơ hiện tại vẫn cho gọi và vẫn được chia cho sale.', cach_sua='Hỏi lại người phụ trách: khách còn từ chối thì chuyển sang Từ chối liên hệ, khách đổi ý thì mở lại liên hệ ở hồ sơ.')
def chan_so_con_goi(db, ng):
    ds, so = _lay(db, 'c.id,c.status,c.owner_id,b.created', 'FROM chan_so b JOIN customers c ON c.phone=b.phone WHERE c.dnc=0', xep='c.id')
    return [dict(khoa=f"khach:{r['id']}", ten=f"Khách #{r['id']}", ct=f"Từ chối từ {ngay_vn(r['created'][:10])}, nay đang ở {r['status']}", chu=r['owner_id'], duong=_khach(r['id'])) for r in ds], so, 0


# ---------- Người đã khóa còn giữ việc ----------
@phep('nguoi_khoa_con_giu', 'Tài khoản đã khóa vẫn giữ khách, việc', 'quyen', 'nguy', man='khach', duong='#khach',
      vi_sao='Người này không vào phần mềm được nữa, nên khách và việc của họ không ai làm.', cach_sua='Lọc khách theo người đó rồi giao cho người khác. Sự cố thì mở ra xử lý.')
def nguoi_khoa_con_giu(db, ng):
    ds = rows(db.execute("""SELECT g.ai, u.name, SUM(g.khach) khach, SUM(g.viec) viec, SUM(g.su_co) su_co FROM (
          SELECT owner_id ai, COUNT(*) khach, 0 viec, 0 su_co FROM customers WHERE owner_id IS NOT NULL AND trong_kho=0 GROUP BY 1
          UNION ALL SELECT t.owner_id, 0, COUNT(*), 0 FROM tasks t JOIN customers c ON c.id=t.customer_id WHERE t.status='cho' AND c.trong_kho=0 AND t.owner_id IS NOT NULL GROUP BY 1
          UNION ALL SELECT assignee_id, 0, 0, COUNT(*) FROM incidents WHERE status='Đang xử lý' AND assignee_id IS NOT NULL GROUP BY 1) g
        LEFT JOIN users u ON u.id=g.ai WHERE COALESCE(u.active,0)=0 GROUP BY g.ai ORDER BY khach DESC, viec DESC, g.ai"""))
    return [dict(khoa=f"nguoi:{r['ai']}", ten=r['name'] or f"Tài khoản #{r['ai']} không còn", ct='Còn giữ ' + ', '.join(f'{r[k]} {t}' for k, t in (('khach', 'khách'), ('viec', 'việc đang chờ'), ('su_co', 'sự cố')) if r[k]),
                 duong=f"#khach?owner={r['ai']}" if r['khach'] else f"#viec?owner={r['ai']}" if r['viec'] else '#viec?kind=su_co') for r in ds]


# ---------- Khách đang rơi ----------
@phep('khach_moi_chua_nhan', 'Khách mới chưa có ai nhận', 'khach', 'nguy', man='khach', duong='#khach?owner=0',
      vi_sao='Khách vừa để lại số mà không ai gọi thì nguội rất nhanh.', cach_sua='Mở danh sách khách chưa giao, chọn rồi bấm Giao khách.')
def khach_moi_chua_nhan(db, ng):
    from ..bao_tin import CHO_NHAN, _truoc  # cùng mốc chờ với chuông báo quản lý; nạp muộn để khỏi vòng
    ds, so = _lay(db, 'c.id,c.status,c.created', f'FROM customers c WHERE c.owner_id IS NULL AND c.trong_kho=0 AND c.dnc=0 AND c.status NOT IN({DUNG_HAN}) AND c.created<=?', (_truoc(CHO_NHAN),), 'c.created DESC,c.id')
    return [dict(khoa=f"khach:{r['id']}", ten=f"Khách #{r['id']}", ct=f"{r['status']}, vào ngày {ngay_vn(r['created'][:10])}", duong=_khach(r['id'])) for r in ds], so, 0


@phep('khach_trong_lich', 'Khách có người phụ trách mà trống lịch', 'khach', 'nguy', man='khach', duong='#khach?loc=trong_lich', theo_nguoi=True,
      vi_sao='Không có việc nào chờ thì khách không hiện ở Việc hôm nay, coi như bị quên.', cach_sua='Mở khách, thêm việc kế tiếp. Không theo nữa thì ghi rõ Không nhu cầu hoặc Sai số.')
def khach_trong_lich(db, ng):
    ds, so = _lay(db, 'c.id,c.status,c.owner_id,c.updated', f'FROM customers c WHERE {rules.CHUA_LICH} AND c.owner_id IS NOT NULL', xep='c.updated,c.id')
    return [dict(khoa=f"khach:{r['id']}", ten=f"Khách #{r['id']}", ct=f"{r['status']}, đụng tới lần cuối {ngay_vn(r['updated'][:10])}", chu=r['owner_id'], duong=_khach(r['id'])) for r in ds], so, 0


@phep('khach_qua_han', 'Khách bị trễ hẹn liên hệ đã lâu', 'khach', 'nguy', man='khach', duong='#khach?loc=tre_lau', theo_nguoi=True, nguong={'ngay': rules.TRE_LAU},
      vi_sao='Đã hẹn mà để quá hẹn nhiều ngày thì khách mua chỗ khác.', cach_sua='Gọi ngay, hoặc giao lại cho người còn sức làm.')
def khach_qua_han(db, ng):
    # cùng điều kiện với "trễ lâu" ở Quy trình chăm lại; mỗi khách một dòng
    tu = f"FROM tasks t JOIN customers c ON c.id=t.customer_id WHERE t.status='cho' AND t.kind IN({khach_cu.LIEN_HE}) AND t.due<?"
    ts = (cong_ngay(hom_nay(), -ng['ngay']),)
    ds = rows(db.execute(f'SELECT c.id,c.owner_id,MIN(t.due) han,COUNT(*) viec {tu} GROUP BY c.id ORDER BY han,c.id LIMIT {TOI_DA}', ts))
    so = len(ds) if len(ds) < TOI_DA else db.execute(f'SELECT COUNT(DISTINCT c.id) {tu}', ts).fetchone()[0]
    return [dict(khoa=f"khach:{r['id']}", ten=f"Khách #{r['id']}", ct=f"{r['viec']} việc quá hẹn, trễ nhất từ {ngay_vn(r['han'])}", chu=r['owner_id'], duong=_khach(r['id'])) for r in ds], so, 0


@phep('khach_cu_cho_chia', 'Khách cũ gọi được mà chưa chia cho ai', 'khach', 'canh', man='chia-khach', duong='#chia-khach',
      vi_sao='Khách từng mua là nhóm dễ bán lại nhất. Chưa chia thì không ai gọi.', cach_sua='Mở Chia khách cũ, chọn nhóm và người nhận.')
def khach_cu_cho_chia(db, ng):
    ds = khach_cu.doc(db)
    tien = sum(c['tien_mua'] or 0 for c in ds)
    dau = sorted(ds, key=lambda c: (-c['diem'], c['id']))[:TOI_DA]
    return [dict(khoa=f"khach:{c['id']}", ten=f"Khách #{c['id']}", tien=c['tien_mua'] or 0, duong=_khach(c['id']),
                 ct=f"Đã mua {c['so_don_mua']} đơn" + (f", lần cuối {ngay_vn(c['mua_cuoi'][:10])}" if c['mua_cuoi'] else '') if c['so_don_mua'] else 'Từng hỏi, chưa mua') for c in dau], len(ds), tien


# ---------- Lệch với đơn ----------
@phep('trang_thai_lech_don', 'Trạng thái khách không khớp với đơn', 'khach', 'canh', man='don', duong='#khach', theo_nguoi=True,
      vi_sao='Trạng thái khách phải theo đơn. Sai thì khách bị gọi nhầm bước và báo cáo đếm sai.', cach_sua='Mở đơn của khách xem bước giao, sửa đơn hoặc sửa trạng thái khách cho khớp.')
def trang_thai_lech_don(db, ng):
    di = "EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND o.status{})"
    dk = f"""FROM customers c WHERE c.dnc=0 AND c.trong_kho=0 AND c.status<>'Khiếu nại' AND NOT {MO_SU_CO} AND (
        (c.status IN('Đã chốt đơn','Đang giao hàng') AND NOT {di.format(" IN('Chờ giao','Đang giao')")})
        OR (c.status<>'Đang giao hàng' AND {di.format("='Đang giao'")})
        OR (c.status<>'Đã chốt đơn' AND {di.format(f"='Chờ giao' AND NOT {nhap()}")} AND NOT {di.format("='Đang giao'")}))"""
    ds, so = _lay(db, 'c.id,c.status,c.owner_id', dk, xep='c.id')
    kq = []
    for r in ds:  # câu trên chỉ khoanh vùng, kết luận là của tt_tu_don; nhiều nhất TOI_DA khách
        dung = rules.tt_tu_don(db, r['id'])
        if dung != r['status']:
            kq.append(dict(khoa=f"khach:{r['id']}", ten=f"Khách #{r['id']}", ct=f"Đang ghi {r['status']}, theo đơn là {dung}" if dung else f"Đang ghi {r['status']} nhưng không còn đơn nào",
                           chu=r['owner_id'], duong=f"#don?khach={r['id']}"))
    return kq, so - (len(ds) - len(kq)), 0


@phep('viec_giao_lech_don', 'Còn việc giao hàng cho đơn đã xong', 'khach', 'canh', man='viec', duong='#viec?kind=giao', theo_nguoi=True,
      vi_sao='Đơn đã giao, hủy hoặc hoàn mà việc vẫn chờ, sale mất công theo đơn không còn.', cach_sua='Mở đơn kiểm lại bước giao, rồi đánh dấu xong việc.')
def viec_giao_lech_don(db, ng):
    ds, so = _lay(db, 't.id,t.order_id,t.due,t.owner_id,o.status,o.customer_id', f"""FROM tasks t JOIN orders o ON o.id=t.order_id
        WHERE t.kind='giao' AND t.status='cho' AND o.status NOT IN('Chờ giao','Đang giao') AND NOT {CHUA_LEN}""", xep='t.due,t.id')
    return [dict(khoa=f"viec:{r['id']}", ten=f"Đơn #{r['order_id']}", ct=f"Đơn đã {r['status'].lower()}, việc hẹn {ngay_vn(r['due'])} vẫn chờ", chu=r['owner_id'], duong=f"#don?khach={r['customer_id']}") for r in ds], so, 0


# ---------- Sự cố ----------
def _su_co(db, ngay, nang):
    ds, so = _lay(db, 'i.id,i.customer_id,i.severity,i.assignee_id,i.created', f"FROM incidents i WHERE i.status='Đang xử lý' AND i.severity{'=' if nang else '<>'}'Nặng' AND i.created<?",
                  (cong_ngay(hom_nay(), -ngay) + bay_gio()[10:],), 'i.created,i.id')
    return [dict(khoa=f"su_co:{r['id']}", ten=f"Sự cố #{r['id']}", ct=f"Mức {r['severity']}, báo ngày {ngay_vn(r['created'][:10])}", chu=r['assignee_id'], duong=_khach(r['customer_id'])) for r in ds], so, 0


_SUA_SU_CO = 'Mở hồ sơ khách, ghi hướng giải quyết rồi đóng sự cố.'


@phep('su_co_nang_lau', 'Sự cố nặng để quá một ngày', 'khach', 'nguy', man='viec', duong='#viec?kind=su_co', theo_nguoi=True, nguong={'ngay': 1},
      vi_sao='Sự cố nặng để lâu thì mất khách và dễ lan ra ngoài. Lịch chăm của khách cũng đang dừng.', cach_sua=_SUA_SU_CO)
def su_co_nang_lau(db, ng):
    return _su_co(db, ng['ngay'], True)


@phep('su_co_lau', 'Sự cố để quá ba ngày', 'khach', 'canh', man='viec', duong='#viec?kind=su_co', theo_nguoi=True, nguong={'ngay': 3},
      vi_sao='Khi sự cố còn mở, mọi lịch chăm của khách đều dừng.', cach_sua=_SUA_SU_CO)
def su_co_lau(db, ng):
    return _su_co(db, ng['ngay'], False)


@phep('khieu_nai_khong_su_co', 'Khách ở trạng thái Khiếu nại mà không có sự cố', 'khach', 'canh', man='khach', duong='#khach?nhom=xu_ly', theo_nguoi=True,
      vi_sao='Không có sự cố thì không ai được giao xử lý, khách nằm yên ở Khiếu nại.', cach_sua='Còn khiếu nại thì báo sự cố ở hồ sơ. Đã xong thì đổi trạng thái khách.')
def khieu_nai_khong_su_co(db, ng):
    ds, so = _lay(db, 'c.id,c.owner_id,c.updated', f"FROM customers c WHERE c.status='Khiếu nại' AND c.dnc=0 AND NOT {MO_SU_CO}", xep='c.updated,c.id')
    return [dict(khoa=f"khach:{r['id']}", ten=f"Khách #{r['id']}", ct=f"Đụng tới lần cuối {ngay_vn(r['updated'][:10])}", chu=r['owner_id'], duong=_khach(r['id'])) for r in ds], so, 0


# ---------- Thiếu thông tin, báo theo tỷ lệ ----------
@phep('khach_thieu_thong_tin', 'Nhiều khách thiếu nguồn, thiếu lý do mất', 'khach', 'goi_y', man='khach', duong='#khach', nguong={'ngay': 30, 'phan_tram': 30, 'it_nhat': 20},
      vi_sao='Thiếu nguồn thì không biết kênh nào ra khách. Thiếu lý do mất thì không biết phải sửa gì.', cach_sua='Nhắc cả đội chọn nguồn khi thêm khách, chọn lý do khi báo Không nhu cầu.')
def khach_thieu_thong_tin(db, ng):
    tu, kq = cong_ngay(hom_nay(), -ng['ngay']), []
    for khoa, ten, cot, dk, duong in (('nguon', 'Khách mới chưa ghi nguồn', 'source', 'created>=?', f'#khach?ky=chon&tu={tu}&den={hom_nay()}'),
                                      ('ly_do', 'Khách không nhu cầu chưa ghi lý do', 'lost_reason', "status='Không nhu cầu' AND updated>=?", '#khach?status=' + quote('Không nhu cầu'))):
        thieu, tong = db.execute(f"SELECT COALESCE(SUM(TRIM(COALESCE({cot},''))=''),0),COUNT(*) FROM customers WHERE trong_kho=0 AND {dk}", (tu,)).fetchone()
        if tong >= ng['it_nhat'] and thieu * 100 > tong * ng['phan_tram']:
            pt = round(thieu * 100 / tong)
            kq.append(dict(khoa=khoa, ten=ten, ct=f"{thieu} trên {tong} khách trong {ng['ngay']} ngày, tức {pt}%", duong=duong, dau=pt // 10))  # chỉ báo lại khi tỷ lệ đổi rõ
    return kq
