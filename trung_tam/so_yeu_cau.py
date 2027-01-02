"""Sổ yêu cầu (màn #so-yeu-cau): mỗi câu lệnh chủ dự án giao cho Claude là một dòng, kèm Kết quả thực hiện, Vấn đề gặp phải, Giải pháp tối ưu, nguồn tham chiếu.

Dữ liệu là các tệp trung_tam/nhat_ky_yeu_cau/<ngày>-<phiên>.json, mỗi phiên một tệp nên nhiều phiên ghi cùng lúc không trùng chỗ. Tệp đi theo gói mã, lên cùng bản mới.
Cách ghi: trung_tam/nhat_ky_yeu_cau/DOC.md. Chỉ người trong NGUOI_XEM được đọc, Chủ hệ thống khác cũng không."""
import collections
import datetime as dt
import functools
import json
import logging
import os
import re

from . import nen, phieu_lenh, so_loi, trao_doi
from .nen import Loi, chuoi, lui_ngay, hom_nay, route, so_nguyen

NOI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nhat_ky_yeu_cau')
NGUOI_XEM = ('quyetthang',)  # tên đăng nhập; đổi sang kiểu email thì phần trước @ vẫn khớp
KIEU = {'yeu_cau': 'Yêu cầu', 'hoi': 'Câu hỏi', 'tu_hoc': 'Claude tự học'}
TT = {'xong': 'Xong', 'cho_len': 'Chờ lên bản', 'dang': 'Đang làm', 'cho_ban': 'Chờ bạn', 'vuong': 'Đang vướng'}
NHOM = {'tinh_nang': 'Tính năng', 'sua_loi': 'Sửa lỗi', 'golive': 'Đưa lên Golive', 'cong_cu': 'Công cụ, kho mã', 'kiem': 'Kiểm thử', 'tu_van': 'Tư vấn, giải thích'}
LOAI_VD = {'': 'Không có', 'quyen': 'Thiếu quyền', 'loi': 'Lỗi phần mềm', 'kiem': 'Bài kiểm sai', 'gioi_han': 'Giới hạn công cụ', 'hieu': 'Hiểu chưa đúng', 'cho': 'Phải chờ'}
NGUON = {'claude': 'Chat Claude', 'doc': 'Tài liệu', 'slack': 'Slack', 'crm': 'Chat CRM', 'tu_tim': 'Claude tự tìm', 'khac': 'Nơi khác'}
BAT_BUOC = ('id', 'luc', 'phien', 'kieu', 'nguon', 'nguon_ten', 'nhom', 'tt', 'hoi', 'ket_qua', 'van_de', 'giai_phap')
CHU = {'hoi': 2000, 'ket_qua': 1500, 'van_de': 1000, 'giai_phap': 1000}
MOI_TOI_DA = 100
# Báo cáo của người làm (chủ dự án yêu cầu 30/12/2026). Từ mốc này, việc xong phải có đủ tk, phat_sinh, bai_hoc; dòng cũ thì có hay không cũng được
PHIEU_TU = '2027-01-02T00:00'  # từ giờ này, tính năng và sửa lỗi phải có phiếu lệnh chuẩn trước khi làm (phieu_lenh.py)
BAO_CAO_TU, TK = '2026-12-31T00:00', {'qt': 'Tài khoản chính', 'lc': 'Tài khoản thứ hai', 'th': 'Tài khoản thứ ba'}
BAO_CAO = {'phat_sinh': 1000, 'bai_hoc': 1000}
AGENT = ('phan-tich-nghiep-vu', 'trai-nghiem', 'kien-truc', 'thiet-ke', 'lap-trinh-may', 'lap-trinh-man', 'kiem-thu', 'bao-mat', 'dua-len', 'dieu-phoi', 'pho-xay-dung', 'pho-chat-luong', 'so-cuu', 'canh-han-muc')
BUOC_LEN = re.compile(r'golive|trang chính|đưa lên|vào main|^gộp|và gộp|lên bản|duyệt|cho gộp|github đạt', re.I)
GIO = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d')


def _khong_dau(s):
    return trao_doi.bo_dau(s.lower())


def loi_dong(d):
    """Câu nói dòng này sai chỗ nào, '' nếu đúng. Dùng khi đọc và trong bài kiểm, để không dòng nào thiếu cột."""
    if not isinstance(d, dict):
        return 'không phải một dòng'
    if thieu := [k for k in BAT_BUOC if not isinstance(d.get(k), str) or not d[k].strip()]:
        return 'thiếu ' + ', '.join(thieu)
    if not GIO.fullmatch(d['luc']) or not re.fullmatch(r'[a-z0-9-]{3,40}', d['id']):
        return 'sai kiểu giờ hoặc mã'
    for k, ds in (('kieu', KIEU), ('nguon', NGUON), ('nhom', NHOM), ('tt', TT), ('loai_vd', LOAI_VD)):
        if d.get(k, '') not in ds:
            return f'{k} lạ: {d.get(k)}'
    if dai := [k for k, n in CHU.items() if len(d[k]) > n]:
        return 'dài quá: ' + ', '.join(dai)
    if not isinstance(d.get('ban', ''), str) or not isinstance(d.get('ma', ''), str):
        return 'ban, ma phải là chữ'
    xong, buoc = d.get('xong_luc', ''), d.get('tien_trinh')
    if (d['tt'] == 'xong') != bool(xong) or xong and (not isinstance(xong, str) or not GIO.fullmatch(xong) or xong < d['luc']):
        return 'việc xong phải có xong_luc, không trước lúc giao; việc chưa xong thì không ghi'
    if not isinstance(buoc, list) or not buoc or any(not isinstance(b, dict) or not isinstance(b.get('ten'), str) or not b['ten'] or b.get('luc') and not GIO.fullmatch(str(b['luc'])) for b in buoc):
        return 'tien_trinh phải là [{ten, luc}], bước chưa làm thì luc để trống'
    if any(not isinstance(ai, list) or any(a not in AGENT for a in ai) for b in buoc for ai in [[b['ai']] if isinstance(b.get('ai'), str) else b.get('ai', [])]):
        return 'ai của một bước phải là mã agent hoặc danh sách mã agent'
    if (d['tt'] == 'xong') != all(b.get('luc') for b in buoc):
        return 'việc xong thì mọi bước có giờ, việc chưa xong thì còn bước chưa làm'
    if not re.match(r'https://|$', d.get('nguon_link', '')):
        return 'nguon_link phải là https'
    tc = d.get('tham_chieu', [])
    if not isinstance(tc, list) or any(not isinstance(t, dict) or not isinstance(t.get('ten'), str) or not t['ten'] or not re.match(r'https://|$', t.get('link', '')) for t in tc):
        return 'tham_chieu phải là [{ten, link https}]'
    if not isinstance(d.get('duyet', []), list) or any(not re.fullmatch(r'YC-\d{1,9}', str(m)) for m in d.get('duyet', [])):
        return 'duyet phải là danh sách mã YC-<số>'
    if sai := _loi_bao_cao(d):
        return sai
    return 'tự học phải có nguồn tham chiếu' if d['kieu'] == 'tu_hoc' and not tc else ''


DO = {'moi', 'lai', 'ra', 'luot', 'agent'}  # số đo của phiên, lấy từ ban-cat/do_token.py --phien. Máy không đo được thì bỏ trống


def _loi_bao_cao(d):
    if 'do' in d and (not isinstance(d['do'], dict) or set(d['do']) != DO or any(type(v) is not int or v < 0 for v in d['do'].values())):
        return 'do phải là {moi, lai, ra, luot, agent}, đều là số nguyên không âm, chép từ do_token.py --phien'
    if d.get('tk', '') not in ('', *TK):
        return 'tk phải là qt, lc hoặc th'
    if any(not isinstance(d.get(k, ''), str) or len(d.get(k, '')) > n for k, n in BAO_CAO.items()):
        return 'phat_sinh, bai_hoc phải là chữ, tối đa 1000'
    ag = d.get('agent', [])
    if not isinstance(ag, list) or any(not isinstance(a, dict) or a.get('ma') not in AGENT or any(not isinstance(a.get(k), str) or not a[k].strip() or len(a[k]) > 500 for k in ('viec', 'ket_qua')) for a in ag):
        return 'agent phải là [{ma: tên agent, viec, ket_qua}]'
    if d['luc'] >= BAO_CAO_TU and d['kieu'] == 'yeu_cau' and d['tt'] in ('xong', 'cho_len') and (thieu := [k for k in ('tk', *BAO_CAO) if not str(d.get(k, '')).strip()]):
        return 'việc xong phải có báo cáo, thiếu ' + ', '.join(thieu)
    if 'phieu' in d or d['luc'] >= PHIEU_TU and d['kieu'] == 'yeu_cau' and d['nhom'] in ('tinh_nang', 'sua_loi') and d['tt'] != 'cho_ban':
        return phieu_lenh.loi(d['phieu']) if 'phieu' in d else 'thiếu phieu: chạy ban-cat/phieu_lenh.py rồi điền đủ trước khi viết mã'
    return ''


def tai_khoan(d):
    """Ai làm dòng này: đọc ở trường tk; dòng cũ thì suy từ mã dòng, tên nhánh, tên phiên. Không rõ thì '', không đoán."""
    if d.get('tk'):
        return d['tk']
    for v, mau in ((d['id'], r'(qt|lc|th)-'), (d.get('ma', ''), r'viec/(qt|lc|th)-'), (d['phien'], r'.*(?:tài khoản |, )(qt|lc|th)\b')):
        if m := re.match(mau, v or ''):
            return m[1]
    return ''


@functools.lru_cache(1)
def doc():
    """Mọi dòng, mới nhất trước. Tệp chỉ đổi khi lên bản mới (phần mềm mở lại) nên đọc một lần là đủ."""
    kq, da = [], set()
    for ten in sorted(os.listdir(NOI)) if os.path.isdir(NOI) else []:
        if not ten.endswith('.json'):
            continue
        try:
            with open(os.path.join(NOI, ten), encoding='utf-8') as f:
                ds = json.load(f)
        except (OSError, ValueError):
            logging.warning('Sổ yêu cầu: không đọc được %s', ten)
            continue
        for d in ds if isinstance(ds, list) else []:
            if (sai := loi_dong(d)) or d['id'] in da:
                logging.warning('Sổ yêu cầu: bỏ một dòng trong %s, %s', ten, sai or 'trùng mã')
                continue
            da.add(d['id'])
            kq.append({'loai_vd': '', 'xong_luc': '', 'nguon_link': '', 'ban': '', 'ma': '', 'tham_chieu': [], **d, '_tim': _khong_dau(' '.join(d[k] for k in (*CHU, 'phien', 'nguon_ten')) + ' ' + d.get('ban', ''))})
    return sorted(kq, key=lambda d: (d['luc'], d['id']), reverse=True)


def ai_xem():
    """Tên những người mở được phần này lúc này, để lời từ chối chỉ đúng người cần hỏi."""
    return [r['ten'] for r in nen.db().execute("SELECT id,ten,ten_dang_nhap,vai_he_thong FROM tai_khoan WHERE hoat_dong=1 AND vai_he_thong='chu' ORDER BY id") if duoc_xem(r)]


def duoc_xem(u):
    return bool(u) and u['vai_he_thong'] == 'chu' and u['ten_dang_nhap'].lower().partition('@')[0] in NGUOI_XEM


def _phut(d):
    return round((dt.datetime.fromisoformat(d['xong_luc']) - dt.datetime.fromisoformat(d['luc'])).total_seconds() / 60)


def la_buoc_len(ten):
    """Bước chỉ là đưa bản lên (gộp, duyệt, lên trang chính). Bước khác như thử thật, kiểm độc lập, cấu hình máy thì lên bản xong vẫn còn phải làm."""
    return bool(BUOC_LEN.search(ten))


def da_len(d):
    """Dòng chờ lên đi cùng gói với phần mã của nó, nên đọc được nó trên máy chủ (có mã bản) nghĩa là mã đã lên.
    Chỉ còn bước lên bản thì là Xong. Còn việc khác thì vẫn là Đang làm, để màn không báo xong khi chưa xong."""
    if d['tt'] != 'cho_len' or not so_loi.BAN:
        return d
    con = any(not b.get('luc') and not la_buoc_len(b['ten']) for b in d['tien_trinh'])
    return {**d, 'tt': 'dang' if con else 'xong', 'tien_trinh': [{**b, 'xong': 1} if not con or la_buoc_len(b['ten']) else b for b in d['tien_trinh']]}


def thong_ke(ds, nay):
    """Số cho phần báo cáo. ds đã lọc theo kỳ nhưng chưa lọc theo trạng thái, để bấm ô nào số cũng khớp."""
    dem = lambda k, ten: [{'khoa': m, 'ten': t, 'so': n} for m, t in ten.items() if (n := sum(d[k] == m for d in ds))]  # noqa: E731
    ngay = collections.Counter(d['luc'][:10] for d in ds)
    viec = [d for d in ds if d['kieu'] != 'tu_hoc']
    lau = sorted(_phut(d) for d in viec if d['xong_luc'])
    return {'tong': len(ds), 'viec': len(viec), 'xong': sum(d['tt'] == 'xong' for d in viec), 'phut': lau[len(lau) // 2] if lau else None, 'co_vd': sum(bool(d['loai_vd']) for d in ds),
            'tt': dem('tt', TT), 'kieu': dem('kieu', KIEU), 'nguon': dem('nguon', NGUON), 'nhom': sorted(dem('nhom', NHOM), key=lambda r: -r['so']),
            'loai_vd': sorted((r for r in dem('loai_vd', LOAI_VD) if r['khoa']), key=lambda r: -r['so']),
            'ngay': [{'ngay': n, 'so': ngay[n]} for i in range(13, -1, -1) if (n := lui_ngay(i, nay)[:10])]}


def da_chuyen(ds):
    """Số yêu cầu Chờ bạn trong ds mà Phòng Claude, Lộ trình không đếm nữa vì câu hỏi đã nằm ở Duyệt việc."""
    from . import lo_trinh  # tệp đó đọc sổ ở đây
    con = {d['ma'] for d in lo_trinh._mo() if d['noi'] == 'so'}
    return sum(d['tt'] == 'cho_ban' and d['kieu'] == 'yeu_cau' and d['id'] not in con for d in ds)


def loc(ds, q):
    """Lọc theo loại, trạng thái, nhóm việc, loại vấn đề ('co' = có vấn đề) và chữ tìm không dấu."""
    tim = _khong_dau(q.get('tim', '')).split()
    return [d for d in ds if all(not q.get(k) or d[k] == q[k] or k == 'loai_vd' and q[k] == 'co' and d[k] for k in ('kieu', 'nguon', 'tt', 'nhom', 'loai_vd')) and all(t in d['_tim'] for t in tim)]


def nguoi(d, u):
    """Người yêu cầu của một dòng, để hiện ảnh đại diện. Yêu cầu trong tài liệu nằm ở thẻ mang tên ai thì là của người đó, còn lại là của người giao việc u."""
    if d['kieu'] == 'tu_hoc' or d['nguon'] == 'tu_tim':
        return {'ten': 'Claude', 'may': 1}
    if d['nguon'] == 'doc' and (m := re.search(r'thẻ (\w+)$', d['nguon_ten'])):
        return {'ten': m[1]}
    return {'ten': u.get('ten', ''), 'anh': u.get('anh', ''), 'gioi': u.get('gioi', '')}


def _ngay(v, ten):
    if v and not re.fullmatch(r'\d{4}-\d\d-\d\d', v):
        raise Loi(f'{ten} chưa đúng')
    return v or ''


@route('GET', '/tt/api/so-yeu-cau', vai=('chu',))
def xem(x):
    """?tu=&den=&kieu=&nguon=&tt=&nhom=&loai_vd=&tim=&ma=&trang=&moi= -> {ds, tong, trang, moi, tk, ten}. ma: chỉ lấy đúng dòng đó, bỏ qua các bộ lọc khác. """
    if not duoc_xem(x.user):
        raise Loi('Màn này chỉ dành cho người giao việc cho Claude', 403)
    tu, den = _ngay(x.q.get('tu'), 'Từ ngày'), _ngay(x.q.get('den'), 'Đến ngày')
    q = {k: chuoi(x.q.get(k) or '', 80) for k in ('kieu', 'nguon', 'tt', 'nhom', 'loai_vd', 'tim')}
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or 20, 'Số dòng')
    if trang < 1 or not 1 <= moi <= MOI_TOI_DA:
        raise Loi('Trang hoặc số dòng chưa đúng')
    ky = [da_len(d) for d in doc() if (not tu or d['luc'][:10] >= tu) and (not den or d['luc'][:10] <= den)]
    ma = chuoi(x.q.get('ma') or '', 40)
    ds = [d for d in map(da_len, doc()) if d['id'] == ma] if ma else loc(ky, q)
    from . import yc_anh  # tệp đó dùng lại quyền xem ở đây
    trang_nay = ds[(trang - 1) * moi:trang * moi]
    anh = yc_anh.cho_so(trang_nay)
    return {'ds': [{**{k: v for k, v in d.items() if k != '_tim'}, 'nguoi': nguoi(d, x.user), 'anh': anh[d['id']]} for d in trang_nay], 'tong': len(ds), 'trang': trang, 'moi': moi,
            'tk': thong_ke(ky, hom_nay()) | {'da_chuyen': da_chuyen(ky)}, 'ten': {'kieu': KIEU, 'nguon': NGUON, 'tt': TT, 'nhom': NHOM, 'loai_vd': LOAI_VD}}
