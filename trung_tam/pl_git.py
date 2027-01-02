"""Luồng việc thật của các tài khoản, đọc thẳng từ kho mã trên GitHub: Phòng phát triển hệ thống và Phòng Claude đúng cả khi không ai gửi báo cáo tiến độ.

Mỗi nhánh viec/<mã tài khoản>-<việc> chưa gộp là một việc. Tên và tình trạng lấy ở dòng Sổ yêu cầu nằm trong nhánh, bước suy từ lượt kiểm và giờ đẩy cuối.
Chỉ đọc phần ai cũng xem được, không cần khóa, không gửi gì đi. Ghi vào đúng chỗ báo cáo tiến độ vẫn ghi (phong_claude.luu), mỗi tài khoản một phiên 'git-<mã>'.
GitHub cho hỏi 60 lượt một giờ khi không có khóa: danh sách nhánh không tính lượt, còn lại mỗi nhịp tối đa 1 + SO_NHANH lượt, lấy ở sổ chung gh_luot.py. Hết lượt thì đợi nhịp sau, không báo là hỏng."""
import collections
import datetime as dt
import json
import logging
import re
import threading
import time

from . import cau_hinh, gh_luot, goi_thue, nen, nv_ai_git, phong_claude as P, so_loi, tai_ngoai
from .nen import bay_gio, ghi, rows

NHIP, SO_NHANH = 300, 3  # giây giữa hai lần đọc; số nhánh hỏi kỹ mỗi lần
CU = 30  # quá chừng này phút chưa đọc lại thì coi là chưa đọc được
MOI, BO = 60, 3  # đẩy trong chừng này phút là đang làm; im quá chừng này ngày thì thôi không hiện
KHOA = 'pl_git'  # bảng rieng: {nhanh: {tên: đã biết gì}, phien: {tên nhánh claude/: {sha, luc}}, loi, luc}
MAY = ('github.com', 'raw.githubusercontent.com')  # gồm cả api.github.com
NHANH = re.compile(rb'([0-9a-f]{40}) refs/heads/(main|viec/(?:qt|lc|th)-[a-z0-9-]{1,60})\n')
PHIEN = re.compile(rb'([0-9a-f]{40}) refs/heads/(claude/[a-z0-9-]{1,60})\n')  # nhánh của một phiên Claude: chỉ cần biết có phần mới lúc nào
SO = re.compile(r'trung_tam/nhat_ky_yeu_cau/[\w.-]+\.json')
SAU = []  # việc chạy tiếp sau mỗi lần đọc xong, tệp lớp ngoài tự thêm (pl_doi_nguoi)
HONG = ('failure', 'timed_out', 'startup_failure')


def TAI(url):  # bài kiểm thay hàm này
    return tai_ngoai.lay(url, MAY, tran=6_000_000, han=20)[0]


def _json(url):
    return json.loads(TAI(url))


def da_biet():
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (KHOA,)).fetchone()
    return json.loads(r[0]) if r else {'nhanh': {}, 'loi': '', 'luc': ''}


def _cac_dong(kho, sha, tep):
    """(mọi dòng Sổ yêu cầu ở các tệp mà nhánh này đổi, có tệp nào chưa tải được không)."""
    ds, thieu = [], False
    for t in tep:
        if SO.fullmatch(t):
            try:
                tho = _json(f'https://raw.githubusercontent.com/{kho}/{sha}/{t}')
            except (tai_ngoai.Hong, ValueError, RecursionError) as e:  # một tệp hỏng hay vừa đổi tên không được làm đứng cả lượt đọc
                thieu |= isinstance(e, tai_ngoai.Hong)
                continue
            ds += [d for d in tho if isinstance(d, dict)] if isinstance(tho, list) else []
    return ds, thieu


def _dong_so(ds, ten):
    """Dòng Sổ yêu cầu của nhánh này, {} nếu nhánh chưa ghi sổ."""
    return next((d for d in ds if d.get('ma') == ten), next((d for d in ds if d.get('tt') == 'dang'), ds[0] if ds else {}))


def _ma_xong(ds):
    """Mã YC mà nhánh ghi là đã sửa xong: dòng Xong hoặc Chờ lên bản, có mã ở duyet."""
    return sorted({m for d in ds if d.get('tt') in ('xong', 'cho_len') and isinstance(d.get('duyet'), list) for m in d['duyet'] if isinstance(m, str) and re.fullmatch(r'YC-[1-9]\d{0,8}', m, re.A)})[:100]


def bao_xong():
    """{số YC} mà một nhánh chưa gộp ghi trong Sổ yêu cầu là đã sửa xong. Nhánh có phần mới mà chưa đọc lại thì đợi nhịp sau."""
    return {int(m[3:]) for n in da_biet()['nhanh'].values() if n['hon'] for m in n.get('xong') or ()}


def chua_doc():
    """Phần đã biết về các nhánh có đang thiếu hay cũ không: GitHub hỏng, chưa đọc lần nào, quá CU phút chưa đọc lại, hoặc còn nhánh chờ lượt sau. Khi đó không thấy báo xong chưa có nghĩa là chưa xong."""
    s = da_biet()
    return bool(s['loi'] or s.get('cho') or s['luc'] < nen.lui_ngay(CU / 1440) or any(n['hon'] and 'xong' not in n for n in s['nhanh'].values()))


def phien_moi(co, cu, chay):
    """{nhánh claude/: {sha, luc}}. luc: lúc CRM thấy nhánh đổi, không tốn lượt hỏi GitHub. Đã từng đọc kho mã thì nhánh mới thấy là vừa có. Lần đọc đầu thì lấy giờ lượt kiểm gần nhất, không có thì để trống: chưa biết, không đoán là mới."""
    kq = {}
    for t, s in co.items():
        c, k = cu.get(t), chay.get(t)
        kq[t] = c if c and c['sha'] == s else {'sha': s, 'luc': bay_gio() if c else _gio(k['updated_at']).isoformat(timespec='seconds') if k else bay_gio() if cu else ''}
    return kq


def hoi_nhanh(kho, ten, sha, main):
    r = _json(f'https://api.github.com/repos/{kho}/compare/main...{ten}')
    cm = r['commits']
    kq = {'sha': sha, 'main': main, 'hon': r['ahead_by'], 'luc': (cm[-1] if cm else r['merge_base_commit'])['commit']['committer']['date']}
    if not kq['hon']:
        return kq
    ds, thieu = _cac_dong(kho, sha, [f['filename'] for f in r.get('files') or () if f.get('status') != 'removed'])
    d = _dong_so(ds, ten)
    kq['doi'] = nv_ai_git.buoc_so(d if d.get('ma') == ten else {})
    chu = {k: ' '.join(str(d.get(k) or '').encode('utf-8', 'replace').decode().split()) for k in ('hoi', 'tt', 'ket_qua', 'van_de')}
    return kq | {'tu': cm[0]['commit']['committer']['date'], 'ten': chu['hoi'][:80] or ten[8:].replace('-', ' '), 'tt': chu['tt'],
                 'giao': kq['hon'] == 1 and chu['ket_qua'].startswith('GIAO VIỆC'), 'vuong': chu['van_de'][:160], 'phieu': chu['ket_qua'][:1500]} | ({} if thieu else {'xong': _ma_xong(ds)})  # thiếu xong thì nhịp sau đọc lại


def _gio(v):
    return min(dt.datetime.fromisoformat(v.replace('Z', '+00:00')).astimezone().replace(tzinfo=None), dt.datetime.now())  # giờ của commit do máy người đẩy ghi, có thể ở tương lai


def buoc(n, chay, nay):
    """(bước, ghi chú) của một nhánh. Không chắc đang có người làm thì nói là chờ và nói rõ từ lúc nào, không đoán."""
    luc = _gio(n['luc'])
    if not n['hon']:
        return 'ghep', 'Đã gộp vào bản chính'
    if chay and chay['status'] != 'completed':
        return 'kiem', 'GitHub đang kiểm'
    if chay and chay['conclusion'] in HONG:
        return 'loi', 'GitHub kiểm hỏng'
    if n['giao']:
        return 'cho', 'Đã giao, chưa thấy phần làm nào'
    if n['tt'] in ('vuong', 'cho_ban'):
        return 'cho', n['vuong'] or 'Đang vướng'
    if n['tt'] == 'cho_len' and chay and chay['conclusion'] == 'success':
        return 'cho', 'Kiểm đạt, chờ gộp vào bản chính'
    if nay - luc <= dt.timedelta(minutes=MOI):
        return 'viet', f'Đẩy phần mới lúc {luc:%H:%M}'
    return 'cho', f'Chưa có phần mới từ {luc:%H:%M ngày %d/%m}'


def than(biet, chay, rieng):
    """Ghép thành một lần báo, cùng dạng với phần Claude gửi. rieng: mã việc đang có phiên tự báo, để phiên đó nói, không hiện hai lần."""
    nay, luong, vua, dem = dt.datetime.now(), [], [], collections.Counter()
    phien = {}
    for ten, n in biet.items():
        ma, luc, c = ten[5:], _gio(n['luc']), chay.get(ten)
        c = c if c and c['head_sha'] == n['sha'] else None
        if nay - luc > dt.timedelta(days=BO if n['hon'] else 1) or ma in rieng:
            continue
        p = 'git-' + ma[:2]
        b, g = buoc(n, c, nay)
        o = phien.setdefault(p, {'ma': p, 'ten': f'Tài khoản {ma[:2]}', 'tt': 'nghi', 'luc': n['luc']})
        o['luc'] = max(o['luc'], n['luc'])
        if b in P.LAM:
            o['tt'] = 'chay'
        luong.append({'ma': ma, 'phien': p, 'ten': n.get('ten') or ma[3:].replace('-', ' '), 'buoc': b, 'tu': n.get('tu') or n['luc'], 'luc': n['luc'], 'ghi': g})
        vua.append({'luc': n['luc'], 'kieu': 'ghep' if b == 'ghep' else 'viet', 'chu': f"{ma}: {'đã gộp vào bản chính' if b == 'ghep' else 'đẩy phần mới'}", 'phien': p})
        if c and n['hon']:
            k = 'dang' if c['status'] != 'completed' else 'dat' if c['conclusion'] == 'success' else 'hong' if c['conclusion'] in HONG else ''
            dem[k] += 1
            if k in ('dat', 'hong'):
                vua.append({'luc': c['updated_at'], 'kieu': 'kiem' if k == 'dat' else 'loi', 'chu': f"Kiểm {ten}: {'đạt' if k == 'dat' else 'hỏng'}", 'phien': ''})
    moi = sorted(luong, key=lambda r: (r['buoc'] in P.XONG, -_gio(r['luc']).timestamp()))[:P.TRAN['luong']]
    return {'phien': list(phien.values()), 'luong': moi, 'vua': sorted(vua, key=lambda r: r['luc'], reverse=True)[:P.TRAN['vua']], 'kiem': {k: dem[k] for k in ('dang', 'dat', 'hong')}}


def _luu(biet, loi, cho=0, phien=None):
    with ghi() as d:
        d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA, json.dumps({'nhanh': biet, 'phien': phien or {}, 'loi': loi, 'luc': bay_gio(), 'cho': cho}, ensure_ascii=False)))


def _bao(biet, chay):
    im = (dt.datetime.now() - dt.timedelta(minutes=P.IM)).isoformat(timespec='seconds')
    khac = rows(nen.db().execute("SELECT l.ma,l.phien,p.nhan FROM pc_luong l JOIN pc_phien p ON p.ma=l.phien WHERE l.phien NOT GLOB 'git-*'"))
    b = than(biet, chay, {r['ma'] for r in khac if r['nhan'] >= im})
    co = {r['ma'] for r in b['phien']}
    b['phien'] += [{'ma': r['ma'], 'ten': r['ten'], 'tt': 'nghi', 'luc': r['luc']} for r in rows(nen.db().execute("SELECT ma,ten,luc FROM pc_phien WHERE ma GLOB 'git-*'")) if r['ma'] not in co]  # hết việc thì luồng cũ phải biến mất
    P.luu(P.doc_than(json.dumps(b)))
    cu = [(r['phien'], r['ma']) for r in khac if r['nhan'] < im and 'viec/' + r['ma'] in biet]  # phiên đã im mà kho mã biết rõ hơn
    if cu:
        with ghi() as d:
            d.executemany('DELETE FROM pc_luong WHERE phien=? AND ma=?', cu)


def mot_lan():
    """Đọc một lần. Hỏng giữa chừng thì giữ phần đã biết, không báo là mới; quá 10 phút màn tự ghi là tin cũ. Hết lượt hỏi của giờ này thì thôi, giữ nguyên mọi thứ."""
    if not gh_luot.xin():  # lượt cho danh sách lượt kiểm ở dưới
        return False
    kho = cau_hinh.lay('kho_ma').removeprefix('https://github.com/')
    biet_, loi, cho = da_biet(), '', 0
    cu, phien = biet_['nhanh'], biet_.get('phien', {})
    try:
        ref = TAI(f'https://github.com/{kho}.git/info/refs?service=git-upload-pack')
        co = {t.decode(): s.decode() for s, t in NHANH.findall(ref)}
        if 'main' not in co:
            raise ValueError('Không thấy bản chính trong kho mã')
        main = co.pop('main')
        chay = {}
        for r in _json(f'https://api.github.com/repos/{kho}/actions/runs?per_page=50')['workflow_runs']:  # mới nhất đứng trước
            if r['conclusion'] not in ('cancelled', 'skipped'):
                chay.setdefault(r['head_branch'], {k: r[k] for k in ('head_sha', 'status', 'conclusion', 'updated_at')})
        phien = phien_moi({t.decode(): s.decode() for s, t in PHIEN.findall(ref)}, phien, chay)
        biet, moc = {t: cu[t] for t in co if t in cu}, dt.datetime.now() - dt.timedelta(days=BO)
        can = [t for t, s in co.items() if t not in biet or biet[t]['sha'] != s or biet[t]['hon'] and 'xong' not in biet[t] or biet[t]['hon'] and biet[t]['main'] != main and _gio(biet[t]['luc']) > moc]
        thu_tu = list(chay)
        can.sort(key=lambda t: (t in biet, thu_tu.index(t) if t in chay else len(thu_tu)))
        cho = len(can)
        for t in can[:SO_NHANH]:
            if not gh_luot.xin():
                break
            cho -= 1
            try:
                biet[t] = hoi_nhanh(kho, t, co[t], main)
                _gio(biet[t]['luc'])
            except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as e:  # nhánh lạ: giữ mục tối thiểu, có sha để nhịp sau khỏi hỏi lại
                logging.warning('Nhánh %s có dữ liệu lạ: %s', t, type(e).__name__)
                biet[t] = {'sha': co[t], 'main': main, 'hon': 0, 'la': 1, 'luc': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
        _bao(biet, chay)
        cu = biet
    except (tai_ngoai.Hong, nen.Loi, ValueError, KeyError, TypeError, AttributeError, OverflowError) as e:
        loi = f'Chưa đọc được kho mã: {e}'[:200] if isinstance(e, tai_ngoai.Hong) else 'Kho mã trả về dữ liệu lạ'
        logging.warning('Đọc luồng việc từ kho mã: %s %s', type(e).__name__, e)
    finally:
        _luu(cu, loi, cho, phien)
        nen.nha()
    for ham in () if loi else SAU:
        try:
            ham()
        except Exception:  # việc phụ hỏng không được làm mất lần đọc
            logging.exception('Việc sau khi đọc kho mã bị lỗi')
        finally:
            nen.nha()
    return not loi


def _vong():
    lan = 0.0
    while True:
        nen.nghi(30)
        try:
            if not lan or time.monotonic() - lan >= NHIP:
                lan = time.monotonic()
                mot_lan() and nv_ai_git.nhan()
        except Exception:
            logging.exception('Đọc luồng việc từ kho mã bị lỗi')


def khoi_tao():
    if so_loi.BAN and not goi_thue.LA_KHACH:  # máy chạy thử, bài kiểm, khách thuê không tự gọi ra ngoài
        threading.Thread(target=_vong, daemon=True, name='pl-git').start()
