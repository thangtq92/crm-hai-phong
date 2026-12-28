"""API màn Đối chiếu POS: so từng đơn ở POS Cake với CRM, chỉ rõ lệch ở đâu, vì sao, nên làm gì và theo dõi việc xử lý. Chỉ đọc POS Cake.

Việc đọc, so, cộng, giải thích, ghi sổ nằm ở nguon/dc_*.py. Đọc POS Cake chạy ở luồng riêng, màn hình hỏi lại tới khi xong."""
import datetime as dt
import re

from . import core, rules, tep_xlsx
from .core import Loi, chuoi, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, route
from .nguon import cau_hinh, dc_doc, dc_kho, dc_so, dc_theo, dc_tong, dc_vi_sao, lay_khoa, pancake as pc, pk_day
from .nguon.dc_doc import dem_mon as _dem_mon, gon as _gon  # noqa: F401  bài kiểm của dự án gọi qua đây

TOI_DA = 31     # ngày mỗi lần xem
GOC = '/api/pos/doi_chieu'
QUYEN = 'bc_hieu_qua'
LOC = {'loai': (*dc_so.LOAI, *dc_so.KEM, *dc_so.THEM), 'muc': tuple(dc_so.TEN_MUC), 'cau': tuple(k for k, _ in dc_tong.CAU), 'o': (*dc_tong.COT, *(f'tt:{t}' for t in dc_tong.DON_TT)), 'rieng': dc_tong.XEM_RIENG, 'xl': ('mo', 'moi', 'dang', 'nhan')}
TEN_LOAI = {'thieu_crm': 'Thiếu ở CRM', 'thieu_pos': 'Thiếu ở POS', 'tien': 'Khác tiền', 'tt': 'Khác trạng thái', 'vd': 'Khác mã vận đơn', 'mon': 'Khác món hàng', 'chua_sang': 'Chưa sang POS', 'chua_doc': 'Chưa đọc được',
            'cho': 'Đang chờ đồng bộ', 'giu': 'Đơn cũ giữ số CRM', 'phu': 'Khác thông tin phụ'}
TEN_XL = {'moi': 'Chưa xử lý', 'dang': 'Đang xử lý', 'nhan': 'Chấp nhận lệch'}


# ---------- Đầu vào chung ----------
def _quyen(x):
    if not x.co('xem_het'):  # cùng điều kiện với phần đối chiếu ở báo cáo Nguồn bán
        raise Loi('Chỉ người được xem số liệu cả đội mới mở được phần đối chiếu', 403)


def _ky(x):
    den = doc_ngay(x.q.get('den'), 'Đến ngày', False) or hom_nay()
    tu = doc_ngay(x.q.get('tu'), 'Từ ngày', False) or den
    if tu > den:
        raise Loi('Từ ngày phải trước hoặc bằng đến ngày')
    if (dt.date.fromisoformat(den) - dt.date.fromisoformat(tu)).days >= TOI_DA:
        raise Loi(f'Mỗi lần đối chiếu được tối đa {TOI_DA} ngày')
    return tu, den


def _loc(x):
    kq = {k: x.q.get(k) or '' for k in LOC}
    if any(v and v not in LOC[k] for k, v in kq.items()):
        raise Loi('Không có loại lệch này')
    return kq | {'hang': chuoi(x.q.get('hang'), 300), 'ngay': doc_ngay(x.q.get('ngay'), 'Ngày', False)}


def _noi(db):
    """(cấu hình, đang nối không)."""
    ch = cau_hinh(db, pc.NGUON)
    return ch, bool(ch.get('bat') and lay_khoa(pc.NGUON))


def _can_noi(db):
    ch, noi = _noi(db)
    if not noi:
        raise Loi('Chưa nối POS Cake, hoặc kết nối đang tắt')
    return ch


def _khoa(v):
    if not isinstance(v, str) or not re.fullmatch(r'p[\w.:-]{1,80}|c\d{1,10}', v):
        raise Loi('Đơn này không đúng')
    return v


def _ten_nv(db, uid=None):
    """{id: tên nhân viên}, mọi người hoặc đúng một người."""
    return dict(db.execute('SELECT id,name FROM users WHERE ? IS NULL OR id=?', (uid, uid)).fetchall())


def _keo(db, ch):
    r = one(db.execute("SELECT MAX(xong) luc FROM nguon_chay WHERE nguon=? AND xong<>'' AND loi=''", (pc.NGUON,)))
    return r['luc'] or '', ch.get('dung', '')


# ---------- Danh sách ----------
def _chon(db, ch, kq, loc):
    """(đơn đã lọc, {khóa: việc xử lý} của mọi đơn lệch). Đơn đã chấp nhận lệch nằm cuối."""
    xl = dc_theo.cua_cac_don(db, ch['shop'], [r['khoa'] for r in kq['dong'] if dc_so.lech(r)])
    ds = dc_tong.loc(kq, **{k: v for k, v in loc.items() if k != 'xl'})
    if loc['xl']:
        chon = dc_theo.MO if loc['xl'] == 'mo' else (loc['xl'],)
        ds = [r for r in ds if dc_so.lech(r) and (xl.get(r['khoa']) or {'tt': 'moi'})['tt'] in chon]
    return sorted(ds, key=lambda r: (xl.get(r['khoa']) or {}).get('tt') == 'nhan'), xl


def _ra(r, xl, keo_loi=''):
    """Một dòng trả về màn hình. Không có gì của khách."""
    cau, chac = dc_vi_sao.vi_sao(r, keo_loi)
    return {**{k: r[k] for k in ('khoa', 'id', 'ma_pos', 'ngay', 'loai', 'khac', 'ly_do', 'pos', 'crm', 'lay', 'rieng', 'muc', 'luat')}, 'o_dau': dc_vi_sao.o_dau(r), 'vi_sao': cau, 'chac': chac, 'xl': xl.get(r['khoa']) if dc_so.lech(r) else None}


def _tong_loc(ds, loc):
    """Cộng lại các đơn đang lọc, để thấy đúng bằng con số vừa bấm."""
    if loc['o']:
        return {b: sum(dc_tong.gia_tri(r[b], loc['o']) for r in ds) for b in ('pos', 'crm')}
    if loc['cau']:
        return {'tien': sum(r['cau'][loc['cau']] for r in ds)}
    return None


@route('GET', GOC, quyen=QUYEN)
def doi_chieu(x):
    """tu, den (mặc định hôm nay), trang, moi_trang, lai=1 đọc lại POS Cake. Lọc: loai, muc (mục so), cau (nguyên nhân chênh tiền), o (ô bảng tổng), rieng (đơn để riêng), hang (mã hàng), ngay, xl (việc xử lý);
    không lọc thì trả mọi đơn lệch. Đang đọc thì trả {dang, da_doc, so_tong}, màn hình hỏi lại sau."""
    _quyen(x)
    (tu, den), loc = _ky(x), _loc(x)
    moi, trang = doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    ch, noi = _noi(x.db)
    chung = {'tu': tu, 'den': den, 'noi': noi, 'dang': False}
    if not noi:
        return chung
    v = dc_kho.lay(ch, tu, den, x.q.get('lai') == '1')
    if not v['xong']:
        return {**chung, 'dang': True, 'da_doc': v['da_doc'], 'so_tong': v['so_tong']}
    if v['loi']:
        raise Loi(v['loi'])
    kq, (keo_luc, keo_loi) = v['kq'], _keo(x.db, ch)
    ds, xl = _chon(x.db, ch, kq, loc)
    trang = min(trang, max(1, -(-len(ds) // moi)))
    dem_xl = {k: sum(r['tt'] == k for r in xl.values()) for k in TEN_XL}
    return {**chung, **{k: t for k, t in kq.items() if k not in ('dong', 'ds_rieng', 'ds_hang', 'ten_hang')}, 'tu_ngay': ch.get('tu_ngay', ''), 'keo_luc': keo_luc, 'keo_loi': keo_loi,
            'lay_duoc': pk_day.cho_phep() and x.co('cd_du_lieu') and x.co('ghi'), 'tong_ds': len(ds), 'trang': trang, 'ds': [_ra(r, xl, keo_loi) for r in ds[(trang - 1) * moi:trang * moi]],
            'tong_loc': _tong_loc(ds, loc), 'xl': dem_xl, 'chua_so': list(dc_so.CHUA_SO), 'dai': dc_theo.dai(x.db, ch['shop'], ch.get('tu_ngay', ''))}


@route('GET', GOC + '/hang', quyen=QUYEN)
def theo_hang(x):
    """Số bán từng mã hàng ở hai bên, từ kết quả đang nhớ. tat=1: cả mã khớp. Chưa có kết quả thì {dang: true}."""
    _quyen(x)
    tu, den = _ky(x)
    moi, trang = doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    kq = dc_kho.dang_nho(_can_noi(x.db), tu, den)
    if not kq:
        return {'dang': True, 'ds': [], 'tong': 0, 'trang': 1}
    ds = [h for h in kq['ds_hang'] if x.q.get('tat') == '1' or h['lech'] or h['don'] or h['kieu'] == 'chua_ghep']
    trang = min(trang, max(1, -(-len(ds) // moi)))
    return {'dang': False, 'ds': ds[(trang - 1) * moi:trang * moi], 'tong': len(ds), 'trang': trang}


# ---------- Một đơn ----------
def _duoc_xem(x, r):
    if r and r['kh']:
        rules.lay_khach(x.db, r['kh'], x.user)


@route('GET', GOC + '/don', quyen=QUYEN)
def mot_don(x):
    """khoa, tu, den; lai=1 đọc lại đúng đơn này ở POS Cake. Trả hai bản đặt cạnh nhau, lệch ở đâu, vì sao, nên làm gì, ai đang xử lý."""
    _quyen(x)
    (tu, den), khoa, ch = _ky(x), _khoa(x.q.get('khoa')), _can_noi(x.db)
    r = dc_kho.tim_dong(dc_kho.dang_nho(ch, tu, den), khoa)
    _duoc_xem(x, r)
    vua_doc = x.q.get('lai') == '1' or not r or not r['goc']  # đơn khớp không giữ sẵn chi tiết
    if vua_doc:
        so = r['ma_pos'] if r else dc_theo.ma_pos(x.db, ch['shop'], khoa)
        try:
            with core.nha_doc(x.db):
                r = dc_kho.doc_lai_mot(ch, khoa, so, tu, den)
        except pc.LoiPancake as e:
            raise Loi(e.msg)
        if not r:
            raise Loi('Đơn này không còn ở cả POS Cake và CRM. Bấm Đọc lại để cập nhật danh sách', 404)
        _duoc_xem(x, r)
    keo_luc, keo_loi = _keo(x.db, ch)
    sua = dc_vi_sao.gio(dc_doc.sua_sau(x.db, r))
    sua = f'Có người sửa đơn này ở CRM lúc {sua}' if sua else ''
    xl, goc = dc_theo.cua_cac_don(x.db, ch['shop'], [r['khoa']]), r['goc'] or {}
    return {**_ra(r, xl, keo_loi), **dc_vi_sao.loi_giai(r, keo_loi, sua), 'vua_doc': vua_doc, 'o': dc_vi_sao.cac_o(r, _ten_nv(x.db, (goc.get('o') or {}).get('user_id') or 0)), 'mon': r['mon'] or [], 'bang_chung': dc_vi_sao.bang_chung(r, keo_luc, keo_loi, sua),
            'lich_su': dc_theo.lich_su(x.db, ch['shop'], r['khoa']), 'viec_tt': (goc.get('o') or {}).get('viec_tt') or ''}


@route('POST', GOC + '/viec', quyen=QUYEN)
def xu_ly(x):
    """{khoa, viec: dang (nhận xử lý) | moi (trả lại) | nhan (chấp nhận lệch, bắt buộc ly_do và dau đang thấy), doi: true để nhận thay người khác}."""
    _quyen(x)
    khoa, viec, ly_do = _khoa(x.body.get('khoa')), x.body.get('viec'), x.body.get('ly_do')
    if viec not in ('dang', 'moi', 'nhan') or not isinstance(ly_do or '', str):
        raise Loi('Chọn việc cần làm với đơn này')
    ly_do = dc_doc.che(chuoi(ly_do, 300)) if viec == 'nhan' else ''
    if viec == 'nhan' and len(ly_do) < 3:
        raise Loi('Ghi lý do chấp nhận lệch')
    ch = _can_noi(x.db)
    _duoc_xem(x, {'kh': dc_theo.khach(x.db, ch['shop'], khoa)})
    moi = dc_theo.dat(x.db, ch['shop'], khoa, x.user['id'], viec, ly_do, chuoi(x.body.get('dau'), 40), x.body.get('doi') is True)
    nhat_ky(x.db, x.user['id'], 'Đối chiếu POS', f"Đơn {dc_theo.ma_pos(x.db, ch['shop'], khoa) or khoa[1:]}: {TEN_XL[viec]}" + (f', {ly_do}' if ly_do else ''))
    return {'xl': moi}


# ---------- Xuất Excel ----------
COT_XUAT = (('Đơn CRM', 'ma'), ('Mã đơn POS', 'chu'), ('Ngày', 'ngay'), ('Loại lệch', 'chu'), ('Lệch ở đâu', 'chu'), ('Tiền POS Cake', 'so'), ('Tiền CRM', 'so'), ('Chênh lệch', 'so'), ('Trạng thái POS Cake', 'chu'), ('Trạng thái CRM', 'chu'),
            ('Vì sao', 'chu'), ('Mức chắc chắn', 'chu'), ('Nên làm gì', 'chu'), ('Xử lý', 'chu'), ('Người xử lý', 'chu'), ('Lý do chấp nhận', 'chu'), ('Lệch từ', 'gio'))


def _dong_xuat(r, xl, ten, keo_loi):
    g, v, p, c = dc_vi_sao.loi_giai(r, keo_loi), xl.get(r['khoa']) or {}, r['pos'] or {}, r['crm'] or {}
    return (r['id'] or '', r['ma_pos'], r['ngay'], ', '.join(TEN_LOAI[k] for k in r['loai']) or ('Để riêng' if r['rieng'] else 'Khớp'), g['o_dau'], p.get('tong', ''), c.get('tong', ''), c.get('tong', 0) - p.get('tong', 0), p.get('tt', ''), c.get('tt', ''),
            g['vi_sao'], 'Có bằng chứng' if g['chac'] else 'Phỏng đoán', '\n'.join(f"{i}. {b['chu']}" for i, b in enumerate(g['buoc'], 1)), TEN_XL.get(v.get('tt'), ''), ten.get(v.get('nguoi'), ''), v.get('ly_do', ''), v.get('lan_dau', ''))


@route('GET', GOC + '/xuat', quyen='xuat_bc')
def xuat(x):
    """Danh sách đang lọc, cả các trang. Không có tên, số điện thoại khách với bất kỳ ai."""
    _quyen(x)
    if not x.co(QUYEN):
        raise Loi('Tài khoản của bạn chưa được mở chức năng này', 403)
    (tu, den), loc, ch = _ky(x), _loc(x), _can_noi(x.db)
    kq = dc_kho.dang_nho(ch, tu, den)
    if not kq:
        raise Loi('Kết quả đã cũ. Bấm Đọc lại rồi xuất', 409)
    ds, xl = _chon(x.db, ch, kq, loc)
    if not ds:
        raise Loi('Không có đơn nào để xuất')
    ten, keo_loi = _ten_nv(x.db), _keo(x.db, ch)[1]
    nhat_ky(x.db, x.user['id'], 'Xuất báo cáo', f'Đối chiếu POS {ngay_vn(tu)} đến {ngay_vn(den)}, {len(ds)} đơn')
    return tep_xlsx.tep(f'doi-chieu-pos-{tu}-{den}', COT_XUAT, (_dong_xuat(r, xl, ten, keo_loi) for r in ds), 'Đối chiếu POS')
