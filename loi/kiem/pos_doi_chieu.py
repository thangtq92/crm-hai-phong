"""Màn Đối chiếu POS: đọc thẳng POS Cake giả rồi so từng đơn với CRM."""
import json
import os
import time

from .pancake import G, KHOA, cho_luot, don_gia, mo_may, mon, utc
from .pos_ban import ng
from .pos_gia_ghi import GiaGhi, cho_phep, du_an_day

P = 'pos/doi_chieu'
N = 60 * 24
COT = ('so_don', 'tien', 'ship', 'giao_tien', 'so_mon')


class GiaNgay(GiaGhi):
    """POS Cake giả hiểu cả endDateTime khi hỏi theo ngày tạo."""
    def _danh_sach(self, q):
        if q.get('updateStatus') != 'inserted_at' or not q.get('endDateTime'):
            return super()._danh_sach(q)
        den, giu = time.strftime('%Y-%m-%dT%H:%M:%S.999999', time.gmtime(int(q['endDateTime']))), self.don
        with self.khoa_ds:
            self.don = [o for o in giu if o['inserted_at'] <= den]
            try:
                return super()._danh_sach(q)
            finally:
                self.don = giu


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    if not t.kb.get('ket_noi'):
        ok('dự án không nối POS Cake: không có đường API, không có màn', ql.get(P)[0] == 404 and b'pos-doi-chieu.js' not in ql.goi('GET', '/')[1])
        return
    gia, day, giu = GiaNgay(), cho_phep(t), bool(t.kb['ket_noi']['pancake'].get('giu_don_cu'))
    thu = du_an_day(t, day)
    if giu:  # bản chép của bài kiểm bỏ khai báo này, khai lại cho đúng dự án đang kiểm
        tep = os.path.join(thu, 'du_an.json')
        with open(tep, encoding='utf-8') as f:
            kb = json.load(f)
        kb['ket_noi']['pancake']['giu_don_cu'] = True
        with open(tep, 'w', encoding='utf-8') as f:
            json.dump(kb, f)
    mo_may(t, gia.goc, thu)
    cu_id = lambda: t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]

    def lay(quet=False):
        n = cu_id()
        ql.post(G + '/ngay', doi_chieu=quet)
        return cho_luot(t, n)

    def xem(m=ql, lai=1, cho=40, **q):
        """Hỏi như màn hình: tới khi máy chủ đọc xong."""
        q = {'moi_trang': 100, **q}
        st, d = m.get(P, **q, **({'lai': 1} if lai else {}))
        het = time.monotonic() + cho
        while st == 200 and d.get('dang') and time.monotonic() < het:
            time.sleep(.1)
            st, d = m.get(P, **q)
        return d if st == 200 else {'st': st, **d}
    ds = lambda d: {(r['ma_pos'] or r['id']): r for r in d.get('ds', [])}

    def lui(phut=10):
        """Mọi đơn đã đổi từ lâu, ở cả hai bên: không còn trong khoảng chờ đồng bộ."""
        for o in gia.don:
            o['updated_at'] = utc(-phut)

    def crm(o, cot='id'):
        r = t.sql(f'SELECT {cot} FROM orders WHERE id=(SELECT order_id FROM nguon_don WHERE ma_ngoai=?)', str(o['system_id']))
        return r[0][0] if r else None

    ok('chưa nối: báo chưa nối, không lỗi', ql.get(P) == (200, {'tu': ng(0), 'den': ng(0), 'noi': False, 'dang': False}), ql.get(P))
    ql.post(G + '/khoa', khoa=KHOA)

    # ---------- Khớp hoàn toàn. Mỗi đơn 200.000 - 10.000 + 30.000 = 220.000, 2 món ----------
    a = don_gia(gia, '0931000001', 0, tao=-3 * N)
    b = don_gia(gia, '0931000002', 2, tao=-3 * N, partner={'extend_code': 'VD2', 'partner_name': 'GHTK'})
    c = don_gia(gia, '0931000003', 3, tao=-2 * N)
    huy, hoan = don_gia(gia, '0931000004', 6, tao=-2 * N), don_gia(gia, '0931000005', 5, tao=-2 * N)
    for i in range(35):  # quá một trang của POS Cake giả
        don_gia(gia, f'09320{i:05d}', 3, [mon('xa', 1, 100000)], tao=-4 * N)
    don_gia(gia, '', 6, tao=-2 * N)          # hủy, không để lại số
    don_gia(gia, '0931000009', 7, tao=-2 * N)  # đã xóa trước khi CRM thấy
    lui()
    n = cu_id()
    ok('bật kết nối', ql.post(G + '/bat', shop='77', ngay=30)[0] == 200)
    ok('lượt đầu xong', cho_luot(t, n)[5] == '')
    ky = dict(tu=ng(-6), den=ng(0))
    st, d = ql.get(P, **ky)
    ok('lần đầu trả lời ngay, không bắt chờ đọc mạng', st == 200 and d['noi'] and (d['dang'] or 'tong' in d), d)
    d = xem(**ky)
    p, q = d['tong']['pos'], d['tong']['crm']
    ok('khớp hoàn toàn: đúng số, hai cột bằng nhau', d['so_lech'] == 0 and p == q and d['ds'] == [] and not any(d['dem'].values()), d.get('ds'))
    ok('số đúng định nghĩa: mọi đơn; tiền, phí, món trừ hủy hoàn', [p[k] for k in COT] == [40, 220000 * 3 + 120000 * 35, 30000 * 38, 220000 + 120000 * 35, 6 + 35], p)
    ok('đơn theo trạng thái', {k: v for k, v in p['tt'].items() if v} == {'Chờ giao': 1, 'Đang giao': 1, 'Giao thành công': 36, 'Hủy đơn': 1, 'Hoàn hàng': 1}, p['tt'])
    ok('đơn hủy không số, đơn đã xóa: để riêng, cộng lại đủ số POS trả', d['rieng'] == {'xoa': 1, 'huy_khong_so': 1, 'bo_qua': 0, 'truoc_noi': 0} and d['doc'] == 42, (d['rieng'], d['doc']))
    ok('bảng ngày cộng lại bằng bảng tổng', all(sum(r[x][k] for r in d['ngay']) == d['tong'][x][k] for x in ('pos', 'crm') for k in ('so_don', 'tien')) and [r['ngay'] for r in d['ngay']] == [ng(-2), ng(-3), ng(-4)], d['ngay'])
    hoi = [g[2] for g in gia.goi if len(g) == 3 and isinstance(g[2], dict) and g[2].get('updateStatus') == 'inserted_at'][-1]
    ok('hỏi POS theo ngày tạo, đủ ngày giờ Việt Nam, kèm đơn đã xóa', int(hoi['endDateTime']) - int(hoi['startDateTime']) == 7 * 86400 - 1 and (int(hoi['startDateTime']) + 7 * 3600) % 86400 == 0 and hoi['include_removed'] == '1', hoi)
    ok('một ngày chỉ có đơn ngày đó', [xem(tu=ng(-3), den=ng(-3))['tong'][x]['so_don'] for x in ('pos', 'crm')] == [2, 2])
    ok('mặc định hôm nay', (lambda e: (e['tu'], e['den'], e['doc']))(xem()) == (ng(0), ng(0), 0))

    # ---------- Nhớ kết quả ----------
    n = len(gia.goi)
    d = xem(lai=0, **ky, trang=2)
    ok('lật trang không đọc lại POS', len(gia.goi) == n and d['trang'] == 1, len(gia.goi) - n)
    xem(**ky)
    ok('bấm Đọc lại thì đọc lại', len(gia.goi) > n)

    # ---------- Từng kiểu lệch: đổi thẳng trong CSDL tạm ----------
    t.sql('UPDATE orders SET total=total+5000 WHERE id=?', crm(a))
    t.sql("UPDATE orders SET status='Chờ giao' WHERE id=?", crm(b))
    t.sql("UPDATE orders SET ma_vd='VDSAI' WHERE id=?", crm(c))
    t.sql("UPDATE orders SET status='Đang giao', so_luong=9 WHERE id=?", crm(huy))
    thieu = don_gia(gia, '0931000011', 1, tao=-2 * N, updated_at=utc(-10))
    la = don_gia(gia, '0931000012', 999, tao=-2 * N, updated_at=utc(-10))
    d = xem(**ky)
    r = ds(d)
    ok('khác tiền', r[str(a['id'])]['loai'] == ['tien'] and (r[str(a['id'])]['pos']['tong'], r[str(a['id'])]['crm']['tong']) == (220000, 225000), r.get(str(a['id'])))
    ok('khác trạng thái', r[str(b['id'])]['loai'] == ['tt'] and (r[str(b['id'])]['pos']['tt'], r[str(b['id'])]['crm']['tt']) == ('Đang giao', 'Chờ giao'), r.get(str(b['id'])))
    ok('khác mã vận đơn', r[str(c['id'])]['loai'] == ['vd'] and r[str(c['id'])]['crm']['ma_vd'] == 'VDSAI', r.get(str(c['id'])))
    ok('đơn hủy ở POS mà CRM còn chạy: khác trạng thái, khác món', r[str(huy['id'])]['loai'] == ['tt', 'mon'], r.get(str(huy['id'])))
    ok('thiếu ở CRM', r[str(thieu['id'])]['loai'] == ['thieu_crm'] and r[str(thieu['id'])]['crm'] is None and not r[str(thieu['id'])]['lay'], r.get(str(thieu['id'])))
    ok('trạng thái lạ: chưa đọc được, nói vì sao', r[str(la['id'])]['loai'] == ['chua_doc'] and '999' in r[str(la['id'])]['ly_do'], r.get(str(la['id'])))
    ok('chỉ ra đúng sáu đơn, không hơn', d['so_lech'] == d['tong_ds'] == len(r) == 6 and d['dem'] == {'thieu_crm': 1, 'thieu_pos': 0, 'tien': 1, 'tt': 2, 'vd': 1, 'mon': 1, 'chua_sang': 0, 'chua_doc': 1, 'cho': 0, 'giu': 0}, d['dem'])
    lech = lambda k: d['tong']['crm'][k] - d['tong']['pos'][k]
    ok('chênh lệch ở bảng tổng đúng bằng các đơn lệch', (lech('so_don'), lech('tien')) == (-2, 5000 + 220000 - 220000), (lech('so_don'), lech('tien')))
    ok('lọc theo loại, phân trang', [e['ma_pos'] for e in xem(lai=0, **ky, loai='vd')['ds']] == [str(c['id'])] and len(xem(lai=0, **ky, moi_trang=4, trang=2)['ds']) == 2)
    ok('số ngày lệch nằm đúng ngày', {e['ngay']: e['lech'] for e in d['ngay']} == {ng(-2): 4, ng(-3): 2, ng(-4): 0}, d['ngay'])

    # ---------- Đang chờ đồng bộ ----------
    c['updated_at'], thieu['updated_at'] = utc(), utc()
    d = xem(**ky, loai='cho')
    ok('vừa đổi trong hai phút: đang chờ, không phải lệch', set(ds(d)) == {str(c['id']), str(thieu['id'])} and d['so_lech'] == 4, d['dem'])
    lay()
    d = xem(**ky)
    ok('CRM lấy về xong thì hết lệch', {str(c['id']), str(thieu['id'])}.isdisjoint(ds(d)) and d['dem']['cho'] == 0, d['dem'])

    # ---------- Đơn đã xóa ở POS, đơn không còn ở POS, đơn chỉ có trong CRM ----------
    hoan.update(status=7, updated_at=utc(-5))
    d = xem(**ky)
    ok('đơn đã xóa ở POS mà CRM còn', ds(d)[str(hoan['id'])]['loai'] == ['tt'] and 'xóa' in ds(d)[str(hoan['id'])]['ly_do'], ds(d).get(str(hoan['id'])))
    mat = gia.don.pop(gia.don.index(b))
    d = xem(**ky)
    e = ds(d)[str(b['id'])]
    ok('thiếu ở POS', e['loai'] == ['thieu_pos'] and e['pos'] is None and e['crm']['tong'] == 220000 and not e['lay'], e)
    gia.don.append(mat)
    t.sql('UPDATE orders SET created=? WHERE id=?', ng(-1) + 'T00:00:05', crm(b))
    d = xem(tu=ng(-1), den=ng(0))
    ok('CRM ghi ngày khác POS: không báo thiếu nhầm', d['so_lech'] == 0 and d['tong']['crm']['so_don'] == 0 and d['khac_ngay'] == 1, d)
    k = t.khach(phone='0931000099')
    t.sql("INSERT INTO orders(customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,?,100000,100000,'Tên Riêng','0931000099','Phố Riêng','COD',?,'Chờ giao',?)", k, t.id1, ng(3), ng(-1) + 'T00:00:01')
    d = xem(**ky)
    ok('đơn chỉ có trong CRM: nêu riêng, không tính là lệch', d['thuan'] == {'so': 1, 'tien': 100000} and all(e['loai'] != ['thieu_pos'] for e in d['ds']), d['thuan'])
    chu = json.dumps(d, ensure_ascii=False)
    ok('không trả số điện thoại, địa chỉ, tên khách', '093100' not in chu and 'Phố' not in chu and 'Khách thử' not in chu and 'Tên Riêng' not in chu)

    # ---------- Đơn cũ giữ số của CRM ----------
    t.sql("UPDATE orders SET nguon='' WHERE id=?", crm(a))
    e = xem(**ky)
    ok('đơn có sẵn từ trước khi nối: dự án khai giữ thì nêu riêng, không khai thì vẫn là lệch', (e['dem']['tien'], e['dem']['giu']) == ((0, 1) if giu else (1, 0)), e['dem'])
    t.sql("UPDATE orders SET nguon='pancake' WHERE id=?", crm(a))

    # ---------- POS trả thiếu, POS hỏng ----------
    goc, thieu_trang = gia.tra, lambda p, q: (lambda r: (r[0], {**r[1], 'data': r[1]['data'][:-1]}, r[2]) if p.endswith('/orders') and q.get('page_number') == '2' else r)(goc(p, q))
    gia.tra = thieu_trang
    e = xem(**ky)
    ok('POS trả thiếu đơn: báo lỗi, không so trên bản thiếu', e.get('st') == 400 and 'thiếu' in e['loi'], e)
    gia.tra = lambda p, q: (lambda r: (r[0], {k: v for k, v in r[1].items() if k != 'total_entries'}, r[2]) if p.endswith('/orders') else r)(goc(p, q))
    ok('POS không báo tổng số: không so', xem(**ky).get('st') == 400)
    gia.tra = lambda p, q: (401, {'success': False, 'message': KHOA}, {})
    e = xem(**ky)
    ok('khóa hỏng: lời dễ hiểu, không lộ khóa', e.get('st') == 400 and 'khóa' in e['loi'] and KHOA not in json.dumps(e), e)
    gia.tra = goc
    ok('hết lỗi, bấm Đọc lại là chạy', 'tong' in xem(**ky))

    # ---------- Không giữ khóa CSDL lúc chờ mạng ----------
    def cham(p, q):
        if p.endswith('/orders') and q.get('updateStatus') == 'inserted_at':
            time.sleep(1.5)
        return goc(p, q)
    gia.tra = cham
    ql.get(P, **ky, lai=1)
    luc = time.monotonic()
    st = s1.post('khach/luu', name='Lưu trong lúc đối chiếu', phone='0931000098')[0]
    xong = time.monotonic() - luc
    ok('đang đọc POS vẫn lưu được khách ngay', st == 200 and xong < 1.2 and ql.get(P, **ky)[1].get('dang'), xong)
    gia.tra = goc
    xem(lai=0, **ky)

    # ---------- Tham số, quyền ----------
    ok('quá 31 ngày, ngày ngược, loại lạ', [ql.get(P, **q)[0] for q in (dict(tu=ng(-31), den=ng(0)), dict(tu=ng(0), den=ng(-1)), dict(loai='la'), dict(tu='x'))] == [400] * 4 and ql.get(P, tu=ng(-30), den=ng(0))[0] == 200)
    xem(lai=0, tu=ng(-30), den=ng(0))
    ok('sale, người lạ bị chặn', s1.get(P)[0] == 403 and t.la.get(P)[0] == 401)
    vt = next(v for v in ql.get('vai_tro')[1]['ds'] if v['id'] == 'sale')
    ql.post('vai_tro/luu', id='sale', ten=vt['ten'], mo_ta=vt['mo_ta'], quyen=[*vt['quyen'], 'bc_hieu_qua'])
    ok('có quyền báo cáo mà không xem cả đội: vẫn chặn', s1.get('pos/ban')[0] == 200 and s1.get(P)[0] == 403)
    ok('giao diện có màn này', b'pos-doi-chieu' in ql.goi('GET', '/')[1])

    # ---------- Hai chiều: chưa sang POS, lấy bản POS về ----------
    d = xem(**ky)
    if not day:
        ok('dự án chỉ lấy về: không mời lấy bản POS', not d['lay_duoc'])
    else:
        ok('đơn khác tiền: được lấy bản POS về', d['lay_duoc'] and ds(d)[str(a['id'])]['lay'], ds(d).get(str(a['id'])))
        st, e = ql.post('dong-bo/lay', ids=[crm(a)])
        ok('lấy bản POS về xong thì hết lệch', st == 200 and e['xong'] == [crm(a)] and str(a['id']) not in ds(xem(**ky)), e)
        k = t.sql('SELECT id,created FROM orders WHERE id=?', crm(c))[0]
        dat = lambda viec, tt, loi, custom='', oid=k[0]: t.sql('INSERT OR REPLACE INTO pos_day(order_id,viec,tt,loi,custom,sinh,hen) VALUES(?,?,?,?,?,1,9999999999)', oid, viec, tt, loi, custom)
        dat('sua', 'loi', 'POS Cake không nhận địa chỉ, gọi 0931000003')
        e = ds(xem(**ky)).get(str(c['id']), {})
        ok('bản sửa ở CRM chưa sang: kèm lý do, che số, không mời đè', e.get('loai') == ['chua_sang'] and 'địa chỉ' in e['ly_do'] and '0931' not in e['ly_do'] and not e['lay'], e)
        t.sql('DELETE FROM pos_day')
        moi = t.sql("SELECT id FROM orders WHERE receiver='Tên Riêng'")[0][0]
        dat('tao', 'cho', '', 'CRM-thu-1', moi)
        d = xem(**ky)
        e = next((e for e in d['ds'] if e['id'] == moi), {})
        ok('đơn sale lên chưa sang POS: nêu riêng, có lý do', e.get('loai') == ['chua_sang'] and e['pos'] is None and 'chờ gửi' in e['ly_do'] and d['thuan']['so'] == 0, e)
        toi = don_gia(gia, '0931000099', 0, tao=-N, custom_id='CRM-thu-1', updated_at=utc(-10))
        d = xem(**ky)
        e = next((e for e in d['ds'] if e['id'] == moi), {})
        ok('đơn đã tới POS mà CRM chưa nối: vẫn là một đơn, không báo hai lần', e.get('loai') == ['chua_sang'] and e['ma_pos'] == str(toi['id']) and sum(x['ma_pos'] == str(toi['id']) for x in d['ds']) == 1, e)
    ok('chỉ đọc: không ghi gì sang POS Cake', gia.lenh() == [])
    gia.sv.shutdown()


if __name__ == '__main__':
    print('Chạy: python kiem_tra.py pos_doi_chieu')
