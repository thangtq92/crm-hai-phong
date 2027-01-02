"""Lên camp ngày mai, lệnh cho camp đang chạy. Chỉ đề xuất, không gọi Facebook. Công thức: GIAO-KEO.md mục A8, A9."""
import re
from collections import defaultdict

from crm import core, quyen
from crm.core import Loi, bo_dau, chen, chuoi, cong_ngay, doc_int, doc_ngay, ngay_vn, nhat_ky, one, route, rows, sua, tien

from . import ads, anh_qc, nguon_so
from .ads import loai_camp
from .api_ads import _nap_luc
from .hang import chuan_ma, chuan_page, chuan_tk

quyen.MAN_DU += ['ms_ads', 'ms_camp']  # vai trò chỉ làm quảng cáo thì không bắt kèm Dashboard
LOAI = ['CBO', 'ABO', 'Postwin']
KIEU = ['nb', 'moi']  # nhân bản, mới
TT = {'de_xuat': 'Đề xuất', 'duyet': 'Đã duyệt', 'da_len': 'Đã lên'}
LENH = {'tang': 'Tăng', 'giu': 'Giữ', 'giam': 'Giảm', 'tat': 'Tắt', 'thu': 'Thử thêm'}
MUC_TIEU = 'Tin nhắn mua hàng'
NS_MOI, NS_NB_CAO, NS_POSTWIN = 250_000, 400_000, (450_000, 500_000)
SO_CHINH, SO_DU_PHONG, IT_NHAT, NHIEU_NHAT = 5, 2, 12, 15
MOI_MA = (2, 4)          # mỗi mã ít nhất, nhiều nhất
HE_SO_TRAN = 1.2
SO_CU = 3                # số liệu cũ hơn từng này ngày thì không lưu lệnh


# ---------- Đọc tên camp ----------
def so_goc(ten):
    """'125-MSmile-BD522-…' -> '125'. Tên không có số ở đầu -> ''."""
    m = re.match(r'\s*(\d+)', str(ten or ''))
    return m[1] if m else ''


def _nguoi(ten):
    m = re.search(r'-\s*MSmile\s*-[^-]+-([^-]+)-\s*Mess', str(ten or ''), re.I)
    return m[1].strip() if m else ''


def ten_camp(d, so='', nguoi=''):
    """Tên đề xuất theo cách đặt của đội, thêm đuôi -NB<số gốc> hoặc -MOI để đo lại được."""
    n = d['ngay']
    ma = 'PostWin' if d['loai'] == 'Postwin' else d['ma']
    duoi = 'NB' + so_goc(d['camp_goc']) if d['kieu'] == 'nb' else 'MOI'
    page = '' if d['loai'] == 'Postwin' else d['page'].replace(' ', '')
    return '-'.join(x for x in (str(so), 'MSmile', ma, nguoi, 'Mess', f'{n[8:10]}.{n[5:7]}.{n[2:4]}', d['loai'], page, duoi) if x)


def _chuan_ten(s):
    return re.sub(r'\s+', '', bo_dau(s)).upper()


# ---------- Số liệu dùng chung ----------
def _roas(dt, chi):
    return round(dt / chi, 2) if chi else None


def _hoan_cao(r, muc=None):
    """Hoàn vượt mức và đủ mẫu để tin."""
    return r.get('hoan') is not None and not r.get('mau_nho') and r['hoan'] >= (ads.HOAN_LOAI if muc is None else muc)


def _x(n):
    return f'{n:.1f}'.replace('.', ',')


def _so(n):
    return f'{n:.2f}'.replace('.', ',')


class So:
    """Mọi con số cần cho một lần gọi, mỗi thứ tính một lần. Phần này chỉ dựa vào chi quảng cáo, đơn và hoàn, nên các lượt mở dùng chung tới khi số đổi:
    bấm "Đã làm" hay đổi ngày xem không phải tính lại. Chỉ đọc, không sửa các bảng số ở đây."""
    def __init__(self, db):
        self.db, self.nay = db, core.hom_nay()
        vars(self).update(core.nho(db, 'camp_so', self.nay, lambda: self._tinh(db)))

    def _tinh(self, db):
        co = set(vars(self))
        self._nap(db)
        return {k: v for k, v in vars(self).items() if k not in co}

    def _nap(self, db):
        self.cuoi = db.execute(f'SELECT max(ngay) FROM {nguon_so.ADS}').fetchone()[0] or ''
        self.ngay_du = (ads.ngay_du(db) or '') if self.cuoi else ''
        self.co = bool(self.ngay_du)
        if not self.co:
            return
        self.cu = self.ngay_du < cong_ngay(self.nay, -SO_CU)
        self.tu3, self.den3 = ads.khoang(db, '3ngay')
        self.ky = ads.khoang(db, 'ky')
        self.camp = {tuple(r['khoa']): r for r in ads.cham(db, 'camp')}
        self._thong_tin_camp()
        # ngày có chi mà chưa nạp đơn thì chưa thể nói là chi không ra đơn
        self.co_don_den = db.execute(f'SELECT max(ngay) FROM {nguon_so.DON}').fetchone()[0] or ''
        self.ngay_camp = ads.theo_ngay(db, 'camp', ads.NGAY_CO_ID, max(self.cuoi, self.nay))

    def _thong_tin_camp(self):
        """(camp, tk) -> mã, Page chi nhiều nhất, các mã trong camp, ngày bắt đầu, còn bật hay không."""
        ma, page, self.tt = defaultdict(lambda: defaultdict(int)), defaultdict(lambda: defaultdict(int)), {}
        for r in self.db.execute(f"""SELECT camp,tk,ma,page,sum(chi) chi,min(ngay) dau,
              max(ngay=? AND trang_thai='Đang chạy') bat FROM {nguon_so.ADS} WHERE mess=1 GROUP BY camp,tk,ma,page""", (self.cuoi,)):
            k = (r['camp'], r['tk'])
            ma[k][r['ma']] += r['chi']
            page[k][r['page']] += r['chi']
            t = self.tt.setdefault(k, dict(dau=r['dau'], bat=False))
            t['dau'], t['bat'] = min(t['dau'], r['dau']), t['bat'] or bool(r['bat'])
        for k, t in self.tt.items():
            t.update(ma=max(ma[k], key=ma[k].get), page=max(page[k], key=page[k].get), cac_ma=[m for m in ma[k] if m], loai=loai_camp(k[0]))

    def mot_camp(self, k):
        """Số chấm + thông tin của một camp, đủ để ra lệnh."""
        t, c, ng = self.tt[k], self.camp.get(k, {}), self.ngay_camp.get(k, {})
        hv = c.get('hoa_von') or ads.hoa_von(c.get('hoan') or 0)
        du = [v['chi'] for n, v in ng.items() if self.tu3 <= n <= self.den3 and v['chi'] > 0]
        nay = ng.get(self.nay, {})
        trong = dict(chi3=0, dt3=0, don3=0, roas3=None, chi_ky=0, dt_ky=0, don_ky=0, roas_ky=None, hoan=None, mau_nho=True, bien=None, hang='Thử thêm')
        return {**trong, **c, 'camp': k[0], 'tk': k[1], 'ten': k[0], 'khoa': list(k), 'page': t['page'], 'ma': t['ma'], 'cac_ma': t['cac_ma'],
                'loai': t['loai'], 'tuoi': c.get('tuoi') or (core.dt.date.fromisoformat(self.cuoi) - core.dt.date.fromisoformat(t['dau'])).days + 1,
                'hoa_von': hv, 'dang_bat': t['bat'], 'chi_homnay': nay.get('chi', 0), 'don_homnay': nay.get('don', 0),
                'chi_tu_dau': sum(v['chi'] for n, v in ng.items() if n <= self.co_don_den), 'don_tu_dau': sum(v['don'] for v in ng.values()),
                'lo_2_ngay': ads.lo_2_ngay(ng, hv, self.ngay_du),
                'ngan_sach_tb': round(sum(du) / len(du)) if du else nay.get('chi', 0), 'moi_chay': not du}

    def dang_chay(self):
        return [{**r, **lenh(r)} for r in (self.mot_camp(k) for k, t in self.tt.items() if t['bat'])]

    def tran(self):
        """Trần chi một ngày = trung bình 3 ngày đủ × 1,2."""
        return core.nho(self.db, 'camp_tran', self.nay, self._tran)

    def _tran(self):
        c = self.db.execute(f'SELECT sum(chi) FROM {nguon_so.ADS} WHERE mess=1 AND ngay BETWEEN ? AND ?', (self.tu3, self.den3)).fetchone()[0] or 0
        return int(c / 3 * HE_SO_TRAN)


# ---------- Lệnh cho camp đang chạy ----------
def lenh(r):
    """Luật nào đúng trước áp trước (A9). r cần: chi_tu_dau, don_tu_dau, hoan, mau_nho, lo_2_ngay, bien, hang."""
    def ra(hd, pt, ly_do, nb=False):
        return dict(hanh_dong=hd, pt=pt, nhan_ban=nb, ly_do=ly_do)
    bien = r.get('bien')
    if r['chi_tu_dau'] >= 250_000 and not r['don_tu_dau']:
        return ra('tat', -100, f"Đã chi {tien(r['chi_tu_dau'])} mà chưa có đơn")
    if _hoan_cao(r):
        return ra('giu', 0, f"Hoàn {_x(r['hoan'])}%, từ {ads.HOAN_LOAI}% trở lên: chỉ giữ, không nhân bản"
                  + ('. Camp này đang lỗ, nên xem lại' if r['lo_2_ngay'] or r['roas3'] is not None and r['hoa_von'] and r['roas3'] < r['hoa_von'] else ''))
    if r['lo_2_ngay']:
        if bien is not None and bien < 0.7:
            return ra('tat', -100, f'Dưới hòa vốn 2 ngày liền, mới được {round(bien * 100)}% mức hòa vốn')
        return ra('giam', -30, 'Dưới hòa vốn 2 ngày liền')
    h, so = r['hang'], f"ROAS 3 ngày {_so(r.get('roas3') or 0)}, hòa vốn {_so(r.get('hoa_von') or 0)}"
    if h == 'A':
        return ra('tang', 20, f'Hạng A. {so}', True)
    if h == 'B':
        return ra('tang', 10, f'Hạng B. {so}')
    if h == 'C':
        return ra('giu', 0, f'Hạng C. {so}')
    if h == 'D':
        return ra('giam', -30, f'Hạng D. {so}')
    if h == 'E':
        return ra('tat', -100, f'Hạng E. {so}')
    return ra('thu', 0, f"Mới chi {tien(r.get('chi3') or 0)} trong 3 ngày, chưa đủ {tien(ads.NGUONG['camp'])} để kết luận")


CANH_CHI, CANH_CUOI = 100_000, 150_000  # chi 3 ngày từ 100k mới nhắc; từ 150k chưa đơn là sắp chạm mức tắt 250k
NHOM_VIEC = ['cat', 'tang', 'canh', 'giu', 'cho']


def canh_bao(r, co_don_nay=False):
    """Điều cần để ý ở một camp dù chưa phải tắt. Mỗi ý một câu, nặng đứng trước."""
    ra, hv = [], r.get('hoa_von')
    if _hoan_cao(r):
        ra.append(f"{'Mã ' + r['ma'] if r.get('hoan_theo_ma') and r.get('ma') else 'Camp'} hoàn {_x(r['hoan'])}%: không tăng, không nhân bản")
    if r['chi_tu_dau'] < 250_000 and r['chi_tu_dau'] >= CANH_CUOI and not r['don_tu_dau']:
        ra.append(f"Đã chi {tien(r['chi_tu_dau'])} chưa có đơn, chạm {tien(250_000)} thì tắt")
    elif (r.get('chi3') or 0) >= CANH_CHI and not r.get('don3'):
        ra.append(f"3 ngày chi {tien(r['chi3'])} chưa có đơn")
    elif (r.get('chi3') or 0) >= CANH_CHI and hv and (r['roas3'] or 0) < hv:
        ra.append(f"ROAS 3 ngày {_so(r['roas3'] or 0)}, dưới hòa vốn {_so(hv)}")
    elif r.get('xu_huong_chu') == 'giảm' and r.get('roas_truoc'):
        ra.append(f"ROAS đang giảm, từ {_so(r['roas_truoc'])} còn {_so(r['roas3'] or 0)}")
    if co_don_nay and r['chi_homnay'] >= 250_000 and not r['don_homnay']:
        ra.append(f"Hôm nay chi {tien(r['chi_homnay'])} chưa có đơn")
    return ra


def viec(r, co_don_nay=False):
    """Xếp camp đang chạy vào đúng một nhóm việc, từ lệnh của lenh(): cat (tắt, giảm), tang, canh (để ý), giu, cho (chờ thêm số)."""
    canh, hd = canh_bao(r, co_don_nay), r['hanh_dong']
    nhom = 'cat' if hd in ('tat', 'giam') else 'tang' if hd == 'tang' else 'canh' if canh else 'giu' if hd == 'giu' else 'cho'
    tot = nhom == 'cho' and (r.get('bien') or 0) >= 1.2
    noi = canh[0] if nhom == 'canh' else r['ly_do']
    if nhom == 'tang' and r.get('hoa_von') and r.get('roas3'):
        noi = f"ROAS 3 ngày {_so(r['roas3'])}, gấp {_x(r['roas3'] / r['hoa_von'])} lần hòa vốn"
    if tot:
        noi = f"Đang tốt, ROAS {_so(r['roas3'])}. Chi thêm khoảng {tien(ads.NGUONG['camp'] - r['chi3'])} là đủ số để quyết"
    return dict(nhom=nhom, canh=[] if hd == 'tat' else canh[1:] if nhom == 'canh' else canh, trien_vong=tot, noi=noi)


def _du_kien(ds):
    """Tiền camp đang chạy sẽ tiêu ngày mai nếu làm đúng lệnh. Camp mới bật chưa đủ ngày: tính ít nhất 250k."""
    return round(sum((max(r['ngan_sach_tb'], NS_MOI) if r['moi_chay'] else r['ngan_sach_tb']) * (100 + r['pt']) / 100 for r in ds))


# ---------- Chọn mã, Page, tài khoản ----------
def loai_ma(r, ngung_ban=()):
    """Lý do không lên camp cho mã này; '' = đủ điều kiện."""
    if r['khoa'] in ngung_ban:
        return 'Đã ngừng bán'
    if _hoan_cao(r):
        return f"Hoàn {_x(r['hoan'])}%, từ {ads.HOAN_LOAI}% trở lên"
    if (r['roas_ky'] or 0) < 3.5:
        return f"ROAS kỳ {_so(r['roas_ky'] or 0)}, dưới 3,5"
    if not r['roas3']:
        return '3 ngày gần nhất không có đơn từ quảng cáo'
    if not r['hoa_von']:
        return 'Đơn giao xong đều bị hoàn'
    if r['roas_ky'] < r['hoa_von']:
        return f"ROAS kỳ {_so(r['roas_ky'])}, dưới hòa vốn {_so(r['hoa_von'])}"
    if r['roas3'] < r['hoa_von'] and r['chi3'] >= ads.NGUONG['camp']:
        return f"ROAS 3 ngày {_so(r['roas3'])}, dưới hòa vốn {_so(r['hoa_von'])}"
    return ''


def diem_chon(r):
    """Doanh số kỳ sau hoàn; ROAS 3 ngày dưới 4 thì bị lùi lại."""
    return (r['dt_ky'] or 0) * (1 - (r['hoan'] or 0) / 100) * (1 if (r['roas3'] or 0) >= 4 else 0.8)


def cham_tk(s, ds):
    """Thêm dat và ly_do_dat: đủ 3 ngày, ROAS3 ≥4, ngày nào cũng trên hòa vốn, hoàn <12%."""
    ng = ads.theo_ngay(s.db, 'tk', s.tu3, s.den3)
    for r in ds:
        d = [v for v in ng.get(r['khoa'], {}).values() if v['chi'] > 0]
        r['ly_do_dat'] = ('Chưa chạy đủ 3 ngày' if len(d) < 3 else f"ROAS 3 ngày {_so(r['roas3'] or 0)}, dưới 4" if (r['roas3'] or 0) < 4
                          else 'Có ngày dưới hòa vốn' if any(not r['hoa_von'] or v['dt'] / v['chi'] < r['hoa_von'] for v in d)
                          else f"Hoàn {_x(r['hoan'])}%, từ 12% trở lên" if _hoan_cao(r, 12) else '')
        r['dat'] = not r['ly_do_dat']
    return ds


def cham_page(ds):
    for r in ds:
        r['tranh'] = _hoan_cao(r, ads.HOAN_TRANH_PAGE)
        r['thu_them'] = r['chi3'] < ads.NGUONG['page']
        r['dat'] = not r['tranh'] and not r['thu_them'] and (r['bien'] or 0) >= 1
    return ds


def la_win(r):
    """Camp đáng nhân bản: hạng A, B; hoặc từ 3 đơn, ROAS kỳ ≥4 mà 3 ngày nay không lỗ."""
    if _hoan_cao(r) or r['lo_2_ngay']:
        return False
    return r['hang'] in ('A', 'B') or ((r['don_ky'] or 0) >= 3 and (r['roas_ky'] or 0) >= 4 and (r['bien'] or 0) >= 1)


def phan_tich(s):
    """→ dict(ma_chon, ma_loai, page, tk). Dùng chung tới khi số đổi: chỉ đọc."""
    return core.nho(s.db, 'camp_chon', s.nay, lambda: _phan_tich(s))


def _phan_tich(s):
    db = s.db
    ngung = {r[0] for r in db.execute('SELECT ma FROM san_pham WHERE dang_ban=0')}
    tk, page = cham_tk(s, ads.cham(db, 'tk')), cham_page(ads.cham(db, 'page'))
    tk_dat = {r['khoa'] for r in tk if r['dat']}
    tk_bo = {r['khoa'] for r in tk if _hoan_cao(r)} | {''}
    page_bo = {r['khoa'] for r in page if r['tranh']} | {'Chưa rõ', ''}
    hoan_cao = set()
    du, loai = [], []
    for r in ads.cham(db, 'ma'):
        if not r['khoa']:
            continue
        if _hoan_cao(r):
            hoan_cao.add(r['khoa'])
        ld = loai_ma(r, ngung)
        if not ld:
            du.append({**r, 'ma': r['khoa']})
        elif r['chi_ky'] or r['chi3']:
            loai.append(dict(ma=r['khoa'], ly_do=ld, dt_ky=r['dt_ky'], roas_ky=r['roas_ky'], roas3=r['roas3'], hoan=r['hoan']))
    du.sort(key=diem_chon, reverse=True)
    loai.sort(key=lambda r: -(r['dt_ky'] or 0))
    camp = [s.mot_camp(k) for k in s.tt if k in s.camp]
    ma_page, ma_tk = ads.gom(db, ('ma', 'page'), *s.ky), ads.gom(db, ('ma', 'tk'), *s.ky)

    def tot_nhat(bang, ma, bo, uu=()):
        o = [(k[1], v) for k, v in bang.items() if k[0] == ma and k[1] not in bo and v['chi'] > 0 and v['dt'] > 0]
        o = [x for x in o if x[1]['chi'] >= ads.NGUONG['camp']] or o  # ít tiền quá thì ROAS không đáng tin
        o.sort(key=lambda x: (x[0] in uu, x[1]['dt'] / x[1]['chi']), reverse=True)
        return (o[0][0], _roas(o[0][1]['dt'], o[0][1]['chi'])) if o else ('', None)

    chon, het = [], []
    for r in du:
        ma = r['ma']
        if len(chon) == SO_CHINH + SO_DU_PHONG:
            het.append((r, 'Đủ điều kiện nhưng doanh số kỳ thấp hơn các mã đã chọn'))
            continue
        r['page_tot'], r['page_tot_roas'] = tot_nhat(ma_page, ma, page_bo)
        r['tk_tot'], r['tk_tot_roas'] = tot_nhat(ma_tk, ma, tk_bo, tk_dat)
        r['camp_win'] = sorted((c for c in camp if c['loai'] != 'Postwin' and c['ma'] == ma and c['page'] not in page_bo and c['tk'] not in tk_bo
                                and la_win(c)), key=lambda c: (c['hang'] in ('A', 'B'), c.get('diem') or 0, c['dt_ky']), reverse=True)[:3]
        # tổ hợp Page + tài khoản: gộp các camp một mã trong kỳ
        th = defaultdict(lambda: [0, 0])
        for c in camp:
            if c['loai'] != 'Postwin' and c['ma'] == ma and c['page'] not in page_bo and c['tk'] not in tk_bo:
                th[c['page'], c['tk']][0] += c['chi_ky'] or 0
                th[c['page'], c['tk']][1] += c['dt_ky'] or 0
        r['to_hop'] = [dict(page=k[0], tk=k[1], chi=v[0], dt=v[1], roas=_roas(*reversed(v)), tk_dat=k[1] in tk_dat)
                       for k, v in th.items() if v[0] >= ads.NGUONG['camp'] and v[1] / v[0] >= r['hoa_von']]
        r['to_hop'].sort(key=lambda t: (t['tk_dat'], t['roas']), reverse=True)
        if not r['to_hop'] and r['page_tot'] and r['tk_tot'] and th[r['page_tot'], r['tk_tot']][0] < ads.NGUONG['camp']:  # chạy chung đủ tiền mà lỗ thì không ghép
            r['to_hop'] = [dict(page=r['page_tot'], tk=r['tk_tot'], chi=0, dt=0, roas=None, tk_dat=r['tk_tot'] in tk_dat)]
        if r['to_hop'] or r['camp_win']:
            r['vai'] = 'chinh' if len(chon) < SO_CHINH else 'du_phong'
            chon.append(r)
        else:
            het.append((r, 'Chưa có Page và tài khoản nào vừa ra đơn vừa hoàn dưới mức cho phép'))
    loai = [dict(ma=r['ma'], ly_do=ld, dt_ky=r['dt_ky'], roas_ky=r['roas_ky'], roas3=r['roas3'], hoan=r['hoan']) for r, ld in het] + loai
    pw = [c for c in camp if c['loai'] == 'Postwin' and c['tk'] not in tk_bo and la_win(c)]
    pw.sort(key=lambda c: (c['hang'] in ('A', 'B'), c.get('diem') or 0), reverse=True)
    return dict(ma_chon=chon, ma_loai=loai, page=page, tk=tk, postwin=pw, hoan_cao=hoan_cao)


# ---------- Lập camp ----------
def ung_vien(r):
    """Các camp có thể lên cho một mã, tốt trước: nhân bản camp win rồi mới. Tối đa 2 tổ hợp Page + tài khoản, 4 camp."""
    to_hop, ra = [], []
    for c in r['camp_win']:
        k = (c['page'], c['tk'])
        if k not in to_hop and len(to_hop) == 2 or len(ra) == 2:
            continue
        if k not in to_hop:
            to_hop.append(k)
        ra.append(dict(ma=r['ma'], tk=c['tk'], page=c['page'], loai='ABO' if c['loai'] == 'ABO' else 'CBO', kieu='nb', camp_goc=c['camp'],
                       ngan_sach=min(NS_NB_CAO, max(NS_MOI, round(c['ngan_sach_tb'], -4))),
                       ly_do=f"Nhân bản camp {so_goc(c['camp']) or 'win'}: ROAS kỳ {_so(c['roas_ky'] or 0)}, {c['don_ky']} đơn, 3 ngày {_so(c['roas3'] or 0)}"))
    for t in r['to_hop']:
        if (t['page'], t['tk']) not in to_hop and len(to_hop) < 2:
            to_hop.append((t['page'], t['tk']))
    so = {(t['page'], t['tk']): t for t in r['to_hop']}
    moi = [dict(ma=r['ma'], tk=tk, page=page, loai='CBO', kieu='moi', camp_goc='', ngan_sach=NS_MOI,
                ly_do=f'{page} trên {tk}' + (f", ROAS kỳ {_so(so[page, tk]['roas'])}" if so.get((page, tk), {}).get('roas') else ': Page và tài khoản bán tốt nhất của mã, chưa đủ số khi chạy chung'))
           for page, tk in to_hop]
    ra += moi + [{**m, 'ly_do': m['ly_do'] + ', thử thêm bài khác'} for m in moi]
    if r.get('hoan') is not None and r.get('mau_nho'):
        for d in ra:
            d['ly_do'] += '. Hoàn mẫu nhỏ, theo dõi thêm'
    return ra[:MOI_MA[1]]


def chia(uv, con_tien, con_so, da_co=None):
    """uv: [(mã, [ứng viên])] mã tốt trước. Mỗi mã 2 camp trước, rồi thêm lượt 3, lượt 4 tới khi hết tiền hoặc đủ số."""
    da_co, ra = dict(da_co or {}), []
    vi = {ma: 0 for ma, _ in uv}
    for dich in range(MOI_MA[0], MOI_MA[1] + 1):
        for ma, ds in uv:
            can = ds[vi[ma]:vi[ma] + max(0, dich - da_co.get(ma, 0))]
            tong = sum(d['ngan_sach'] for d in can)
            if not can or len(can) > con_so or tong > con_tien:
                continue
            ra += can
            vi[ma] += len(can)
            da_co[ma] = da_co.get(ma, 0) + len(can)
            con_tien, con_so = con_tien - tong, con_so - len(can)
    if not ra and con_so > 0:  # tiền chỉ đủ một camp
        ra = next(([d] for _, ds in uv for d in ds[:1] if d['ngan_sach'] <= con_tien), [])
    thu_tu = {ma: i for i, (ma, _) in enumerate(uv)}
    return sorted(ra, key=lambda d: thu_tu[d['ma']])


def _dat_ten(s, ds, ngay):
    """Đánh số tiếp theo dãy số camp gần nhất của từng tài khoản (Postwin có dãy riêng)."""
    cuoi, nguoi = {}, {}
    for k, t in s.tt.items():
        n, o = so_goc(k[0]), (k[1], t['loai'] == 'Postwin')
        if n and (t['dau'], int(n)) > cuoi.get(o, ('', 0)):
            cuoi[o], nguoi[o] = (t['dau'], int(n)), _nguoi(k[0])
    dung = {k: v[1] for k, v in cuoi.items()}
    for r in s.db.execute("SELECT tk,loai,ten_camp FROM camp_ke_hoach WHERE ngay>=?", (s.nay,)):
        o = (r['tk'], r['loai'] == 'Postwin')
        if so_goc(r['ten_camp']):
            dung[o] = max(dung.get(o, 0), int(so_goc(r['ten_camp'])))
    for d in ds:
        o = (d['tk'], d['loai'] == 'Postwin')
        dung[o] = dung.get(o, 0) + 1
        d['ten_camp'] = ten_camp({**d, 'ngay': ngay}, dung[o], nguoi.get(o, ''))


def _ds(db, ngay):
    ds = rows(db.execute('SELECT * FROM camp_ke_hoach WHERE ngay=? ORDER BY du_phong,stt,id', (ngay,)))
    for r in ds:
        r['tt_ten'] = TT[r['tt']]
    return ds


def _tong(ds):
    return sum(r['ngan_sach'] for r in ds if not r['du_phong'])


def _chua_len(ds, chay):
    """Bỏ camp thuộc kế hoạch này đã lên và đã có số, để không tính tiền hai lần."""
    len_roi = {(_chuan_ten(r['ten_camp']), r['tk']) for r in ds if r['tt'] == 'da_len'}
    return [r for r in chay if (_chuan_ten(r['camp']), r['tk']) not in len_roi]


def _dang_chi(s, ds, chay=None):
    """Tiền camp cũ chạy tiếp; camp trong kế hoạch này đã lên và đã có số thì không tính hai lần."""
    return _du_kien(_chua_len(ds, s.dang_chay() if chay is None else chay))


def nguyen_tac(s, tran, dang_chi):
    ra = [f'Tổng chi một ngày không quá {tien(tran)} (trung bình 3 ngày cộng 20%). Camp đang chạy dự kiến tiêu {tien(dang_chi)} nếu làm đúng lệnh',
          'Mục tiêu dùng Tin nhắn mua hàng. Camp mới 250k mỗi ngày, Postwin 450k đến 500k',
          'Chi 250k chưa có đơn thì tắt. Dưới hòa vốn 2 ngày liền thì giảm 30% hoặc tắt',
          'Camp hạng A tăng 20% mỗi ngày, hạng B tăng 10%, không tăng quá 30%',
          f'Mã hoàn từ {ads.HOAN_LOAI}% trở lên: không lên camp mới, không nhân bản']
    nh = defaultdict(lambda: [0, 0, 0, 0])  # chi, doanh thu, số camp, camp có đơn
    tu = max(ads.NGAY_CO_ID, cong_ngay(s.ngay_du, -29))
    for k, ng in s.ngay_camp.items():
        r = _cong(ng, tu, s.ngay_du)
        if r['chi'] > 0:
            n = nh[loai_camp(k[0])]
            n[0] += r['chi']
            n[1] += r['dt']
            n[2] += 1
            n[3] += r['don'] > 0
    so = ', '.join(f'{l} ROAS {_so(nh[l][1] / nh[l][0])} ({nh[l][3]}/{nh[l][2]} camp ra đơn)' for l in LOAI if nh[l][0])
    return ra + ([f'Từ {ngay_vn(max(ads.NGAY_CO_ID, cong_ngay(s.ngay_du, -29)))}: {so}. Mặc định CBO, ABO chỉ khi camp gốc là ABO'] if so else [])


def _doc_ngay_kh(v):
    return doc_ngay(v, 'Ngày lên camp') if v else cong_ngay(core.hom_nay(), 1)


def ke_hoach(db, ngay, s=None, pt=None):
    s = s or So(db)
    ds = _ds(db, ngay)
    ra = dict(ngay=ngay, co_du_lieu=s.co, ngay_du=s.ngay_du, ds=ds, tong_ngan_sach=_tong(ds))
    if not s.co:
        return ra | dict(ma_chon=[], ma_loai=[], page=[], tk=[], tran_ngan_sach=0, dang_chi=0, con_lai=0, vuot_tran=False, nguyen_tac=[],
                         ghi_chu=['Chưa có số quảng cáo. Nạp số liệu trước rồi lập kế hoạch'])
    pt = pt or phan_tich(s)
    tran, dang = s.tran(), _dang_chi(s, ds)
    chinh = [r for r in pt['ma_chon'] if r['vai'] == 'chinh']
    ghi = []
    if s.cu:
        ghi.append(f'Số liệu mới đủ đến {ngay_vn(s.ngay_du)}, đã cũ. Nên nạp lại trước khi lên camp')
    if len(chinh) < SO_CHINH:
        ghi.append(f'Chỉ có {len(chinh)} mã đủ điều kiện, cần {SO_CHINH}. Không ép thêm mã yếu' if chinh else 'Không mã nào đủ điều kiện lên camp mới')
    n = sum(1 for r in ds if not r['du_phong'])
    if ds and n < IT_NHAT:
        ghi.append(f'Mới có {n} camp, ít hơn mức {IT_NHAT} đến {NHIEU_NHAT}, vì ' + (
            'ít mã đủ điều kiện' if sum(min(MOI_MA[1], len(ung_vien(r))) for r in chinh) <= n
            else f'chỉ còn {tien(max(0, tran - dang))} cho camp mới, phần còn lại camp đang chạy dùng'))
    vuot = ra['tong_ngan_sach'] + dang > tran
    if vuot and ds:
        ghi.append(f"Camp mới và camp đang chạy cộng lại {tien(ra['tong_ngan_sach'] + dang)}, vượt mức {tien(tran)}")
    return ra | dict(ma_chon=pt['ma_chon'], ma_loai=pt['ma_loai'], page=pt['page'], tk=pt['tk'], tran_ngan_sach=tran, dang_chi=dang,
                     con_lai=tran - dang - ra['tong_ngan_sach'], vuot_tran=vuot, nguyen_tac=nguyen_tac(s, tran, dang), ghi_chu=ghi)


def _ngan_sach(db):
    """{(camp, tk): ngân sách ngày đang đặt}. Đặt ở camp thì lấy ở camp, không thì cộng các nhóm."""
    return {(r[0], r[1]): r[2] or r[3] or None for r in db.execute(f"""SELECT camp,tk,SUM(CASE WHEN nhom_qc='' THEN ngan_sach END),
        SUM(CASE WHEN nhom_qc<>'' THEN ngan_sach END) FROM {nguon_so.NGAN} WHERE mess=1 GROUP BY camp,tk""")}


@route('GET', '/api/camp/quyet_dinh', quyen='ms_camp', nho_ca=True)
def api_quyet_dinh(x):
    """Màn "Tăng, tắt, lên camp": camp đang chạy đã xếp theo việc, cùng kế hoạch lên mới và trần chi của ngày đó."""
    db, ngay = x.db, _doc_ngay_kh(x.q.get('ngay'))
    s = So(db)
    kh = ke_hoach(db, ngay, s)
    if not s.co:
        return kh | dict(chay=[], tre=0, lap_cu=False)
    chay, ns = _chay_kem_da_lam(db, s), _ngan_sach(db)
    lay = ('camp', 'tk', 'page', 'ma', 'loai', 'tuoi', 'hanh_dong', 'pt', 'nhan_ban', 'hang', 'roas3', 'hoa_von', 'chi3', 'dt3', 'don3', 'hoan',
           'mau_nho', 'hoan_theo_ma', 'chi_homnay', 'don_homnay', 'da_lam', 'da_lam_lenh')
    qua, moc = cong_ngay(s.nay, -1), {}
    for k, (tu, den) in dict(nay=(s.nay, s.nay), qua=(qua, qua), ba=(s.tu3, s.den3), bay=ads.khoang(db, '7ngay')).items():
        moc[k] = dict(tu=tu, den=den, co=tu <= s.cuoi)  # co=False: chưa nạp số tới ngày này
    ds = []
    for r in chay:
        ng = s.ngay_camp.get((r['camp'], r['tk']), {})
        theo = {k: {c: v[c] for c in ('chi', 'dt', 'don', 'roas')} for k, v in ((k, _cong(ng, m['tu'], m['den'])) for k, m in moc.items())}
        dat = ns.get((r['camp'], r['tk']))
        goc = dat or r['ngan_sach_tb']
        ds.append({k: r.get(k) for k in lay} | viec(r, s.co_don_den >= s.nay) | dict(theo=theo, ngan_sach=goc, da_dat=bool(dat), ngan_sach_moi=int(round(goc * (100 + r['pt']) / 100, -4) if r['pt'] > -100 else 0)
                                                                                    if r['pt'] else goc))
    ds.sort(key=lambda r: (NHOM_VIEC.index(r['nhom']), r['hanh_dong'] != 'tat', not r['trien_vong'], -(r['chi3'] or 0)))
    nap = _nap_luc(db)
    return kh | dict(chay=ds, moc=moc, anh_qc=anh_qc.cua_ma(db), dang_chi_nay=round(sum(max(r['ngan_sach_tb'], NS_MOI) if r['moi_chay'] else r['ngan_sach_tb'] for r in _chua_len(kh['ds'], chay))),
                     tre=max(0, (core.dt.date.fromisoformat(s.nay) - core.dt.date.fromisoformat(s.ngay_du)).days - 1),
                     lap_cu=any(r['tt'] == 'de_xuat' and r['sua_luc'] < nap for r in kh['ds']))


@route('POST', '/api/camp/lap', quyen='ms_camp')
def api_lap(x):
    """Thay các dòng còn là đề xuất. Dòng đã duyệt, đã lên giữ nguyên và tính vào số camp, ngân sách."""
    db, ngay = x.db, _doc_ngay_kh(x.body.get('ngay'))
    if ngay < core.hom_nay():
        raise Loi('Ngày này đã qua, hãy chọn hôm nay hoặc ngày sau')
    s = So(db)
    if not s.co:
        raise Loi('Chưa có số quảng cáo. Hãy nạp số liệu trước')
    cu = _ds(db, ngay)
    if any(r['tt'] == 'de_xuat' for r in cu) and not x.body.get('lam_lai'):
        raise Loi('Ngày này đã có đề xuất. Lập lại sẽ thay các dòng chưa duyệt', 409)
    pt = phan_tich(s)
    id_cuoi = db.execute('SELECT coalesce(max(id),0) FROM camp_ke_hoach').fetchone()[0]  # không dùng lại id vừa xóa: màn đang mở ở máy khác sẽ sửa nhầm dòng
    db.execute("DELETE FROM camp_ke_hoach WHERE ngay=? AND tt='de_xuat'", (ngay,))
    giu = [r for r in cu if r['tt'] != 'de_xuat']
    chinh = [r for r in giu if not r['du_phong']]
    con = s.tran() - _dang_chi(s, giu) - _tong(giu)
    da_co, co_nb = defaultdict(int), {(r['camp_goc'], r['tk']) for r in giu if r['camp_goc']}
    for r in chinh:
        if r['loai'] != 'Postwin':
            da_co[r['ma']] += 1
    uv = [(r['ma'], [d for d in ung_vien(r) if (d['camp_goc'], d['tk']) not in co_nb]) for r in pt['ma_chon'] if r['vai'] == 'chinh']
    ds, so = [], max(0, NHIEU_NHAT - len(chinh))
    # một camp Postwin đang win thì nhân bản, chừa đủ tiền cho 2 camp của mỗi mã chính trước
    ma_chon = [r['ma'] for r in pt['ma_chon']]
    can = sum(d['ngan_sach'] for ma, v in uv for d in v[:max(0, MOI_MA[0] - da_co[ma])])
    pw = next((c for c in pt['postwin'] if set(c['cac_ma']) & set(ma_chon) and (c['camp'], c['tk']) not in co_nb), None)
    if pw and so and not any(r['loai'] == 'Postwin' for r in chinh):
        ns = min(NS_POSTWIN[1], max(NS_POSTWIN[0], round(pw['ngan_sach_tb'], -4)))
        if can + ns <= con:
            bo = sorted(set(pw['cac_ma']) & pt['hoan_cao'])
            ds.append(dict(ma=next(m for m in ma_chon if m in pw['cac_ma']), tk=pw['tk'], page=pw['page'], loai='Postwin', kieu='nb', camp_goc=pw['camp'],
                           ngan_sach=ns, ly_do=f"Nhân bản Postwin {so_goc(pw['camp'])}: ROAS kỳ {_so(pw['roas_ky'] or 0)}, {pw['don_ky']} đơn"
                           + (f". Bỏ nhóm {', '.join(bo)} khi nhân bản vì hoàn cao" if bo else '')))
    ds = chia(uv, con - _tong([d | dict(du_phong=0) for d in ds]), so - len(ds), da_co) + ds
    for d in ds:
        d['du_phong'] = 0
    for r in pt['ma_chon']:
        if r['vai'] == 'du_phong' and not any(g['ma'] == r['ma'] for g in giu):
            ds += [d | dict(du_phong=1, ly_do='Dự phòng. ' + d['ly_do']) for d in ung_vien(r)[:1]]
    _dat_ten(s, ds, ngay)
    stt = max((r['stt'] for r in giu), default=0)
    for i, d in enumerate(ds, 1):
        chen(db, 'camp_ke_hoach', d | dict(id=id_cuoi + i, ngay=ngay, stt=stt + i, muc_tieu=MUC_TIEU, tt='de_xuat', user_id=x.user['id'], sua_luc=core.bay_gio()))
    nhat_ky(db, x.user['id'], 'Lập kế hoạch camp', f'Ngày {ngay_vn(ngay)}: {len(ds)} camp, giữ {len(giu)} dòng đã duyệt')
    return ke_hoach(db, ngay, s, pt) | dict(them=len(ds), giu=len(giu), bo=len(cu) - len(giu))


# ---------- Sửa, duyệt, chép ----------
def _dong(db, id_):
    return one(db.execute('SELECT * FROM camp_ke_hoach WHERE id=?', (doc_int(id_, 'Mã dòng'),))) or _mat()


def _mat():
    raise Loi('Dòng này không còn, hãy tải lại', 409)


def _doc_cot(b):
    """Chỉ lấy cột người dùng gửi lên, đã kiểm."""
    d = {}
    if 'ma' in b:
        d['ma'] = chuan_ma(b['ma']) or _bao('Mã hàng chưa đúng')
    if 'tk' in b:
        d['tk'] = chuan_tk(chuoi(b['tk'], 80))
    if 'page' in b:
        d['page'] = chuan_page(chuoi(b['page'], 80))
    for c, ds, ten in (('loai', LOAI, 'Loại camp'), ('kieu', KIEU, 'Kiểu camp')):
        if c in b:
            d[c] = b[c] if b[c] in ds else _bao(f'{ten} chưa đúng')
    for c, dai in (('muc_tieu', 80), ('camp_goc', 200), ('ten_camp', 200), ('ly_do', 500)):
        if c in b:
            d[c] = ' '.join(chuoi(b[c], dai).split())
    if 'ngan_sach' in b:
        d['ngan_sach'] = doc_int(b['ngan_sach'], 'Ngân sách', 50_000, 10_000_000)
    if 'stt' in b:
        d['stt'] = doc_int(b['stt'], 'Số thứ tự', 1, 999)
    if 'du_phong' in b:
        d['du_phong'] = int(bool(b['du_phong']))
    return d


def _bao(chu):
    raise Loi(chu)


DUYET_LAI = {'ma': 'mã hàng', 'loai': 'loại camp', 'ngan_sach': 'ngân sách', 'tk': 'tài khoản', 'page': 'Page', 'camp_goc': 'camp gốc'}  # đổi một trong các mục này thì lời duyệt cũ không còn đúng


def khac_gi(cu, moi, muc=None):
    """[câu nói rõ từng mục phải duyệt lại đã đổi từ gì thành gì]."""
    o = lambda r, c: core.tien(r[c]) if c == 'ngan_sach' else r[c] or 'để trống'  # noqa: E731
    gon = {'tk': chuan_tk, 'page': chuan_page, 'camp_goc': lambda v: ' '.join(v.split())}  # hộp Sửa gửi lại mọi ô: cùng một tên mà khác cách viết thì không phải là đổi
    return [f'{ten} từ {o(cu, c)} thành {o(moi, c)}' for c, ten in (muc or DUYET_LAI).items() if moi[c] != cu[c] and (c not in gon or gon[c](moi[c]) != gon[c](cu[c]))]


def _doi_sau_duyet(cu, moi):
    """Câu nói rõ dòng đã đổi gì sau khi duyệt, '' nếu không phải duyệt lại."""
    doi = khac_gi(cu, moi)
    if not doi or cu['tt'] != 'duyet' and not cu['cho_lai']:
        return ''
    return (cu['cho_lai'] + '; ' if cu['cho_lai'] else 'Đã đổi sau khi duyệt: ')[:400] + ', '.join(doi)


@route('POST', '/api/camp/sua', quyen='ms_camp')
def api_sua(x):
    db, b = x.db, x.body
    d, id_ = _doc_cot(b), b.get('id')
    cu = _dong(db, id_) if id_ else None
    if cu and cu['tt'] == 'da_len':
        doi = {k for k, v in d.items() if v != cu[k]} - {'ten_camp', 'ngan_sach', 'ly_do'}
        if doi:
            raise Loi('Camp đã lên: chỉ sửa được tên, ngân sách, lý do')
    if not cu:
        ngay = _doc_ngay_kh(b.get('ngay'))
        if not d.get('ma'):
            raise Loi('Chưa chọn mã hàng')
        stt = db.execute('SELECT coalesce(max(stt),0)+1 FROM camp_ke_hoach WHERE ngay=?', (ngay,)).fetchone()[0]
        d = dict(ngay=ngay, stt=stt, tk='', page='', loai='CBO', kieu='moi', camp_goc='', ngan_sach=NS_MOI, muc_tieu=MUC_TIEU, ten_camp='', ly_do='Tự thêm') | d
    moi = (cu or {}) | d
    if not moi['tk'] or moi['page'] in ('', 'Chưa rõ') and moi['loai'] != 'Postwin':
        raise Loi('Chưa chọn tài khoản' if not moi['tk'] else 'Chưa chọn Page')
    if moi['kieu'] == 'nb' and not moi['camp_goc']:
        raise Loi('Nhân bản thì phải chọn camp gốc')
    if moi['kieu'] == 'moi':
        moi['camp_goc'] = d['camp_goc'] = ''
    # đổi mã, Page... mà không tự đặt tên thì tên đổi theo, giữ số đầu nếu vẫn tài khoản cũ
    khac = not cu or any(moi[c] != cu[c] for c in ('ma', 'tk', 'page', 'loai', 'kieu', 'camp_goc'))
    if khac and (not moi['ten_camp'] or cu and moi['ten_camp'] == cu['ten_camp']):
        if cu and moi['tk'] == cu['tk'] and (moi['loai'] == 'Postwin') == (cu['loai'] == 'Postwin'):
            d['ten_camp'] = ten_camp(moi, so_goc(cu['ten_camp']), _nguoi(cu['ten_camp']))
        else:
            s = So.__new__(So)
            s.db, s.nay, s.cuoi = db, core.hom_nay(), ''
            s._thong_tin_camp()
            _dat_ten(s, [moi], moi['ngay'])
            d['ten_camp'] = moi['ten_camp']
    d |= dict(user_id=x.user['id'], sua_luc=core.bay_gio())
    if cu and cu['tt'] != 'da_len' and (vi := _doi_sau_duyet(cu, moi | d)):
        d |= dict(tt='de_xuat', cho_lai=vi[:1000])
        if cu['tt'] == 'duyet':
            nhat_ky(db, x.user['id'], 'Kế hoạch camp: về chờ duyệt', f"{moi['ten_camp']}. {vi}")
    if cu:
        sua(db, 'camp_ke_hoach', cu['id'], d)
    else:
        id_ = chen(db, 'camp_ke_hoach', d)
    return dict(dong=_dong(db, id_), id=int(id_))


@route('POST', '/api/camp/xoa', quyen='ms_camp')
def api_xoa(x):
    r = _dong(x.db, x.body.get('id'))
    if r['tt'] == 'da_len':
        raise Loi('Camp này đã đánh dấu đã lên, bỏ đánh dấu trước khi xóa')
    x.db.execute('DELETE FROM camp_ke_hoach WHERE id=?', (r['id'],))
    return dict(ok=True)


def _khop_nhin(ds, thay):
    """thay: {mã dòng: các mục người bấm đang nhìn}. Có dòng đã đổi thì 409 kèm số mới, không dòng nào được duyệt."""
    if not isinstance(thay, dict):
        raise Loi('Số đang xem gửi lên chưa đúng. Tải lại rồi duyệt')
    muc, lech = DUYET_LAI, []
    for r in ds:
        t = thay.get(str(r['id']))
        if not isinstance(t, dict):
            raise Loi(f"Chưa rõ bạn đang xem số nào của \"{r['ten_camp'] or r['ma']}\". Tải lại rồi duyệt", 409)
        nhin = {c: doc_int(t[c], 'Ngân sách đang xem', 0) if c == 'ngan_sach' else chuoi(t[c], 300) for c in muc if c in t}
        if doi := khac_gi({**r, **nhin}, r, muc):
            lech.append(f"\"{r['ten_camp'] or r['ma']}\" đã đổi {', '.join(doi)}")
    if lech:
        raise Loi('. '.join(lech[:3]) + (f'. Còn {len(lech) - 3} dòng khác cũng đã đổi' if len(lech) > 3 else '') + '. Chưa duyệt dòng nào. Xem số mới rồi bấm lần nữa', 409)


@route('POST', '/api/camp/duyet', quyen='ms_camp')
def api_duyet(x):
    """Dòng dự phòng được duyệt thì thành camp chính, tính vào tổng ngân sách. thay: số người bấm đang nhìn, xem _khop_nhin; bỏ duyệt thì không cần khớp."""
    ids, tt = x.body.get('ids'), x.body.get('tt')
    if not isinstance(ids, list) or not 1 <= len(ids) <= 200:
        raise Loi('Chưa chọn camp nào')
    if tt not in TT:
        raise Loi('Trạng thái chưa đúng')
    luc = core.bay_gio()
    ds = [_dong(x.db, i) for i in ids]
    if 'thay' in x.body and tt != 'de_xuat':
        _khop_nhin(ds, x.body['thay'])
    for r in ds:
        d = dict(tt=tt, sua_luc=luc, cho_lai='', len_luc=(r['len_luc'] or luc) if tt == 'da_len' else '')
        sua(x.db, 'camp_ke_hoach', r['id'], d if tt == 'de_xuat' else d | dict(du_phong=0))
    nhat_ky(x.db, x.user['id'], 'Kế hoạch camp: ' + TT[tt], ', '.join(r['ten_camp'] for r in ds))
    return dict(so=len(ds))


@route('GET', '/api/camp/chep', quyen='ms_camp')
def api_chep(x):
    ngay = _doc_ngay_kh(x.q.get('ngay'))
    ds = [r for r in _ds(x.db, ngay) if not r['du_phong']]
    if not ds:
        raise Loi('Ngày này chưa có camp nào để chép')

    def o(v):  # tab, xuống dòng làm vỡ bảng; dấu = ở đầu bị Sheet hiểu là công thức
        v = ' '.join(str(v).split())
        return "'" + v if v[:1] in ('=', '+', '-', '@') else v
    bang = [['STT', 'Mã', 'Tài khoản', 'Page', 'Loại', 'Mục tiêu', 'Ngân sách/ngày', 'Kiểu', 'Camp gốc', 'Tên camp', 'Lý do']]
    bang += [[i, r['ma'], r['tk'], r['page'], r['loai'], r['muc_tieu'], f"{r['ngan_sach']:,}".replace(',', '.'),
              'Nhân bản' if r['kieu'] == 'nb' else 'Mới', r['camp_goc'], r['ten_camp'], r['ly_do']] for i, r in enumerate(ds, 1)]
    bang.append(['', 'Tổng', '', '', '', '', f'{_tong(ds):,}'.replace(',', '.'), f'{len(ds)} camp', '', '', ''])
    return dict(chu=f'Kế hoạch lên camp {ngay_vn(ngay)}\n' + '\n'.join('\t'.join(map(o, r)) for r in bang), so=len(ds))


# ---------- Camp đang chạy ----------
def _chay_kem_da_lam(db, s):
    """Camp đang chạy kèm lệnh và đã làm hay chưa. Ghi lại lệnh của hôm nay để sau này đo."""
    ds = s.dang_chay()
    if not s.cu:
        _luu_lenh(db, s, ds)
    da = {(r['camp'], r['tk']): r for r in db.execute('SELECT camp,tk,hanh_dong,da_lam FROM camp_lenh WHERE ngay=?', (s.nay,))}
    for r in ds:
        c = da.get((r['camp'], r['tk']))
        r['da_lam'] = bool(c and c['da_lam'])
        r['da_lam_lenh'] = c['hanh_dong'] if r['da_lam'] else ''
    return ds


def dem_viec(db):
    """Số camp theo từng nhóm việc, bằng đúng màn Tăng, tắt, lên camp, trừ camp đã đánh dấu Đã làm. Chỉ đọc. Chưa có số thì None."""
    s = So(db)
    if not s.co:
        return None
    da = {tuple(r) for r in db.execute('SELECT camp,tk FROM camp_lenh WHERE ngay=? AND da_lam=1', (s.nay,))}
    chay, nhom = s.dang_chay(), dict.fromkeys(NHOM_VIEC, 0)
    for r in chay:
        if (r['camp'], r['tk']) not in da:
            nhom[viec(r, s.co_don_den >= s.nay)['nhom']] += 1
    cho = db.execute("SELECT ngay,COUNT(*) FROM camp_ke_hoach WHERE ngay>=? AND tt='de_xuat' AND du_phong=0 GROUP BY ngay ORDER BY ngay LIMIT 1", (s.nay,)).fetchone()  # ngày gần nhất còn chờ: màn kế hoạch mở theo từng ngày
    return dict(chay=len(chay), da_lam=len(chay) - sum(nhom.values()), nhom=nhom, hoan_cao=sum(_hoan_cao(r) for r in chay), ngay_du=s.ngay_du, cu=s.cu,
                cho_duyet=cho[1] if cho else 0, cho_ngay=cho[0] if cho else '')


def _luu_lenh(db, s, ds):
    """Nhớ lệnh tăng, giảm, tắt của hôm nay để sau 3 ngày đo lại. Lệnh đã bấm làm thì không sửa nữa. Chưa đổi gì thì không ghi, để mở màn không chặn người khác."""
    cu = {(r['camp'], r['tk']): tuple(r)[2:] for r in db.execute('SELECT camp,tk,da_lam,hanh_dong,hang,ly_do,roas FROM camp_lenh WHERE ngay=?', (s.nay,))}
    lam = {k for k, v in cu.items() if v[0]}
    moi = {(r['camp'], r['tk']): (0, r['hanh_dong'], r['hang'], r['ly_do'], r['roas3']) for r in ds if r['hanh_dong'] in ('tang', 'giam', 'tat')}
    if {k: v for k, v in cu.items() if k not in lam} == {k: v for k, v in moi.items() if k not in lam}:
        return
    luc = core.bay_gio()
    core.ghi_kem(db, [('DELETE FROM camp_lenh WHERE ngay=? AND da_lam=0', (s.nay,)), *(
        ('INSERT INTO camp_lenh(ngay,camp,tk,hanh_dong,hang,ly_do,roas,luc) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(ngay,camp,tk) DO NOTHING',
         (s.nay, r['camp'], r['tk'], r['hanh_dong'], r['hang'], r['ly_do'], r['roas3'], luc)) for r in ds if r['hanh_dong'] in ('tang', 'giam', 'tat'))])


@route('POST', '/api/camp/da_lam', quyen='ms_camp')
def api_da_lam(x):
    db, b = x.db, x.body
    camp, tk, hd, lam = chuoi(b.get('camp'), 300), chuoi(b.get('tk'), 80), b.get('hanh_dong'), int(bool(b.get('da_lam', True)))
    if hd not in LENH:
        raise Loi('Lệnh chưa đúng')
    if not db.execute(f'SELECT 1 FROM {nguon_so.ADS} WHERE camp=? AND tk=? LIMIT 1', (camp, tk)).fetchone():
        raise Loi('Không thấy camp này trong số liệu, hãy tải lại', 409)
    ghi_da_lam(db, camp, tk, hd, lam, x.user['id'])
    return dict(ok=True)


def ghi_da_lam(db, camp, tk, hd, lam, uid):
    db.execute("""INSERT INTO camp_lenh(ngay,camp,tk,hanh_dong,da_lam,user_id,luc) VALUES(?,?,?,?,?,?,?) ON CONFLICT(ngay,camp,tk)
                  DO UPDATE SET hanh_dong=excluded.hanh_dong,da_lam=excluded.da_lam,user_id=excluded.user_id,luc=excluded.luc""",
               (core.hom_nay(), camp, tk, hd, lam, uid, core.bay_gio()))


def _cong(ng, tu, den):
    """Cộng một camp từ ngày tu đến den."""
    v = [r for n, r in ng.items() if tu <= n <= den]
    chi, dt = sum(r['chi'] for r in v), sum(r['dt'] for r in v)
    return dict(chi=chi, dt=dt, don=sum(r['don'] for r in v), roas=_roas(dt, chi))
