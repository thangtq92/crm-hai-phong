"""Kiểm phần Msmile khi nối POS Cake: mã, màu, size, Page, vận đơn, doanh số không cộng hai nguồn, nạp tệp cũ không nhân đôi. Dữ liệu bịa, thư mục tạm, không gọi mạng.
Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_pos.py"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_msmile import chay_ma, ng, ok, so  # noqa: E402

MA = """import json, datetime as dt
from collections import Counter
from crm import core, du_an
du_an.nap_api()
from crm.core import cong_ngay, hom_nay, Loi
from crm.nguon import pancake as pc, pk_ban, pk_day, pk_kho, ghi_cau_hinh
from da import api_doi_hang, api_hoan, api_nap_khach as nk, hang
db = core.db(); L = du_an.luat(); ra = {}
ng = lambda n: cong_ngay(hom_nay(), n)
def utc(ngay, gio='05:00:00'): return f'{ngay}T{gio}'
def bien(pid, ma, ten, mau, size, gia=450000, vid=None): return {'id': vid or f'{pid}-{mau}-{size}', 'product_id': pid, 'display_id': f'{ma}-{mau}{size}', 'retail_price': gia, 'fields': [{'name': 'Màu sắc', 'value': mau}, {'name': 'Kích thước', 'value': size}], 'product': {'name': ten, 'display_id': ma}}
db.execute("INSERT INTO san_pham(ma,ten,gia,gia_duyet,mau_sac,size) VALUES('BD522','BD522',500000,1,'[\\"Xanh than\\"]','[\\"L\\"]')")
db.execute("INSERT INTO san_pham(ma,ten,gia,gia_duyet) VALUES('BD531','BD531',0,0)")
pc.nap_sp(db, [bien('p1', 'MBD522', 'Đồ bộ lụa', 'XT', 'XXL'), bien('p1', 'MBD522', 'Đồ bộ lụa', 'đen', 'l'), bien('p2', '531', 'Bộ dài', 'Đỏ', 'M'), bien('p3', 'SP0003', 'Bộ lụa BD531 mới', 'be', 'S'), bien('p4', 'SP0004', 'Áo khoác', 'Kẻ', 'Free')], 1, du=True)
ra['sp'] = [tuple(r) for r in db.execute('SELECT ma,gia,gia_duyet,mau_sac,size FROM san_pham ORDER BY ma')]
ra['ma'] = [hang.ma_ngoai(['db 522'], ''), hang.ma_ngoai(['522'], ''), hang.ma_ngoai(['8936012345678', 'SP522001'], 'Bộ lụa'), hang.ma_ngoai(['x'], 'Combo BD522 và BD531'), hang.ma_ngoai(['x'], 'Set BD522 đen')]
ch = dict(bat=True, lan='x', shop='1', tien_te='VND', moc_bat=ng(-1) + 'T00:00:00', chia='page', page={'pg1': 'Page 1 - Đồ Lụa'})
ghi_cau_hinh(db, 'pancake', ch)
dem = [0]
def don(sdt, ngay, tt=3, vid='p1-XT-XXL', ten='Đồ bộ lụa', ma='MBD522', gia=450000, vd='', **k):
    dem[0] += 1; i = dem[0]
    o = {'id': i, 'system_id': 900 + i, 'status': tt, 'inserted_at': utc(ngay), 'updated_at': utc(ngay, '06:00:00'), 'bill_full_name': 'Thử', 'bill_phone_number': sdt, 'shipping_address': {'full_address': 'x', 'phone_number': sdt, 'province_name': 'Huế'},
         'items': [{'variation_id': vid, 'quantity': 1, 'variation_info': {'name': ten, 'display_id': ma, 'retail_price': gia, 'fields': [{'name': 'Màu', 'value': 'xt'}, {'name': 'Size', 'value': 'xxl'}]}}], 'total_price': gia, 'total_discount': 0,
         'shipping_fee': 30000, 'cod': gia + 30000, 'page_id': 'pg1', 'partner': {'extend_code': vd, 'partner_name': 'Hãng'} if vd else None, 'status_history': [], **k}
    kq = pc.ghi_don(db, ch, pc.doc_don(o)); r = db.execute('SELECT order_id FROM nguon_don WHERE ma_ngoai=?', (str(o['system_id']),)).fetchone()
    return o, kq, r and r[0]
def sua(o, gio='07:00:00', **k):
    o.update(k, updated_at=utc(hom_nay(), gio)); return pc.ghi_don(db, ch, pc.doc_don(o))
hang_cua = lambda oid: [tuple(r) for r in db.execute('SELECT ma,mau_sac,size FROM don_dong WHERE order_id=?', (oid,))]
vd = lambda m: (lambda r: r and dict(r))(db.execute('SELECT * FROM van_don WHERE ma_vd=?', (m,)).fetchone())
# Tệp có trước, POS về sau
def tep(ma, sdt, ngay, tien, noi, tt='Giao thành công', mon=None): return dict(ma=ma, sdt=sdt, tt=tt, noi=noi, ghi='', doi=False, xac_nhan='', ma_hoan='', so_bo=1, mon=mon if mon is not None else hang.doc_noi_dung(noi), page='Page 1', sale='Lan', kiem='', tong=tien, ten='Thử', dia_chi='Số 1', ngay=ngay, thu_ve=[])
def kh(sdt): db.execute("INSERT INTO customers(name,phone,status,trong_kho,created,updated) VALUES('Thử',?,'Đang CSKH',1,?,?)", (sdt, ng(-90), ng(-90))); return db.execute('SELECT id FROM customers WHERE phone=?', (sdt,)).fetchone()[0]
S = ['091200%04d' % i for i in range(9)]; tim = {s: kh(s) for s in S[:4]}
def nap(ds):
    kq = dict(them=Counter(), bo_qua=Counter(), doi=Counter(), trung_ma=0); nk._nap_don(db, ds, tim, None, kq); return kq
cu = [tep('DH00001', S[0], ng(-20), 450000, 'BD522XT2XL'), tep('DH00002', S[1], ng(-20), 480000, 'BD522XTXL')]
nap(cu)
truoc = [tuple(r) for r in db.execute('SELECT id,total,hang,status,created,nguon,ma_don_cu FROM orders ORDER BY id')]
o1 = don(S[0], ng(-20), vd='VD001')
ra['tep_truoc'] = [truoc == [tuple(r) for r in db.execute('SELECT id,total,hang,status,created,nguon,ma_don_cu FROM orders ORDER BY id')], o1[2] == truoc[0][0], vd('VD001')['tt_goc'], vd('VD001')['page']]
# POS có trước, tệp nạp sau
o3 = don(S[2], ng(-15)); n0 = db.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
kq = nap(cu + [tep('DH00003', S[2], ng(-14), 450000, 'BD522XT2XL'), tep('DH00004', S[3], ng(-14), 450000, 'BD522XT2XL')])
ra['pos_truoc'] = [db.execute('SELECT COUNT(*) FROM orders').fetchone()[0] - n0, dict(kq['bo_qua']), tuple(db.execute('SELECT ma_don_cu,nguon,sale_cu FROM orders WHERE id=?', (o3[2],)).fetchone())]
nap([tep('DH00003', S[2], ng(-14), 450000, 'BD522XT2XL')]); ra['nap_lai'] = db.execute('SELECT COUNT(*) FROM orders').fetchone()[0] - n0
# Đơn mới từ POS: món, Page, vận đơn, doanh số
o5 = don(S[5], hom_nay(), 2, vd='VD005', ad_id='qc9')
ra['moi'] = [hang_cua(o5[2]), db.execute('SELECT page FROM orders WHERE id=?', (o5[2],)).fetchone()[0], vd('VD005')['tt_goc'], vd('VD005')['cod'], vd('VD005')['ma'], vd('VD005')['tinh_hoan']]
db.execute("UPDATE van_don SET cuu_tt='Đã gọi, giao lại' WHERE ma_vd='VD005'")
sua(o5[0], partner={'extend_code': 'VD005', 'partner_name': 'Hãng', 'first_undeliverable_at': utc(hom_nay())}); a = vd('VD005')['tt_goc']
sua(o5[0], '08:00:00', status=4); b = vd('VD005')['tt_goc'], vd('VD005')['tinh_hoan']
sua(o5[0], '09:00:00', status=5); ra['hoan'] = [a, *b, vd('VD005')['tt_goc'], vd('VD005')['cuu_tt'], db.execute('SELECT status FROM orders WHERE id=?', (o5[2],)).fetchone()[0]]
# Vận đơn đã nạp từ tệp hãng: không lùi, không đổi tiền
db.execute("INSERT INTO van_don(ma_vd,ngay,cod,thuc_thu,tt_goc,tu_hang) VALUES('VD006',?,333,333,'Giao thành công',1)", (ng(-3),))
o6 = don(S[6], ng(-3), 2, vd='VD006'); ra['tep_hang'] = [vd('VD006')['tt_goc'], vd('VD006')['cod'], vd('VD006')['ngay'] == ng(-3)]
# Người dùng sửa giá, bỏ màu thì POS không ghi đè; POS đổi giá mã chưa ai sửa thì theo
L2 = [bien('p4', 'SP0004', 'Áo khoác', 'Kẻ', 'Free'), bien('p4', 'SP0004', 'Áo khoác', 'Đen', 'Free')]
pc.nap_sp(db, L2, 1, du=False); a = tuple(db.execute("SELECT gia,mau_sac FROM san_pham WHERE ma='SP0004'").fetchone())
db.execute("UPDATE san_pham SET gia=600000, mau_sac=? WHERE ma='SP0004'", (json.dumps([m for m in json.loads(a[1]) if m != 'Đen'], ensure_ascii=False),)); pc.nap_sp(db, L2, 1, du=False)
b = tuple(db.execute("SELECT gia,mau_sac FROM san_pham WHERE ma='SP0004'").fetchone())
c = [bien('p5', 'SP0005', 'Váy', 'Đỏ', 'M', 300000)]; pc.nap_sp(db, c, 1); c[0]['retail_price'] = 320000; pc.nap_sp(db, c, 1)
ra['giu_sua'] = ['Đen' in json.loads(a[1]), b[0], 'Đen' in json.loads(b[1]), db.execute("SELECT gia FROM san_pham WHERE ma='SP0005'").fetchone()[0]]
# Tệp sau POS: đặt bằng số khác thì vẫn một đơn; tiền lệch nhiều thì đưa ra cho người chọn
T = ['092200%04d' % i for i in range(9)]; tim.update({s: kh(s) for s in T[:2]}); kh(T[3])
p1 = don(T[2], ng(-9)); p2 = don(T[1], ng(-9), gia=830000)
db.execute('UPDATE orders SET phone=? WHERE id=?', (T[0], p1[2])); n0 = db.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
nap([tep('DH00021', T[0], ng(-9), 450000, 'BD522XT2XL'), tep('DH00022', T[1], ng(-9), 450000, 'BD522XT2XL')])
ra['tep_sau'] = [db.execute('SELECT COUNT(*) FROM orders').fetchone()[0] - n0, db.execute('SELECT ma_don_cu FROM orders WHERE id=?', (p1[2],)).fetchone()[0], db.execute("SELECT o.ma_don_cu FROM pos_nghi g JOIN orders o ON o.id=g.cu_id WHERE g.order_id=?", (p2[2],)).fetchone()[0]]
# POS sửa tiền khi trạng thái không đổi: số gộp của khách tính lại
p3 = don(T[3], ng(-8)); g = lambda: db.execute('SELECT tien_mua FROM customers WHERE phone=?', (T[3],)).fetchone()[0]; a = g()
sua(p3[0], total_price=250000, cod=280000); ra['so_gop'] = [a - g()]
# Đổi mã vận đơn, đơn đổi, khách nhận khác người đặt
p4 = don(T[4], ng(-2), 2, vd='VA'); sua(p4[0], '08:00:00', partner={'extend_code': 'VB', 'partner_name': 'Hãng'}); sua(p4[0], '09:00:00', status=3)
ra['doi_ma'] = [vd('VA')['tt_goc'], vd('VB')['tt_goc'], db.execute("SELECT COUNT(*) FROM van_don WHERE ma_vd IN('VA','VB')").fetchone()[0]]
p5 = don(T[4], ng(-1), 3, vd='VC'); a = vd('VC')['tinh_hoan']; pc._danh_dau_doi(db, {**ch, 'doi': {str(p5[0]['system_id']): str(p4[0]['system_id'])}}); ra['don_doi'] = [a, vd('VC')['tinh_hoan']]
sua(p4[0], '10:00:00', status=5); ra['goc_hoan'] = db.execute('SELECT status FROM orders WHERE id=?', (p4[2],)).fetchone()[0]
from da import api_nap_ads
db.execute("UPDATE van_don SET sdt='0933000000' WHERE ma_vd='VB'"); a = vd('VB')['customer_id']; api_nap_ads.gan_vd(db); ra['giu_khach'] = bool(a) and vd('VB')['customer_id'] == a
class X:
    def __init__(s, **q): s.db, s.q = db, q
o7 = don(S[7], hom_nay(), 0, ad_id='qc9'); o8 = don(S[8], hom_nay(), 0)
k = L.so_ngay(db, hom_nay(), hom_nay())['ngay'][hom_nay()]; ra['tt'] = [k['don_moi'], k['doanh_so']]
db.execute("INSERT INTO ds_dong(dong_so,ngay,so_luong,doanh_thu,chot) VALUES(1,?,1,111000,1)", (hom_nay(),))
k = L.so_ngay(db, hom_nay(), hom_nay())['ngay'][hom_nay()]
ra['ds_sheet'] = [k['don_moi'], k['doanh_so']]
try: __import__('crm.nguon', fromlist=['x']).chan_tao(db); ra['chan'] = ''
except Loi as e: ra['chan'] = str(e)
# Mã tạm sinh từ đơn cũ: tên, giá theo POS Cake; người sửa sau đó thì giữ. Đặt cuối để không đổi giá các phép trên
db.execute("INSERT INTO san_pham(ma,ten,gia,gia_duyet) VALUES('BD283','BD283',594000,0)"); db.execute("INSERT INTO san_pham(ma,ten,gia,gia_duyet) VALUES('BD296','BD296',613000,1)")
L3 = [bien('q1', 'BD283', 'Bộ quần dài áo cộc BD283', 'XA', 'S', 655000), bien('q2', 'BD296', 'Bộ quần dài BD296', 'XA', 'S', 675000)]
xem_sp = lambda m: tuple(db.execute('SELECT ten,gia,gia_duyet FROM san_pham WHERE ma=?', (m,)).fetchone())
pc.nap_sp(db, L3, 1); ra['tam'] = [xem_sp('BD283'), xem_sp('BD296')]
L3[0]['retail_price'] = 665000; pc.nap_sp(db, L3, 1); a = xem_sp('BD283'); db.execute("UPDATE san_pham SET gia=600000, gia_duyet=0 WHERE ma='BD283'"); pc.nap_sp(db, L3, 1); ra['tam_sua'] = [a, xem_sp('BD283')]
# Món gõ gộp: tách đúng món, đúng tiền, không còn báo chưa khớp; thiếu một mã thì để nguyên chờ khớp
def gop(sdt, ten, gia, **k): return don(sdt, hom_nay(), 0, vid='', ten=ten, ma='', gia=gia, **k)
G = ['093300%04d' % i for i in range(4)]
g1 = gop(G[0], 'BD283XAL+BD296XAL-15%+LKM', 1130500); r = db.execute('SELECT ma,mau_sac,size,so_luong,gia FROM don_dong WHERE order_id=? ORDER BY id', (g1[2],)).fetchall()
ra['gop'] = [[tuple(x)[:4] for x in r], sum(x[3] * x[4] for x in r), tuple(db.execute('SELECT so_luong,total FROM orders WHERE id=?', (g1[2],)).fetchone()), db.execute("SELECT COUNT(*) FROM sp_ngoai WHERE ma='' AND ten LIKE 'BD283XAL+%'").fetchone()[0]]
from crm import api_pos_doi_chieu as DC
def dem_mon(so_crm):
    p = DC._gon(g1[0], 'VND'); a = p['so_mon']; DC._dem_mon(db, {p['ma']: p}, {p['ma']: {'id': g1[2], 'so_luong': so_crm}}, {}); return [a, p['so_mon']]
ra['dc_mon'] = [dem_mon(2), dem_mon(3)]
g2 = gop(G[1], 'BD283XAL+BD777DOL-10%', 1000000); a = [db.execute('SELECT COUNT(*) FROM don_dong WHERE order_id=?', (g2[2],)).fetchone()[0], db.execute("SELECT COUNT(*) FROM sp_ngoai WHERE ma='' AND ten LIKE '%BD777%'").fetchone()[0]]
pc.nap_sp(db, L3 + [bien('q3', 'BD777', 'Bộ BD777', 'DO', 'L', 500000)], 1); ra['gop_sau'] = [a, [r[0] for r in db.execute('SELECT ma FROM don_dong WHERE order_id=? ORDER BY id', (g2[2],))], db.execute("SELECT COUNT(*) FROM sp_ngoai WHERE ma='' AND ten LIKE '%BD777%'").fetchone()[0], db.execute('SELECT total FROM orders WHERE id=?', (g2[2],)).fetchone()[0]]
g4 = gop(G[3], 'BD283XAL', 640000, items=[{'quantity': 1, 'variation_info': {'name': 'BD283XAL', 'retail_price': 640000}}]); ra['mot_ma'] = [tuple(r) for r in db.execute('SELECT ma,mau_sac,size,so_luong,gia FROM don_dong WHERE order_id=?', (g4[2],))]
g3 = gop(G[2], 'Quà tặng khách', 0); ra['khong_gop'] = db.execute('SELECT COUNT(*) FROM don_dong WHERE order_id=?', (g3[2],)).fetchone()[0]
# Cửa hàng không nhập tồn: không được báo hết hàng
from crm import api_pos_kho as K
ghi_cau_hinh(db, 'pancake_kho', {'shop': '1', 'luc': core.bay_gio()})
for v in ('q1-XA-S', 'q2-XA-S'): db.execute("INSERT OR REPLACE INTO pos_bt(id,sp,ma,ma_sp,ten,mau,size,khac,ngung) VALUES(?,?,'','','x','XA','S','',0)", (v, v[:2])); db.execute("INSERT OR REPLACE INTO pos_ton(bt,kho,ban) VALUES(?,'k',?)", (v, -1 if v[1] == '1' else 0))
a = K.ton_theo_ma(db); b = [a[1]['chua_nhap'], a[0]['BD283']['tt'], a[0]['BD283']['no'], 'het' in a[0]['BD283']['muc']]
db.execute("UPDATE pos_ton SET ban=5, that=5 WHERE bt='q1-XA-S'"); a = K.ton_theo_ma(db); ra['ton'] = [b, [a[1]['chua_nhap'], a[0]['BD283']['tt'], a[0]['BD296']['tt']]]
print(json.dumps(ra, ensure_ascii=False))
"""


def chinh():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
        r = chay_ma(os.path.join(tam, 'thu.db'), MA)
        if r.returncode:
            ok('chạy được', False, r.stderr[-2500:])
            print(f'Đúng {so[0]}, sai {so[1]}')
            return 1
        k = json.loads(r.stdout.strip().split('\n')[-1])
    sp = {x[0]: x[1:] for x in k['sp']}
    ok('mã POS Cake về đúng mã BD, không sinh mã đôi', sorted(sp) == ['BD522', 'BD531', 'SP0004'], sorted(sp))
    ok('màu, size viết theo chuẩn Msmile', json.loads(sp['BD522'][2]) == ['Xanh than', 'Đen'] and json.loads(sp['BD522'][3]) == ['L', '2XL'], sp['BD522'])
    ok('giá đã có thì giữ, giá 0 thì lấy của POS', sp['BD522'][0] == 500000 and sp['BD531'][:2] == [450000, 1], (sp['BD522'], sp['BD531']))
    ok('hai sản phẩm POS cùng mã thì gom màu', set(json.loads(sp['BD531'][2])) == {'Đỏ', 'Be'}, sp['BD531'])
    ok('đoán mã chặt', k['ma'] == ['BD522', 'BD522', '', '', 'BD522'], k['ma'])
    ok('tệp có trước: đơn cũ nguyên vẹn, chỉ một bản, vận đơn có số', k['tep_truoc'] == [True, True, 'Giao thành công', 'Page 1'], k['tep_truoc'])
    ok('POS có trước: nạp tệp chỉ thêm đơn thật sự thiếu', k['pos_truoc'][0] == 1 and k['pos_truoc'][1].get('Đơn đã có từ POS Cake') == 1 and k['pos_truoc'][2] == ['DH00003', 'pancake', 'Lan'], k['pos_truoc'])
    ok('nạp tệp lần nữa không nhân đôi', k['nap_lai'] == 1, k['nap_lai'])
    ok('đơn mới: đúng món, Page, vận đơn', k['moi'] == [[['BD522', 'Xanh than', '2XL']], 'Page 1', 'Đang vận chuyển', 480000, 'BD522', 0], k['moi'])
    ok('vận đơn theo trạng thái POS, giữ kết quả gọi cứu', k['hoan'] == ['Kiện vấn đề', 'Đang chuyển hoàn', 1, 'Ký nhận chuyển hoàn', 'Đã gọi, giao lại', 'Hoàn hàng'], k['hoan'])
    ok('dòng của hãng không bị lùi hay đổi tiền', k['tep_hang'] == ['Giao thành công', 333, True], k['tep_hang'])
    ok('giá, màu người dùng sửa thì giữ; chưa ai sửa thì theo POS', k['giu_sua'] == [True, 600000, False, 320000], k['giu_sua'])
    ok('tệp sau POS: khác số đặt vẫn một đơn, lệch tiền thì chờ chọn', k['tep_sau'] == [1, 'DH00021', 'DH00022'], k['tep_sau'])
    ok('POS sửa tiền thì số gộp của khách theo', k['so_gop'] == [200000], k['so_gop'])
    ok('đổi mã vận đơn: mã cũ thành hủy', k['doi_ma'] == ['Hủy', 'Giao thành công', 2], k['doi_ma'])
    ok('biết là đơn đổi thì bỏ khỏi tỷ lệ hoàn', k['don_doi'] == [1, 0], k['don_doi'])
    ok('đơn gốc hoàn theo POS dù còn đơn đổi', k['goc_hoan'] == 'Hoàn hàng', k['goc_hoan'])
    ok('dò lại vận đơn không làm mất khách', k['giu_khach'])
    ok('số nộp Trung tâm khớp', k['tt'] == [2, 960000], k['tt'])
    ok('ngày có Sheet thì không cộng thêm đơn POS', k['ds_sheet'] == [1, 111000], k['ds_sheet'])
    ok('đang nối thì không lên đơn đổi ở CRM', 'POS Cake' in k['chan'], k['chan'])
    ok('mã tạm lấy tên, giá POS Cake; mã đã duyệt giá giữ giá, tên', k['tam'] == [['Bộ quần dài áo cộc BD283', 655000, 1], ['BD296', 613000, 1]], k['tam'])
    ok('sau đó POS đổi giá thì theo, người sửa giá chờ duyệt thì giữ', k['tam_sua'] == [['Bộ quần dài áo cộc BD283', 665000, 1], ['Bộ quần dài áo cộc BD283', 600000, 0]], k['tam_sua'])
    ok('món gõ gộp tách đúng món, đúng tiền', k['gop'] == [[['BD283', 'Xanh', 'L', 1], ['BD296', 'Xanh', 'L', 1]], 1130500, [2, 1160500], 0], k['gop'])
    ok('Đối chiếu POS đếm món gõ gộp như CRM; lệch thật vẫn thấy', k['dc_mon'] == [[1, 2], [1, 2]], k['dc_mon'])
    ok('thiếu một mã thì chờ, có mã rồi thì tự tách, tổng đơn không đổi', k['gop_sau'] == [[0, 1], ['BD283', 'BD777'], 0, 1030000], k['gop_sau'])
    ok('gõ tay một mã vẫn đủ màu, size', k['mot_ma'] == [['BD283', 'Xanh', 'L', 1, 640000]], k['mot_ma'])
    ok('chữ thường không bị tách', k['khong_gop'] == 0, k['khong_gop'])
    ok('chưa nhập tồn thì không báo hết hàng, nhập rồi thì báo đúng', k['ton'] == [[True, 'an', 0, False], [False, 'con', 'het']], k['ton'])
    print(f'Đúng {so[0]}, sai {so[1]}')
    return so[1]


if __name__ == '__main__':
    sys.exit(bool(chinh()))
