"""Cấu trúc mã nhìn theo dự án: mỗi dự án có những chức năng nào, mỗi chức năng chạy qua đâu, ngoài đời đang dùng nhiều hay ít, nhanh hay chậm, có lỗi không.
Phần nối lấy từ cau_truc.doc(); số chạy thật lấy từ Sức khỏe (lượt gọi API), Thống kê sử dụng (người mở màn), Sổ lỗi. Không ghi gì, không đo thêm."""
import os
import re
import threading
import time

from . import ct_phan_tich as P, du_an, lo_trinh, nen, so_loi, so_yeu_cau, su_dung, suc_khoe
from .cau_truc import _co, doc
from .nen import Loi, chuoi, khong_dau, route, tu_gio

GIU, NGAY, NGAY_IM = 20, 7, 30  # giây nhớ số đo; số ngày xem lượt dùng; bao lâu không ai mở thì coi là bỏ không
CAN_NOI = {'ket-noi', 'pos-kho', 'pos-hoan', 'dong-bo', 'pos-doi-chieu', 'lai-that'}  # màn chỉ có khi dự án nối POS
_nho, _khoa = {}, threading.Lock()


def do():
    """{'duong': {(mã, 'GET /api/x'): số đo}, 'mo': {(mã, màn): (lượt 7 ngày, người, lượt 30 ngày)}, 'loi': [sự cố chưa sửa gặp trong 7 ngày], 'loi_cu': {mã: số lỗi chưa sửa đã lâu không gặp}}. Nhớ 20 giây."""
    with _khoa:
        if _nho and time.monotonic() - _nho['luc'] < GIU:
            return _nho['kq']
        tu, c = tu_gio(NGAY), suc_khoe.mo()
        try:
            suc_khoe.ghi(c)
            duong = {(r['ma'], r['duong']): r for r in suc_khoe._toc(c, tu)['duong']}
        finally:
            c.close()
        c = su_dung.mo()
        try:
            mo = {(r['ma'], r['man']): (r['lan'], r['nguoi'], r['het']) for r in c.execute(
                'SELECT ma,man,SUM(CASE WHEN ngay>=? THEN lan ELSE 0 END) lan,COUNT(DISTINCT CASE WHEN ngay>=? THEN tk_id END) nguoi,SUM(lan) het FROM dung WHERE ngay>=? GROUP BY ma,man', (tu[:10], tu[:10], tu_gio(NGAY_IM)[:10]))}
        finally:
            c.close()
        c = so_loi.mo()
        try:
            loi = [dict(r) for r in c.execute("SELECT id,ma,muc,loai,noi,loi,lan,cuoi FROM su_co WHERE tt IN('moi','tai_phat') AND cuoi>=? ORDER BY cuoi DESC LIMIT 500", (tu,))]
            loi_cu = dict(c.execute("SELECT ma,COUNT(*) FROM su_co WHERE tt IN('moi','tai_phat') AND muc='loi' AND cuoi<? GROUP BY ma", (tu,)).fetchall())
        finally:
            c.close()
        _nho.update(luc=time.monotonic(), kq=dict(duong=duong, mo=mo, loi=loi, loi_cu=loi_cu))
        return _nho['kq']


def cac_du_an():
    """[[mã, tên, khai]] theo thứ tự ở Trung tâm, Trung tâm đứng cuối."""
    return [[r['ma'], r['ten'], du_an._khai.get(r['ma']) or {}] for r in du_an.danh_sach() if r['ma'] in du_an._khai] + [['tt', 'Trung tâm', {}]]


def cua(d, ma, khai):
    """Các chức năng dự án này có, đúng luật chọn màn của loi/crm/giao_dien.py."""
    if ma == 'tt':
        return [m for m in d['man'] if m['vung'] == 'tt']
    dv, tat, chung = khai.get('loai') == 'dich_vu', set(khai.get('tat_man') or ()), set(d['chung'])
    noi = khai.get('ket_noi') or {}
    if not noi:
        tat |= CAN_NOI
    if 'chat' not in noi:
        tat.add('tin-nhan')
    if 'api_ads' in (khai.get('api') or ()):
        tat.add('mkt-quang-cao')

    def hop(m):
        t = os.path.basename(m['tep'])[:-3]
        if m['vung'] == ma:
            return True
        if m['vung'] != 'loi' or m['id'] in tat or m['id'].startswith('~chat') and 'chat' not in noi:
            return False
        return t.startswith(('dv-', 'media')) or t in chung if dv else not t.startswith('dv-')
    return [m for m in d['man'] if hop(m)]


def _ten_do(khoa):
    """'loi GET /api/x/12' -> 'GET /api/x/#', cùng cách ghi với suc_khoe.do."""
    _, cach, p = khoa.split(' ', 2)
    return f"{cach} {re.sub(r'[0-9]+', '#', p.removeprefix('/tt'))[:80]}"


def _loi_cua(s, ma, m, duong):
    """Sự cố trong Sổ lỗi thuộc chức năng này: xảy ra khi đang mở màn đó, hoặc ở đúng đường API nó gọi."""
    ma = 'trung-tam' if ma == 'tt' else ma
    return [r for r in s['loi'] if r['ma'] == ma and (r['noi'].startswith(f"Màn {m['id']} ") or r['noi'] == f"Màn {m['id']}" or any(p in r['noi'].split() for p in duong))]


def gon(d, s, ma, m):
    """Một chức năng trên một dòng: chạy qua bao nhiêu, dùng bao nhiêu, nhanh chậm, lỗi.
    loi: lỗi phần mềm trong Sổ lỗi, đếm như Sức khỏe hệ thống. bao: báo chậm và cảnh báo trong Sổ lỗi. goc: các chỗ hỏng, chậm gây ra; hai chức năng cùng goc là cùng một chuyện."""
    kh = [k for p in m['duong'] for k in P.khoa_duong(d, m, p)]
    v = [d['chay'][k] for k in kh]
    so = [r for t in dict.fromkeys(map(_ten_do, kh)) if (r := s['duong'].get(('trung-tam' if ma == 'tt' else ma, t)))]  # hai đường cùng một tên đo thì chỉ cộng một lần
    lan, nguoi, het = s['mo'].get((ma, m['id']), (0, 0, 0))
    loi = _loi_cua(s, ma, m, set(m['duong']))
    cham = max((r['p95'] or 0 for r in so if r['lan'] >= 20), default=0)
    hong = sum(r['hong'] for r in so)
    im = not m.get('chung') and not het
    return dict(id=m['id'], ten=m['ten'], nhom=m['nhom'], rieng=m['vung'] not in ('loi', 'tt'), chung=bool(m.get('chung')), man=len(m['js']), api=len(kh), nv=len({t for r in v for t in r['qua']}), bang=len({b for r in v for b in r['bang']}),
                lan=lan, nguoi=nguoi, goi=sum(r['lan'] for r in so), cham=cham, hong=hong, loi=sum(r['muc'] == 'loi' for r in loi), bao=sum(r['muc'] != 'loi' for r in loi),
                goc=[r['duong'] for r in so if r['hong'] or r['lan'] >= 20 and (r['p95'] or 0) > suc_khoe.CHAM] + [r['id'] for r in loi], kiem=sum(bool(r['kiem']) for r in v), doi=len(P.tep_cua(d, m) & _doi()),
                tt='loi' if hong or any(r['muc'] == 'loi' for r in loi) else 'cham' if cham > suc_khoe.CHAM or loi else 'im' if im else 'tot')


def tong_loi(s, ma, ds):
    """Số thật của dự án, mỗi đường gọi và mỗi lỗi chỉ đếm một lần dù nhiều chức năng cùng dùng. ds: các dòng gon().
    {hong, duong, loi}: lượt hỏng, số đường hỏng, lỗi phần mềm trong Sổ lỗi; ngoai: {hong, loi} chưa gắn được với chức năng nào; cu: lỗi chưa sửa đã quá NGAY ngày không gặp."""
    ma = 'trung-tam' if ma == 'tt' else ma
    goc = {g for f in ds for g in f['goc']}
    hong = {r['duong']: r['hong'] for (m, _), r in s['duong'].items() if m == ma and r['hong'] and 'Tệp giao diện' not in r['duong']}  # tệp giao diện hỏng đếm riêng, như Sức khỏe hệ thống
    loi = {r['id'] for r in s['loi'] if r['ma'] == ma and r['muc'] == 'loi'}
    gan = {d: n for d, n in hong.items() if d in goc}
    return dict(hong=sum(gan.values()), duong=len(gan), loi=len(loi & goc), ngoai=dict(hong=sum(hong.values()) - sum(gan.values()), loi=len(loi - goc)), cu=s['loi_cu'].get(ma, 0))


def _doi():
    return set(P.doc_git().get('doi') or ())


def _tim(d, ma):
    r = next((r for r in cac_du_an() if r[0] == ma), None)
    if not r:
        raise Loi('Không có dự án này', 404)
    return r, cua(d, ma, r[2])


@route('GET', '/tt/api/cau-truc/du-an', vai=('chu',))
def xem_da(x):
    """?ma -> {ds: [[mã, tên]], ma, ten, nhom: [[tên nhóm, [chức năng]]], tong: xem tong_loi, ngay}"""
    d, _ = _co()
    ds = cac_du_an()
    (ma, ten, _), man = _tim(d, chuoi(x.q.get('ma'), 40) or ds[0][0])
    s = do()
    r = [gon(d, s, ma, m) for m in man]
    thu_tu = [*dict.fromkeys(d['thu_tu']), 'Khác', 'Dùng chung nhiều màn']
    return dict(ds=[r[:2] for r in ds], ma=ma, ten=ten, ngay=NGAY, tong=tong_loi(s, ma, r), nhom=[[n, sorted((f for f in r if f['nhom'] == n), key=lambda f: -f['lan'])] for n in dict.fromkeys(thu_tu) if any(f['nhom'] == n for f in r)])


@route('GET', '/tt/api/cau-truc/chuc-nang', vai=('chu',))
def xem_cn(x):
    """?ma&man -> dòng chảy của một chức năng: {cn, ten_da, man: [[tệp, việc, [đường]]], api: [...], nv: [[tệp, việc, số API]], bang: [[tên, số đọc, số ghi]], loi, ban, viec}"""
    d, _ = _co()
    (ma, ten, _), man = _tim(d, chuoi(x.q.get('ma'), 40))
    m = next((m for m in man if m['id'] == x.q.get('man')), None)
    if not m:
        raise Loi('Dự án này không có chức năng đó', 404)
    s, api, nv, bang = do(), [], {}, {}
    for p in m['duong']:
        for k in P.khoa_duong(d, m, p):
            v, r = d['chay'][k], s['duong'].get(('trung-tam' if ma == 'tt' else ma, _ten_do(k))) or {}
            api.append(dict(cach=k.split(' ')[1], p=p, tep=v['tep'], dong=v['dong'], ai=v['ai'], kiem=v['kiem'], qua=sorted(v['qua']), bang=v['bang'], lan=r.get('lan', 0), p50=r.get('p50'), p95=r.get('p95'), hong=r.get('hong', 0)))
            for t in v['qua']:
                nv[t] = nv.get(t, 0) + 1
            for b, cach in v['bang'].items():
                bang.setdefault(b, [0, 0])[cach == 'ghi'] += 1
    day = [[t, b, k] for (t, b), k in sorted({(t, b): k for t in nv for b, k, _ in sorted(d['di'].get(t, ()), key=lambda r: r[1]) if b in bang and k in ('doc', 'ghi')}.items())]
    api.sort(key=lambda r: (-r['hong'], -r['lan'], r['p']))
    tim = khong_dau(m['ten'])
    ban = [dict(so=b['so'], luc=b['luc'], chu=v['chu'], loai=v['loai']) for g in lo_trinh.da_lam() for b in g['ban'] for v in b['viec'] if tim in khong_dau(v['chu'])][:6] if len(tim) > 3 else []
    viec = [dict(ma=v['ma'], chu=v['chu'][:200], ten_tt=v['ten_tt']) for v in lo_trinh._mo() if tim in khong_dau(v['chu'])][:5] if so_yeu_cau.duoc_xem(x.user) and len(tim) > 3 else []
    tep = lambda t: d['tep'][t]['mo'] if t in d['tep'] else ''  # noqa: E731
    return dict(cn=gon(d, s, ma, m), ma=ma, ten_da=ten, day=day, man=[[t, tep(t), p] for t, p in m['js'].items()], api=api, nv=[[t, tep(t), n] for t, n in sorted(nv.items(), key=lambda r: -r[1])], bang=[[b, *n] for b, n in sorted(bang.items(), key=lambda r: -sum(r[1]))],
                loi=[dict(id=r['id'], loi=r['loi'][:200], lan=r['lan'], cuoi=r['cuoi']) for r in _loi_cua(s, ma, m, set(m['duong']))[:5]], ban=ban, viec=viec, can=[dict(k=p['k'], ten=p['ten'], tep=r['tep'], ct=r['ct']) for p in d['phep'] if p['muc'] in ('canh', 'xem') and p['k'] not in ('can_thu', 'chua_kiem') for r in p['ds'] if r['tep'] in {*m['js'], *(a['tep'] for a in api)}][:12])


# ---------- Phép soi cần số chạy thật ----------
SONG = {
    'cn_loi': ('Chức năng đang có lỗi', 'canh', 'qc qa leader', 'Người dùng đã gặp thật trong 7 ngày qua, chưa ai đánh dấu đã sửa.', 'Mở chức năng đó xem lỗi ở đường nào, rồi qua Sổ lỗi lấy chi tiết.'),
    'cn_cham': ('Chức năng trả lời chậm', 'canh', 'qc dev', f'Cứ 100 lượt thì có hơn 5 lượt chờ quá {suc_khoe.CHAM} phần nghìn giây.', 'Mở chức năng đó, đường chậm nhất ghi ở cột API. Đường chờ Pancake hay AI thì chậm là do nơi kia.'),
    'cn_im': (f'Chức năng không ai mở trong {NGAY_IM} ngày', 'xem', 'ba leader', 'Làm ra mà không ai dùng: hoặc chưa ai biết, hoặc không hợp việc.', 'Hỏi người đáng lẽ phải dùng. Không cần thì ẩn đi cho menu gọn.')}


def song(d):
    s, ra = do(), {k: [] for k in SONG}
    for ma, ten, khai in cac_du_an():
        for m in cua(d, ma, khai):
            f = gon(d, s, ma, m)
            chung = dict(tep=m['tep'], ct=f"{ten}: {m['ten']}", ma=ma, man=m['id'])
            if f['tt'] == 'loi':
                ra['cn_loi'].append(chung | {'so': f['hong'] + f['loi']})
            if f['cham'] > suc_khoe.CHAM:
                ra['cn_cham'].append(chung | {'so': f['cham']})
            if f['tt'] == 'im':
                ra['cn_im'].append(chung | {'so': f['api']})
    return [dict(k=k, ten=t, muc=mu if ra[k] else 'tot', vai=v.split(), vi=vi, lam=lam, so=len(ra[k]), ds=sorted(ra[k], key=lambda r: -r['so'])[:P.TOI_DA], song=True) for k, (t, mu, v, vi, lam) in SONG.items()]


def cac_phep():
    d, _ = doc()
    return song(d) + d['phep']


@route('GET', '/tt/api/cau-truc/vai', vai=('chu',))
def xem_vai(x):
    """{vai: [[mã, tên]], phep (không kèm danh sách), thua: số dòng bỏ được, ban, doi: số tệp bản này đổi, giao}"""
    d, _ = _co()
    g = P.doc_git()
    kiem = [bool(v['kiem']) for v in d['chay'].values()]
    return dict(vai=P.VAI, phep=[{k: v for k, v in p.items() if k != 'ds'} for p in cac_phep()], thua=d['thua'], ban=g.get('ban', ''), doi=len(g.get('doi') or ()), kiem=[sum(kiem), len(kiem)], truoc=d['truoc'], git=d['git'], giao=so_yeu_cau.duoc_xem(x.user))


@route('GET', '/tt/api/cau-truc/phep', vai=('chu',))
def xem_phep(x):
    """?k=dai -> {k, ten, muc, vai, vi, lam, so, ds: [{tep, so, ct}] tối đa 60 chỗ}"""
    d, _ = _co()
    k = x.q.get('k')
    p = next((p for p in (song(d) if k in SONG else d['phep']) if p['k'] == k), None)
    if not p:
        raise Loi('Không có mục này', 404)
    return p


@route('GET', '/tt/api/cau-truc/mang', vai=('chu',))
def xem_mang(x):
    """{ten, tep: số tệp mỗi mảng, o: [[từ, tới, gọi, đọc, ghi]]}; ?a&b -> {ds: [[tệp gọi, tệp hoặc bảng, loại, số]] tối đa 80, tong}"""
    d, _ = _co()
    g = d['mang']
    if 'a' not in x.q:
        return dict(ten=g['ten'], tep=[sum(v == i for v in g['cua'].values()) for i in range(len(g['ten']))], o=g['o'])
    a, b = x.q.get('a', ''), x.q.get('b', '')
    if not all(i.isascii() and i.isdigit() and int(i[:4]) < len(g['ten']) for i in (a, b)):
        raise Loi('Mảng cần xem chưa đúng')
    ds = [r for r in d['day'] if g['cua'].get(r[0]) == int(a) and g['cua'].get(r[1]) == int(b)]
    xep = {'ghi': 0, 'api': 1, 'nap': 2, 'ten': 3, 'doc': 4}
    return dict(tong=len(ds), ds=sorted(ds, key=lambda r: (xep[r[2]], -r[3]))[:80])
