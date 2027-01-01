"""Roadmap của Kế hoạch dự án Dịch vụ: việc chưa xong xếp vào quý này và bốn quý sau, xong hết từng quý thì dự án đạt tới bao nhiêu phần trăm, và đích của từng quý. API ở api_dv_roadmap.py.

Quý lấy theo hạn của hạng mục, không có bảng xếp quý riêng: đổi quý là đổi hạn, nên mọi màn khác luôn khớp. Việc quá hạn mà chưa xong nằm ở quý này.
cot, dk, a: câu chọn cột và bộ lọc của api_dich_vu. Mọi con số đếm trên đủ dữ liệu, số dòng gửi đi có giới hạn và luôn nói còn thiếu bao nhiêu."""
from . import core, dich_vu as dv, dv_ht as H, dv_kieu as K
from .core import Loi, bay_gio, chuoi, cong_ngay, hom_nay, nhat_ky, rows

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_chang(quy TEXT PRIMARY KEY, ten TEXT NOT NULL, dich TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL);
"""
SO_QUY = 5  # quý đang chạy và bốn quý sau
SAU, KHONG = 'sau', 'khong'  # hạn xa hơn năm quý, và chưa có hạn
GAP = 7  # hạn còn từ bấy nhiêu ngày trở xuống, hoặc đã qua, thì là gấp
DONG = 500
THEO = {'nhom': 'Danh mục', 'gd': 'Giai đoạn', 'nguoi': 'Người làm'}


def cac_quy(nay):
    ds = [H.ma_ky('quy', nay)]
    while len(ds) < SO_QUY:
        ds.append(H.ma_ky('quy', cong_ngay(H.khoang(ds[-1])[1], 1)))
    return ds


def _hang(h, theo):
    """Mã hàng của một việc. Theo người: u<mã> người làm chính, k phía khách, n đội ngoài, a nhân sự AI, 0 chưa giao."""
    if theo != 'nguoi':
        return h[theo]
    return 'k' if h['ben'] == 'khach' else f"u{h['lam_id']}" if h['lam_id'] else 'a' if h['ai'] else 'n' if h['lam_ngoai'] else '0'


def _xep_hang(db, theo, dem):
    """[{id, ten, cha, tong, xong}] theo thứ tự người lập kế hoạch đã xếp; theo người thì ai nhiều việc chưa xong đứng trước."""
    if theo == 'nguoi':
        ds = [dict(id=k, ten='', cha='') for k in sorted(dem, key=lambda k: ('0uank'.index(k[0]), dem[k][1] - dem[k][0], k))]
    else:
        biet = [n for n in K._nhanh(db, theo) if n['id'] in dem]
        co = {n['id'] for n in biet}
        ds = biet + [dict(id=k, ten=k or '', cha='') for k in sorted((k for k in dem if k not in co), key=lambda k: (not k, str(k)))]
    return [n | dict(tong=dem[n['id']][0], xong=dem[n['id']][1]) for n in ds]


def xem(db, cot, dk, a, theo):
    """{nay, theo, tong, xong, bat, gap, giao, chang [{q, ten, tu, den, tong, gap, giao, toi, dich}], hang, ds [... q, hg, gap], thieu}.
    bat: phần trăm đã xong lúc này; toi: xong hết tới chặng đó thì đạt bao nhiêu phần trăm."""
    if theo not in THEO:
        raise Loi('Cách chia hàng không hợp lệ')
    nay = hom_nay()
    quy, gan = cac_quy(nay), cong_ngay(nay, GAP)
    chang = {q: dict(q=q, ten=H.ten_ky(q), tu=(k := H.khoang(q))[0], den=k[1], tong=0, gap=0, giao=0) for q in quy}
    chang |= {q: dict(q=q, ten=t, tu='', den='', tong=0, gap=0, giao=0) for q, t in ((SAU, 'Về sau'), (KHONG, 'Chưa có hạn'))}
    cuoi, dem, mo, xong = chang[quy[-1]]['den'], {}, [], 0
    for h in db.execute(f'SELECT h.id,h.han,h.tt,h.uu,h.ben,h.lam_id,h.lam_ngoai,h.ai,h.nhom,COALESCE(g.id,0) gd {K.TU} WHERE {dk}', a):
        d = dem.setdefault(_hang(h, theo), [0, 0])
        d[0] += 1
        if h['tt'] == dv.XONG:
            d[1] += 1
            xong += 1
            continue
        q = KHONG if not h['han'] else SAU if h['han'] > cuoi else max(quy[0], H.ma_ky('quy', h['han']))
        gap = h['uu'] == 2 or bool(h['han']) and h['han'] <= gan
        c = chang[q]
        c['tong'] += 1
        c['gap'] += gap
        c['giao'] += not dv.chua_giao(h)
        mo.append(dict(id=h['id'], q=q, hg=_hang(h, theo), gap=gap, xep=(list(chang).index(q), not gap, h['han'] or '9', -h['uu'], h['id'])))
    tong = xong + len(mo)
    dich = {r['quy']: dict(ten=r['ten'], dich=r['dich']) for r in db.execute(f"SELECT quy,ten,dich FROM dv_chang WHERE quy IN({K._hoi(quy)})", quy)}
    dat = xong
    for q, c in chang.items():
        dat += c['tong']
        c.update(toi=dat * 100 // max(1, tong), dich=dich.get(q))
    mo.sort(key=lambda h: h.pop('xep'))
    gui = mo[:DONG]
    day = {h['id']: h for h in rows(db.execute(f'{cot} WHERE h.id IN({K._hoi(gui)})', [h['id'] for h in gui]))} if gui else {}
    return dict(nay=nay, theo=theo, tong=tong, xong=xong, bat=xong * 100 // max(1, tong), gap=sum(c['gap'] for c in chang.values()), giao=sum(c['giao'] for c in chang.values()),
                chang=[c for q, c in chang.items() if c['tong'] or q not in (SAU, KHONG)], hang=_xep_hang(db, theo, dem), ds=[day[h['id']] | h for h in gui], thieu=len(mo) - len(gui))


def dat_dich(x, b):
    """{quy, ten, dich}: đích của một quý, chung cho cả dự án. Để trống cả hai ô thì bỏ đích."""
    q, ten, dich = b.get('quy'), chuoi(b.get('ten'), 80), chuoi(b.get('dich'), 500)
    if q not in cac_quy(hom_nay()):
        raise Loi('Chỉ đặt đích cho quý này và bốn quý sau')
    if dich and not ten:
        raise Loi('Đặt tên chặng cho dễ nhận ra')
    if ten:
        x.db.execute('INSERT OR REPLACE INTO dv_chang(quy,ten,dich,boi,luc) VALUES(?,?,?,?,?)', (q, ten, dich, x.user['id'], bay_gio()))
    else:
        x.db.execute('DELETE FROM dv_chang WHERE quy=?', (q,))
    nhat_ky(x.db, x.user['id'], 'Đặt đích quý' if ten else 'Bỏ đích quý', f'{H.ten_ky(q)}: {ten}' if ten else H.ten_ky(q))
