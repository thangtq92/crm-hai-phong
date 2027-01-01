"""Quy trình chăm lại: sửa mốc trong Cài đặt, lịch mới theo ngay, việc cũ giữ nguyên, lời nhắn đi theo mốc, báo cáo và chia khách cùng một bộ mốc."""
import json
import os
import sqlite3
from datetime import date, timedelta


def ng(n):
    return (date.today() + timedelta(days=n)).isoformat()


def _khai(d):
    """Bộ mốc không có ngày 45, để chắc không chỗ nào còn viết cứng số đó."""
    p = os.path.join(d, 'du_an.json')
    with open(p, encoding='utf-8-sig') as f:
        k = json.load(f)
    k.update(moc_follow={'1': 'Gửi thông tin', '3': 'Giải đáp', '7': 'Hỏi lại'}, moc_cskh={'0': 'Hướng dẫn', '3': 'Hỏi trải nghiệm', '30': 'Hỏi nhu cầu thêm', '60': 'Giữ liên hệ'})
    k.pop('quy_trinh', None)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(k, f, ensure_ascii=False)
    p = os.path.join(d, 'kich_ban.json')
    with open(p, encoding='utf-8-sig') as f:
        k = json.load(f)
    k.update(follow=[dict(moc=m, ten=t, loi=f'Lời ngày {m}') for m, t in ((1, 'Gửi thông tin'), (3, 'Giải đáp'), (7, 'Hỏi lại'))],
             cskh=[dict(moc=m, ten=t, loi=f'Lời sau mua {m}') for m, t in ((0, 'Hướng dẫn'), (3, 'Hỏi trải nghiệm'), (30, 'Hỏi nhu cầu thêm'), (60, 'Giữ liên hệ'))] + [dict(moc=None, ten='Câu chung', loi='Chung')])
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(k, f, ensure_ascii=False)


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    lich = lambda c, k='cskh': t.sql("SELECT milestone,due FROM tasks WHERE customer_id=? AND kind=? AND status IN('cho','tam_dung') ORDER BY milestone", c, k)
    da_nhan = lambda: (c := t.khach(), t.giao(t.don(c)[1]['id']))[0]

    def tep(ten='du_an.json'):
        with open(os.path.join(t.du_an, ten), encoding='utf-8') as f:
            return json.load(f)

    def than(q, **doi):
        return {k: q[k] for k in ('phien', 'mua_lai', 'dinh_ky', 'hoi_lai')} | {b: [dict(n=m['n'], ten=m['ten'], loi=m['loi'], cu=m['n']) for m in q[b]] for b in ('follow', 'cskh')} | doi

    st, q = ql.get('quy_trinh')
    ok('mở được quy trình, đủ mốc dự án khai', st == 200 and [m['n'] for m in q['cskh']] == [0, 3, 30, 60] and [m['n'] for m in q['follow']] == [1, 3, 7], q)
    ok('không có ngày 45 thì lấy mốc gần nhất làm lúc mời mua lại', q['mua_lai'] == 30, q['mua_lai'])

    # Đến kỳ mua lại chạy theo mốc của dự án
    cu = da_nhan()
    ok('lịch theo mốc đang dùng', lich(cu) == [(n, ng(n)) for n in (0, 3, 30, 60)], lich(cu))
    ky = da_nhan()
    t.sql("UPDATE tasks SET due=? WHERE customer_id=? AND milestone=30", ng(0), ky)
    t.ql.get('viec')
    ok('tới mốc mời mua lại thì sang Đến kỳ Resale', t.tt(ky) == 'Đến kỳ Resale', t.tt(ky))
    t.ghi(ky, 'Đã nói chuyện', task_id=next(v['id'] for v in t.viec(ky, 'cskh') if v['milestone'] == 30))
    ok('gọi xong thì ra khỏi kỳ', t.tt(ky) == 'Đang CSKH', t.tt(ky))
    cho_ky = da_nhan()

    # Quyền và dữ liệu sai
    ok('sale không xem, không sửa được', s1.get('quy_trinh')[0] == 403 and s1.post('quy_trinh/luu', **than(q))[0] == 403)
    truoc = tep(), tep('kich_ban.json')
    moc = lambda *a: [dict(n=n, ten=ten, loi='', cu=None) for n, ten in a]
    sai = {'không có mốc': dict(cskh=[]), 'trùng ngày': dict(cskh=moc((3, 'Một'), (3, 'Hai'))), 'trùng tên': dict(cskh=moc((3, 'Một'), (4, 'Một'))), 'thiếu tên': dict(follow=moc((3, ' '))),
           'ngày âm': dict(cskh=moc((-1, 'Một'))), 'khách chưa mua từ ngày 0': dict(follow=moc((0, 'Một'))), 'quá 999 ngày': dict(cskh=moc((1000, 'Một'))), 'ngày là chữ': dict(cskh=moc(('ba', 'Một'))),
           'mốc mời không có': dict(mua_lai=31), 'hỏi lại quá dày': dict(dinh_ky=1), 'tên có ở cả hai bên': dict(follow=moc((1, 'Hướng dẫn'))), 'quá 20 mốc': dict(cskh=moc(*((i, f'V{i}') for i in range(21)))),
           'mốc là chuỗi': dict(cskh=['x']), 'mốc cũ gửi hai lần': dict(cskh=[dict(n=30, ten='A', loi='', cu=30), dict(n=31, ten='B', loi='', cu=30)])}
    for ten, d in sai.items():
        r = ql.post('quy_trinh/luu', **than(q, **d))
        ok(f'chặn: {ten}', r[0] == 400 and r[1].get('loi'), r)
    ok('bị chặn thì tệp không đổi', (tep(), tep('kich_ban.json')) == truoc)
    ok('không đổi gì thì không ghi', ql.post('quy_trinh/luu', **than(q))[1].get('doi') is False and tep() == truoc[0])

    # Đổi: ngày 30 thành 25, bỏ 60, thêm 40, đổi tên ngày 3 của khách chưa mua
    v0 = ql.get('meta')[1]
    d = than(q, mua_lai=25, dinh_ky=50, hoi_lai=20)
    d['cskh'] = [d['cskh'][0], dict(n=40, ten='Báo hàng mới', loi='Có hàng mới', cu=None), dict(n=25, ten='Hỏi nhu cầu thêm', loi='Lời sau mua 30', cu=30), d['cskh'][1]]
    d['follow'][1]['ten'] = 'Giải đáp kỹ'
    st, r = ql.post('quy_trinh/luu', **d)
    ok('lưu được', st == 200 and r['doi'], r)
    k = tep()
    ok('ghi vào khai báo dự án, xếp theo ngày', list(k['moc_cskh'].items()) == [('0', 'Hướng dẫn'), ('3', 'Hỏi trải nghiệm'), ('25', 'Hỏi nhu cầu thêm'), ('40', 'Báo hàng mới')] and k['moc_follow']['3'] == 'Giải đáp kỹ', k['moc_cskh'])
    ok('phần khác của khai báo giữ nguyên', {a: b for a, b in k.items() if a not in ('moc_follow', 'moc_cskh', 'quy_trinh')} == {a: b for a, b in truoc[0].items() if a not in ('moc_follow', 'moc_cskh')})
    kb = {m['moc']: m['loi'] for m in tep('kich_ban.json')['cskh']}
    ok('lời nhắn đi theo mốc, câu chung còn', kb == {0: 'Lời sau mua 0', 3: 'Lời sau mua 3', 25: 'Lời sau mua 30', 40: 'Có hàng mới', None: 'Chung'}, kb)
    ls = os.listdir(os.path.join(t.du_an, 'lich-su'))
    with open(os.path.join(t.du_an, 'lich-su', ls[0], 'du_an.json'), encoding='utf-8') as f:
        ok('bản cũ được cất lại', len(ls) == 1 and json.load(f) == truoc[0])
    meta = ql.get('meta')[1]
    ok('giao diện nhận mốc mới, máy đang mở biết để tải lại', list(meta['moc_cskh']) == ['0', '3', '25', '40'] and meta['quy_trinh'] == dict(mua_lai=25, dinh_ky=50, hoi_lai=20)
       and meta['cd_v'] != v0['cd_v'], (meta.get('moc_cskh'), meta.get('quy_trinh')))
    ok('có trong nhật ký', t.sql("SELECT chi_tiet FROM nhat_ky WHERE viec='Đổi quy trình chăm lại'")[0][0].startswith('Khách chưa mua: '))
    ok('sửa bằng trang cũ thì báo tải lại', ql.post('quy_trinh/luu', **than(q))[0] == 409)

    # Lịch
    ok('việc đã giao giữ nguyên', lich(cu) == [(n, ng(n)) for n in (0, 3, 30, 60)], lich(cu))
    moi = da_nhan()
    ok('đơn giao sau đó chạy lịch mới', lich(moi) == [(n, ng(n)) for n in (0, 3, 25, 40)], lich(moi))
    t.sql("UPDATE tasks SET due=? WHERE customer_id=? AND milestone=30", ng(0), cho_ky)
    t.sql("UPDATE tasks SET due=? WHERE customer_id=? AND milestone=25", ng(0), moi)
    ql.get('viec')
    ok('mốc mời cũ và mới đều đưa khách vào kỳ mua lại', (t.tt(cho_ky), t.tt(moi)) == ('Đến kỳ Resale',) * 2, (t.tt(cho_ky), t.tt(moi)))
    t.sql("UPDATE tasks SET status='huy' WHERE customer_id=? AND milestone<>40", moi)
    t.sql("UPDATE tasks SET due=? WHERE customer_id=? AND milestone=40", ng(0), moi)
    t.ghi(moi, 'Đã nói chuyện', task_id=next(v['id'] for v in t.viec(moi, 'cskh') if v['milestone'] == 40))
    ok('hết mốc: hỏi thăm lại theo số ngày đã đặt', [v['due'] for v in t.viec(moi)] == [ng(50)], t.viec(moi))
    ct = ql.get('cham_lai', tu=ng(0), den=ng(0))[1]['chi_tiet']['C']['theo_moc']
    ok('báo cáo vẫn đọc được mốc đã bỏ', any(m['khoa'] == 30 and m['name'] == 'Ngày 30: Hỏi nhu cầu thêm' and m['lan'] for m in ct) and {25, 40} <= {m['khoa'] for m in ct}, ct)
    bc = {n['khoa']: n['mo'] for n in ql.get('bao_cao/khach_hang', tu=ng(-6), den=ng(0))[1]['nhom']}
    ok('nhóm khách trong báo cáo theo quy trình', '25 ngày' in bc['moi'] and '41' in bc['sap'], bc)

    # Mở lại phần mềm vẫn đúng: khai báo hợp lệ
    from crm import du_an
    ok('khai báo mới qua được phép kiểm khi mở máy', du_an.kiem(tep()) == [], du_an.kiem(tep()))

    # Khách rơi khỏi quy trình, chia khách theo cùng bộ mốc
    kho = [t.khach(ql) for _ in range(3)]
    for i, c in enumerate(kho):
        if i < 2:
            t.giao(t.don(c, ql)[1]['id'], ql)
        t.sql("DELETE FROM tasks WHERE customer_id=?", c)
        t.sql("UPDATE activities SET created=? WHERE customer_id=?", ng(-12), c)
        t.sql("UPDATE customers SET owner_id=NULL,trong_kho=1,created=? WHERE id=?", ng(-90), c)
        t.sql("UPDATE orders SET created=?,delivered=? WHERE customer_id=?", ng(-12), ng(-10), c)
    db = sqlite3.connect(t.db_path)
    cot = {r[1] for r in db.execute('PRAGMA table_info(customers)')}
    db.close()
    if 'so_don_mua' in cot:  # dự án giữ số gộp ở bảng khách
        for c in kho[:2]:
            t.sql('UPDATE customers SET so_don_mua=1,tien_mua=500000,mua_cuoi=? WHERE id=?', ng(-10), c)
    n = ql.get('quy_trinh/ngoai')[1]
    ok('đếm đúng khách chưa ai phụ trách', (n['cho_chia'], n['da_mua'], n['nguoi']) == (3, 2, 2), n)
    ok('sale không thấy số cả đội', s1.get('quy_trinh/ngoai')[0] == 403)
    c0 = t.khach()
    t.sql("DELETE FROM tasks WHERE customer_id=?", c0)
    n = ql.get('quy_trinh/ngoai')[1]
    ds = ql.get('khach', loc='khong_lich')[1]
    ok('khách trống lịch khớp danh sách mở ra', n['trong_lich'] == ds['tong'] == 1, (n, ds['tong']))
    c1 = t.khach()  # chưa giao ai, cũng trống lịch: không thuộc ô "Đã giao nhưng trống lịch"
    t.sql("DELETE FROM tasks WHERE customer_id=?", c1)
    t.sql("UPDATE customers SET owner_id=NULL WHERE id=?", c1)
    n, mo = ql.get('quy_trinh/ngoai')[1], lambda loc, m=ql: m.get('khach', loc=loc)[1]
    ok('thêm khách chưa giao: ô đã giao mà trống lịch vẫn bằng danh sách mở ra', n['trong_lich'] == mo('trong_lich')['tong'] == 1 and mo('trong_lich')['ds'][0]['id'] == c0 and mo('khong_lich')['tong'] == 2, n)
    ok('danh sách trống lịch giữ phạm vi từng người', (mo('trong_lich', s1)['tong'], mo('trong_lich', t.s2)['tong']) == (1, 0))
    t.sql("DELETE FROM customers WHERE id=?", c1)
    t.sql("UPDATE tasks SET due=? WHERE customer_id=?", ng(-9), cu)
    n = ql.get('quy_trinh/ngoai')[1]
    ok('quá hạn: mỗi khách đếm một lần, khớp danh sách mở ra', (n['qua_han'], n['tre_lau']) == (1, 1) and ql.get('khach', loc='qua_han')[1]['tong'] == 1, n)

    g, h = t.khach(), t.khach()  # g chỉ trễ việc theo dõi giao hàng; h trễ việc gọi mới 2 ngày
    t.sql("UPDATE tasks SET due=?,kind='giao' WHERE customer_id=?", ng(-9), g)
    t.sql("UPDATE tasks SET due=?,kind='goi' WHERE customer_id=?", ng(-2), h)
    n = ql.get('quy_trinh/ngoai')[1]
    ok('quá hạn chưa gọi, trễ lâu: bằng đúng danh sách mở ra, không lẫn việc giao', (n['qua_han'], n['tre_lau']) == (mo('tre_lien_he')['tong'], mo('tre_lau')['tong']) == (2, 1) and mo('qua_han')['tong'] == 3, n)
    t.sql("UPDATE customers SET trong_kho=1 WHERE id=?", h)
    ok('khách trong kho còn việc trễ: ô và danh sách vẫn bằng nhau', ql.get('quy_trinh/ngoai')[1]['qua_han'] == mo('tre_lien_he')['tong'] == 2)
    for c in (g, h):
        t.sql("DELETE FROM tasks WHERE customer_id=?", c)
        t.sql("DELETE FROM customers WHERE id=?", c)
    n = ql.get('quy_trinh/ngoai')[1]

    ch = ql.get('chia_khach')[1]
    dem = {x['khoa']: x['so'] for x in ch['nhom']}
    ok('chia khách cũ đếm khớp số khách rơi', dem['vua_mua'] == 2 and dem['chua_mua'] == 1 and sum(dem.values()) + ch['cho'] == n['cho_chia'], dem)
    ok('số khách theo hạng trong từng nhóm cộng lại đúng số của nhóm', all(sum(x['hang'].values()) == x['so'] for x in ch['nhom']), ch['nhom'])
    b = dict(nhom=['vua_mua', 'chua_mua'], nguoi=[t.id1], moi_ngay=20, so_ngay=2, tu=ng(0), ca_chu_nhat=True)
    x = ql.post('chia_khach/xem', **b)[1]
    ok('xem trước đủ khách', x.get('so') == 3, x)
    r = ql.post('chia_khach/luu', **b, dau=x['dau'])
    ok('chia xong: việc đầu hôm nay, các mốc sau đúng quy trình đang dùng', r[0] == 200 and [lich(c) for c in kho[:2]] == [[(3, ng(0)), (25, ng(15)), (40, ng(30))]] * 2, (r, [lich(c) for c in kho[:2]]))
    n = ql.get('quy_trinh/ngoai')[1]
    ok('chia xong thì không còn khách rơi', n['cho_chia'] == 0, n)
    ok('sale không chia được', s1.get('chia_khach')[0] == 403)
    ok('khách đã chia mà chưa có đơn vẫn xóa được, không để lại dấu', ql.post('khach/xoa', id=kho[2])[0] == 200 and t.sql('SELECT COUNT(*) FROM chia_khach WHERE customer_id=?', kho[2]) == [(0,)])


kiem.chep, kiem.sua_khai = True, _khai
