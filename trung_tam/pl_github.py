"""Luồng vận hành trên GitHub: tài khoản nào vừa đẩy gì lên, GitHub kiểm tới đâu, phần nào đã vào bản chính, máy chủ đã nhận bản nào (thẻ của Phòng phát triển hệ thống).

Chỉ đọc phần ai cũng xem được của kho mã, không cần khóa, không gửi gì đi. Có người mở màn thì đọc danh sách nhánh 15 giây một lần (không tính lượt); không ai mở thì 5 phút một lần.
Lượt kiểm và so nhánh thì tính lượt: GitHub cho 60 lượt một giờ khi không có khóa, ở đây tự giữ dưới TRAN_LUOT và lấy lượt ở sổ chung gh_luot.py để chừa phần cho pl_git.py."""
import datetime as dt
import hashlib
import json
import logging
import re
import threading
import time

from . import cau_hinh, chi_phi_dem, gh_luot, goi_thue, len_ban, nen, phong_claude as P, so_loi, so_yeu_cau as S, tai_ngoai
from .nen import bay_gio, ghi, route
from .pl_dau_vao import _quyen

NHANH_GIAY, THUA_GIAY, CON_XEM = 15, 300, 40  # đọc khi có người xem; khi không ai xem; im quá chừng này giây là hết người xem
CACH_KIEM, CACH_KIEM_YEN = 120, 900  # hỏi lượt kiểm: khi đang có gì chạy hay vừa đẩy; khi yên
TRAN_LUOT, SO_NHANH = 24, 3  # lượt tính tiền mỗi giờ; số nhánh so với bản chính mỗi lần đọc
BO, GOP_HIEN, GIU_CHAY, TOI_DA = 3, 1, 60, 18  # ngày còn hiện nhánh chưa gộp; đã gộp; số lượt kiểm giữ lại; số nhánh vẽ
KHOA, MAY = 'pl_github', ('github.com',)  # gồm cả api.github.com
REF = re.compile(rb'([0-9a-f]{40}) refs/(?:heads/(main|viec/[a-z]{2}-[a-z0-9-]{1,60})|kiem/([0-9a-f]{40}))\n')
HONG = ('failure', 'timed_out', 'startup_failure')
TK = {'qt': 'Tài khoản chính', 'lc': 'Tài khoản thứ hai', 'th': 'Tài khoản thứ ba'}

_khoa, _luot, _xem, _hoi_kiem, _nghi = threading.Lock(), [], [-1e9], [-1e9], [-1e9]  # giờ các lượt đã tính; lần cuối có người xem; lần cuối hỏi lượt kiểm; GitHub bảo hết lượt thì nghỉ tới lúc này


def TAI(url):  # bài kiểm thay hàm này
    return tai_ngoai.lay(url, MAY, tran=6_000_000, han=20)[0]


def _tinh(url):
    """Một lượt có tính. Hết phần của giờ này, hay GitHub bảo hết lượt, thì trả None: danh sách nhánh vẫn đọc tiếp."""
    nay = time.monotonic()
    _luot[:] = [t for t in _luot if nay - t < 3600]
    if len(_luot) >= TRAN_LUOT or nay < _nghi[0] or not gh_luot.xin():
        return None
    _luot.append(nay)
    try:
        return json.loads(TAI(url))
    except tai_ngoai.Hong as e:
        if '(mã 403)' not in str(e) and '(mã 429)' not in str(e):
            raise
        _nghi[0] = nay + 900
        return None


def _gio(v):
    return dt.datetime.fromisoformat(v.replace('Z', '+00:00')).astimezone().replace(tzinfo=None).isoformat(timespec='seconds')


def da_biet():
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (KHOA,)).fetchone()
    return json.loads(r[0]) if r else {'ref': {}, 'thay': {}, 'du': [], 'chay': {}, 'so': {}, 'luc': '', 'loi': ''}


def _luot_kiem(c):
    """Một lượt GitHub kiểm một nhánh việc hoặc bản chính. None: nhánh lạ, lượt chạy theo lịch, lượt bị hủy, bỏ qua."""
    ten = str(c['head_branch'])
    if ten != 'main' and not re.fullmatch(r'viec/[a-z]{2}-[a-z0-9-]{1,60}', ten) or c['event'] != 'push' or c['conclusion'] in ('cancelled', 'skipped'):
        return None
    kq = 'dang' if c['status'] != 'completed' else 'dat' if c['conclusion'] == 'success' else 'hong' if c['conclusion'] in HONG else 'bo'
    return {'nhanh': ten, 'sha': c['head_sha'], 'kq': kq, 'chu': ' '.join(str(c.get('display_title') or '').split())[:120], 'tu': _gio(c['created_at']), 'xong': '' if kq == 'dang' else _gio(c['updated_at'])}


def _dem(ds, trang, lui=False):
    """Đưa một trang lượt kiểm vào sổ đếm theo tháng. Lượt ở bản chính chỉ dùng lại kết quả của nhánh nên không đếm."""
    if not ds and not lui:
        return
    gio = sorted(_gio(c['created_at']) for c in ds) or [chi_phi_dem.DAU]
    v = [(str(c['id']), k) for c in ds if (k := _luot_kiem(c))]
    chi_phi_dem.nhan([(i, k['tu'], k['kq']) for i, k in v if k['kq'] in ('dat', 'hong') and k['nhanh'] != 'main'], gio[0], gio[-1], len(ds) < trang, lui)


def _lui_kiem(kho):
    """Đọc lùi lượt kiểm cũ, mỗi lần một trang, tới đầu tháng Sổ yêu cầu bắt đầu ghi: báo cáo chi phí mới đếm đủ tháng."""
    tu = chi_phi_dem.can_lui(S.doc()[-1]['luc'][:7] + '-01T00:00:00' if S.doc() else nen.hom_nay()[:7] + '-01T00:00:00')
    if tu:
        moc = dt.datetime.fromisoformat(tu).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        try:
            r = _tinh(f'https://api.github.com/repos/{kho}/actions/runs?per_page=100&created=%3C%3D{moc}')
            if r is not None:
                _dem(r['workflow_runs'], 100, lui=True)
        except (tai_ngoai.Hong, ValueError, KeyError, TypeError, AttributeError) as e:  # lượt cũ chưa lấy được thì lần sau lấy tiếp, màn Luồng GitHub vẫn đúng
            logging.warning('Đọc lùi lượt kiểm: %s %s', type(e).__name__, e)


def _doc_kiem(kho, s):
    r = _tinh(f'https://api.github.com/repos/{kho}/actions/runs?per_page=30')
    if r is None:
        return
    for c in r['workflow_runs']:
        v = _luot_kiem(c)
        if v:
            s['chay'][str(c['id'])] = v
        else:
            s['chay'].pop(str(c['id']), None)
    _dem(r['workflow_runs'], 30)
    s['kiem_luc'] = bay_gio()
    s['chay'] = dict(sorted(s['chay'].items(), key=lambda r: r[1]['tu'], reverse=True)[:GIU_CHAY])


def _so_nhanh(kho, s):
    """Nhánh hơn, kém bản chính mấy phần. Đã gộp thì mãi là đã gộp, khỏi hỏi lại."""
    main, can = s['ref']['main'], []
    for ten, n in _nhanh(s).items():
        cu = s['so'].get(ten)
        if n['sha'] == main:
            s['so'][ten] = {'sha': main, 'main': main, 'hon': 0, 'kem': 0}
        elif not cu or cu['sha'] != n['sha'] or cu['hon'] and cu['main'] != main:
            can.append((n['luc'], ten, n['sha']))
    for _, ten, sha in sorted(can, reverse=True)[:SO_NHANH]:
        r = _tinh(f'https://api.github.com/repos/{kho}/compare/main...{ten}?per_page=1')
        if r is None:
            return
        s['so'][ten] = {'sha': sha, 'main': main, 'hon': int(r['ahead_by']), 'kem': int(r['behind_by'])}


def _nhanh(s):
    """{tên: {sha, luc, chu, kq}} của các nhánh còn thời sự. Giờ đẩy lấy từ lượt kiểm; chưa có lượt nào thì lấy lúc CRM thấy nhánh đổi."""
    ra, moc = {}, nen.lui_ngay(BO)
    cuoi = {}
    for c in s['chay'].values():  # mới nhất đứng trước
        cuoi.setdefault((c['nhanh'], c['sha']), c)
    for ten, sha in s['ref'].items():
        if ten == 'main':
            continue
        c = cuoi.get((ten, sha))
        luc = c['tu'] if c else s['thay'].get(ten, '')
        if luc >= moc:
            ra[ten] = {'sha': sha, 'luc': luc, 'chu': c['chu'] if c else '', 'kq': 'dat' if sha in s['du'] else c['kq'] if c else ''}
    return ra


def mot_lan():
    """Đọc một lần. Hỏng giữa chừng thì giữ phần đã biết và nói rõ là hỏng."""
    with _khoa:
        s, kho = da_biet(), cau_hinh.lay('kho_ma').removeprefix('https://github.com/')
        truoc, loi = json.dumps([s[k] for k in ('ref', 'thay', 'du', 'chay', 'so')]), ''
        try:
            co, du = {}, []
            for sha, ten, k in REF.findall(TAI(f'https://github.com/{kho}.git/info/refs?service=git-upload-pack')):
                if ten:
                    co[ten.decode()] = sha.decode()
                else:
                    du.append(k.decode())
            if 'main' not in co:
                raise ValueError('Không thấy bản chính')
            moi = [t for t, sha in co.items() if s['ref'].get(t) != sha]
            if s['ref']:  # lần đọc đầu thì chưa biết cái nào vừa đổi
                s['thay'].update(dict.fromkeys(moi, bay_gio()))
            s['ref'], s['thay'], s['so'] = co, {t: v for t, v in s['thay'].items() if t in co}, {t: v for t, v in s['so'].items() if t in co}
            s['du'] = [k for k in du if k in set(co.values())]
            cho = CACH_KIEM if any(c['kq'] == 'dang' for c in s['chay'].values()) or any(t > nen.lui_ngay(1 / 96) for t in s['thay'].values()) else CACH_KIEM_YEN
            if moi and time.monotonic() - _hoi_kiem[0] > 20 or time.monotonic() - _hoi_kiem[0] >= cho:
                _hoi_kiem[0] = time.monotonic()
                _doc_kiem(kho, s)
                _lui_kiem(kho)
            _so_nhanh(kho, s)
        except (tai_ngoai.Hong, nen.Loi, ValueError, KeyError, TypeError, AttributeError) as e:
            loi = f'Chưa đọc được GitHub: {e}'[:200] if isinstance(e, tai_ngoai.Hong) else 'GitHub trả về dữ liệu lạ'
            logging.warning('Đọc luồng GitHub: %s %s', type(e).__name__, e)
        if not loi:
            s['luc'] = bay_gio()
        if loi != s['loi'] or not loi or truoc != json.dumps([s[k] for k in ('ref', 'thay', 'du', 'chay', 'so')]):
            s['loi'] = loi
            with ghi() as d:
                d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA, json.dumps(s, ensure_ascii=False)))
        nen.nha()
        return not loi


def _vua(s, ds_ban):
    """Việc xảy ra trong 3 ngày, mới trước. tu, den: hai đầu đoạn đường đi trên hình."""
    ra, co = [], {(c['nhanh'], c['sha']) for c in s['chay'].values()}
    for c in s['chay'].values():
        chinh, ten = c['nhanh'] == 'main', c['nhanh'].removeprefix('viec/')
        o = 'chinh' if chinh else 'n:' + ten
        ra.append({'luc': c['tu'], 'loai': 'ghep' if chinh else 'day', 'nhanh': ten, 'chu': c['chu'], 'tu': 'kiem' if chinh else 'tk:' + ten[:2], 'den': o})
        if c['kq'] in ('dat', 'hong') and not chinh:  # lượt ở bản chính chỉ dùng lại kết quả của nhánh
            ra.append({'luc': c['xong'], 'loai': c['kq'], 'nhanh': ten, 'chu': c['chu'], 'tu': o, 'den': 'kiem'})
    for t, luc in s['thay'].items():
        if (t, s['ref'][t]) not in co:
            ten = t.removeprefix('viec/')
            ra.append({'luc': luc, 'loai': 'ghep' if t == 'main' else 'day', 'nhanh': ten, 'chu': '', 'tu': 'kiem' if t == 'main' else 'tk:' + ten[:2], 'den': 'chinh' if t == 'main' else 'n:' + ten})
    ra += [{'luc': b['luc'], 'loai': 'len', 'nhanh': '', 'chu': f"Bản {b['so']}: {b['tom']}"[:120], 'tu': 'chinh', 'den': 'may'} for b in ds_ban[:10] if b['luc']]
    moc = nen.lui_ngay(BO)
    return sorted((r for r in ra if r['luc'] >= moc), key=lambda r: r['luc'], reverse=True)[:60]


def tong():
    s, ds_ban = da_biet(), P.cac_ban()
    (gl, vuong), nh, hom = P.golive_nay(ds_ban), _nhanh(s), nen.lui_ngay(GOP_HIEN)
    nhanh = []
    for ten, n in sorted(nh.items(), key=lambda r: r[1]['luc'], reverse=True):
        so = s['so'].get(ten)
        so = so if so and so['sha'] == n['sha'] else None
        gop = bool(so) and not so['hon']
        if gop and n['luc'] < hom:
            continue
        ma = ten.removeprefix('viec/')
        nhanh.append({'id': 'n:' + ma, 'ma': ma, 'tk': ma[:2], 'tt': 'gop' if gop else n['kq'] or 'moi', 'du': n['sha'] in s['du'], 'luc': n['luc'], 'chu': n['chu'], 'hon': so and so['hon'], 'kem': so and so['kem']})
    nhanh = nhanh[:TOI_DA]
    main = s['ref'].get('main', '')
    cm = next((c for c in s['chay'].values() if c['nhanh'] == 'main' and c['sha'] == main), None)
    tk = list(TK) + sorted({n['tk'] for n in nhanh} - set(TK))
    return {'kho': cau_hinh.lay('kho_ma'), 'luc': bay_gio(), 'doc': s['luc'], 'kiem_luc': s.get('kiem_luc', ''), 'loi': s['loi'], 'dau': dau(s), 'tk': [{'id': 'tk:' + k, 'ma': k, 'ten': TK.get(k, 'Tài khoản ' + k)} for k in tk], 'nhanh': nhanh,
            'kiem': sum(n['tt'] == 'dang' for n in nhanh), 'chinh': {'sha': main[:8], 'du': main in s['du'], 'luc': cm['tu'] if cm else s['thay'].get('main', ''), 'chu': cm['chu'] if cm else ''},
            'may': gl | {'ma': so_loi.BAN, 'khop': bool(so_loi.BAN) and main.startswith(so_loi.BAN), 'vuong': vuong[:200]}, 'vua': _vua(s, ds_ban)}


def dau(s):
    return hashlib.sha1(json.dumps([s, len_ban.tinh_trang()], sort_keys=True, default=str).encode()).hexdigest()[:16]


@route('GET', '/tt/api/phong-lap-trinh/github', vai=('chu',))
def xem(x):
    """-> {kho, doc: giờ đọc GitHub, loi, dau, tk, nhanh, kiem, chinh, may, vua}, xem DOC.md."""
    _quyen(x)
    _xem[0] = time.monotonic()
    return tong()


@route('GET', '/tt/api/phong-lap-trinh/github/nhip', vai=('chu',))
def nhip(x):
    """-> {dau}. Màn hỏi 3 giây một lần; có người hỏi thì việc nền mới đọc GitHub dày."""
    _quyen(x)
    _xem[0] = time.monotonic()
    return {'dau': dau(da_biet())}


def _vong():
    lan = -1e9
    while True:
        nen.nghi(3)
        nay = time.monotonic()
        if nay - lan >= (NHANH_GIAY if nay - _xem[0] < CON_XEM else THUA_GIAY):
            lan = nay
            try:
                mot_lan()
            except Exception:
                logging.exception('Đọc luồng GitHub bị lỗi')


def khoi_tao():
    chi_phi_dem.khoi_tao()
    if so_loi.BAN and not goi_thue.LA_KHACH:  # máy chạy thử, bài kiểm, khách thuê không tự gọi ra ngoài
        threading.Thread(target=_vong, daemon=True, name='pl-github').start()
