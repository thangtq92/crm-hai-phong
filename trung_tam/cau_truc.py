"""Tab Cấu trúc mã của Sức khỏe hệ thống: bản đồ tệp, đường API, bảng dữ liệu và chỗ nên tối ưu. Chỉ Chủ hệ thống xem.
Việc đọc mã nằm ở tiến trình con (ct_quet.py), chạy lại khi mã đổi, tức là sau mỗi lần lên bản. Kết quả giữ ở cau-truc.json cạnh dữ liệu Trung tâm.
Không bao giờ trả nội dung dòng mã, chỉ tên tệp, tên hàm, số dòng."""
import collections
import json
import logging
import os
import subprocess
import sys
import threading

from . import du_an, goi_thue, nen, ra_ma
from .ghi_dia import ghi_tep
from .nen import Loi, bay_gio, chuoi, khong_dau, route
from .phong_claude import khoa_xem_yc

DAY = os.path.dirname(os.path.abspath(__file__))
TEP = os.path.join(os.path.dirname(nen.DB_PATH), 'cau-truc.json')
LOP = [('man', 'Màn hình'), ('api', 'Đường API'), ('trong', 'Nghiệp vụ'), ('bang', 'Bảng dữ liệu')]
LOAI = {'nap': 'dùng hàm của', 'api': 'gọi đường API ở', 'ten': 'dùng phần chung của', 'doc': 'đọc bảng', 'ghi': 'ghi bảng'}
XEP = {'dong': 'dong', 'sua': 'sua', 'noi': 'noi', 'goi': 'goi'}
MOI = 25
_nho, _khoa, _dang = {'dau': None, 'kq': None}, threading.Lock(), threading.Lock()


def _goc():
    return [nen.LOI, DAY, nen.DU_AN]


def quet():
    """Đọc mã trong tiến trình con, nhường máy cho việc khác. Trả True nếu có kết quả mới."""
    them = {'creationflags': 0x08004000} if os.name == 'nt' else {'preexec_fn': lambda: os.nice(15)}
    try:
        dau = ra_ma.dau(_goc())
        with subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(DAY, 'ct_quet.py'), *_goc()], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, **them) as p:
            try:
                du_an.tat_theo(p)
                d = json.loads(p.communicate(timeout=180)[0])
            finally:
                p.kill()
        ghi_tep(TEP, json.dumps(d | {'dau': dau, 'luc': bay_gio()}, ensure_ascii=False, separators=(',', ':')))
        return True
    except (OSError, ValueError, subprocess.SubprocessError):
        logging.warning('Chưa đọc được cấu trúc mã', exc_info=True)
        return False


def _chay_nen():
    """Mỗi lúc một lượt. Hỏng thì lần mở màn sau thử lại."""
    if _dang.acquire(blocking=False):
        def lam():
            try:
                quet()
            finally:
                _dang.release()
        threading.Thread(target=lam, daemon=True, name='doc-cau-truc').start()


def lap(d):
    """Thêm phần tra nhanh: ai gọi tới, gọi đi đâu, số lần sửa."""
    toi, di = collections.defaultdict(list), collections.defaultdict(list)
    for a, b, loai, n in d['day']:
        di[a].append((b, loai, n))
        toi[b].append((a, loai, n))
    loi = collections.defaultdict(list)
    for p in d['phep']:
        if p['muc'] != 'biet':
            for r in p['ds']:
                loi[r['tep']].append(p['k'])
    git = _git()
    for t, x in d['tep'].items():
        s = git.get('tep', {}).get(t, [0, 0, ''])
        x.update(sua=s[0], sua_loi=s[1], ngay=s[2], noi=len({a for a, *_ in toi[t]}), goi=len({b for b, *_ in di[t]}), phep=sorted(set(loi[t])))
    return d | {'toi': toi, 'di': di, 'git': {k: git.get(k) for k in ('lan', 'tu', 'den')}}


def _git():
    from .ct_phan_tich import doc_git
    return doc_git()


def doc():
    """(dữ liệu hoặc None, đang đọc lại). Mã đổi thì đọc lại ngầm, trong lúc đó vẫn xem được số cũ."""
    try:
        s = os.stat(TEP)
        dau = (s.st_mtime_ns, s.st_size)
        with _khoa:
            if _nho['dau'] != dau:
                with open(TEP, encoding='utf-8') as f:
                    _nho.update(kq=lap(json.load(f)), dau=dau)
            d = _nho['kq']
    except (OSError, ValueError, KeyError):
        d = None
    if not d or d.get('dau') != ra_ma.dau(_goc()):
        _chay_nen()
    return d, _dang.locked()


def _co():
    if goi_thue.LA_KHACH:
        raise Loi('Không có phần này', 404)
    d, dang = doc()
    if not d:
        raise Loi('Đang đọc mã lần đầu, chờ chừng nửa phút', 409)
    return d, dang


def ten_vung(d):
    ten = {'loi': 'Lõi CRM', 'tt': 'Trung tâm'}
    with nen.db() as c:
        ten |= dict(c.execute('SELECT ma, ten FROM du_an').fetchall())
    co = sorted({x['vung'] for x in d['tep'].values()}, key=lambda v: (v not in ('loi', 'tt'), v != 'loi', v))
    return [[v, ten.get(v, v)] for v in co]


def khoi(d):
    """Các ô (vùng, lớp) và dây giữa chúng: [{vung, lop, tep, dong, canh}], [[ô từ, ô tới, số dây]]."""
    o, day = {}, collections.Counter()
    for t, x in d['tep'].items():
        r = o.setdefault((x['vung'], x['lop']), dict(vung=x['vung'], lop=x['lop'], tep=0, dong=0, canh=0))
        r['tep'] += 1
        r['dong'] += x['dong']
        r['canh'] += bool(x['phep'])
    vung_bang = {b: d['tep'][t]['vung'] for b, t in d['bang'].items() if t in d['tep']}
    for b, v in vung_bang.items():
        r = o.setdefault((v, 'bang'), dict(vung=v, lop='bang', tep=0, dong=0, canh=0))
        r['tep'] += 1
    def cho(t):
        return f"{d['tep'][t]['vung']}/{d['tep'][t]['lop']}" if t in d['tep'] else f'{vung_bang[t]}/bang' if t in vung_bang else ''
    for a, b, _, n in d['day']:
        a, b = cho(a), cho(b)
        if a and b and a != b:
            day[a, b] += 1
    return list(o.values()), [[a, b, n] for (a, b), n in day.most_common()]


@route('GET', '/tt/api/cau-truc', vai=('chu',))
def xem(x):
    """{cho: true} khi chưa đọc xong lần đầu; không thì {luc, dang, tong, vung, lop, khoi, day, phep (không kèm danh sách), truoc, git, giao}."""
    if goi_thue.LA_KHACH:
        raise Loi('Không có phần này', 404)
    d, dang = doc()
    if not d:
        return {'cho': True}
    o, day = khoi(d)
    t = d['tep'].values()
    return dict(luc=d['luc'], dang=dang, tong=dict(tep=len(t), dong=sum(r['dong'] for r in t), duong=len(d['duong']), bang=len(d['bang']), day=len(d['day'])),
                vung=ten_vung(d), lop=LOP, khoi=o, day=day, phep=[{k: v for k, v in p.items() if k != 'ds'} for p in d['phep']], truoc=d['truoc'], git=d['git'], giao=khoa_xem_yc(x.user))


@route('GET', '/tt/api/cau-truc/phep', vai=('chu',))
def xem_phep(x):
    """?k=dai -> {k, ten, muc, vi, lam, so, ds: [{tep, so, ct}] tối đa 60 chỗ}"""
    d, _ = _co()
    p = next((p for p in d['phep'] if p['k'] == x.q.get('k')), None)
    if not p:
        raise Loi('Không có mục này', 404)
    return p


@route('GET', '/tt/api/cau-truc/ds', vai=('chu',))
def xem_ds(x):
    """?vung&lop&tim&phep&xep=dong|sua|noi|goi&trang -> {tong, trang, moi, ds}. lop=bang thì ds là bảng dữ liệu."""
    d, _ = _co()
    q = x.q
    tim, vung, lop, phep = khong_dau(chuoi(q.get('tim'), 80)), q.get('vung') or '', q.get('lop') or '', q.get('phep') or ''
    trang = int(q['trang']) if str(q.get('trang', '')).isascii() and str(q.get('trang', '')).isdigit() and len(q['trang']) < 6 else 1
    if lop == 'bang':
        ds = [dict(t=b, tep=t, noi=len(d['toi'][b]), ghi=sum(r[1] == 'ghi' for r in d['toi'][b])) for b, t in d['bang'].items() if t in d['tep'] and vung in ('', d['tep'][t]['vung']) and tim in khong_dau(b)]
        ds.sort(key=lambda r: (-r['noi'], r['t']))
    else:
        xep = XEP.get(q.get('xep'), 'dong')
        ds = [dict(t=t, **r) for t, r in d['tep'].items() if vung in ('', r['vung']) and lop in ('', r['lop']) and tim in khong_dau(t) and (not phep or phep in r['phep'])]
        ds.sort(key=lambda r: (-r[xep], r['t']))
    trang = max(1, min(trang, -(-len(ds) // MOI)))
    return dict(tong=len(ds), trang=trang, moi=MOI, ds=ds[(trang - 1) * MOI:trang * MOI])


@route('GET', '/tt/api/cau-truc/tep', vai=('chu',))
def xem_tep(x):
    """?t=<tên tệp hoặc bảng> -> {t, la_bang, ..., toi: [[tên, loại, số]], di: [...], duong, ham_dai, cung}"""
    d, _ = _co()
    t = chuoi(x.q.get('t'), 200)
    if t not in d['tep'] and t not in d['bang']:
        raise Loi('Tệp này không còn trong bản đang chạy', 404)
    def gon(ds):
        return [[a, LOAI[k], n, d['tep'][a]['lop'] if a in d['tep'] else 'bang'] for a, k, n in sorted(ds, key=lambda r: (-r[2], r[0]))][:80]
    kq = dict(t=t, toi=gon(d['toi'].get(t, [])), di=gon(d['di'].get(t, [])))
    if t in d['bang']:
        return kq | dict(la_bang=True, tep=d['bang'][t])
    return kq | dict(la_bang=False, **d['tep'][t], ds_duong=[[c, p, dg, n] for c, p, u, dg, n in d['duong'] if u == t], ham_dai=d['ham_dai'].get(t, []),
                     cung=[[b if a == t else a, n] for a, b, n in _git().get('cap', []) if t in (a, b)][:6], loi=[dict(ten=p['ten'], lam=p['lam']) for p in d['phep'] if p['k'] in d['tep'][t]['phep']])
