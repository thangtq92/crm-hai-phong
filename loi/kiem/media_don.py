"""Phòng Media, đơn từ video: nối bằng mã trên đơn, một đơn một video, phần chưa rõ, mua lại, khớp báo cáo Doanh số, quyền xem tiền và lãi, chỗ gắn lãi thật."""
import json
import os
import subprocess
import sys

from .pancake import Gia, don_gia, noi
from .pos_ban import ng

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = 'media/don'
FB = 'https://www.facebook.com/'
QC1, QC_LA, BAI2 = '1200000111', '1200000888', '7700000222'
# Chạy trên bản dữ liệu của bài kiểm với một hàm lãi giả đặt vào chỗ gắn
MA_LAI = r"""import sys, json; sys.path.insert(0, sys.argv[1])
import server
from crm import core, media_don
class X:
    q = json.loads(sys.argv[2]); user = {'id': 1}
    def co(self, *k): return True
with core.LOCK:
    x = X(); x.db = core.db(); nhan = []
    def gia(db, ds): nhan.extend(ds); return {i: 1000 for i in ds}
    media_don.LAI_DON = gia; du = media_don.tinh(x)
    media_don.LAI_DON = lambda db, ds: {i: 1000 for i in ds if i != max(ds)}; thieu = media_don.tinh(x)
print('KQ' + json.dumps([du, thieu, nhan]))"""


def _video(t, ten, link='', buoc=5, boi=None, mau=0):
    """Một video đã duyệt, ghi thẳng vào dữ liệu tạm."""
    t.sql('INSERT INTO md_bai(ten,buoc,dang,boi,created,updated,mau) VALUES(?,?,?,?,?,?,?)', ten, buoc, 'x', boi, ng(0), ng(0), mau)
    i = t.sql('SELECT MAX(id) FROM md_bai')[0][0]
    t.sql('INSERT INTO md_kq(bai_id,phien,tt,link_dang,created) VALUES(?,1,1,?,?)', i, link, ng(0))
    return i


def kiem(t):
    ok, ql, a, b = t.ok, t.ql, t.s1, t.s2
    N, gia = 60 * 24, Gia()
    s = lambda n: f'0900000{n:03d}'

    def ko(ten, kq, ma):
        ok(ten, kq[0] == ma and isinstance(kq[1], dict) and kq[1].get('loi') and 'Traceback' not in str(kq[1]), kq)

    # Mỗi đơn 2 món 100.000, giảm 10.000, phí giao 30.000: 220.000
    don_gia(gia, s(1), 3, tao=-40 * N, ad_id=QC1)
    don_gia(gia, s(1), 3, tao=-20 * N)                                      # mua lại sau 20 ngày, đơn không mang mã
    don_gia(gia, s(2), 3, tao=-40 * N, ad_id=QC1, post_id=f'900_{BAI2}')    # hai mã của hai video: theo mã quảng cáo
    don_gia(gia, s(2), 3, tao=-40 * N)                                      # cùng ngày, không phải mua lại
    don_gia(gia, s(3), 3, tao=-5 * N, post_id=f'900_{BAI2}')                # chỉ có mã bài, chưa đủ 30 ngày
    don_gia(gia, s(3), 3, tao=-2 * N)                                       # đã mua lại nhưng khách chưa đủ ngày
    don_gia(gia, s(4), 3, tao=-10 * N, ad_id='1200000999', post_id=BAI2)    # mã quảng cáo chưa gắn, mã bài đã có
    don_gia(gia, s(5), 1, tao=-10 * N, ad_id=QC_LA)                         # mã chưa thuộc video nào
    don_gia(gia, s(6), 5, tao=-10 * N, ad_id=QC1)                           # hoàn
    don_gia(gia, s(7), 6, tao=-10 * N, ad_id=QC1)                           # hủy
    don_gia(gia, s(8), 1, tao=-10 * N, post_id='900_7700000333')            # link bài này nằm ở hai video
    noi(t, gia, 60)
    v1, v2 = _video(t, 'Video Một', boi=t.id1), _video(t, 'Video Hai', FB + f'trang/posts/{BAI2}')
    v3, v4 = _video(t, 'Video Ba', FB + 'trang/posts/7700000333'), _video(t, 'Video Bốn', FB + 'permalink.php?story_fbid=7700000333&id=900')
    nhap, mau = _video(t, 'Video đang làm', buoc=3), _video(t, 'Video mẫu', FB + 'trang/posts/7700000333', mau=1)
    ky = dict(tu=ng(-50), den=ng(0))
    xem = lambda m=ql, **k: m.get(D, **{**ky, **k})
    dong = lambda d: {r['id']: r for r in d['ds']}

    # ---------- Gắn mã ----------
    ok('gắn mã quảng cáo', ql.post(D + '/ma', id=v1, loai='qc', ma=QC1)[0] == 200)
    ok('gắn lại đúng mã đó không ra dòng thứ hai', ql.post(D + '/ma', id=v1, loai='qc', ma=QC1)[0] == 200 and t.sql('SELECT COUNT(*) FROM md_ma_qc')[0][0] == 1)
    ko('một mã không ở hai video', ql.post(D + '/ma', id=v2, loai='qc', ma=QC1), 409)
    ko('mã đã đọc được từ link của video khác', ql.post(D + '/ma', id=v1, loai='bai', ma=BAI2), 409)
    ko('video chưa duyệt chưa gắn được', ql.post(D + '/ma', id=nhap, loai='qc', ma='1200000777'), 409)
    ko('video mẫu không gắn được', ql.post(D + '/ma', id=mau, loai='qc', ma='1200000777'), 409)
    for sai in ('', 'abc', '12', "1' OR 1=1", FB + 'reel/7700000555', 'https://example.com/posts/7700000555', FB + 'trang/posts/pfbid02abc', ['1']):
        ko(f'mã sai bị chặn: {str(sai)[:30]}', ql.post(D + '/ma', id=v1, loai='qc', ma=sai), 400)
    ko('loại mã lạ bị chặn', ql.post(D + '/ma', id=v1, loai='khac', ma='1200000777'), 400)
    r = ql.post(D + '/ma', id=v1, loai='qc', ma='https://adsmanager.facebook.com/adsmanager/manage/ads?selected_ad_ids=1200000666')[1]
    ok('link quảng cáo đọc ra mã', r == dict(loai='qc', ma='1200000666'), r)
    ok('gỡ được mã gắn tay', ql.post(D + '/ma/bo', loai='qc', ma='1200000666')[0] == 200)
    ko('gỡ mã không có', ql.post(D + '/ma/bo', loai='qc', ma='1200000666'), 404)

    # ---------- Số ----------
    st, d = xem()
    ok('đọc được', st == 200, d)
    g = dong(d)
    lay = lambda r: (r['don'], r['tien'], r['hoan'])
    ok('video theo mã quảng cáo, đơn hủy và hoàn không tính doanh thu', lay(g[v1]) == (2, 440000, 1), g[v1])
    ok('video theo mã bài đọc từ link', lay(g[v2]) == (2, 440000, 0) and g[v2]['ma'] == [dict(loai='bai', ma=BAI2, tay=False)], g[v2])
    ok('đơn hai mã đếm một lần, có báo', d['hai'] == 1 and d['ro'] == {**d['ro'], 'don': 4, 'tien': 880000, 'hoan': 1}, d['ro'])
    ok('link ở hai video thì không tính cho video nào', v3 not in g and v4 not in g and d['ma_trung'] == ['7700000333'], d['ma_trung'])
    ok('chưa rõ video tách theo lý do', [d['chua'][k] for k in ('don', 'co_ma', 'khong_ma', 'ngoai_pos')] == [5, 2, 3, 0], d['chua'])
    ok('các phần cộng lại bằng cả kỳ', all(d['ro'][k] + d['chua'][k] == d['ca_ky'][k] == sum(r[k] for r in d['ds']) + d['chua'][k] for k in ('don', 'tien', 'hoan')), d)
    bc = ql.get('bao_cao', **ky)[1]['tong']
    ok('khớp báo cáo Doanh số cùng kỳ', (d['ca_ky']['don'], d['ca_ky']['tien']) == (bc['so_don'], bc['doanh_thu']), (d['ca_ky'], bc['so_don'], bc['doanh_thu']))
    ok('mua lại trong 30 ngày, cùng ngày không tính', (g[v1]['khach'], g[v1]['du'], g[v1]['lai_mua']) == (2, 2, 1), g[v1])
    ok('chưa qua đủ ngày thì nằm ngoài tỷ lệ', (g[v2]['khach'], g[v2]['du'], g[v2]['lai_mua']) == (2, 0, 0), g[v2])
    ok('60 ngày thì chưa khách nào đủ', dong(xem(ngay=60)[1])[v1]['du'] == 0)
    ko('số ngày lạ bị chặn', xem(ngay=45), 400)
    ok('dưới 5 video thì chưa kết luận loại nào thắng', d['theo_dang'] and not any(r['du'] for r in d['theo_dang']), d['theo_dang'])
    ok('phân trang', len(xem(moi=1)[1]['ds']) == 1 and xem(moi=1, trang=2)[1]['tong'] == 2)
    ok('chưa có lãi thì để trống, không phải 0', d['co_lai'] is False and all(r['lai'] is None for r in d['ds']), d['ds'])
    c = ql.get(D + '/chua', **ky)[1]
    ok('mã chưa gắn kèm số đơn', {(r['loai'], r['ma'], r['don']) for r in c['ds']} == {('qc', QC_LA, 1), ('bai', '7700000333', 1)} and c['tong'] == 2, c)
    ql.post(D + '/ma', id=v3, loai='bai', ma='900_7700000333')
    ql.post(D + '/ma', id=v2, loai='qc', ma=QC_LA)
    d2 = xem()[1]
    ok('gắn tay xong đơn về đúng video, tổng không đổi', lay(dong(d2)[v3]) == (1, 220000, 0) and lay(dong(d2)[v2]) == (3, 660000, 0) and d2['ca_ky'] == d['ca_ky'] and not d2['ma_trung'], d2['ds'])
    t.sql('UPDATE md_bai SET bo=1 WHERE id IN(?,?)', v3, v4)
    ok('bỏ video thì đơn về chưa rõ', v3 not in dong(xem()[1]) and xem()[1]['chua']['co_ma'] == 1)

    # Đủ 5 video nhưng cả nhóm mới có vài đơn thì vẫn chưa kết luận
    them = [_video(t, f'Video thêm {i}', FB + f'trang/posts/77000009{i:02d}') for i in range(3)]
    kh, tay = t.sql('SELECT MIN(id) FROM customers')[0][0], []

    def len_don(n):
        for _ in range(n):
            t.sql("INSERT INTO orders(customer_id,hang,nguon,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,'x','pancake',90000,90000,'x','0900000001','x','COD','','Giao thành công',?)", kh, ng(-1) + 'T08:00:00')
            tay.append(t.sql('SELECT MAX(id) FROM orders')[0][0])
            t.sql("INSERT INTO don_pos(order_id,shop,ma,tt_goc,quang_cao) VALUES(?,'77',?,3,?)", tay[-1], f'tay{tay[-1]}', QC1)
        d = xem()[1]
        return d.get('du_don'), [(r['so'], r['don'], r['du']) for r in d['theo_dang']]
    ok('5 video mà 9 đơn thì chưa kết luận', len_don(4) == (10, [(5, 9, False)]), xem()[1]['theo_dang'])
    ok('5 video và 10 đơn thì kết luận được', len_don(1) == (10, [(5, 10, True)]), xem()[1]['theo_dang'])
    for i in tay:
        t.sql('DELETE FROM don_pos WHERE order_id=?', i)
        t.sql('DELETE FROM orders WHERE id=?', i)
    for i in them:
        t.sql('UPDATE md_bai SET bo=1 WHERE id=?', i)

    # ---------- Quyền ----------
    ko('chưa đăng nhập', t.la.get(D), 401)
    ko('không có màn Phòng Media', a.get(D), 403)

    def vai(i, ten, *q):
        r = ql.post('vai_tro/luu', ten=ten, mo_ta='', quyen=['phong-media', *q])
        t.sql('UPDATE users SET role=? WHERE id=?', r[1].get('id') or t.sql('SELECT id FROM vai_tro WHERE ten=?', ten)[0][0], i)
    vai(t.id1, 'Làm media', 'media_ghi', 'ghi')
    vai(t.id2, 'Xem số', 'xem_het', 'bc_hieu_qua')
    ko('làm media không thấy doanh thu cả đội', a.get(D, **ky), 403)
    ko('làm media không thấy tiền của mã chưa gắn', a.get(D + '/chua', **ky), 403)
    ok('làm media gắn được mã vào video của mình', a.post(D + '/ma', id=v1, loai='qc', ma='1200000555')[0] == 200)
    ko('không gắn được vào video của người khác', a.post(D + '/ma', id=v2, loai='qc', ma='1200000554'), 403)
    ko('không gỡ được mã ở video của người khác', a.post(D + '/ma/bo', loai='qc', ma=QC_LA), 403)
    ok('chỉ được chọn video mình sửa được', [r['id'] for r in a.get(D + '/video')[1]['ds']] == [v1], a.get(D + '/video'))
    r = a.get(D + '/ma', id=v2)[1]
    ok('xem mã của video khác thì được, không có số tiền', r['sua'] is False and all(set(m) == {'loai', 'ma', 'tay'} for m in r['ds']), r)
    st, d = b.get(D, **ky)
    ok('được xem số cả đội nhưng không có quyền giá vốn: không có lãi', st == 200 and 'co_lai' not in d and all('lai' not in r and 'lai_thieu' not in r for r in d['ds']), d)
    ko('chỉ xem thì không gắn được mã', b.post(D + '/ma', id=v1, loai='qc', ma='1200000553'), 403)

    # ---------- Chỗ gắn lãi thật theo đơn ----------
    env = {**os.environ, 'CRM_DU_AN': os.path.join(t.tmp.name, 'du_an', t.kb['ma']), 'CRM_DB': t.db_path, 'PYTHONUTF8': '1'}
    p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA_LAI, ROOT, json.dumps(ky)], env=env, capture_output=True, text=True, encoding='utf-8', timeout=120)
    ra = next((x for x in p.stdout.splitlines() if x.startswith('KQ')), None)
    ok('chạy được khi đã đặt hàm lãi', ra, p.stderr[-500:])
    if ra:
        du, thieu, nhan = json.loads(ra[2:])
        g, h = dong(du), dong(thieu)
        ok('lãi cộng theo đơn của video, gồm đơn hoàn và hủy', du['co_lai'] and g[v1]['lai'] == 4000 and g[v2]['lai'] == 3000 and len(nhan) == len(set(nhan)) == 7, (g, nhan))
        ok('một đơn thiếu khoản thì cả video chưa ra lãi, nói rõ thiếu mấy đơn', sorted((r['lai'] is None, r['lai_thieu']) for r in h.values()) == [(False, 0), (True, 1)], h)
