"""Màn Lịch chăm sóc: ba số theo hạn, bảng tuần, lấy mã theo bộ lọc, dời nhiều việc và rải đều."""
import datetime as dt
import os
import re


def _ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2

    def viec(due, kind='khac', gio='', m=None):
        c = t.khach(m)
        t.sql('DELETE FROM tasks WHERE customer_id=? AND id<>(SELECT MIN(id) FROM tasks WHERE customer_id=?)', c, c)
        t.sql('UPDATE tasks SET kind=?,due=?,gio=? WHERE customer_id=?', kind, due, gio, c)
        return t.sql('SELECT id FROM tasks WHERE customer_id=?', c)[0][0]

    def mot(i):
        return t.sql('SELECT due,gio,so_lan_doi FROM tasks WHERE id=?', i)[0]
    qua = [viec(_ng(-n)) for n in (6, 5, 4, 3, 2, 1)]
    nay, toi, xa = viec(_ng(0), 'goi'), viec(_ng(7)), viec(_ng(8))
    nguoi_khac = viec(_ng(-1), m=s2)

    # ---- Ba số trên cùng ----
    d = s1.get('viec/thang', tu=_ng(20), den=_ng(21))[1]
    ok('quá hạn, hôm nay, 7 ngày tới không theo khoảng đang xem', [d[k]['tong'] for k in ('qua_han', 'hom_nay', 'sap_toi')] == [6, 1, 1] and d['ngay'] == {}, d)

    # ---- Bảng tuần ----
    dong = [viec(_ng(3), gio=g) for g in ('', '14:00', '09:00')]
    b = s1.get('viec/tuan', tu=_ng(0), moi=2)[1]['ngay']
    ok('bảng tuần đủ 7 ngày, mỗi ngày có giới hạn, có giờ lên trước', list(b) == [_ng(i) for i in range(7)] and [v['id'] for v in b[_ng(3)]] == [dong[2], dong[1]] and [v['id'] for v in b[_ng(0)]] == [nay], b.keys())
    ok('bảng tuần lọc loại', [len(v) for v in s1.get('viec/tuan', tu=_ng(0), loai='goi')[1]['ngay'].values()] == [1, 0, 0, 0, 0, 0, 0])
    ok('bảng tuần: tham số sai báo lỗi', s1.get('viec/tuan')[0] == 400 and s1.get('viec/tuan', tu=_ng(0), moi=99)[0] == 400 and s1.get('viec/tuan', tu=_ng(0), loai='x')[0] == 400)
    ok('người khác không thấy việc của mình', all(not v for v in s2.get('viec/tuan', tu=_ng(0), owner=t.id1)[1]['ngay'].values()))
    ok('mã việc theo bộ lọc', s1.get('viec/ma', den=_ng(-1))[1] == {'ids': qua, 'tong': 6} and nguoi_khac in ql.get('viec/ma', den=_ng(-1))[1]['ids'])

    # ---- Dời nhiều việc sang một ngày ----
    def loat(m=s1, **k):
        return m.post('viec/doi_loat', **k)
    truoc = [mot(i) for i in qua]
    st, r = loat(ids=[*qua[:2], nguoi_khac, 999999], due=_ng(3), xem=True)
    ok('xem thử tính đủ mà không ghi gì', st == 200 and r['xong'] == 2 and r['ngay'] == [dict(ngay=_ng(3), co=3, them=2)] and [mot(i) for i in qua] == truoc, r)
    ok('việc người khác, mã lạ thì bỏ qua, không lộ tên', [(b['id'], b['ten']) for b in r['bo_qua']] == [(nguoi_khac, ''), (999999, '')], r['bo_qua'])
    st, r = loat(ids=[qua[0], qua[0], nguoi_khac], due=_ng(9))
    ok('dời thật: đổi ngày, đếm lần dời, ghi lịch sử', r['xong'] == 1 and mot(qua[0]) == (_ng(9), '', 1) and mot(nguoi_khac)[0] == _ng(-1)
       and any('Dời việc' in h['content'] for h in t.xem(t.sql('SELECT customer_id FROM tasks WHERE id=?', qua[0])[0][0])['lich_su']), r)
    ok('đang đúng ngày đó thì giữ, không đếm thêm lần dời', loat(ids=[qua[0]], due=_ng(9))[1]['giu'] == 1 and mot(qua[0])[2] == 1)
    ok('nhật ký ghi một dòng cho cả lượt', len([1 for v, in t.sql("SELECT viec FROM nhat_ky WHERE viec='Dời nhiều việc'")]) == 1)
    for ten, k in (('ngày đã qua', dict(ids=[nay], due=_ng(-1))), ('không chọn việc', dict(ids=[], due=_ng(1))), ('quá 300 việc', dict(ids=list(range(1, 302)), due=_ng(1))),
                   ('mã không phải số', dict(ids=['x'], due=_ng(1))), ('rải quá 14 ngày', dict(ids=[nay], due=_ng(1), rai=15))):
        ok(f'chặn: {ten}', loat(**k)[0] == 400)

    s2.post('viec/doi', id=nguoi_khac, due=_ng(3))
    co = [loat(ql, ids=[xa], due=_ng(3), xem=True, **k)[1]['ngay'][0]['co'] for k in ({}, dict(owner=str(t.id1)), dict(owner=t.id2), dict(owner='0'))]
    ok('xem trước khớp lịch: đang lọc một người thì chỉ đếm việc người đó', co == [4, 3, 1, 0] and loat(ql, ids=[xa], due=_ng(3), owner='x')[0] == 400, co)
    s2.post('viec/doi', id=nguoi_khac, due=_ng(1))
    web = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')
    for f in ('lich.js', 'lich-hop.js'):
        js = open(os.path.join(web, f), encoding='utf-8').read()
        ok(f'{f}: dt dùng thì phải khai trong tệp', not re.search(r'\bdt\.matches', js) or 'const dt = ' in js)

    # ---- Rải đều ----
    st, r = loat(ids=qua[1:], due=_ng(2), rai=3)
    ngay = [mot(i)[0] for i in qua[1:]]
    ok('rải đều có tính việc sẵn có: ngày đang đông nhận ít hơn', [x['co'] + x['them'] for x in r['ngay']] == [3, 3, 2] and [x['co'] for x in r['ngay']] == [0, 3, 0], r['ngay'])
    ok('việc trễ lâu nhất được làm sớm nhất', ngay == sorted(ngay), ngay)
    cn = next(i for i in range(1, 8) if (dt.date.today() + dt.timedelta(days=i)).weekday() == 6)
    r = loat(ids=[nay], due=_ng(cn), rai=2, nghi_cn=True, xem=True)[1]
    ok('bỏ Chủ nhật khi rải', [x['ngay'] for x in r['ngay']] == [_ng(cn + 1), _ng(cn + 2)], r['ngay'])
    hen = viec(_ng(-1), gio='00:00')
    r = loat(ids=[hen], due=_ng(0))[1]
    ok('dời việc cũ về hôm nay mà giờ hẹn đã qua thì bỏ giờ', r['bo_gio'] == (dt.datetime.now().strftime('%H:%M') > '00:00') and mot(hen)[0] == _ng(0), r)
    tam = viec(_ng(1))
    t.sql("UPDATE tasks SET status='tam_dung' WHERE id=?", tam)
    r = loat(ids=[tam, xa], due=_ng(4))[1]
    ok('một việc không dời được không làm hỏng cả lượt', r['xong'] == 1 and r['bo_qua'][0]['id'] == tam and 'sự cố' in r['bo_qua'][0]['vi'] and mot(xa)[0] == _ng(4), r)
    r = loat(ql, ids=[toi, nguoi_khac], due=_ng(5))[1]
    ok('quản lý dời được việc cả đội', r['xong'] == 2 and mot(nguoi_khac)[0] == _ng(5), r)
