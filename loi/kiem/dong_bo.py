"""Màn Đồng bộ POS: bật tắt, danh sách đẩy đi, so từng ô, chọn bên thắng, quyền, không lộ khóa. Thử với POS Cake giả, qua HTTP."""
import json
import os

from .pancake import G, KHOA, cho_luot, don_gia, mo_may, mon
from .pos_di import Ban, ids_cua
from .pos_gia_ghi import GiaGhi, cho, cho_phep, du_an_day, noi_day

LENH = ('bat', 'so', 'day', 'lay', 'gui_lai', 'bo')
CAN_DL = (('GET', 'dong-bo'), ('GET', 'dong-bo/ds'), ('POST', 'dong-bo/bat'), ('POST', 'dong-bo/lay_ngay'), ('POST', 'dong-bo/lay'), ('POST', 'dong-bo/bo'))  # cần cd_du_lieu
CAN_DON = (('POST', 'dong-bo/so'), ('POST', 'dong-bo/day'), ('POST', 'dong-bo/gui_lai'))  # cần don_tao


def nghe(*may):
    """Giữ lại mọi câu trả lời của máy chủ để cuối bài soi có lộ khóa không."""
    ghi = []
    for m in may:
        def goi(*a, _cu=m.goi, **k):
            r = _cu(*a, **k)
            ghi.append(r[1] if isinstance(r[1], bytes) else json.dumps(r[1], ensure_ascii=False).encode())
            return r
        m.goi = goi
    return ghi


def bi_tu_choi(t, oid, ten):
    """Dự án không cho phép: mọi đường đẩy đi báo từ chối gọn, không vỡ."""
    st, d = t.ql.get('dong-bo')
    t.ok(f'{ten}: màn Đồng bộ báo không cho phép', st in (400, 403, 404) or st == 200 and d['cho_phep'] is False and d['bat'] is False, (st, d))
    kq = {p: t.ql.post('dong-bo/' + p, bat=True, kho='kho-a', ids=[oid], dau={}) for p in LENH}
    kq.update({'di ' + p: t.ql.post('di-don/' + p, ids=[oid], hang='3', tk='31') for p in ('gui', 'dong_bo', 'kiem')})
    t.ok(f'{ten}: các lệnh đẩy, đi đơn bị từ chối gọn', all(st in (400, 403, 404) and d.get('loi') or st == 200 and not d.get('xong') and d.get('bo_qua') for st, d in kq.values()), {k: v for k, v in kq.items() if v[0] not in (400, 403, 404)} or kq)
    t.ok(f'{ten}: nhân viên cũng vậy, không lỗi máy chủ', all(t.s1.post('dong-bo/' + p, ids=[oid])[0] in (400, 403, 404) for p in LENH if p != 'gui_lai'))


def khong_cho_phep(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    k0 = t.khach()
    st, d = t.don(k0)
    ok('lên đơn trong CRM như cũ', st == 200, d)
    o0 = d['id']
    bi_tu_choi(t, o0, 'máy đang dùng')
    if not t.kb.get('ket_noi'):
        return
    gia = GiaGhi()
    gia.them_bt('AO', 'Đỏ', 'M')
    ve = don_gia(gia, '0933000009', 0, [mon('x', is_bonus_product=False)])
    mo_may(t, gia.goc, du_an_day(t, False))
    ql.post(G + '/khoa', khoa=KHOA)
    ok('bật kết nối', ql.post(G + '/bat', shop='77', ngay=30)[0] == 200)
    r = cho_luot(t, 0)
    ok('vẫn lấy đơn về như cũ', r[5] == '' and r[2] == 1, (r, t.sql('SELECT loi FROM nguon_don')))
    oid = t.sql("SELECT id FROM orders WHERE ma_ngoai=?", str(ve['id']))[0][0]
    bi_tu_choi(t, oid, 'đang nối POS')
    ok('giao diện nhận đúng khuôn cũ', ql.get('meta')[1]['don_ngoai'] == {'ma': 'pancake', 'ten': 'POS Cake'}, ql.get('meta')[1]['don_ngoai'])
    st, d = t.don(t.khach())
    ok('đang nối thì vẫn không lên đơn trong CRM', st == 400 and 'POS Cake' in d['loi'], d)
    kq = [ql.post('don/trang_thai', id=oid, status='Đang giao'), ql.post('don/sua', id=oid, address='x'), ql.post('don/thu_tien', id=oid)]
    ok('đơn lấy từ POS vẫn không sửa được', all(st == 400 and 'POS Cake' in d['loi'] for st, d in kq), kq)
    d = next(o for o in ql.get('don')[1]['ds'] if o['id'] == oid)
    ok('danh sách đơn không có nhãn đẩy, đi đơn', 'day' not in d and 'di' not in d)
    ql.post(G + '/tat')
    st, d = t.don(t.khach())
    ok('tắt kết nối thì lên đơn, đi các bước như cũ', st == 200 and t.giao(d['id'], st='Đang giao')[0] == t.giao(d['id'])[0] == 200, d)
    ok('không lệnh ghi nào sang POS, không có việc đẩy', not gia.lenh() and not t.sql('SELECT 1 FROM pos_day') and not t.sql('SELECT 1 FROM pos_di'))
    gia.sv.shutdown()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    if not cho_phep(t):
        return khong_cho_phep(t)
    loi_ra = nghe(ql, s1, s2)
    gia = GiaGhi()
    gia.them_bt('AO', 'Đỏ', 'M', ton=100)
    truoc = t.don(t.khach())[1]['id']  # đơn CRM có từ trước khi nối
    ve = don_gia(gia, '0933000009', 0, [mon('x', is_bonus_product=False)])
    lay = noi_day(t, gia, day=False)
    b = Ban(t, gia)
    xem = lambda: ql.get('dong-bo')[1]
    ds = lambda m=ql, **q: m.get('dong-bo/ds', **q)[1]
    so = lambda oid, m=ql: next((r for r in m.post('dong-bo/so', ids=[oid])[1].get('ds', []) if r['id'] == oid), {})
    doi_dc = lambda oid, dc, **k: gia.doi(b.pos(oid), shipping_address={**b.pos(oid)['shipping_address'], 'address': dc, 'full_address': dc}, **k)
    dc_pos = lambda oid: b.pos(oid)['shipping_address']['full_address']
    cua = lambda oid, **q: next((r for r in ds(moi_trang=100, **q)['ds'] if r['id'] == oid), {})

    def chua_bat():
        d = xem()
        ok('đúng khuôn', {'cho_phep', 'noi', 'bat', 'kho', 'ds_kho', 'dung', 'thu', 'keo', 'day', 'phan'} <= set(d) and {'dang', 'da_doc', 'tong', 'luc', 'loi', 'moi', 'sua'} <= set(d['keo'])
           and {'cho', 'dang', 'loi', 'xong_nay', 'luc'} <= set(d['day']) and all({'ten', 'luc', 'loi'} <= set(p) for p in d['phan']), d)
        ok('chưa bật: cho phép, đang nối, chưa đẩy, có hai kho', (d['cho_phep'], d['noi'], d['bat'], d['thu']) == (True, True, False, True) and {k['id'] for k in d['ds_kho']} >= {'kho-a', 'kho-b'}, d)
        ok('chưa bật: danh sách đẩy trống', ds()['tong'] == 0 and ds()['dem'] == {'cho': 0, 'dang': 0, 'loi': 0, 'xong': 0}, ds())
        st, d = t.don(t.khach())
        ok('chưa bật: lên đơn vẫn bị chặn như cũ', st == 400 and 'POS Cake' in d['loi'] and ql.get('meta')[1]['don_ngoai'].get('day') is False, d)
        oid = b.theo_pos(ve)
        st, d = s1.post('don/sua', id=oid, address='x')
        ok('chưa bật: đơn POS không sửa được, không đi được', ql.post('don/sua', id=oid, address='x')[0] == 400 and not ql.post('di-don/gui', ids=[oid], hang='3', tk='31')[1].get('xong'))
        ok('chưa bật: đẩy đè bị từ chối', all(ql.post('dong-bo/' + p, ids=[oid], dau={})[0] == 400 or not ql.post('dong-bo/' + p, ids=[oid], dau={})[1].get('xong') for p in ('day', 'gui_lai')))
        ok('chưa bật: không lệnh ghi nào', not gia.lenh())

    def bat():
        ok('kho lạ, thiếu kho, thiếu lựa chọn', [ql.post('dong-bo/bat', **k)[0] for k in (dict(bat=True, kho='kho-la'), dict(bat=True), dict(kho='kho-a'))] == [400] * 3 and not xem()['bat'])
        ok('nhân viên không bật được', s1.post('dong-bo/bat', bat=True, kho='kho-a')[0] == 403)
        st, d = ql.post('dong-bo/bat', bat=True, kho='kho-a')
        ok('bật', st == 200 and xem()['bat'] and xem()['kho'] == 'kho-a' and not xem()['dung'] and ql.get('meta')[1]['don_ngoai'].get('day') is True, (d, xem()))
        st, d = ql.post('dong-bo/bat', bat=True, kho='kho-b', moi=True)
        ok('hai người cùng bật: người sau được báo, kho người trước giữ nguyên', st == 200 and d.get('da_bat') is True and (d['kho'], d['nguoi']) == ('kho-a', '') and d['kho_ten'] and xem()['kho'] == 'kho-a', d)
        st, d = ql.post('dong-bo/bat', bat=True, kho='kho-b', kho_cu='kho-b')
        ok('đổi kho theo màn đã cũ: báo kho đang dùng, không đổi', st == 409 and 'Kho vừa' in d['loi'] and xem()['kho'] == 'kho-a', d)
        ok('đổi kho theo đúng kho đang thấy thì được', [ql.post('dong-bo/bat', bat=True, kho=m, kho_cu=c)[0] for m, c in (('kho-b', 'kho-a'), ('kho-a', 'kho-b'))] == [200, 200] and xem()['kho'] == 'kho-a')
        ok('đơn có từ trước khi bật không tự sang POS', s1.post('don/sua', id=truoc, address='5 Phố Cũ')[0] == 200 and not cho(gia.lenh, 1.5) and not cua(truoc))

    def danh_sach():
        ids = [b.len() for _ in range(5)]
        gia.tu_choi = {'tao': 'Kho đang khóa sổ'}
        hong = b.len(cho_sang=False)
        ok('đơn bị từ chối vào mục lỗi, có lý do', cho(lambda: cua(hong, tt='loi')) and 'Kho đang khóa sổ' in cua(hong)['loi'], cua(hong))
        d = ds()
        ok('danh sách đúng khuôn', {'ds', 'tong', 'trang', 'dem'} <= set(d) and all({'id', 'ten', 'sdt', 'hang', 'total', 'viec', 'tt', 'loi', 'luc', 'lan', 'ma_pos'} <= set(r) for r in d['ds']), d['ds'][:1])
        ok('đếm từng tình trạng', d['tong'] == 6 and d['dem'] == {'cho': 0, 'dang': 0, 'loi': 1, 'xong': 5} and (xem()['day']['loi'], xem()['day']['xong_nay']) == (1, 5) and xem()['day']['luc'], (d['dem'], xem()['day']))
        ok('có mã đơn ở POS, đơn chưa sang thì trống', cua(ids[0])['ma_pos'] == str(b.pos(ids[0])['id']) and not cua(hong)['ma_pos'], (cua(ids[0]), cua(hong)))
        trang = [ds(trang=i, moi_trang=4) for i in (1, 2, 9)]
        ok('phân trang, quá trang cuối thì về trang cuối', [(p['trang'], len(p['ds'])) for p in trang] == [(1, 4), (2, 2), (2, 2)] and sorted(ids_cua(trang[0]['ds'] + trang[1]['ds'])) == sorted([*ids, hong]), [(p['trang'], ids_cua(p['ds'])) for p in trang])
        ok('lọc theo tình trạng, số đếm giữ nguyên', ids_cua(ds(tt='loi')['ds']) == [hong] and ds(tt='loi')['tong'] == 1 and ds(tt='xong')['tong'] == 5 and ds(tt='loi')['dem'] == d['dem'])
        ok('tham số lạ bị chặn', ql.get('dong-bo/ds', tt='la')[0] == ql.get('dong-bo/ds', trang='x')[0] == 400)
        gia.tu_choi = ''
        n = len(gia.lenh('tao'))
        d = ql.post('dong-bo/gui_lai', ids=[hong, ids[0], 99999])[1]
        ok('gửi lại: đơn lỗi được gửi, đơn đã xong và đơn không có thì bỏ qua kèm lý do', d['xong'] == [hong] and [r['id'] for r in d['bo_qua']] == [ids[0], 99999] and all(r['vi'] for r in d['bo_qua']), d)
        ok('gửi lại thành công, một đơn ở POS', b.sang(hong) and len(gia.lenh('tao')) == n + 1 and not cua(hong)['loi'] and ds()['dem']['loi'] == 0, cua(hong))
        d = next(o for o in s1.get('don')[1]['ds'] if o['id'] == hong)
        ok('danh sách đơn có nhãn đẩy', {'viec', 'tt', 'loi', 'luc'} <= set(d.get('day') or {}) and d['day']['tt'] == 'xong', d.get('day'))

    def so_o():
        oid = b.len(2, note='Giao giờ hành chính')
        r = so(oid, s1)
        ok('so đơn vừa sang: đúng khuôn, không ô nào khác', {'id', 'ma_pos', 'ten', 'dau', 'chan', 'o'} <= set(r) and r['ma_pos'] == str(b.pos(oid)['id']) and r['o'] and all({'k', 'ten', 'crm', 'pos', 'khac', 'day_duoc'} <= set(o) for o in r['o'])
           and not [o for o in r['o'] if o['khac']] and r['dau'] and not r['chan'], r)
        doi_dc(oid, '77 Phố Ở POS', note='Ghi chú ở POS')
        r2 = so(oid, s1)
        khac = {o['k']: o for o in r2['o'] if o['khac']}
        ok('POS đổi địa chỉ và ghi chú: đúng hai ô khác, có giá trị hai bên', sorted((o['crm'], o['pos']) for o in khac.values()) == sorted([('1 Phố Mẫu', '77 Phố Ở POS'), ('Giao giờ hành chính', 'Ghi chú ở POS')]) and all(o['day_duoc'] for o in khac.values()), khac)
        ok('dấu đổi khi bản POS đổi', r2['dau'] != r['dau'] and so(oid)['dau'] == r2['dau'])
        gia.doi(b.pos(oid), partner={'partner_id': 15, 'partner_name': 'J&T Express', 'extend_code': 'VDX'})
        o = [o for o in so(oid)['o'] if 'VDX' in str(o['pos'])]
        ok('mã vận đơn do POS quyết, không đẩy đè được', all(not x['day_duoc'] for x in o), o)
        ok('so không ghi gì ở cả hai bên', b.crm(oid, 'address,note') == ('1 Phố Mẫu', 'Giao giờ hành chính') and dc_pos(oid) == '77 Phố Ở POS')
        gia.doi(b.pos(oid), status=2)
        r = so(oid)
        d = ql.post('dong-bo/day', ids=[oid], dau={oid: r['dau']})[1]
        ok('POS đã gửi hàng thì không đè được, có lý do', r['chan'] and not d['xong'] and d['bo_qua'][0]['vi'] and dc_pos(oid) == '77 Phố Ở POS', (r['chan'], d))
        ok('danh sách rỗng, quá 20 đơn', ql.post('dong-bo/so', ids=[])[0] == ql.post('dong-bo/so', ids=list(range(1, 22)))[0] == 400)
        r = ql.post('dong-bo/so', ids=[99999, truoc])
        ok('đơn không có, đơn không nối POS: nói lý do', r[0] == 200 and all(x['chan'] for x in r[1]['ds']) and len(r[1]['ds']) == 2, r)

    def crm_thang():
        a, c = b.len(note='CRM'), b.len()
        for oid in (a, c):
            doi_dc(oid, 'Phố Bị Đè')
        da, dcu = so(a)['dau'], so(c)['dau']
        doi_dc(c, 'Phố Vừa Đổi')
        d = s1.post('dong-bo/day', ids=[a, c], dau={a: da, c: dcu})[1]
        ok('đẩy đè: đơn đúng dấu thì nhận, dấu cũ thì chặn kèm lý do', d['xong'] == [a] and d['bo_qua'][0]['id'] == c and d['bo_qua'][0]['vi'], d)
        ok('CRM thắng: POS nhận địa chỉ của CRM', cho(lambda: dc_pos(a) == '1 Phố Mẫu') and b.sang(a) and b.crm(a, 'address') == '1 Phố Mẫu' and not [o for o in so(a)['o'] if o['khac']], (dc_pos(a), so(a)))
        ok('đơn dấu cũ: POS không bị đè', not cho(lambda: dc_pos(c) != 'Phố Vừa Đổi', 1.5))
        ok('đẩy đè không gửi món, không đổi trạng thái', not [n for n in gia.lenh('sua') if {'items', 'status'} & set(n['than'])])
        doi_dc(a, 'POS sửa trước')
        s1.post('don/sua', id=a, address='CRM sửa sau')
        ok('sửa ở CRM khi POS đã khác: CRM thắng', cho(lambda: dc_pos(a) == 'CRM sửa sau') and b.sang(a), dc_pos(a))
        lay()
        ok('lượt lấy về sau đó giữ bản CRM', b.crm(a, 'address') == 'CRM sửa sau', b.crm(a, 'address'))

    def pos_thang():
        oid = b.len()
        gia.tu_choi = {'sua': 'Đơn đang khóa'}
        s1.post('don/sua', id=oid, address='CRM chờ đẩy')
        ok('việc sửa bị từ chối thì chờ ở mục lỗi', cho(lambda: cua(oid).get('tt') == 'loi') and cua(oid)['viec'] == 'sua', cua(oid))
        doi_dc(oid, 'Bản POS', note='POS ghi')
        lay()
        ok('còn việc chưa xong: lượt lấy về không đè bản CRM', b.crm(oid, 'address') == 'CRM chờ đẩy', b.crm(oid, 'address'))
        ok('nhân viên không lấy bản POS đè CRM được', s1.post('dong-bo/lay', ids=[oid])[0] == 403)
        d = ql.post('dong-bo/lay', ids=[oid, 99999])[1]
        ok('lấy về: POS thắng', d['xong'] == [oid] and d['bo_qua'][0]['vi'] and b.crm(oid, 'address,note') == ('Bản POS', 'POS ghi'), (d, b.crm(oid, 'address,note')))
        gia.tu_choi = ''
        n = len(gia.lenh('sua'))
        ok('việc đang chờ bị bỏ, không đẩy lại nữa', cua(oid).get('tt') in (None, 'xong') and not cho(lambda: len(gia.lenh('sua')) > n, 2) and dc_pos(oid) == 'Bản POS', cua(oid))
        ok('nhật ký có ghi ai lấy, không kèm địa chỉ', any('Đồng bộ' in r['viec'] and f'#{oid}' in r['chi_tiet'] and 'Bản POS' not in r['chi_tiet'] for r in ql.get('nhat_ky')[1]['ds']))

    def bo_viec():
        oid = b.len()
        gia.tu_choi = 'Đang bảo trì'
        s1.post('don/sua', id=oid, address='CRM sửa')
        moi = b.len(cho_sang=False)
        cho(lambda: cua(oid).get('tt') == cua(moi).get('tt') == 'loi')
        d = ql.post('dong-bo/bo', ids=[oid, moi, 99999])[1]
        ok('bỏ việc: nhận hai đơn, đơn không có thì nói lý do', sorted(d['xong']) == [oid, moi] and d['bo_qua'][0]['vi'], d)
        gia.tu_choi, n = '', len(gia.lenh())
        ql.post('dong-bo/lay_ngay')
        ok('đã bỏ thì không gửi nữa', not cho(lambda: len(gia.lenh()) > n, 3) and all(cua(o).get('tt') in (None, 'xong') for o in (oid, moi)) and not b.pos(moi), (cua(oid), cua(moi)))
        ok('bỏ lần nữa thì báo không còn việc', not ql.post('dong-bo/bo', ids=[oid])[1].get('xong'))

    def khoa_thieu_quyen():
        co = b.len()
        ql.post('dong-bo/bat', bat=False)
        gia.khong_quyen_ghi = True
        st, d = ql.post('dong-bo/bat', bat=True, kho='kho-a')
        if st != 200:
            ok('khóa thiếu quyền ghi: không cho bật, nói rõ', 'quyền' in d['loi'] and not xem()['bat'], d)
            gia.khong_quyen_ghi = False
            ok('đủ quyền thì bật được', ql.post('dong-bo/bat', bat=True, kho='kho-a')[0] == 200)
            gia.khong_quyen_ghi = True
        a = b.len(cho_sang=False)
        ok('khóa thiếu quyền ghi: màn Đồng bộ báo lý do', cho(lambda: xem()['dung']) and 'quyền' in xem()['dung'], xem()['dung'])
        n = len(gia.lenh())
        c = b.len(cho_sang=False)
        s1.post('don/sua', id=co, address='Chờ quyền')
        ok('hàng đợi nghỉ, không gõ cửa mãi', not cho(lambda: len(gia.lenh()) > n + 1, 3) and ds()['dem']['xong'] and cua(c)['tt'] in ('cho', 'loi'), (len(gia.lenh()) - n, cua(c)))
        ngoai = don_gia(gia, '0933000077', 0, [mon('x', is_bonus_product=False)])
        r = lay()
        ok('chiều lấy về vẫn chạy', r[5] == '' and b.theo_pos(ngoai) and not xem()['keo']['loi'], r)
        gia.khong_quyen_ghi = False
        ok('đang tạm dừng mà người khác bấm bật: nói rõ đang dừng, không tự chạy tiếp', bool(ql.post('dong-bo/bat', bat=True, kho='kho-a', moi=True)[1].get('dung')) and xem()['dung'])
        ok('sửa quyền rồi bật lại', ql.post('dong-bo/bat', bat=True, kho='kho-a')[0] == 200 and not xem()['dung'])
        con = [r['id'] for r in ds(tt='loi', moi_trang=100)['ds']]
        if con:
            ql.post('dong-bo/gui_lai', ids=con)
        ok('các đơn chờ được đẩy nốt, không thừa đơn', all([b.sang(a), b.sang(c), cho(lambda: dc_pos(co) == 'Chờ quyền')]) and all(len(gia.cua(b.crm(o, 'phone'))) == 1 for o in (a, c)), (cua(a), cua(c), cua(co)))

    def tat():
        ql.post('dong-bo/bat', bat=False)
        n = len(gia.lenh())
        ok('tắt đẩy: lên đơn bị chặn lại như cũ', not xem()['bat'] and t.don(t.khach())[0] == 400 and ql.get('meta')[1]['don_ngoai'].get('day') is False)
        ok('tắt đẩy: không gửi gì', not cho(lambda: len(gia.lenh()) > n, 1.5) and all(ql.post('dong-bo/' + p, ids=[b.theo_pos(ve)], dau={})[0] == 400 for p in ('day', 'gui_lai')))
        ql.post('dong-bo/bat', bat=True, kho='kho-b')
        oid = b.len()
        ok('bật lại với kho khác: đơn mới xuất kho đó', b.pos(oid)['warehouse_id'] == 'kho-b', b.pos(oid)['warehouse_id'])

    def quyen():
        a, c = b.len(), b.len(m=s2)
        ok('chưa đăng nhập: mọi đường đều chặn', [t.la.goi(m, '/api/' + p, {})[0] for m, p in CAN_DL + CAN_DON] == [401] * 9)
        ok('nhân viên không vào được màn quản lý', [s1.goi(m, '/api/' + p, {})[0] for m, p in CAN_DL] == [403] * 6, [s1.goi(m, '/api/' + p, {})[0] for m, p in CAN_DL])
        doi_dc(a, 'Bản POS của A')
        dau = so(a)['dau']
        r = so(a, s2)
        ok('so đơn của người khác: không lộ gì', not r.get('o') and not r.get('ten') and not r.get('ma_pos') and r.get('chan'), r)
        n = len(gia.lenh())
        for p in ('day', 'gui_lai'):
            d = s2.post('dong-bo/' + p, ids=[a], dau={a: dau})[1]
            ok(f'{p} đơn của người khác: bỏ qua, không lộ tên', not d['xong'] and d['bo_qua'][0]['id'] == a and not d['bo_qua'][0]['ten'] and d['bo_qua'][0]['vi'], d)
        ok('không lệnh nào sang POS', not cho(lambda: len(gia.lenh()) > n, 1.5))
        doi_dc(c, 'Bản POS của C')
        d = ql.post('dong-bo/day', ids=[a, c], dau={o: so(o)['dau'] for o in (a, c)})[1]
        ok('quản lý đẩy được đơn của mọi người', sorted(d['xong']) == [a, c], d)
        vt = t.sql("SELECT quyen FROM vai_tro WHERE id='sale'")[0][0]
        t.sql("UPDATE vai_tro SET quyen=? WHERE id='sale'", json.dumps([q for q in json.loads(vt) if q != 'don_tao']))
        ok('không có quyền lên đơn thì không so, không đẩy', [s1.goi(m, '/api/' + p, {})[0] for m, p in CAN_DON] == [403] * 3)
        t.sql("UPDATE vai_tro SET quyen=? WHERE id='sale'", vt)

    def khong_lo_khoa():
        """POS trả nguyên khóa, số điện thoại trong lời lỗi: CRM phải cắt bỏ."""
        gia.tu_choi = f'api_key={KHOA} khách 0912300001 sai'
        oid = b.len(cho_sang=False)
        ok('đơn báo lỗi mà không kèm khóa, số khách', cho(lambda: cua(oid).get('tt') == 'loi') and KHOA not in cua(oid)['loi'] and '0912300001' not in cua(oid)['loi'], cua(oid).get('loi'))
        gia.tu_choi, that = '', gia.tra
        gia.tra = lambda p, q: (400, {'success': False, 'message': 'api_key ' + KHOA}, {}) if '/orders/' in p else that(p, q)
        so(b.theo_pos(ve))
        gia.tra = that
        gia.mat_tra_loi = {'tao': 1}
        b.len(cho_sang=False)
        cho(lambda: not gia.mat_tra_loi['tao'])
        for p in ('dong-bo', 'dong-bo/ds', 'nhat_ky', 'meta', 'don', 'di-don/hang', G):
            ql.get(p)
        ok('không câu trả lời nào có khóa', loi_ra and not [d[:200] for d in loi_ra if KHOA.encode() in d])
        t.sql('PRAGMA wal_checkpoint(TRUNCATE)')
        thu_muc = os.path.dirname(t.db_path)
        tep = {f: open(os.path.join(thu_muc, f), 'rb').read() for f in os.listdir(thu_muc) if os.path.isfile(os.path.join(thu_muc, f))}
        ok('khóa chỉ nằm trong tệp bí mật', [f for f, d in tep.items() if KHOA.encode() in d] == ['bi-mat.json'], [f for f, d in tep.items() if KHOA.encode() in d])
        log = tep.get('loi.log', b'').decode('utf-8', 'replace')
        ok('nhật ký lỗi không có khóa, số, tên, địa chỉ khách', not [x for x in ('api_key', '09123', '0912300001', 'Khách Đẩy', 'Phố') if x in log], log[-400:])

    def rut_phep():
        """Dự án từng đẩy đơn nay bị rút phép: mọi thứ về như chỉ lấy về."""
        oid, n = b.theo_pos(ve), len(gia.lenh())
        tep = os.path.join(t.thu_da, 'du_an.json')
        with open(tep, encoding='utf-8') as f:
            kb = json.load(f)
        kb['ket_noi']['pancake']['day'] = False
        with open(tep, 'w', encoding='utf-8') as f:
            json.dump(kb, f)
        mo_may(t, gia.goc, t.thu_da)
        bi_tu_choi(t, oid, 'rút phép')
        st, d = t.don(t.khach())
        ok('rút phép: không lên đơn, không gửi gì', st == 400 and 'POS Cake' in d['loi'] and not cho(lambda: len(gia.lenh()) > n, 2) and ql.get('meta')[1]['don_ngoai'] == {'ma': 'pancake', 'ten': 'POS Cake'}, d)
        ok('rút phép: lấy về vẫn chạy', lay()[5] == '')

    b.chay(chua_bat, bat, danh_sach, so_o, crm_thang, pos_thang, bo_viec, khoa_thieu_quyen, tat, quyen, khong_lo_khoa, rut_phep)
    gia.sv.shutdown()
