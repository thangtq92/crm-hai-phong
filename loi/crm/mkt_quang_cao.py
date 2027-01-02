"""Quảng cáo: kế hoạch camp, chi theo ngày, hiệu quả. Khách, đơn, doanh thu lấy từ CRM, không nhập tay.
Khách gán cho camp theo hồ sơ khách. Đơn, doanh thu gán theo UTM trên đơn, không có UTM mới theo hồ sơ khách (marketing.Khop.cua_don).

Lợi nhuận = doanh thu (đơn không hủy, không hoàn) - giá vốn - chi quảng cáo. Đơn hoàn đã nằm ngoài doanh thu nên không trừ thêm lần nữa.
Doanh thu tính như màn Báo cáo (gồm phí giao thu của khách). CRM chưa ghi phí trả đơn vị vận chuyển nên chưa trừ, màn hình nói rõ điều này."""
import datetime as dt
import json

from . import don_pos, hang
from . import marketing as mk
from .bc_chung import _ky
from .doanh_so import DON, KHACH, MUA_LAI
from .core import Loi, bay_gio, bo_dau, chen, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, nhat_ky, one, route, rows, sua, tien

MAN = 'mkt-quang-cao'
TT = ['Đang chuẩn bị', 'Đang chạy', 'Tạm dừng', 'Đã kết thúc']
WEB, NHAN = 'Mua hàng trên web', 'Nhận tin nhắn'
MUC_TIEU = [NHAN, WEB, 'Lấy số điện thoại', 'Xem video', 'Nhận diện thương hiệu']
CAN_PIXEL = (WEB, 'Lấy số điện thoại')  # các mục tiêu dẫn khách ra trang đích
# (khóa, tên, phòng phụ trách, bắt buộc khi). Bắt buộc: True, False, hoặc 'web' = chỉ khi dẫn ra trang đích
O = [('san_pham', 'Sản phẩm', 'Quản lý', True), ('muc_tieu', 'Mục tiêu', 'Quản lý', True), ('ngan_sach', 'Ngân sách mỗi ngày', 'Quản lý', True), ('bat_dau', 'Ngày bắt đầu', 'Quản lý', True),
     ('hook', 'Hook', 'Content', True), ('content', 'Nội dung quảng cáo', 'Content', True), ('cta', 'Nút bấm', 'Content', True),
     ('video', 'Link video', 'Media', True), ('khop_video', 'Xác nhận chữ khớp video', 'Media', True),
     ('landing', 'Trang đích', 'Landing', 'web'), ('pixel', 'Pixel', 'Landing', 'web'),
     ('tai_khoan', 'Tài khoản quảng cáo', 'Quảng cáo', True), ('page', 'Trang chạy', 'Quảng cáo', True), ('loai_ngan_sach', 'Loại ngân sách', 'Quảng cáo', False),
     ('khu_vuc', 'Khu vực', 'Quảng cáo', False), ('tuoi', 'Tuổi', 'Quảng cáo', False), ('gioi_tinh', 'Giới tính', 'Quảng cáo', False), ('so_thich', 'Sở thích', 'Quảng cáo', False),
     ('vi_tri', 'Vị trí hiện', 'Quảng cáo', False), ('thiet_bi', 'Thiết bị', 'Quảng cáo', False), ('nhom', 'Tên nhóm quảng cáo', 'Quảng cáo', False), ('quang_cao', 'Tên quảng cáo', 'Quảng cáo', False),
     ('ghi_chu', 'Ghi chú', '', False)]
DU_DON = 3  # ít hơn số đơn này thì chưa đủ để khuyên


def thieu(c, cam):
    """[{ten, phong}] còn thiếu trước khi chạy."""
    o = c['o']
    kq = [dict(khoa=k, ten=t, phong=p) for k, t, p, bat in O if (bat is True or bat == 'web' and o.get('muc_tieu') in CAN_PIXEL) and not o.get(k)]
    if vp := mk.soi(' \n '.join([o.get('hook') or '', o.get('content') or '']), cam, gia=False):
        kq.append(dict(khoa='content', ten=', '.join(vp), phong='Content'))
    return kq


def _mo(r):
    r['o'], r['khop'] = json.loads(r['o']), json.loads(r['khop'])
    return r


def _camp(db, id_):
    r = one(db.execute('SELECT * FROM mkt_camp WHERE id=?', (doc_int(id_, 'Mã camp'),)))
    if not r:
        raise Loi('Không tìm thấy camp này', 404)
    return _mo(r)


# ---------- Kế hoạch ----------
@route('GET', '/api/mkt/camp', quyen=MAN)
def ds_camp(x):
    q, dk, a = x.q, ['1=1'], []
    if q.get('q'):
        t = bo_dau(chuoi(q['q'], 100))
        dk.append('(instr(bo_dau(ten),?)>0 OR instr(bo_dau(ma),?)>0)')
        a += [t, t]
    if q.get('nen') in mk.NEN:
        dk.append('nen=?')
        a.append(q['nen'])
    dem = {r[0]: r[1] for r in x.db.execute(f"SELECT trang_thai,COUNT(*) FROM mkt_camp WHERE {' AND '.join(dk)} GROUP BY 1", a)}
    if q.get('tt') in TT:
        dk.append('trang_thai=?')
        a.append(q['tt'])
    moi, trang, dk = doc_int(q.get('moi') or 10, 'Số dòng', 1, 100), doc_int(q.get('trang') or 1, 'Trang', 1, 10**6), ' AND '.join(dk)
    tong, cam = x.db.execute(f'SELECT COUNT(*) FROM mkt_camp WHERE {dk}', a).fetchone()[0], mk.cau_cam(x.db)
    ds = [_mo(r) for r in rows(x.db.execute(f"""SELECT * FROM mkt_camp WHERE {dk} ORDER BY CASE trang_thai WHEN 'Đang chuẩn bị' THEN 0 WHEN 'Đang chạy' THEN 1 WHEN 'Tạm dừng' THEN 2 ELSE 3 END, id DESC
        LIMIT ? OFFSET ?""", [*a, moi, (trang - 1) * moi]))]
    for c in ds:
        c['thieu'] = thieu(c, cam)
    return dict(ds=ds, tong=tong, trang=trang, moi=moi, dem=dem)


@route('GET', '/api/mkt/camp/khung', quyen=MAN)
def khung(x):
    """Thứ để vẽ biểu mẫu và gợi ý từ các camp trước."""
    ds, goi = [json.loads(r[0]) for r in x.db.execute('SELECT o FROM mkt_camp ORDER BY id DESC LIMIT 100')], {}
    for k in ('tai_khoan', 'page', 'pixel', 'landing', 'khu_vuc', 'tuoi', 'so_thich'):
        goi[k] = list(dict.fromkeys(o[k] for o in ds if o.get(k)))[:10]
    goi['page'] = list(dict.fromkeys([*(r[0] for r in x.db.execute("SELECT ten FROM mkt_kenh WHERE nen='facebook' ORDER BY thu_tu")), *goi['page']]))[:20]
    return dict(o=[dict(khoa=k, ten=t, phong=p, bat=b) for k, t, p, b in O], tt=TT, muc_tieu=MUC_TIEU, can_pixel=CAN_PIXEL, nen=mk.NEN, goi=goi, soi=mk.mau_soi(x.db))


@route('POST', '/api/mkt/camp/luu', quyen=MAN)
def luu_camp(x):
    """id? ban? ten, nen, utm, khop[], o{...}. Lưu dở được; thiếu gì thì báo, chỉ chặn lúc bấm chạy."""
    b, db, nay = x.body, x.db, bay_gio()
    vao = b.get('o') if isinstance(b.get('o'), dict) else {}
    o = {k: chuoi(vao.get(k), 5000 if k == 'content' else 500) for k, *_ in O if k not in ('ngan_sach', 'bat_dau', 'khop_video', 'video', 'landing')}
    o.update(ngan_sach=doc_int(vao.get('ngan_sach'), 'Ngân sách mỗi ngày'), bat_dau=doc_ngay(vao.get('bat_dau'), 'Ngày bắt đầu', False), khop_video=vao.get('khop_video') is True,
             video=mk.link(vao.get('video'), 'Link video'), landing=mk.link(vao.get('landing'), 'Link trang đích'))
    if o['muc_tieu'] and o['muc_tieu'] not in MUC_TIEU:
        raise Loi('Chọn mục tiêu')
    if o['san_pham'] and not db.execute('SELECT 1 FROM san_pham WHERE ma=?', (o['san_pham'],)).fetchone():
        raise Loi('Không tìm thấy sản phẩm')
    khop = b.get('khop') if isinstance(b.get('khop'), list) else []
    d = dict(ten=chuoi(b.get('ten'), 200), nen=chuoi(b.get('nen'), 20), utm=chuoi(b.get('utm'), 100), khop=list(dict.fromkeys(s for t in khop[:50] if (s := chuoi(t, 200)))))
    if not d['ten']:
        raise Loi('Nhập tên camp')
    if d['nen'] not in mk.NEN:
        raise Loi('Chọn nền tảng')
    cu = _camp(db, b['id']) if b.get('id') else None
    if cu and b.get('ban') is not None and doc_int(b['ban'], 'Bản') != cu['ban']:
        raise Loi('Camp vừa được người khác sửa. Đóng ra mở lại để không ghi đè', 409)
    if cu and any(o[k] != cu['o'].get(k) for k in ('video', 'hook', 'content')) and cu['o'].get('khop_video') and not b.get('da_xem_lai'):
        o['khop_video'] = False  # đổi video hoặc chữ thì phải xem lại cho khớp
    _khong_trung(db, d, cu and cu['id'])
    ghi = {**d, 'khop': json.dumps(d['khop'], ensure_ascii=False), 'o': json.dumps(o, ensure_ascii=False), 'updated': nay}
    con = thieu({'o': o}, mk.cau_cam(db))
    if cu:
        sua(db, 'mkt_camp', cu['id'], {**ghi, 'ban': cu['ban'] + 1})
        cid, ma = cu['id'], cu['ma']
    else:
        cid = chen(db, 'mkt_camp', {**ghi, 'nguoi': x.user['id'], 'created': nay})
        ma = f'QC{cid:03d}'
        sua(db, 'mkt_camp', cid, {'ma': ma})
    return dict(id=cid, ma=ma, thieu=con, xem_lai=bool(cu and cu['o'].get('khop_video') and not o['khop_video'] and vao.get('khop_video') is True))


def _khong_trung(db, d, tru):
    """Mã, UTM, tên gắn thêm phải riêng từng camp, trùng thì không biết khách thuộc camp nào."""
    co = {}
    for r in db.execute('SELECT id,ma,utm,khop FROM mkt_camp WHERE id<>?', (tru or 0,)):
        for t in (r['ma'], r['utm'], *json.loads(r['khop'])):
            if bo_dau(t):
                co[bo_dau(t)] = r['ma']
    for t in (d['utm'], *d['khop']):
        if bo_dau(t) in co:
            raise Loi(f'"{t}" đã dùng cho camp {co[bo_dau(t)]}')


@route('POST', '/api/mkt/camp/tt', quyen=MAN)
def doi_tt(x):
    c, tt = _camp(x.db, x.body.get('id')), chuoi(x.body.get('tt'), 30)
    if tt not in TT:
        raise Loi('Chọn trạng thái')
    if tt == 'Đang chạy' and (t := thieu(c, mk.cau_cam(x.db))):
        raise Loi('Chưa chạy được, còn thiếu: ' + ', '.join(f"{i['ten']} ({i['phong']})" for i in t))
    if tt != c['trang_thai']:
        sua(x.db, 'mkt_camp', c['id'], dict(trang_thai=tt, updated=bay_gio(), ban=c['ban'] + 1))
        nhat_ky(x.db, x.user['id'], 'Đổi trạng thái camp', f"{c['ma']} {c['ten']}: {c['trang_thai']} sang {tt}")
    return {}


@route('POST', '/api/mkt/camp/xoa', quyen=MAN)
def xoa_camp(x):
    c = _camp(x.db, x.body.get('id'))
    if x.db.execute('SELECT 1 FROM mkt_chi WHERE camp_id=?', (c['id'],)).fetchone():
        raise Loi('Camp đã có chi phí nên giữ lại để tính số. Chuyển sang Đã kết thúc')
    x.db.execute('DELETE FROM mkt_camp WHERE id=?', (c['id'],))
    nhat_ky(x.db, x.user['id'], 'Xóa camp', f"{c['ma']} {c['ten']}")
    return {}


@route('POST', '/api/mkt/camp/gan', quyen=MAN)
def gan(x):
    """Gắn một tên chiến dịch đang ghi ở hồ sơ khách hoặc UTM của đơn vào camp. Từ nay khách, đơn ghi tên đó tính cho camp này."""
    c, ten = _camp(x.db, x.body.get('id')), chuoi(x.body.get('chien_dich'), 200)
    if not bo_dau(ten):
        raise Loi('Khách chưa ghi chiến dịch thì không gắn được. Sửa ô Chiến dịch trong hồ sơ khách')
    if ten not in c['khop']:
        _khong_trung(x.db, dict(utm='', khop=[ten]), c['id'])
        sua(x.db, 'mkt_camp', c['id'], dict(khop=json.dumps([*c['khop'], ten], ensure_ascii=False), updated=bay_gio(), ban=c['ban'] + 1))
        nhat_ky(x.db, x.user['id'], 'Gắn chiến dịch vào camp', f"{ten} vào {c['ma']} {c['ten']}")
    return {}


# ---------- Chi theo ngày ----------
def _chi_cua(x):
    """Không có quyền xem tiền thì chỉ thấy dòng chính mình nhập."""
    return ('', []) if x.co('mkt_tien') else (' AND h.nguoi=?', [x.user['id']])


@route('GET', '/api/mkt/chi/ngay', quyen=MAN)
def chi_ngay(x):
    """Bảng nhập nhanh một ngày: camp đang chạy, và camp đã có số ngày đó."""
    ngay = doc_ngay(x.q.get('ngay'), bat_buoc=False) or hom_nay()
    s, a = _chi_cua(x)
    co = {r['camp_id']: r for r in rows(x.db.execute(f'SELECT h.* FROM mkt_chi h WHERE h.ngay=?{s}', (ngay, *a)))}
    khac = {r[0] for r in x.db.execute('SELECT camp_id FROM mkt_chi WHERE ngay=?', (ngay,))} - set(co)
    ds = [dict(id=r['id'], ma=r['ma'], ten=r['ten'], nen=r['nen'], trang_thai=r['trang_thai'], chi=co[r['id']]['chi'] if r['id'] in co else None,
               nguon=co[r['id']]['nguon'] if r['id'] in co else '', da_co=r['id'] in khac)
          for r in x.db.execute('SELECT id,ma,ten,nen,trang_thai FROM mkt_camp ORDER BY id DESC') if r['trang_thai'] == 'Đang chạy' or r['id'] in co or r['id'] in khac]
    return dict(ngay=ngay, ds=ds)


@route('GET', '/api/mkt/chi', quyen=MAN)
def ds_chi(x):
    tu, den, _ = _ky(x.q)
    s, a = _chi_cua(x)
    moi, trang = doc_int(x.q.get('moi') or 10, 'Số dòng', 1, 100), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    tong, tien = x.db.execute(f'SELECT COUNT(*),COALESCE(SUM(h.chi),0) FROM mkt_chi h WHERE h.ngay BETWEEN ? AND ?{s}', (tu, den, *a)).fetchone()
    ds = rows(x.db.execute(f"""SELECT h.ngay,h.camp_id,h.chi,h.nguon,h.nguoi,c.ma,c.ten,c.nen FROM mkt_chi h JOIN mkt_camp c ON c.id=h.camp_id
        WHERE h.ngay BETWEEN ? AND ?{s} ORDER BY h.ngay DESC,h.chi DESC,c.id LIMIT ? OFFSET ?""", (tu, den, *a, moi, (trang - 1) * moi)))
    ngay, camp = {}, {}  # cả kỳ, không theo trang: cộng lại đúng bằng tien
    for r in x.db.execute(f'SELECT h.ngay,h.camp_id,h.chi,c.ten FROM mkt_chi h JOIN mkt_camp c ON c.id=h.camp_id WHERE h.ngay BETWEEN ? AND ?{s} ORDER BY h.ngay', (tu, den, *a)):
        ngay[r['ngay']] = ngay.get(r['ngay'], 0) + r['chi']
        camp.setdefault(r['camp_id'], dict(id=r['camp_id'], ten=r['ten'], chi=0))['chi'] += r['chi']
    return dict(ds=ds, tong=tong, tien=tien, trang=trang, moi=moi, cua_minh=bool(s), theo_ngay=[dict(ngay=n, chi=v) for n, v in ngay.items()], theo_camp=sorted(camp.values(), key=lambda c: (-c['chi'], c['id'])))


@route('POST', '/api/mkt/chi/luu', quyen=MAN)
def luu_chi(x):
    """ngay, ds [{camp_id, chi}]. chi trống (null) = xóa số ngày đó."""
    ngay, ds = doc_ngay(x.body.get('ngay')), x.body.get('ds')
    if ngay > hom_nay():
        raise Loi('Chưa tới ngày này nên chưa có chi phí')
    if not isinstance(ds, list) or not 1 <= len(ds) <= 500 or not all(isinstance(d, dict) for d in ds):
        raise Loi('Nhập chi phí của ít nhất một camp')
    co_tien, n = x.co('mkt_tien'), 0
    for d in ds:
        c = _camp(x.db, d.get('camp_id'))
        cu = one(x.db.execute('SELECT * FROM mkt_chi WHERE camp_id=? AND ngay=?', (c['id'], ngay)))
        if cu and not co_tien and cu['nguoi'] != x.user['id']:
            raise Loi(f"{c['ma']} ngày này đã có số do người khác nhập. Nhờ quản lý sửa", 403)
        if d.get('chi') in (None, ''):
            if cu:
                n += x.db.execute('DELETE FROM mkt_chi WHERE camp_id=? AND ngay=?', (c['id'], ngay)).rowcount
                nhat_ky(x.db, x.user['id'], 'Xóa chi quảng cáo', f"{c['ma'] or c['ten']} ngày {ngay}: {tien(cu['chi'])}")
            continue
        chi = doc_int(d['chi'], 'Chi phí')
        if cu and cu['chi'] == chi:
            continue
        x.db.execute("""INSERT INTO mkt_chi(camp_id,ngay,chi,nguoi,nguon,luc) VALUES(?,?,?,?,'tay',?)
            ON CONFLICT(camp_id,ngay) DO UPDATE SET chi=excluded.chi,nguoi=excluded.nguoi,nguon='tay',luc=excluded.luc""", (c['id'], ngay, chi, x.user['id'], bay_gio()))
        n += 1
        if cu:
            nhat_ky(x.db, x.user['id'], 'Sửa chi quảng cáo', f"{c['ma']} ngày {ngay}: {cu['chi']} thành {chi}")
    return {'so': n}


# ---------- Hiệu quả ----------
def _moi():
    return dict(khach=0, don=0, doanh_thu=0, mua_lai=0, chua_giao=0, phi_giao=0, gia_von=0, chi=0, don_thieu=0, tien_thieu=0, von_thieu=0, lech=0, thieu=set())


def _chot(g, ten):
    """Các chỉ số của một nhóm. Thiếu giá vốn thì lợi nhuận, ROAS hòa vốn để trống, nói thiếu mã nào, bao nhiêu đơn (don_thieu, tien_thieu).
    lai_gop_du = tiền bán trừ giá vốn của riêng các đơn đủ giá vốn, chưa trừ quảng cáo."""
    g['lai_gop_du'] = g['doanh_thu'] - g['tien_thieu'] - g['gia_von'] + g.pop('von_thieu')
    thu, chi, thieu_ = g['doanh_thu'], g['chi'], sorted(g.pop('thieu'))
    g['thieu_gia_von'] = [ten.get(m, m) for m in thieu_]
    g['khach_lech'] = g.pop('lech') > g['khach']  # phần lớn đơn tới theo UTM mà hồ sơ khách không ghi: chia chi cho số khách ghi ở hồ sơ thì ra số vô nghĩa
    g['gia_khach'] = round(chi / g['khach']) if chi and g['khach'] and not g['khach_lech'] else None
    g['roas'] = round(thu / chi, 2) if chi else None
    lai_gop = thu - g['gia_von']
    g['hoa_von'] = round(thu / lai_gop, 2) if thu and lai_gop > 0 and not thieu_ else None
    g['loi_nhuan'] = None if thieu_ else lai_gop - chi
    if thieu_:
        g['gia_von'] = None
    return g


def goi_y(g, tong):
    """(việc, lý do). So ROAS với mức hòa vốn của chính camp, chưa có thì của cả kỳ."""
    from .core import tien
    hv, tb = g['hoa_von'] or tong['hoa_von'], round(tong['doanh_thu'] / tong['don']) if tong['don'] else 0
    if not g['chi']:
        return 'Chưa đủ số liệu', 'Chưa nhập chi phí kỳ này'
    if not g['don']:
        if tb and g['chi'] >= 2 * tb:
            return 'Tắt', f"Đã chi {tien(g['chi'])}, bằng hơn 2 đơn trung bình, mà chưa có đơn nào"
        return 'Chưa đủ số liệu', 'Chưa có đơn, chi còn ít nên chờ thêm'
    if g['don'] < DU_DON:
        return 'Chưa đủ số liệu', f"Mới có {g['don']} đơn, chờ ít nhất {DU_DON} đơn"
    if not hv or g['thieu_gia_von']:
        return 'Chưa đủ số liệu', 'Còn đơn thiếu món hoặc thiếu giá vốn nên chưa biết ROAS hòa vốn' if g['thieu_gia_von'] else 'Bán chưa có lãi gộp, xem lại giá bán và giá vốn'
    so = f"ROAS {g['roas']:g}, hòa vốn {hv:g}".replace('.', ',')
    if g['roas'] >= hv * 1.3:
        return 'Tăng', f'{so}: đang lãi rõ, tăng ngân sách từng bước'
    if g['roas'] >= hv:
        return 'Giữ', f'{so}: có lãi mỏng, giữ và theo dõi'
    if g['roas'] >= hv * .7:
        return 'Giảm', f'{so}: đang lỗ nhẹ, giảm ngân sách, đổi video hoặc hook'
    return 'Tắt', f'{so}: lỗ nặng'


def _theo_ngay(tu, den, thu):
    """Doanh thu của các camp theo từng ngày, ngày trống là 0. Cộng lại bằng tong.doanh_thu."""
    kq, n = [], tu
    while n <= den:
        kq.append(dict(ngay=n, doanh_thu=thu.get(n, 0)))
        n = cong_ngay(n, 1)
    return kq


def tinh(db, tu, den, ca_mau=True):
    """Số của một kỳ. ca_mau=False: bỏ camp mẫu, khách mẫu và đơn của họ, cho số nộp Trung tâm. tong = các camp đã gắn; chua_gan = khách, đơn từ nguồn quảng cáo hoặc có ghi chiến dịch mà không khớp camp nào; khac = còn lại. Ba phần cộng lại bằng Báo cáo."""
    camp, ky, that = rows(db.execute(f"SELECT * FROM mkt_camp{'' if ca_mau else ' WHERE mau=0'}")), (tu, cong_ngay(den, 1)), '1' if ca_mau else 'COALESCE(c.mau,0)=0'
    khop, von, ten = mk.Khop(camp), hang.von_that(db), hang.ten_sp(db)
    nhom, chua, khac, kenh = {c['id']: _moi() for c in camp}, {}, _moi(), {}

    def vao(nguon, cd, i):
        """Các nhóm mà một khách hay đơn thuộc camp i được cộng vào."""
        nen = mk.nen_goc(mk.nen_cua(nguon))
        if i:
            nen = nen or mk.nen_goc(next(c['nen'] for c in camp if c['id'] == i))
            return [nhom[i], kenh.setdefault(nen, _moi())]
        if nen or cd:
            return [chua.setdefault((nguon, cd), _moi()), *([kenh.setdefault(nen, _moi())] if nen else [])]
        return [khac]
    N, C = "TRIM(COALESCE(c.source,'')) nguon", "TRIM(COALESCE(c.campaign,'')) cd"
    for r in db.execute(f'SELECT {N},{C},COUNT(*) so FROM customers c WHERE {KHACH} AND {that} AND c.created>=? AND c.created<? GROUP BY 1,2', ky):
        for g in vao(r['nguon'], r['cd'], khop.tim(r['nguon'], r['cd'])):
            g['khach'] += r['so']
    utm, noi = ("COALESCE(p.utm_camp,'') utm_camp,COALESCE(p.utm_nguon,'') utm_nguon", ' LEFT JOIN don_pos p ON p.order_id=o.id') if don_pos.co() else ("'' utm_camp,'' utm_nguon", '')
    don = {r['id']: r for r in db.execute(f"""SELECT o.id,substr(o.created,1,10) ngay,o.total,o.ship,o.loai='Bán' ban,o.status,o.so_luong,{MUA_LAI} mua_lai,{N},{C},{utm} FROM orders o LEFT JOIN customers c ON c.id=o.customer_id{noi}
        WHERE {DON} AND {that} AND o.created>=? AND o.created<?""", ky)}
    dong = {}
    for r in db.execute(f"""SELECT d.order_id,d.ma,SUM(d.so_luong-d.tra) so,SUM(d.so_luong) dat FROM orders o JOIN don_dong d ON d.order_id=o.id
            WHERE {DON} AND o.created>=? AND o.created<? GROUP BY 1,2""", ky):
        dong.setdefault(r['order_id'], []).append((r['ma'], r['so'], r['dat']))
    cua_camp, thu_ngay, lech_tong = {id(g) for g in nhom.values()}, {}, 0
    for i, r in don.items():
        mon = dong.get(i, ())
        von_don, thieu_don = sum(von.get(ma, 0) * so for ma, so, _ in mon), {ma for ma, so, _ in mon if so and ma not in von}
        if not mon:
            thieu_don.add('Đơn không ghi rõ sản phẩm')
        elif hang.thieu_mon(r['so_luong'], [dat for *_, dat in mon]):  # món chưa nối với sản phẩm thì chỉ có trong số món của đơn, không có dòng hàng
            thieu_don.add('Món chưa nối với sản phẩm trong CRM')
        camp_id, cd = khop.cua_don(r['utm_camp'], r['utm_nguon'], r['nguon'], r['cd'])
        camp_khach = khop.tim(r['nguon'], r['cd'])
        cac, khac_camp, khong_kenh = vao(r['nguon'], cd, camp_id), camp_id != camp_khach, not camp_khach and not mk.nen_cua(r['nguon'])
        lech_tong += r['ban'] if camp_id and not camp_khach else 0
        if id(cac[0]) in cua_camp:
            thu_ngay[r['ngay']] = thu_ngay.get(r['ngay'], 0) + r['total']
        for g, lech in zip(cac, (khac_camp, khong_kenh)):  # lech: khách của đơn này không được đếm ở chính nhóm này
            g['doanh_thu'] += r['total']
            g['phi_giao'] += r['ship']
            g['don'] += r['ban']
            g['lech'] += r['ban'] if lech else 0
            g['mua_lai'] += r['total'] if r['mua_lai'] else 0
            g['chua_giao'] += r['status'] != 'Giao thành công'
            g['gia_von'] += von_don
            if thieu_don:
                g['thieu'] |= thieu_don
                g['don_thieu'] += 1
                g['tien_thieu'] += r['total']
                g['von_thieu'] += von_don
    ngay_chi = {}
    for r in db.execute('SELECT camp_id,SUM(chi) chi,COUNT(*) so FROM mkt_chi WHERE ngay BETWEEN ? AND ? GROUP BY 1', (tu, den)):
        if r['camp_id'] in nhom:
            nhom[r['camp_id']]['chi'] += r['chi']
            ngay_chi[r['camp_id']] = r['so']
            kenh.setdefault(mk.nen_goc(next(c['nen'] for c in camp if c['id'] == r['camp_id'])), _moi())['chi'] += r['chi']

    def gop(ds, lech=None):
        """lech: số đơn có camp mà khách không thuộc camp nào. Đơn của camp này, khách của camp kia thì cộng chung vẫn khớp."""
        t = _moi()
        for g in ds:
            for k in t:
                t[k] = t[k] | g[k] if k == 'thieu' else t[k] + g[k]
        t['lech'] = t['lech'] if lech is None else lech
        return _chot(t, ten)
    tong, tong_chua = gop(nhom.values(), lech_tong), gop(chua.values())
    ds = []
    for c in camp:
        g = _chot(nhom[c['id']], ten)
        if g['khach'] or g['don'] or g['doanh_thu'] or g['chi'] or c['trang_thai'] == 'Đang chạy':
            v, ly = goi_y(g, tong)
            dau = max(tu, json.loads(c['o']).get('bat_dau') or tu)
            can = (dt.date.fromisoformat(min(den, hom_nay())) - dt.date.fromisoformat(dau)).days + 1
            if c['trang_thai'] == 'Đang chạy' and g['chi'] and ngay_chi[c['id']] * 2 < can:  # chi nhập thiếu ngày thì ROAS cao giả
                v, ly = 'Chưa đủ số liệu', f"Mới nhập chi phí {ngay_chi[c['id']]} trên {can} ngày nên ROAS chưa đúng"
            ds.append(dict(id=c['id'], ma=c['ma'], ten=c['ten'], nen=c['nen'], trang_thai=c['trang_thai'], goi_y=v, ly_do=ly, **g))
    ds.sort(key=lambda g: (-g['chi'], -g['doanh_thu'], -g['khach'], g['id']))
    co_chi = db.execute('SELECT COUNT(DISTINCT ngay) FROM mkt_chi WHERE ngay BETWEEN ? AND ?', (tu, den)).fetchone()[0]
    return dict(tu=tu, den=den, so_ngay=(dt.date.fromisoformat(min(den, hom_nay())) - dt.date.fromisoformat(tu)).days + 1, ngay_co_chi=co_chi, tong=tong, camp=ds, kenh=sorted((dict(nen=n, **_chot(g, ten)) for n, g in kenh.items()), key=lambda g: (-g['chi'], -g['doanh_thu'])),
                tong_chua=tong_chua, chua_gan=sorted((dict(nguon=n, chien_dich=c, **_chot(g, ten)) for (n, c), g in chua.items()), key=lambda g: (-g['doanh_thu'], -g['khach'])),
                khac=_chot(khac, ten), theo_ngay=_theo_ngay(tu, min(den, hom_nay()), thu_ngay))


TIEN = ('doanh_thu', 'mua_lai', 'phi_giao', 'gia_von', 'chi', 'gia_khach', 'roas', 'hoa_von', 'loi_nhuan', 'thieu_gia_von', 'don_thieu', 'tien_thieu', 'lai_gop_du', 'goi_y', 'ly_do')


@route('GET', '/api/mkt/hieu_qua', quyen=MAN)
def hieu_qua(x):
    tu, den, _ = _ky(x.q)
    kq = tinh(x.db, tu, den)
    if not x.co('mkt_tien'):
        kq.pop('ngay_co_chi')
        kq.pop('theo_ngay')
        for g in (kq['tong'], kq['tong_chua'], kq['khac'], *kq['camp'], *kq['kenh'], *kq['chua_gan']):
            for k in TIEN:
                g.pop(k, None)
    kq['chua_gan'], kq['so_chua_gan'] = kq['chua_gan'][:100], len(kq['chua_gan'])
    kq['co_tien'], kq['co_camp'] = x.co('mkt_tien'), x.db.execute('SELECT 1 FROM mkt_camp').fetchone() is not None
    return kq
