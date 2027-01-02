"""Màn Vận hành: đội, agent, chia việc, bài học đang ra sao, và lời khai nào có bằng chứng. Chủ dự án yêu cầu 02/01/2027, chỉ số thật.

Không có bảng riêng, không ai nhập tay. Mỗi con số là độ dài của một danh sách trong _tap(), và bấm vào số thì màn hỏi đúng danh sách đó, nên số với danh sách không lệch nhau được.
Nguồn nào chưa có hoặc đang hỏng thì danh sách là None, màn ghi Chưa có số, không ghi 0. Không chấm điểm agent ở đây, không đưa ra thời gian làm việc: giờ trong sổ do người làm tự ghi."""
import logging
import re

from . import kinh_nghiem as K, nen, pl_bang_chung as BC, pl_bao_cao as B, pl_github as G, pl_hang as H, so_yeu_cau as S
from .nen import Loi, bay_gio, chuoi, lui_ngay, route, rows

KY = {'7': '7 ngày', '30': '30 ngày', '0': 'Từ đầu'}
COT_TOI_DA, KIEM_TOI_DA, BAI_MOI = 30, 8, 3  # cột ngày trên tấm việc; cột ngày trên tấm kiểm; số bài học mới nhất
NGUON = {'viec': 'Sổ yêu cầu của bản đang chạy', 'giao': 'Duyệt việc trên CRM, đối chiếu Sổ yêu cầu', 'bai': 'Sổ kinh nghiệm của bản đang chạy', 'kiem': 'Lượt kiểm CRM đọc từ GitHub'}
TT = {'xong': ('xong',), 'cho_len': ('cho_len',), 'cho_ban': ('cho_ban',), 'dang': ('dang', 'vuong')}
NOI = {'so': 'Đội đã ghi vào Sổ', 'doc': 'Đội đã đọc, chưa ghi', 'phien': 'Mở phiên, chưa ai nhận', 'chep': 'Chép lệnh tay'}


# ---------- Lấy dữ liệu ----------
def _kiem(tu):
    """-> {ds: lượt kiểm đã có kết quả trong kỳ, mới trước, None là chưa có số; loi: vì sao không có; doc: lúc đọc GitHub; giu: lượt cũ nhất CRM còn giữ, khi kỳ này dài hơn phần đang giữ}."""
    ra = {'ds': None, 'loi': '', 'doc': '', 'giu': ''}
    try:
        s = G.da_biet()
        if s['loi'] or not s.get('kiem_luc'):
            return ra | {'loi': s['loi'] or 'CRM chưa đọc được lượt kiểm nào từ GitHub'}
        cu = min((c['tu'] for c in s['chay'].values()), default='')
        return ra | {'ds': [{'id': k, **c} for k, c in s['chay'].items() if c['kq'] in ('dat', 'hong') and c['tu'] >= tu], 'doc': s['kiem_luc'], 'giu': cu if len(s['chay']) >= G.GIU_CHAY and cu[:10] >= tu else ''}
    except (ValueError, KeyError, TypeError, AttributeError):
        logging.exception('Vận hành: không đọc được số GitHub đã lưu')
        return ra | {'loi': 'Số GitHub đã lưu bị hỏng'}


def _giao(tu, so):
    """Việc ở ngăn đã giao đội, kèm đang ở đâu. -> (danh sách, CRM có ghi lúc đội đọc việc không)."""
    d = nen.db()
    nhan = any(r['name'] == 'nhan' for r in d.execute('PRAGMA table_info(yc_muc)'))
    ds = rows(d.execute("SELECT * FROM yc_muc WHERE tt='gui' AND gui>=? ORDER BY gui DESC,id DESC", (tu,)))
    nhac = {int(m[3:]) for r in so for m in r.get('duyet', [])}
    dong = {'so:' + r['id'] for r in so if r['tt'] != 'cho_ban'}  # việc lấy từ một dòng Sổ: dòng đó hết chờ bạn là đội đã cầm
    kq = []
    for r in ds:
        doc = nhan and bool(re.match(r'\d{4}-\d\d-\d\dT', r['nhan']))
        noi = 'so' if r['id'] in nhac or r['khoa'] in dong else 'doc' if doc else 'phien' if r['phien'] else 'chep'
        kq.append({'ma': f"YC-{r['id']}", 'ten': (r['tieu'] or r['hoi'].strip().partition('\n')[0])[:200], 'luc': r['gui'], 'phien': r['phien'], 'noi': noi, 'ten_noi': NOI[noi], 'doc': r['nhan'] if doc else ''})
    return kq, nhan


# ---------- Mọi danh sách của màn ----------
def _tap(ngay):
    """-> ({khóa: {loai, ten, ds}}, phần kèm). ds None là chưa có số."""
    tu = lui_ngay(ngay - 1)[:10] if ngay else ''  # ngày lịch kể cả hôm nay, như pl_bao_cao
    so = [d for d in map(S.da_len, S.doc()) if d['kieu'] != 'tu_hoc']
    ky, ra = [d for d in so if d['luc'] >= tu], {}
    ai, ag = {d['id']: S.tai_khoan(d) or 'chua' for d in ky}, {d['id']: H.nguoi(d) for d in ky}
    viet = {m for m, b in BC.BUOC.items() if b == 'viet'}

    def them(khoa, loai, ten, ds):
        ra[khoa] = {'loai': loai, 'ten': ten, 'ds': ds}

    def chia(khoa, ds, dung, co, thieu, loai='viec'):
        them(khoa + ':co', loai, co, [d for d in ds if dung(d)])
        them(khoa + ':thieu', loai, thieu, [d for d in ds if not dung(d)])
    them('', 'viec', 'Tất cả việc', ky)
    ten_tt = {'xong': 'Việc đã xong', 'cho_len': 'Chờ đưa lên', 'cho_ban': 'Chờ bạn', 'dang': 'Đang làm'}
    for k, ds in TT.items():
        them('tt:' + k, 'viec', ten_tt[k], [d for d in ky if d['tt'] in ds])
    ma = [d for d in ky if d['kieu'] == 'yeu_cau' and d['nhom'] in BC.VIET_MA]  # tính năng, sửa lỗi: việc có sản phẩm để đối chiếu
    lam = [d for d in ma if d['tt'] in H.DIEM]  # đã làm xong, kể cả đang chờ đưa lên
    chia('ban', [d for d in ma if d['tt'] == 'xong'], lambda d: H._co(d['ban']) or H._co(d['ma']), 'Xong, có số bản hoặc nhánh mã', 'Xong, thiếu bằng chứng')
    chia('nguoi_kiem', [d for d in lam if viet & set(ag[d['id']])], lambda d: set(H.KIEM) & set(ag[d['id']]), 'Viết mã, có người kiểm riêng', 'Viết mã, chưa ghi ai kiểm')
    chia('token', [d for d in ky if ag[d['id']]], lambda d: 'do' in d, 'Có gọi agent, có số token', 'Có gọi agent, chưa đo token')
    them('chua_agent', 'viec', 'Làm xong, không ghi agent nào', [d for d in lam if d['luc'] >= S.BAO_CAO_TU and not ag[d['id']]])
    them('chua_ban', 'viec', 'Chờ đưa lên, không ghi số bản', [d for d in ky if d['tt'] == 'cho_len' and not H._co(d['ban'])])
    for n in sorted({d['luc'][:10] for d in ky}):
        them('ngay:' + n, 'viec', f'Việc giao ngày {n[8:]}/{n[5:7]}', [d for d in ky if d['luc'][:10] == n])
    for m, t in (*S.TK.items(), ('chua', 'Chưa ghi ai làm')):
        cua = [d for d in ky if ai[d['id']] == m]
        them('tk:' + m, 'viec', t, cua)
        for k, ds in TT.items():
            them(f'tk:{m}:{k}', 'viec', f'{t}, {ten_tt[k].lower()}', [d for d in cua if d['tt'] in ds])
        them(f'tk:{m}:agent', 'viec', f'{t}, có ghi agent', [d for d in cua if ag[d['id']]])
        them(f'tk:{m}:bai', 'viec', f'{t}, có bài học', [d for d in cua if H._co(d.get('bai_hoc'))])
    for m, t in B.AGENT.items():
        them('vai:' + m, 'viec', t, [d for d in ky if m in ag[d['id']]])
    them('vuong', 'viec', 'Việc có vướng', [d for d in ky if d['loai_vd']])
    for k, t in S.LOAI_VD.items():
        if k:
            them('vuong:' + k, 'viec', 'Vướng: ' + t, [d for d in ky if d['loai_vd'] == k])

    giao, nhan = _giao(tu, so)
    them('giao', 'giao', 'Việc đã giao cho đội', giao)
    for k, t in NOI.items():
        them('giao:' + k, 'giao', t, [d for d in giao if d['noi'] == k] if k != 'doc' or nhan else None)
    chia('nhan', giao, lambda d: d['noi'] in ('so', 'doc'), 'Đã giao, đội đã nhận', 'Đã giao, chưa thấy ai nhận', 'giao')

    bai = [d for d in K.doc() if d['lan'][-1] >= tu]
    them('bai', 'bai', 'Bài học gặp trong kỳ', bai)
    chia('chan', bai, lambda d: d['chan']['loai'] == 'kiem', 'Bài học có máy tự chặn', 'Bài học còn phải tự nhớ', 'bai')
    for k, t in K.MANG.items():
        them('mang:' + k, 'bai', 'Bài học: ' + t, [d for d in bai if d['mang'] == k])

    gh = _kiem(tu)
    kiem = gh['ds']
    loc = lambda dk: None if kiem is None else [c for c in kiem if dk(c)]  # noqa: E731
    them('kiem', 'kiem', 'Lượt kiểm có kết quả', kiem)
    them('kiem:dat', 'kiem', 'Lượt kiểm đạt', loc(lambda c: c['kq'] == 'dat'))
    them('kiem:hong', 'kiem', 'Lượt kiểm hỏng', loc(lambda c: c['kq'] == 'hong'))
    for n in sorted({c['tu'][:10] for c in kiem or ()}):
        them('kiem:' + n, 'kiem', f'Lượt kiểm ngày {n[8:]}/{n[5:7]}', loc(lambda c, n=n: c['tu'][:10] == n))
    return ra, {'tu': tu, 'nhan': nhan, 'loi_kiem': gh['loi'], 'doc_kiem': gh['doc'], 'giu': gh['giu'], 'lam': sum(d['luc'] >= S.BAO_CAO_TU for d in lam), 'so_moi': so[0]['luc'] if so else ''}


def _pt(co, tong):
    return None if not tong else round(100 * co / tong, 1)


def _doi_chieu(so):
    """Lời khai so với bằng chứng, mỗi dòng một cặp có và thiếu."""
    return [{'k': k, 'ten': t, 'co': c, 'thieu': th, 'tong': so[k + ':co'] + so[k + ':thieu'], 'pt': _pt(so[k + ':co'], so[k + ':co'] + so[k + ':thieu'])}
            for k, t, c, th in (('ban', 'Xong có mã đối chiếu', 'Có bản, nhánh', 'Không có gì'), ('nguoi_kiem', 'Viết mã có kiểm', 'Có người kiểm', 'Chưa ghi ai kiểm'),
                                ('token', 'Gọi agent có số đo', 'Có số đo', 'Chưa đo'), ('chan', 'Bài học có máy chặn', 'Máy tự chặn', 'Phải tự nhớ'))]


def _chua_du(so, kem):
    """Những điều chưa đủ số để kết luận, kèm vì sao. khoa: bấm vào ra danh sách nào."""
    ds = [{'ten': 'Agent nào làm tốt hơn', 'so': so['chua_agent'], 'khoa': 'chua_agent', 'ly': f"việc không ghi agent nào, trên {kem['lam']} việc tính năng, sửa lỗi làm xong từ {S.BAO_CAO_TU[8:10]}/{S.BAO_CAO_TU[5:7]}. Chấm lúc này là đoán."},
          {'ten': 'Một việc tốn bao nhiêu token', 'so': so['token:thieu'], 'khoa': 'token:thieu', 'ly': 'việc có gọi agent mà chưa ghi số đo.'},
          {'ten': 'Việc chờ đưa lên đã lên chưa', 'so': so['chua_ban'], 'khoa': 'chua_ban', 'ly': 'việc không ghi số bản nên không đối chiếu được.'}]
    ds = [d for d in ds if d['so']]
    if not kem['nhan']:
        ds.append({'ten': 'Đội đã đọc việc lúc nào', 'so': None, 'khoa': '', 'ly': 'CRM chưa ghi lại lúc đội đọc việc.'})
    if kem['loi_kiem']:
        ds.append({'ten': 'Kiểm tự động đạt bao nhiêu', 'so': None, 'khoa': '', 'ly': kem['loi_kiem'] + '.'})
    elif giu := kem['giu']:
        ds.append({'ten': 'Kiểm tự động trong cả kỳ', 'so': None, 'khoa': '', 'ly': f'CRM chỉ giữ {G.GIU_CHAY} lượt gần nhất, từ {giu[11:16]} ngày {giu[8:10]}/{giu[5:7]}. Trước lúc đó không có số.'})
    return ds + [{'ten': 'Làm một việc mất bao lâu', 'so': None, 'khoa': '', 'ly': 'Giờ giao, giờ xong do người làm tự ghi nên không đem so với nhau.'}]


def tong(ngay):
    tap, kem = _tap(ngay)
    so, luc = {k: None if t['ds'] is None else len(t['ds']) for k, t in tap.items()}, bay_gio()
    kiem, cac = tap['kiem']['ds'], lambda dau: [k for k in tap if k.startswith(dau)]
    viec_ngay = [k[5:] for k in cac('ngay:')]
    if viec_ngay:  # ngày không có việc vẫn là một cột, không thì hai ngày xa nhau trông như liền nhau
        viec_ngay = [n for i in range(COT_TOI_DA - 1, -1, -1) if (n := lui_ngay(i)[:10]) >= (kem['tu'] or viec_ngay[0])]
    gan = lambda k: max((d['luc'] for d in tap[k]['ds']), default='')  # noqa: E731
    xep = lambda dau: sorted((k for k in cac(dau) if so[k]), key=lambda k: -so[k])  # noqa: E731
    return {'luc': luc, 'ngay': ngay, 'tu': kem['tu'], 'ky': KY, 'so': so,
            'viec_ngay': [{'ngay': n, 'so': so.get('ngay:' + n, 0)} for n in viec_ngay],
            'tk': [{'ma': k[3:], 'ten': tap[k]['ten'], 'so': so[k]} for k in cac('tk:') if k.count(':') == 1],
            'vai': [{'ma': k[4:], 'ten': tap[k]['ten'], 'so': so[k], 'gan': gan(k)} for k in xep('vai:')],
            'vuong': [{'khoa': k, 'ten': S.LOAI_VD[k[6:]], 'so': so[k]} for k in xep('vuong:')],
            'giao': [{'khoa': 'giao:' + k, 'ten': t, 'so': so['giao:' + k]} for k, t in NOI.items()],
            'mang': [{'khoa': k, 'ten': K.MANG[k[5:]], 'so': so[k]} for k in xep('mang:')],
            'bai_moi': [{'id': d['id'], 'loi': d['loi'], 'lam': d['lam'], 'may': d['chan']['loai'] == 'kiem', 'ngay': d['lan'][-1]} for d in sorted(tap['bai']['ds'], key=lambda d: (d['lan'][-1], d['id']), reverse=True)[:BAI_MOI]],
            'kiem': {'co': kiem is not None, 'loi': kem['loi_kiem'], 'pt': _pt(so['kiem:dat'], so['kiem']) if kiem else None,
                     'ngay': [{'khoa': k, 'ngay': k[5:], 'tong': so[k], 'dat': (n := sum(c['kq'] == 'dat' for c in tap[k]['ds'])), 'pt': _pt(n, so[k])} for k in cac('kiem:2')[-KIEM_TOI_DA:]]},
            'doi_chieu': _doi_chieu(so), 'chua_du': _chua_du(so, kem),
            'nguon': {k: {'ten': t, 'luc': kem['doc_kiem'] if k == 'kiem' else luc, 'moi': kem['so_moi'] if k == 'viec' else ''} for k, t in NGUON.items()}}


# ---------- Danh sách của một số ----------
def _chu(loai, d):
    return d['_tim'] if loai in ('viec', 'bai') else S._khong_dau(' '.join((d['ma'], d['ten'], d['ten_noi']) if loai == 'giao' else (d['nhanh'], d['chu'], d['sha'])))


def _dong(loai, d):
    if loai == 'viec':
        return B._dong(d) | {'do': d.get('do')}
    return {k: v for k, v in d.items() if k not in ('_tim', 'tu')} if loai == 'bai' else d


def danh_sach(ngay, o, tim='', trang=1, moi=20):
    tap, kem = _tap(ngay)
    if o not in tap:
        t = {'loai': 'kiem' if o.startswith('kiem:') else 'viec', 'ten': 'Không có gì trong kỳ này', 'ds': []}  # ngày chỉ có ở kỳ dài hơn
        if not re.fullmatch(r'(ngay|kiem):\d{4}-\d\d-\d\d', o):
            raise Loi('Không có danh sách này')
    else:
        t = tap[o]
    ds, tu = t['ds'] or [], S._khong_dau(tim).split()
    if tu:
        ds = [d for d in ds if all(x in _chu(t['loai'], d) for x in tu)]
    return {'o': o, 'ten': t['ten'], 'loai': t['loai'], 'co': t['ds'] is not None, 'nguon': NGUON[t['loai']], 'luc': kem['doc_kiem'] if t['loai'] == 'kiem' else bay_gio(), 'ly': kem['loi_kiem'] if t['loai'] == 'kiem' else '',
            'ten_phu': {'tt': S.TT, 'nhom': S.NHOM, 'chan': K.CHAN, 'mang': [{'k': k, 'ten': v} for k, v in K.MANG.items()]},
            'ds': [_dong(t['loai'], d) for d in ds[(trang - 1) * moi:trang * moi]], 'tong': len(ds), 'trang': trang, 'moi': moi}


def _ky(x):
    B._quyen(x)
    v = x.q.get('ngay') or '7'
    if v not in KY:
        raise Loi('Khoảng thời gian chưa đúng')
    return int(v)


@route('GET', '/tt/api/phong-lap-trinh/van-hanh', vai=('chu',))
def xem(x):
    """?ngay=7|30|0 (0 là từ đầu) -> số của cả màn, xem DOC.md. so: {khóa: số dòng, null là chưa có số}."""
    return tong(_ky(x))


@route('GET', '/tt/api/phong-lap-trinh/van-hanh/danh-sach', vai=('chu',))
def xem_ds(x):
    """?ngay=&o=<khóa trong so>&tim=&trang=&moi= -> {o, ten, loai: viec|giao|bai|kiem, co, nguon, luc, ly, ten_phu, ds, tong, trang, moi}."""
    return danh_sach(_ky(x), chuoi(x.q.get('o'), 60), chuoi(x.q.get('tim'), 60), B._so(x.q.get('trang'), 1, 10_000), B._so(x.q.get('moi'), 20, 100))
