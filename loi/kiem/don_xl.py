"""Đơn hàng phần xử lý đơn: nguồn đơn, Page, quảng cáo, gọi xác nhận, nợ hàng, thẻ, hạng khách, cảnh báo, ngày đi, tiền, xếp cột, quyền."""
import datetime as dt
import os
import re
import sqlite3
import time

from crm import core, don_pos, don_xl, hang
from kiem.pancake import Gia, don_gia, noi, utc

N = 1440


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def ham(t):
    """Các hàm đọc, không cần máy chủ."""
    k = don_xl.phan_kenh
    ra = [k('9', 'p', ''), k('9', '', 'google'), k('', 'p', ''), k('', 'p', 'zalo'), k('', '', 'tiktok'), k(nguon_khach='Facebook Ads'), k(nguon_khach='Zalo'),
          k(nguon_khach='Hotline'), k(nguon_khach='Giới thiệu'), k(), k(nguon_khach='Gian hàng 1', pos=True)]
    t.ok('nguồn đơn', ra == (['ads_fb', 'ads_khac', 'tu_nhien', 'zalo', *['tu_nhien'] * 2, 'zalo', *['tu_nhien'] * 4] if don_xl.CAN_ID  # dự án khai ads_can_id: không có ID thì chỉ là Zalo hoặc tự nhiên
         else ['ads_fb', 'ads_khac', 'tu_nhien', 'zalo', 'ads_khac', 'ads_fb', 'zalo', 'goi_dien', 'khac', 'chua_ro', 'chua_ro']), ra)
    d = don_xl.doc_the
    ra = [d('["Đổi size", "ĐỔI MẪU"]'), d('["Hoàn hàng"]'), d('["Hoàn thành"]'), d('["Gửi lại đơn"]'), d('["Khách quen"]'), d('')]
    t.ok('đọc thẻ nơi bán', ra == [('doi_size', 'doi_mau'), ('hoan',), (), ('gui_lai',), (), ()], ra)
    g = hang.ma_gon
    ra = [g('BD522', 'Bộ quần dài áo cộc BD522'), g('MAU01', 'Mẫu áo 01'), g('sp-1a', 'Bộ quần dài áo cộc BD522'), g('goi', 'Dầu gội'), g('goi', ''), g('kem', 'Kem SPF50'), g('bo', 'Bộ BD522 và BD531')]
    t.ok('chữ ở ô chọn mã chỉ còn mã', ra == ['BD522', 'MAU01', 'BD522', 'Dầu gội', 'goi', 'Kem SPF50', 'Bộ BD522 và BD531'], ra)
    web = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web')
    with open(os.path.join(web, 'css', 'don.css'), encoding='utf-8') as f, open(os.path.join(web, 'js', 'don.js'), encoding='utf-8') as j:
        css, js = f.read(), j.read()
    mo = ' '.join(re.search(r'^[^@\n]*' + re.escape(c) + r' \{([^}]*)\}', css, re.M)[1] for c in ('.don-them', '.don-them:popover-open'))
    t.ok('tấm Thêm lọc: tên sản phẩm dài không đẩy nút Xong ra ngoài, tấm không cao quá màn, mở ô mã thì đặt lại chỗ',
         'minmax(0, 1fr)' in mo and 'max-height: calc(100dvh' in mo and 'overflow-y: auto' in mo and re.search(r"khung\.addEventListener\('toggle', [^\n]*datCho\(\)[^\n]*, true\)", js), mo)
    h = don_xl.hang_khach
    t.ok('hạng theo cả số đơn lẫn tiền', [h(0, 0), h(1, 9 * 10**7), h(2, 100), h(2, 3_000_000), h(2, 5_000_000), h(3, 1), h(4, 1)] == ['moi', 'moi', 'quen', 'than_thiet', 'vip', 'than_thiet', 'vip'])
    o = dict(status='Chờ giao', paid_at='', pay='COD', total=500, nguon='', cu=0)

    def td(a=None, b=None, **x):
        return don_xl.tien_don({**o, **x}, a, b)
    ra = [td(), td(pay='Chuyển khoản'), td(pay='Chuyển khoản', paid_at='x'), td(paid_at='x'), td(status='Hủy đơn'), td(nguon='pancake'), td(-1, -1, nguon='pancake'),
          td(200, 300, nguon='pancake'), td(0, 500, nguon='pancake', status='Giao thành công', paid_at='x'), td(cu=1)]
    t.ok('tiền: chưa biết thì để trống, không thành 0', ra == [(0, 500), (0, 0), (500, 0), (0, 0), (0, 0), (None, None), (None, None), (200, 300), (0, 0), (None, None)], ra)


def gop(t):
    c = sqlite3.connect(':memory:')
    c.row_factory = sqlite3.Row
    c.executescript(core.SCHEMA)
    don_xl.ghi_goi(c, 5, 'khong_nghe', '', 1)
    don_xl.ghi(c, 7, no_hang=1, the='["hoan"]')
    don_xl.ghi_goi(c, 7, 'da_xac_nhan', '', 1)
    don_xl.gop(c, 7, 5)
    don_xl.ghi(c, 8, no_hang=1)
    don_xl.gop(c, 8, 9)
    ra = [tuple(r) for r in c.execute('SELECT order_id, goi_tt, goi_lan, no_hang FROM don_xl ORDER BY 1')]
    t.ok('gộp hai đơn: lịch sử gọi về chung, không để sót dòng của đơn đã bỏ', ra == [(5, 'da_xac_nhan', 2, None), (9, 'chua', 0, 1)], ra)
    c.close()


def bao_no(t, lay, oa, oc):
    """Báo cáo nợ hàng: khớp danh sách đơn, khớp dòng hàng trong kho, đúng phạm vi người xem. oa đang nợ, oc thì chưa."""
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    bao = lambda m=ql, **q: m.get('don/no_hang', **q)[1]  # noqa: E731
    mot = bao()
    ok('báo cáo nợ: chỉ đơn đang nợ', mot['don'] == 1 and mot['doanh_so'] == lay(no=1)['tien'] > 0, mot)
    s1.post('don/danh_dau', id=oc, no_hang=1)
    r, d = bao(), lay(no=1)
    that = {m: (n, sd, tien) for m, n, sd, tien in t.sql('SELECT ma, SUM(so_luong), COUNT(DISTINCT order_id), SUM(so_luong*gia) FROM don_dong WHERE tang=0 AND order_id IN(?,?) GROUP BY ma', oa, oc)}
    ok('báo cáo nợ: số đơn, doanh số bằng danh sách đang lọc', (r['don'], r['doanh_so']) == (2, d['tien']) == (d['tong'], sum(o['total'] for o in d['ds'])), (r, d['tong'], d['tien']))
    ok('báo cáo nợ: số món, số đơn, tiền từng mã khớp dòng hàng', len(that) > 1 and {x['ma']: (x['mon'], x['don'], x['tien']) for x in r['ds']} == that and r['so_ma'] == len(that) and r['mon'] == sum(v[0] for v in that.values()), (r['ds'], that))
    ok('báo cáo nợ: màu, size cộng lại bằng số món, mã nợ nhiều đứng trước', all(sum(l['mon'] for l in x['loai']) == x['mon'] for x in r['ds']) and [x['mon'] for x in r['ds']] == sorted((x['mon'] for x in r['ds']), reverse=True), r['ds'])
    ok('báo cáo nợ: bấm mã nào ra đúng số đơn của mã đó', all(lay(no=1, ma_sp=x['ma'])['tong'] == x['don'] for x in r['ds']))
    ok('báo cáo nợ: theo bộ lọc ngày', bao(den=ng(-1))['don'] == 0 and bao(tu=ng(0))['don'] == 2 and bao(no='0')['don'] == 2)
    ok('báo cáo nợ: sale khác không thấy, chưa đăng nhập bị chặn', bao(s2)['don'] == 0 and bao(s2)['ds'] == [] and bao(s1)['don'] == 2 and t.la.get('don/no_hang')[0] == 401, bao(s2))
    s1.post('don/danh_dau', id=oc, no_hang=0)
    ok('báo cáo nợ: hết nợ thì số giảm ngay', bao() == mot, bao())


def kiem(t):
    ham(t)
    gop(t)
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2

    def lay(m=ql, **q):
        return m.get('don', **q)[1]

    def ids(**q):
        return [o['id'] for o in lay(**q)['ds']]

    def mot(oid):
        return next(o for o in lay()['ds'] if o['id'] == oid)
    a, b, c = t.khach(name='An Bình', source='Zalo'), t.khach(name='Bảo'), t.khach(name='Cúc')
    oa, ob, oc = t.don(a)[1]['id'], t.don(b, xa=0, xit=0, pay='Chuyển khoản')[1]['id'], t.don(c, goi=2)[1]['id']
    x = mot(oa)
    ok('dòng đơn đủ trường mới', set(don_xl.COT_KEM) <= set(x) and isinstance(x['hang'], str) and x['sale_chot'] == 'sale1', x)
    ok('đơn mới: chưa gọi, không nợ, không thẻ', x['goi'] == dict(tt='chua', ten='Chưa gọi', lan=0, luc='', boi='', ghi='') and x['no_hang']['co'] == 0 and x['the'] == []
       and x['canh_bao'] is None and x['di_luc'] == '', x)
    ok('nguồn theo hồ sơ khách', x['kenh'] == 'zalo' and mot(ob)['kenh'] == ('tu_nhien' if don_xl.CAN_ID else 'chua_ro'), x['kenh'])
    ok('tiền đơn CRM', (x['da_ck'], x['cod']) == (0, x['total']) and mot(ob)['cod'] == 0)

    # Nhà mạng theo đầu số
    ok('nhà mạng: đủ đầu số', [don_xl.nha_mang(x) for x in ('0961234567', '0861234567', '0321234567', '0911234567', '0881234567', '0851234567', '0901234567', '0701234567', '0891234567', '0921234567', '0561234567', '0591234567', '')]
       == ['viettel'] * 3 + ['vina'] * 3 + ['mobi'] * 3 + ['khac'] * 3 + [''])
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'core.js'), encoding='utf-8') as f:
        mau = re.findall(r"\['(\w+)', '([^']+)', /(.+?)/\]", re.search(r'const MANG = .*', f.read())[0])
    ok('nhà mạng: nhãn trên trình duyệt khớp máy chủ ở mọi đầu số', {k: t for k, t, _ in mau} == don_xl.MANG and all(
        next(k for k, _, m in mau if re.search(m, s)) == don_xl.nha_mang(s) for s in (f'0{i:02}1234567' for i in range(100))), mau)
    ok('nhà mạng: tên viết tắt cho gọn', (don_xl.MANG['vina'], don_xl.MANG['mobi']) == ('Vina', 'Mobi'), don_xl.MANG)
    dem_mang = {m: {o['id'] for o in lay(mang=m)['ds']} for m in don_xl.MANG}
    ok('nhà mạng: lọc đúng nhãn từng dòng, không sót đơn nào', all(o['id'] in dem_mang[o['mang']] and o['mang_ten'] == don_xl.MANG[o['mang']] for o in lay()['ds']) and sum(map(len, dem_mang.values())) == 3, dem_mang)

    # Gọi xác nhận
    lh = t.sql("SELECT COUNT(*) FROM activities WHERE type='lien_he'")
    ok('gọi lần 1, lần 2', s1.post('don/goi', id=oa, tt='khong_nghe', ghi='máy bận')[0] == 200 and s1.post('don/goi', id=oa, tt='da_xac_nhan')[1]['goi']['lan'] == 2)
    g = mot(oa)['goi']
    ok('hiện lần gọi mới nhất', (g['tt'], g['ten'], g['lan'], g['boi'], g['ghi']) == ('da_xac_nhan', 'Đã xác nhận', 2, 'sale1', '') and g['luc'][:10] == ng(0), g)
    ls = ql.get('don/goi', id=oa)[1]['ds']
    ok('lịch sử gọi, mới trước', [(r['tt'], r['ghi'], r['boi']) for r in ls] == [('da_xac_nhan', '', 'sale1'), ('khong_nghe', 'máy bận', 'sale1')], ls)
    ok('gọi được ghi vào lịch sử khách, không tính là lần liên hệ', any('gọi xác nhận lần 1' in h['content'] for h in t.xem(a)['lich_su'] if h['type'] == 'don')
       and t.sql("SELECT COUNT(*) FROM activities WHERE type='lien_he'") == lh)
    ok('đặt lại vì bấm nhầm', s1.post('don/goi', id=ob, tt='sai_so')[0] == 200 and s1.post('don/goi', id=ob, tt='chua')[1]['goi']['lan'] == 1 and mot(ob)['goi']['tt'] == 'chua')
    ok('kết quả gọi lạ', s1.post('don/goi', id=oa, tt='xyz')[0] == 400 and s1.post('don/goi', id=oa, tt=['chua'])[0] == 400 and s1.post('don/goi', id=99999, tt='chua')[0] == 404)
    ok('lọc theo gọi', ids(goi='da_xac_nhan') == [oa] and set(ids(goi='chua')) == {ob, oc})

    # Đánh dấu: chỉ đổi trường có gửi
    r = s1.post('don/danh_dau', id=oa, the=['doi_mau', 'gui_lai'], no_hang=1, no_ghi='chờ xưởng', no_hen=ng(3))
    ok('đánh dấu', r[0] == 200 and [h['ma'] for h in r[1]['the']] == ['doi_mau', 'gui_lai'] and r[1]['no_hang'] == dict(co=1, ghi='chờ xưởng', hen=ng(3)), r)
    s1.post('don/danh_dau', id=oa, kenh='goi_dien')
    x = mot(oa)
    ok('đổi nguồn không mất thẻ, nợ hàng', x['kenh'] == 'goi_dien' and x['kenh_tay'] == 1 and len(x['the']) == 2 and x['no_hang']['co'] == 1 and x['goi']['lan'] == 2, x)
    # YC-140: đã gọi xác nhận xong mà việc vẫn nằm ở Việc hôm nay
    han = lambda o: t.sql("SELECT due FROM tasks WHERE order_id=? AND kind='giao' AND status='cho'", o)[0][0]  # noqa: E731
    con = lambda o: bool(t.sql("SELECT 1 FROM tasks WHERE order_id=? AND kind='giao' AND status='cho' AND due<=?", o, ng(0)))  # noqa: E731
    t.sql("UPDATE tasks SET due=? WHERE order_id=? AND kind='giao'", ng(-2), oa)
    s1.post('don/goi', id=oa, tt='khong_nghe')
    ok('không nghe máy thì việc vẫn còn ở hôm nay', con(oa) and han(oa) == ng(-2), han(oa))
    s1.post('don/goi', id=oa, tt='da_xac_nhan')
    ok('đã xác nhận thì việc rời hôm nay, mai hiện lại nếu chưa giao', not con(oa) and han(oa) == ng(1), han(oa))
    t.sql("UPDATE tasks SET due=? WHERE order_id=? AND kind='giao'", ng(5), oa)
    s1.post('don/goi', id=oa, tt='da_xac_nhan')
    ok('hẹn giao xa hơn thì giữ nguyên', han(oa) == ng(5), han(oa))
    ok('lọc nợ hàng, thẻ, nguồn', ids(no=1) == [oa] and ids(the='gui_lai') == [oa] and ids(the='hoan') == [] and ids(kenh='goi_dien') == [oa] and ids(kenh='goi_dien', goi='chua') == [])

    def so_nk():
        return sum('Đánh dấu đơn' in str(r) for r in t.sql('SELECT * FROM nhat_ky'))
    n = so_nk()
    ok('ghi nhật ký, gửi lại y cũ thì không ghi thêm', n == 2 and s1.post('don/danh_dau', id=oa, kenh='goi_dien')[0] == 200 and so_nk() == n, n)
    bao_no(t, lay, oa, oc)
    r = s1.post('don/danh_dau', id=oa, kenh='', the=[], no_hang=0)[1]
    ok('trả nguồn về như cũ, bỏ thẻ, hết nợ', r == dict(ok=True, kenh='zalo', kenh_ten='Zalo', kenh_tay=0, the=[], no_hang=dict(co=0, ghi='', hen='')), r)
    ra = [s1.post('don/danh_dau', id=oa, **k)[0] for k in (dict(the='hoan'), dict(the=['x']), dict(kenh='x'), dict(no_hang=5), dict(no_hang=1, no_hen='mai'))]
    ok('dữ liệu lạ bị chặn', ra == [400] * 5 and mot(oa)['no_hang']['co'] == 0, ra)
    ok('bộ lọc lạ', [ql.get('don', **{k: 'x'})[0] for k in ('kenh', 'goi', 'the', 'hang', 'xep', 'ngay_theo')] == [400] * 6)

    # Quyền
    ok('sale khác không gọi, không đánh dấu, không xem lịch sử', [s2.post('don/goi', id=oa, tt='chua')[0], s2.post('don/danh_dau', id=oa, no_hang=1)[0], s2.get('don/goi', id=oa)[0]] == [404] * 3)
    ok('số đếm trong phạm vi người xem', sum(k['so'] for k in lay(s2)['loc_moi']['kenh']) == 0 and sum(k['so'] for k in lay(s1)['loc_moi']['kenh']) == 3)

    # Ngày đi, xếp cột
    ok('chưa đi thì không có ở lọc ngày đi', ids(ngay_theo='di', tu=ng(0)) == [])
    t.giao(oc, st='Đang giao')
    t.giao(ob, st='Đang giao')
    t.sql('UPDATE don_xl SET di_luc=? WHERE order_id=?', ng(-3) + 'T09:00:00', oc)
    x = lay()
    ok('chưa gọi chỉ tính đơn Chờ giao', ids(goi='chua') == [] and x['loc_moi']['goi'][0] == dict(ma='chua', ten='Chưa gọi', so=0) and mot(oc)['goi']['tt'] == 'chua', x['loc_moi']['goi'])
    ok('ngày đi của đơn CRM', mot(ob)['di_luc'][:10] == ng(0) and ids(ngay_theo='di', tu=ng(0), den=ng(0)) == [ob] and ids(ngay_theo='di', den=ng(-1)) == [oc]
       and ids(ngay_theo='di', tu=ng(-3), den=ng(0), xep='di', giam=0) == [oc, ob])
    ok('đơn đã đi thì không đánh dấu nợ hàng', s1.post('don/danh_dau', id=ob, no_hang=1)[0] == 400)
    ql.post('don/lui', id=ob, ly_do='bấm nhầm')
    ok('lùi về Chờ giao thì hết ngày đi, lại cần gọi', mot(ob)['di_luc'] == '' and ids(goi='chua') == [ob])
    t.sql('UPDATE orders SET total=CASE id WHEN ? THEN 300 WHEN ? THEN 100 ELSE 200 END', oa, ob)
    ok('xếp theo tiền', ids(xep='tien') == [oa, oc, ob] and ids(xep='tien', giam=0) == [ob, oc, oa])
    ok('xếp trên toàn bộ rồi mới cắt trang', [ids(xep='tien', moi_trang=1, trang=p) for p in (1, 2, 3)] == [[oa], [oc], [ob]])
    ok('xếp kèm trạng thái', ids(xep='tien', giam=0, status='Chờ giao') == [ob, oa])
    ok('không có ngày đi thì đứng cuối cả hai chiều', ids(xep='di')[0] == oc and ids(xep='di', giam=0)[0] == oc)
    ok('chọn mọi đơn theo bộ lọc mới', [o['id'] for o in lay(chi_id=1, goi='da_xac_nhan')['ds']] == [oa])

    # Hạng khách, cảnh báo hoàn
    for _ in range(4):
        t.giao(t.don(c, them_don=True)[1]['id'])
    x = lay(khach=c)['ds'][0]
    ok('khách 4 đơn là VIP', x['so_don_mua'] == 4 and x['hang_khach'] == dict(ma='vip', ten='VIP') and x['tien_mua'] > 0, x)
    ok('lọc hạng, xếp theo số đơn', {o['customer_id'] for o in lay(hang='vip')['ds']} == {c} and lay(xep='so_don', giam=0)['ds'][0]['customer_id'] != c)
    for _ in range(2):
        o = t.don(b, them_don=True)[1]['id']
        t.giao(o, st='Đang giao')
        t.giao(o, st='Hoàn hàng', reason='khách không nhận')
    x = lay(canh=1)
    ok('cảnh báo hoàn nhiều', {o['customer_id'] for o in x['ds']} == {b} and x['ds'][0]['canh_bao'] == dict(bao_xau=0, hoan=2, nhan=0) and x['loc_moi']['canh'] == x['tong'] == 3, x['ds'][:1])
    so = {r['ma']: r['so'] for r in x['loc_moi']['rui_ro']}
    ok('khách rủi ro: lọc và đếm khớp', {o['customer_id'] for o in lay(rui_ro='bom')['ds']} == {b} and so == dict(co=3, bom=3, hoan=3, huy=0) and x['can_lam']['rui_ro'] == lay(rui_ro='co', status='Chờ giao')['tong'] == 1, (so, x['can_lam']))
    huy = [t.don(a, them_don=True)[1]['id'] for _ in range(2)]
    ok('chưa hủy thì chưa rủi ro', ids(rui_ro='huy') == [])
    for o in huy:
        t.giao(o, st='Hủy đơn', reason='khách đổi ý')
    ok('hủy từ 2 đơn, nhiều hơn số đã nhận: hay hủy', set(ids(rui_ro='huy')) >= set(huy) and mot(huy[0])['hay_huy'] == 2 and ql.get('don', rui_ro='la')[0] == 400)
    t.sql(f"DELETE FROM orders WHERE id IN({','.join(map(str, huy))})")
    khop_so(t, lay)
    v, d = ql.get('don/xem', id=oa)[1], mot(oa)
    ok('xem một đơn có cùng các trường', all(v[k] == d[k] for k in don_xl.COT_KEM), v)
    pos(t, lay)


def khop_so(t, lay):
    """Số trên bộ lọc phải bằng số đơn bấm vào thấy, kể cả khi đang tìm chữ, đang ở một tab, đang lọc nhanh hay đã chọn ô khác."""
    lech, co = [], 0
    for dang in (dict(q='an binh'), dict(q='cuc', goi='chua'), dict(status='Giao thành công'), dict(status='Chờ giao', hang='moi'), dict(loc='tre'), dict(loc='chua_thu'), dict(kenh='zalo'),
                 *([dict(loc='de_so'), dict(q='0905', status='Chờ giao')] if don_pos.co() else [])):
        x = lay(**dang)
        for k, ds in x['loc_moi'].items():
            for m in ([dict(ma=1, so=ds)] if isinstance(ds, int) else ds):
                n = lay(**{**dang, k: m['ma']})['tong']
                co += n > 0
                lech += [(dang, k, m['ma'], m['so'], n)] if n != m['so'] else []
        bo = {k: v for k, v in dang.items() if k != 'kenh'}
        mong, kenh = lay(**bo)['tinh'], x['loc_moi']['kenh']
        if (sum(k.get('so_don', k['so']) for k in kenh), sum(k['tien'] for k in kenh)) != (mong['so_don'], mong['doanh_thu']):
            lech.append((dang, 'kênh', kenh, mong))
    t.ok('số trên ô lọc theo chữ tìm, tab và các ô khác; nguồn đơn cộng lại bằng số đơn, doanh thu đầu màn', co > 10 and not lech, (co, lech[:5]))
    for k, ds in lay()['loc_moi'].items():
        for m in ([dict(ma=1, so=ds)] if isinstance(ds, int) else ds):
            n = lay(**{k: m['ma']})['tong']
            t.ok(f'số đếm khớp bộ lọc {k} {m["ma"]}', n == m['so'], (n, m))


def ma_page(t, lay):
    """Lọc mã sản phẩm, Page, tình trạng cùng lúc: số trong ô này phải đúng theo các ô kia. So với tự đếm từng đơn, không dùng lại cách đếm của máy chủ."""
    ok, ds = t.ok, lay(moi_trang=200)['ds']
    dong = {}
    for oid, ma in t.sql('SELECT DISTINCT order_id, ma FROM don_dong WHERE tang=0'):
        dong.setdefault(oid, set()).add(ma)
    ma_page_ = dict(t.sql('SELECT order_id, page_id FROM don_pos'))
    cac_ma, muc = sorted({m for o in ds for m in dong.get(o['id'], ())}), sorted({o['muc'] for o in ds})

    def dem(khoa, dk):
        so = {}
        for o in ds:
            if dk(o):
                for k in khoa(o):
                    so[k] = so.get(k, 0) + 1
        return so
    cua = lambda o: dong.get(o['id'], ())
    trang = lambda o: [p for p in [ma_page_.get(o['id'])] if p]
    lech = []
    for m in cac_ma:
        x = lay(ma_sp=m, moi_trang=200)
        if {o['id'] for o in x['ds']} != {o['id'] for o in ds if m in cua(o)}:
            lech.append(('đơn', m))
        if {p['ma']: p['so'] for p in x['loc_moi']['page']} != dem(trang, lambda o: m in cua(o)):
            lech.append(('page', m))
        if {k: v for k, v in x['muc'].items() if v} != dem(lambda o: [o['muc']], lambda o: m in cua(o)):
            lech.append(('mục', m))
    for tt in muc:
        x = lay(status=tt)['loc_moi']
        if {p['ma']: p['so'] for p in x['ma_sp']} != dem(cua, lambda o: o['muc'] == tt) or {p['ma']: p['so'] for p in x['page']} != dem(trang, lambda o: o['muc'] == tt):
            lech.append(('mã, page theo mục', tt))
    x = {p['ma']: p['so'] for p in lay(page='p1')['loc_moi']['ma_sp']}
    ok('mã sản phẩm, Page, tình trạng: số ô này theo đúng các ô kia', cac_ma and len(muc) > 1 and not lech and x and x == dem(cua, lambda o: 'p1' in trang(o)), (cac_ma, muc, lech, x))
    x = lay(ma_sp='KHONG-CO', page='p1')
    ok('mã không có đơn nào: danh sách trống, ô đang chọn vẫn còn', x['tong'] == 0 and dict(ma='KHONG-CO', ten='KHONG-CO', so=0) in x['loc_moi']['ma_sp'] and [(p['ten'], p['so']) for p in x['loc_moi']['page']] == [('Page Một', 0)], x['loc_moi'])
    ok('ô mã theo phạm vi người xem', not lay(t.s2)['loc_moi']['ma_sp'] or lay(t.s2)['tong'] > 0)
    hai = cac_ma[:2]
    x = lay(ma_sp=' {0},{1},{0},'.format(*hai), moi_trang=200)
    ok('chọn hai mã: đơn có một trong hai, đơn có cả hai chỉ đếm một lần, số ở ô mã không đổi', len(hai) == 2 and {o['id'] for o in x['ds']} == {o['id'] for o in ds if set(hai) & set(cua(o))} and x['tong'] == len(x['ds'])
       and {p['ma']: p['so'] for p in x['loc_moi']['ma_sp']} == dem(cua, lambda o: True) and {p['ma']: p['so'] for p in x['loc_moi']['page']} == dem(trang, lambda o: set(hai) & set(cua(o))), (hai, x['tong']))
    x = lay(ma_sp=f'{hai[0]},KHONG-CO', moi_trang=200)
    ok('một mã có đơn, một mã không: vẫn ra đơn của mã có', x['tong'] == lay(ma_sp=hai[0])['tong'] > 0 and dict(ma='KHONG-CO', ten='KHONG-CO', so=0) in x['loc_moi']['ma_sp'])
    ok('chọn mọi đơn đang lọc theo hai mã', {o['id'] for o in lay(ma_sp=','.join(hai), chi_id=1)['ds']} == {o['id'] for o in ds if set(hai) & set(cua(o))})
    ok('quá nhiều mã hay mã quá dài thì báo lỗi', [t.ql.get('don', ma_sp=v)[0] for v in (','.join(f'M{i}' for i in range(301)), 'x' * 41)] == [400, 400])
    m = cac_ma[0]
    ok('tìm chữ cùng lúc với lọc mã', {o['id'] for o in lay(ma_sp=m, q='0905000101')['ds']} == {o['id'] for o in ds if o['phone'] == '0905000101' and m in cua(o)})


def pos(t, lay):
    """Đơn từ POS Cake: tiền, Page, quảng cáo, thẻ, chờ hàng; đọc lại đơn cũ thì điền được phần tiền."""
    ok, ql = t.ok, t.ql
    gia = Gia()
    chung = dict(p_utm_campaign='', page_id='p1', account_name='Facebook')
    don_gia(gia, '0905000101', 11, tao=-5, ad_id='6123456789012', tags=[{'name': 'Đổi size'}, {'name': 'Khách quen'}], cod=120000, prepaid=100000,
            assigning_seller={'id': 'nv9', 'name': 'Sale Chưa Khớp'}, **chung)
    don_gia(gia, '0905000102', 2, tao=-3 * N, status_history=[{'status': 2, 'updated_at': utc(-2 * N)}], **chung)
    don_gia(gia, '0905000103', 1, tao=-3)
    don_gia(gia, '0905000104', 6, tao=-3)
    noi(t, gia)
    t.sql("INSERT OR REPLACE INTO pos_nguon(shop,id,ten) VALUES('77','p1','Page Một')")
    t.sql("INSERT OR REPLACE INTO pos_camp(shop,id,ten,qc) VALUES('77','c1','Camp Thử','[\"6123456789012\"]')")
    ds = {o['phone']: o for o in lay()['ds']}
    a, b, c = (ds[f'090500010{i}'] for i in (1, 2, 3))

    def lai_a():
        return next(o for o in lay()['ds'] if o['id'] == a['id'])
    ra = (a['kenh'], a['quang_cao'], a['camp_ten'], a['page_ten'], a['sale_chot'])
    ok('POS: quảng cáo, chiến dịch, Page, sale', ra == ('ads_fb', '6123456789012', 'Camp Thử', 'Page Một', 'Sale Chưa Khớp'), ra)
    ok('POS: Page không có quảng cáo là tự nhiên, có ngày đi', b['kenh'] == 'tu_nhien' and b['di_luc'][:10] == ng(-2), (b['kenh'], b['di_luc']))
    ok('POS: tiền đã trả, COD còn thu', (a['da_ck'], a['cod'], c['da_ck'], c['cod']) == (100000, 120000, 0, c['total']), (a['da_ck'], a['cod'], c['da_ck'], c['cod']))
    ok('POS: chờ hàng là nợ hàng', a['no_hang']['co'] == 1 and [o['id'] for o in lay(no=1)['ds']] == [a['id']])
    ok('POS: thẻ đọc từ tên thẻ', a['the'] == [dict(ma='doi_size', ten='Đổi size', pos=1)], a['the'])
    r = ql.post('don/danh_dau', id=a['id'], the=['doi_size'], no_hang=True, no_ghi='chờ vải')
    ok('POS: gửi lại thẻ và nợ hàng sẵn có thì không khóa cứng theo tay', r[0] == 200 and t.sql('SELECT the, no_hang, no_ghi FROM don_xl WHERE order_id=?', a['id']) == [('[]', None, 'chờ vải')], r)
    ok('đơn POS vẫn đánh dấu được trong CRM', ql.post('don/danh_dau', id=a['id'], the=['gui_lai'], no_hang=0)[0] == 200 and ql.post('don/goi', id=a['id'], tt='hen_lai', ghi='chiều')[0] == 200)
    x = lai_a()
    ok('thẻ gộp từ hai nơi, hết nợ theo người đánh dấu', [(h['ma'], h['pos']) for h in x['the']] == [('doi_size', 1), ('gui_lai', 0)] and x['no_hang']['co'] == 0, x['the'])
    ok('lọc Page, ngày đi', len(lay(page='p1')['ds']) == 2 and [o['id'] for o in lay(ngay_theo='di', tu=ng(-2), den=ng(-2))['ds']] == [b['id']])
    t.sql("INSERT OR REPLACE INTO pos_sdt(sdt,nhan,hoan,canh_bao) VALUES('0905000103',5,0,1)")
    ra = [o['canh_bao'] for o in lay(canh=1, khach=c['customer_id'])['ds']]
    ok('SĐT báo xấu', ra == [dict(bao_xau=1, hoan=0, nhan=5)], ra)
    khop_so(t, lay)
    ma_page(t, lay)
    # Bản cũ chưa có phần tiền
    t.sql('UPDATE don_pos SET da_tra=-1, cod=-1')
    x = lai_a()
    ok('chưa đọc lại thì tiền để trống', x['da_ck'] is None and x['cod'] is None)

    def dem():
        return t.sql('SELECT (SELECT COUNT(*) FROM activities), (SELECT COUNT(*) FROM tasks), (SELECT COUNT(*) FROM orders)')
    t.sql("UPDATE settings SET value=json_set(value,'$.ban_doc',4) WHERE key='nguon_pancake'")
    truoc = dem()
    ql.post('nguon/pancake/ngay')
    for _ in range(100):
        if t.sql('SELECT MIN(cod) FROM don_pos')[0][0] >= 0:
            break
        time.sleep(.1)
    x = lai_a()
    ok('đọc lại thì điền tiền, giữ phần đánh dấu, không sinh việc', (x['da_ck'], x['cod'], x['goi']['tt'], len(x['the'])) == (100000, 120000, 'hen_lai', 2) and truoc == dem(), x)
    gia.sv.shutdown()
