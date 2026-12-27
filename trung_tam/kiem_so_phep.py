"""Các phép kiểm riêng của Trung tâm: người đã nghỉ, công và lương, phân quyền, mục tiêu, màn chưa ai dùng. Chạy và lọc quyền ở kiem_so.py.

    @phep('ma', 'Tên', nhom, muc, chu=False, duong='#man', vi_sao='', cach_sua='')
    def ham(): return [dong('khóa ổn định', 'tên dòng', 'chi tiết', duong='', da='mã dự án')]      # hoặc (dòng, {mã dự án: lỗi})

Chỉ đọc, dùng lại phép tính sẵn có của từng màn. Không ghi số tiền lương vào bất kỳ dòng nào. da='tt' là phần của Trung tâm, chỉ Chủ hệ thống thấy."""
import datetime as dt
import json
from types import SimpleNamespace

from . import du_an, nen, ns_bang_cong as BC, ns_ho_so as HS, ns_luong as L, su_dung, suc_khoe, tai_khoan
from . import ns_nen as N
from . import toan_canh as tc
from .nen import Loi, ghi, hom_nay, lui_ngay, rows

SO = {}
CHO_DUYET, CHOT_TRE, KHONG_CHAM, IT_DUNG = 2, 5, 7, 30  # ngày: đơn chờ duyệt, hạn chốt công và trả lương sang tháng, không ai chấm công, màn không ai mở
VAI_CA_DOI = ('quanly', 'giam_doc', 'truong_nhom')      # vai có sẵn vốn được xem cả đội


class ChuaNguon(Exception):
    """Chưa có số để kiểm. Khác với đã kiểm mà không thấy gì."""


def phep(ma, ten, nhom, muc, duong='', chu=False, vi_sao='', cach_sua=''):
    def boc(ham):
        SO[ma] = SimpleNamespace(ma=ma, ten=ten, nhom=nhom, muc=muc, duong=duong, chu=chu, vi_sao=vi_sao, cach_sua=cach_sua, ham=ham)
        return ham
    return boc


def dong(khoa, ten, ct='', **k):
    return {'khoa': str(khoa), 'ten': ten, 'ct': ct, **k}


def _vn(ngay):
    return f'{ngay[8:10]}/{ngay[5:7]}/{ngay[:4]}'


def _th(t):
    return f'{t[5:7]}/{t[:4]}'


def _thang():
    """(tháng trước, tháng này) theo giờ của phần Nhân sự."""
    nay = N.nay()[:7]
    return (dt.date.fromisoformat(nay + '-01') - dt.timedelta(1)).isoformat()[:7], nay


def _nhan_vien():
    ds = rows(N.db().execute('SELECT * FROM nhan_vien ORDER BY ma'))
    if not ds:
        raise ChuaNguon('Chưa nhập hồ sơ nhân viên nào')
    return ds


def _ho_so(n, tt=''):
    """Đường mở hồ sơ một người trong màn Nhân viên."""
    return f"#nhan-vien?{'tt=' + tt + '&' if tt else ''}tim={n['ma']}"


# ---------- 14. Người đã nghỉ ----------
@phep('nghi_con_tk', 'Đã nghỉ việc nhưng tài khoản còn mở', 'ns', 'nguy', vi_sao='Người đã nghỉ vẫn đăng nhập được, xem được khách và đơn.', cach_sua='Khóa tài khoản, rồi giao lại khách của người đó.')
def nghi_con_tk():
    mo = {r[0] for r in nen.db().execute('SELECT id FROM tai_khoan WHERE hoat_dong=1')}
    return [dong(f"nv:{n['id']}", n['ten'], f"Nghỉ từ {_vn(n['ngay_nghi'])}", duong=f"#nhan-su?id={n['tai_khoan_id']}") for n in _nhan_vien() if HS._da_nghi(n, N.nay()) and n['tai_khoan_id'] in mo]


@phep('nghi_con_do', 'Đã nghỉ việc nhưng chưa trả thiết bị', 'ns', 'canh', vi_sao='Máy móc của công ty chưa được ghi là đã thu hồi.', cach_sua='Mở hồ sơ, phần Tài sản, ghi ngày trả.')
def nghi_con_do():
    nghi = {n['id']: n for n in _nhan_vien() if HS._da_nghi(n, N.nay())}
    return [dong(f"ts:{t['id']}", f"{nghi[t['nv_id']]['ten']}: {t['ten']}", f"Giao {_vn(t['giao'])}, nghỉ từ {_vn(nghi[t['nv_id']]['ngay_nghi'])}", duong=_ho_so(nghi[t['nv_id']], 'nghi'))
            for t in rows(N.db().execute("SELECT * FROM tai_san WHERE tra='' ORDER BY giao")) if t['nv_id'] in nghi]


# ---------- 32. Công, lương, hợp đồng ----------
@phep('luong_thieu', 'Chưa tính được lương cho một số người', 'ns', 'nguy', vi_sao='Thiếu mức lương thì tới kỳ không chốt được bảng lương.', cach_sua='Mở Bảng lương đúng tháng, bấm tên người rồi nhập phần còn thiếu.')
def luong_thieu():
    _nhan_vien()
    if not N.db().execute('SELECT 1 FROM muc_luong WHERE bo=0').fetchone():
        raise ChuaNguon('Chưa nhập mức lương cho ai')
    kq = []
    for t in _thang():
        ds, chot, _ = L.bang(t)
        if not chot:
            kq += [dong(f"{t}:{r['nv']['id']}", r['nv']['ten'], f"Tháng {_th(t)}: {'; '.join(r['chan'])}", duong=f'#bang-luong?thang={t}') for r in ds if r['chan']]
    return kq


@phep('cong_chua_chot', 'Công tháng trước chưa chốt', 'ns', 'canh', vi_sao=f'Quá ngày {CHOT_TRE} mà chưa chốt thì lương trả trễ.', cach_sua='Xử lý hết đơn chờ duyệt và ngày thiếu giờ, rồi bấm Chốt công.')
def cong_chua_chot():
    _nhan_vien()
    t = _thang()[0]
    if N.da_chot(t) or int(N.nay()[8:10]) <= CHOT_TRE:
        return []
    if not N.db().execute('SELECT 1 FROM cham WHERE bo=0 AND ngay BETWEEN ? AND ? LIMIT 1', N.dau_cuoi(t)).fetchone():
        raise ChuaNguon(f'Tháng {_th(t)} chưa có ai chấm công')
    don, thieu, _ = BC._viec_con(t, BC.bang_thang(t, phep=False)[0])
    return [dong(t, f'Công tháng {_th(t)}', f'Còn {len(don)} đơn chờ duyệt, {len(thieu)} lần thiếu giờ', duong=f'#bang-cong?tab=thang&thang={t}')]


@phep('luong_chua_tra', 'Lương đã chốt nhưng chưa ghi đã trả', 'ns', 'canh', vi_sao='Bảng lương đã duyệt mà chưa xác nhận trả, nhân viên dễ hỏi lại.', cach_sua='Trả xong thì mở Bảng lương và ghi ngày trả.')
def luong_chua_tra():
    ds = rows(N.db().execute('SELECT thang,tra FROM luong_chot ORDER BY thang'))
    if not ds:
        raise ChuaNguon('Chưa chốt bảng lương tháng nào')
    truoc = _thang()[0]
    return [dong(r['thang'], f"Lương tháng {_th(r['thang'])}", 'Đã chốt, chưa ghi ngày trả', duong=f"#bang-luong?thang={r['thang']}") for r in ds
            if not r['tra'] and (r['thang'] < truoc or r['thang'] == truoc and int(N.nay()[8:10]) > CHOT_TRE)]


@phep('vang_khong_don', 'Vắng mà không có đơn', 'ns', 'canh', vi_sao='Ngày vắng không đơn bị tính là không có công.', cach_sua='Hỏi người đó, nhờ gửi đơn bổ sung nếu có lý do.')
def vang_khong_don():
    _nhan_vien()
    if not N.db().execute('SELECT 1 FROM cham WHERE bo=0 AND ngay>=? LIMIT 1', ((N.gio() - dt.timedelta(KHONG_CHAM)).date().isoformat(),)).fetchone():
        raise ChuaNguon(f'{KHONG_CHAM} ngày qua chưa có ai chấm công')
    kq = []
    for t in _thang():
        if N.da_chot(t) or not N.db().execute('SELECT 1 FROM cham WHERE bo=0 AND ngay BETWEEN ? AND ? LIMIT 1', N.dau_cuoi(t)).fetchone():
            continue
        nguoi = {}
        for v in BC._viec_con(t, BC.bang_thang(t, phep=False)[0])[2]:
            nguoi.setdefault((v['nv'], v['ten']), []).append(v['ngay'])
        kq += [dong(f'{t}:{i}', ten, f"Tháng {_th(t)}: {len(ng)} buổi, ngày {', '.join(str(int(d[8:])) for d in sorted(ng))}", duong=f'#bang-cong?tab=thang&thang={t}') for (i, ten), ng in nguoi.items()]
    return kq


@phep('don_cho_lau', f'Đơn từ chờ duyệt quá {CHO_DUYET} ngày', 'ns', 'canh', duong='#don-tu?tab=duyet', vi_sao='Chưa duyệt thì công của người gửi chưa đúng.', cach_sua='Nhắc quản lý trực tiếp duyệt, hoặc duyệt thay.')
def don_cho_lau():
    ten, moc = {n['id']: n['ten'] for n in _nhan_vien()}, (N.gio() - dt.timedelta(CHO_DUYET)).isoformat(timespec='seconds')
    return [dong(f"don:{r['id']}", ten[r['nv_id']], f"{N.LOAI_DON[r['loai']]['ten']} ngày {_vn(r['tu'])}, gửi {_vn(r['tao'])}")
            for r in rows(N.db().execute("SELECT id,nv_id,loai,tu,tao FROM don WHERE trang_thai='cho' AND tao<? ORDER BY tao", (moc,)))]


@phep('hop_dong_han', 'Hợp đồng, thử việc tới hạn', 'ns', 'canh', vi_sao='Quá hạn mà chưa ký lại là làm việc không có hợp đồng.', cach_sua='Mở hồ sơ, thêm hợp đồng mới hoặc ghi ngày chính thức.')
def hop_dong_han():
    ds, nay = _nhan_vien(), N.nay()
    nv, (hd, thu) = {n['id']: n for n in ds}, HS._nhac_hd(ds, nay, HS._hd_cuoi())
    return [dong(f"{loai}:{r['nv']}", nv[r['nv']]['ten'], f"{ten} {'đã hết hạn' if r['het'] < nay else 'hết hạn'} {_vn(r['het'])}", duong=_ho_so(nv[r['nv']], 'thu_viec' if loai == 'thu' else ''))
            for loai, ten, nhom in (('hd', 'Hợp đồng', hd), ('thu', 'Thử việc', thu)) for r in nhom]


@phep('hop_dong_thieu', 'Nhân viên chính thức chưa có hợp đồng', 'ns', 'canh', vi_sao='Phần mềm không nhắc hạn được khi chưa nhập hợp đồng.', cach_sua='Mở hồ sơ, thêm hợp đồng đang dùng.')
def hop_dong_thieu():
    hd = HS._hd_cuoi()
    return [dong(f"nv:{n['id']}", n['ten'], f"Vào làm {_vn(n['ngay_vao'])}", duong=_ho_so(n)) for n in _nhan_vien() if n['loai'] == 'chinh_thuc' and not n['nghi_viec'] and n['id'] not in hd]


# ---------- 33. Tài khoản, phân quyền ----------
def _dang_bat():
    return [d for d in du_an.danh_sach() if d['bat'] and d['trang_thai'] != 'thieu']


def _tung_du_an(lam):
    """Gọi lam(dự án) cho từng dự án đang bật: (mọi dòng, {mã: lỗi})."""
    ds, loi = [], {}
    for d in _dang_bat():
        try:
            ds += lam(d)
        except Loi as e:
            loi[d['ma']] = e.msg
    return ds, loi


@phep('nhieu_chu', f'Hơn {suc_khoe.SO_CHU} Chủ hệ thống', 'quyen', 'canh', chu=True, vi_sao='Chủ hệ thống làm được mọi việc, kể cả xem lương và khóa người khác.', cach_sua='Giữ lại người thật sự cần, còn lại hạ xuống vai khác.')
def nhieu_chu():
    chu = [t for t in suc_khoe.tk_mo() if t['vai_he_thong'] == 'chu']
    return [dong(f"tk:{t['id']}", t['ten'], f'Một trong {len(chu)} người có toàn quyền', duong=f"#nhan-su?id={t['id']}") for t in chu] if len(chu) > suc_khoe.SO_CHU else []


@phep('tk_bo_khong', f'Tài khoản quá {suc_khoe.BO_KHONG} ngày không vào', 'quyen', 'canh', chu=True, vi_sao='Tài khoản bỏ không là cửa ngỏ khi lộ mật khẩu.', cach_sua='Khóa lại nếu người đó không còn dùng.')
def tk_bo_khong():
    return [dong(f"tk:{t['id']}", t['ten'], f"Vào lần cuối {_vn(t['vao_luc'])}" if t['vao_luc'] else 'Chưa vào lần nào', duong=f"#nhan-su?id={t['id']}") for t in suc_khoe.tk_bo(suc_khoe.tk_mo())]


@phep('ho_so_chua_noi', 'Người trong dự án chưa nối tài khoản', 'quyen', 'canh', duong='#nhan-su?tab=cu', chu=True, vi_sao='Người này không vào được dự án, khách của họ dễ bị bỏ quên.', cach_sua='Nối với tài khoản đang có, hoặc tạo tài khoản mới.')
def ho_so_chua_noi():
    return _tung_du_an(lambda d: [dong(f"{d['ma']}:{i}", n['name'], f"{d['ten']}, đang giữ {n.get('so_khach') or 0} khách", da=d['ma']) for i, n in tai_khoan._chua_noi(d)[1].items()])


@phep('tk_khong_ho_so', 'Tài khoản chưa có hồ sơ nhân viên', 'quyen', 'goi_y', duong='#nhan-vien', chu=True, vi_sao='Không có hồ sơ thì không chấm công, không tính lương được.', cach_sua='Thêm nhân viên rồi chọn đúng tài khoản này.')
def tk_khong_ho_so():
    _nhan_vien()
    return [dong(f"tk:{t['id']}", t['ten'], f"Tạo {_vn(t['tao'])}" if len(t['tao'] or '') == 10 else '') for t in HS._tk_trong()]


@phep('xem_ca_doi', 'Nhân viên thường xem được khách cả đội', 'quyen', 'nguy', chu=True, vi_sao='Người này xem hoặc tải được khách của mọi người trong dự án.', cach_sua='Mở tài khoản, đổi sang vai khác, hoặc bỏ quyền ở màn Phân quyền của dự án.')
def xem_ca_doi():
    tk = {(r[0], r[1]): r[2] for r in nen.db().execute('SELECT d.ma,v.nguoi_id,v.tai_khoan_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.nguoi_id IS NOT NULL')}

    def lam(d):
        n = tai_khoan._nguoi_mo(d['ma'])
        rong = {v['id']: v['ten'] for v in n['vai_tro'] if v.get('xem_het') and v['id'] not in VAI_CA_DOI}
        return [dong(f"{d['ma']}:{i}", k['name'], f"{d['ten']}, vai {rong[k['role']]}", da=d['ma'], duong=f"#nhan-su?id={tk[d['ma'], i]}" if (d['ma'], i) in tk else '')
                for i, k in n['ds'].items() if k['active'] and not k.get('mau') and k['role'] in rong]
    return _tung_du_an(lam)


# ---------- 35. Mục tiêu, hoa hồng ----------
@phep('chua_muc_tieu', 'Dự án chưa đặt mục tiêu tháng', 'cau_hinh', 'goi_y', duong='#tong-quan', vi_sao='Chưa có mục tiêu thì Tổng quan không biết tháng này đạt hay hụt.', cach_sua='Chủ hệ thống mở Tổng quan, bấm đặt mục tiêu của dự án.')
def chua_muc_tieu():
    dat = tc._dat()
    return [dong(d['ma'], d['ten'], 'Chưa đặt mục tiêu doanh số', da=d['ma']) for d in _dang_bat() if not dat.get(d['ma'], {}).get('muc_tieu')]


@phep('chua_hoa_hong', 'Dự án chưa đặt mức hoa hồng', 'cau_hinh', 'goi_y', duong='#tong-quan', vi_sao='Chưa có mức hoa hồng thì chưa tính được phần công ty nhận về.', cach_sua='Chủ hệ thống mở Tổng quan, đặt phần trăm hoa hồng.')
def chua_hoa_hong():
    dat, nay = tc._dat(), hom_nay()
    can = [d for d in _dang_bat() if dat.get(d['ma'], {}).get('hoa_hong') is None]
    so = tc._hoi_het([d['ma'] for d in can], nay[:8] + '01', nay)
    # Dự án tự tính hoa hồng rồi thì khỏi đặt
    return ([dong(d['ma'], d['ten'], 'Chưa đặt phần trăm hoa hồng', da=d['ma']) for d in can if not isinstance(so[d['ma']], str) and tc.hoa_hong(so[d['ma']]['nay'], tc.DAT0)[1] != 'rieng'],
            {m: s for m, s in so.items() if isinstance(s, str)})


# ---------- 36. Màn chưa ai dùng ----------
@phep('man_khong_dung', f'Màn {IT_DUNG} ngày không ai mở', 'dung', 'goi_y', vi_sao='Có thể mọi người chưa biết màn này, hoặc chưa ai được cấp quyền vào.', cach_sua='Xem vai nào được vào màn ở Phân quyền của dự án, rồi hướng dẫn. Không cần nữa thì báo để tắt.')
def man_khong_dung():
    moc, nay = lui_ngay(IT_DUNG)[:10], hom_nay()
    c = su_dung.mo()
    try:
        dau = c.execute('SELECT MIN(ngay) FROM dung').fetchone()[0]
        co = {(r[0], r[1]) for r in c.execute('SELECT DISTINCT ma,man FROM dung WHERE ngay>=?', (moc,))}
    finally:
        c.close()
    het = {'tt': 'Trung tâm'} | {d['ma']: d['ten'] for d in _dang_bat()}
    man = {ma: ds for ma, ds in su_dung.ten_man().items() if ma in het}
    # Nhớ ngày đầu thấy từng màn để màn mới lên chưa đủ 30 ngày không bị kể. Lần chạy đầu tiên: coi mọi màn là đã có từ trước
    r = nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='kiem_so_man'").fetchone()
    thay = json.loads(r[0]) if r else {}
    moi = {ma: {m: thay.get(ma, {}).get(m, nay if r else '') for m in ds} for ma, ds in man.items()}
    if moi != thay:
        with ghi() as g:
            g.execute("INSERT OR REPLACE INTO rieng VALUES('kiem_so_man',?)", (json.dumps(moi),))
    if not dau or dau > moc:
        n = (dt.date.fromisoformat(nay) - dt.date.fromisoformat(dau)).days if dau else 0
        raise ChuaNguon(f'Mới đếm lượt mở được {n} ngày, cần đủ {IT_DUNG} ngày')
    return [dong(f'{ma}:{m}', ten, het[ma], da=ma) for ma, ds in man.items() for m, ten in ds.items() if (ma, m) not in co and moi[ma][m] <= moc]
