"""Phần đưa việc được giao ra ngoài màn của nó: nhắc hạn vào chuông, số chờ trên menu, thẻ từng người ở Văn phòng."""
from . import giao_viec, mt_so, muc_tieu, nen, thong_bao, tin_du_an, viec_chat
from . import ns_nen as N
from .nen import rows

_da_nhac = ['']


def nhac_han():
    """Vòng nền gọi mỗi phút. Từ 8 giờ sáng ngày làm việc, mỗi người một tin gộp: việc trễ, tới hạn hôm nay, ngày mai."""
    luc, nay = N.gio(), N.nay()
    if luc.hour < 8 or _da_nhac[0] == nay:
        return
    mai = nen.lui_ngay(-1, nay)[:10]
    for r in rows(nen.db().execute('SELECT ai,SUM(han<?) tre,SUM(han=?) nay,SUM(han=?) mai FROM giao_viec WHERE bo=0 AND tt<2 AND han<=? GROUP BY 1', (nay, nay, mai, mai))):
        chu = [f'{r[k]} việc {t}' for k, t in (('tre', 'đã trễ hạn'), ('nay', 'tới hạn hôm nay'), ('mai', 'tới hạn ngày mai')) if r[k]]
        if tin_du_an.di_lam(nay, r['ai']):
            thong_bao.bao('viec_han', [r['ai']], 'Bạn có ' + chu[0], (f"Còn {', '.join(chu[1:])}." if chu[1:] else 'Vướng gì thì báo người giao sớm.'), 'muc-tieu?tab=toi', 'Mở việc của tôi', 'Giao việc', khoa=f'viec-han:{nay}')
    _da_nhac[0] = nay


def dem(x):
    """Số trên menu: việc chờ mình nhận, việc trễ, việc chờ mình duyệt."""
    return x.db.execute('SELECT COUNT(*) FROM giao_viec WHERE bo=0 AND ai=? AND (tt=0 OR tt=1 AND han<?)', (x.user['id'], N.nay())).fetchone()[0] + len(giao_viec.cho_duyet(x.user))


N.DEM['viec'] = dem


def cho_van_phong(u, ids):
    """{tài khoản: {kq: tối đa 2, viec: tối đa 3 ưu tiên trước, so, tre, chat?: việc giao trong chat}} cho thẻ ở màn Văn phòng. Chỉ những người mà người xem được thấy việc."""
    thay = None if giao_viec.het(u) else giao_viec.duoi(u) | {u['id']}
    ids = [i for i in ids if i and (thay is None or i in thay)]
    if not ids:
        return {}
    o, nay = ','.join('?' * len(ids)), N.nay()
    kq = {i: {'kq': [], 'viec': [], 'so': 0, 'tre': 0} for i in ids}
    theo = {}
    for v in nen.db().execute(f'SELECT ai,ten,han,uu,kq_id FROM giao_viec WHERE bo=0 AND tt<2 AND ai IN({o}) ORDER BY uu DESC,han,id LIMIT 2000', ids):
        k, tre = kq[v['ai']], v['han'] < nay
        k['so'], k['tre'] = k['so'] + 1, k['tre'] + tre
        if len(k['viec']) < 3 and (v['uu'] or not (k['viec'] and k['viec'][0]['uu'])):  # có việc ưu tiên thì chỉ bày việc ưu tiên
            k['viec'].append({'ten': v['ten'], 'han': v['han'], 'tre': tre, 'uu': v['uu']})
        if v['kq_id']:
            theo.setdefault(v['ai'], []).append(v['kq_id'])
    ds = muc_tieu.hien(rows(nen.db().execute(muc_tieu.COT + ' AND m.quy=? ORDER BY m.id,k.thu_tu', (mt_so.quy_cua(nay),))), u)
    for i in ids:  # kết quả mình đứng tên trước, chưa đứng tên kết quả nào thì lấy kết quả mà việc của mình đang phục vụ
        minh = [k for k in ds if k['ai'] and k['ai']['id'] == i] or [k for k in ds if k['id'] in theo.get(i, ())]
        kq[i]['kq'] = [{c: k[c] for c in ('ten', 'p', 'nhip', 'muc', 'nay', 'dich', 'dv', 'an')} for k in minh[:2]]
    for i, c in viec_chat.cho_the(u['id'], ids).items():
        kq[i]['chat'] = c
    return {i: k for i, k in kq.items() if k['kq'] or k['so'] or 'chat' in k}
