"""Kiểm màn Kiểm tra dữ liệu ở Quản trị: gom dự án, dự án hỏng, quyền xem, bốn trạng thái, "đúng là vậy", từng phép riêng của Trung tâm. Chạy: python -X utf8 -B trung_tam/kiem/kiem_so_kiem.py
Dự án là bản giả (du_an_gia.py) thêm /noi-bo/kiem-so và /noi-bo/toan-canh, trả đúng những gì ghi trong <đường>.json cạnh dữ liệu của nó."""
import datetime as dt
import json
import os
import sqlite3
import sys
import time

DAY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DAY)
from ns_chung import GOC, May  # noqa: E402

GIA = f"""import json, os, sys
sys.path.insert(0, {DAY!r})
import du_an_gia as g
cu = g.H.lam
def lam(self, than):
    o, p = self.ai(), self.path.partition('?')[0]
    if o and o.get('nb') and p in ('/noi-bo/kiem-so', '/noi-bo/toan-canh'):
        t = os.path.join(os.path.dirname(os.environ['CRM_DB']), p[8:] + '.json')
        if not os.path.exists(t):
            return self.json({{'loi': 'Không có'}}, 404)
        with open(t, encoding='utf-8') as f:
            return self.json(json.load(f))
    return cu(self, than)
g.H.lam = lam
s = g.ThreadingHTTPServer(('127.0.0.1', int(os.environ['CRM_PORT'])), g.H)
s.daemon_threads = True
s.serve_forever()
"""
A = '/tt/api/kiem-so'


def pd(ma, tt, so, tien, nhom='tien', muc='nguy'):
    return {'ma': ma, 'ten': 'Phép ' + ma, 'nhom': nhom, 'muc': muc, 'tt': tt, 'so': so, 'tien': tien}


class MayKS(May):
    def gio(self, s):  # chạy lần đầu trước khi máy chủ mở: đặt sẵn các dự án
        super().gio(s)
        os.environ['HP_MAY_DU_AN'] = tep = os.path.join(self.tam, 'gia.py')
        with open(tep, 'w', encoding='utf-8') as f:
            f.write(GIA)
        for ma, ten in (('mot', 'Dự án Một'), ('hai', 'Dự án Hai')):
            t = os.path.join(self.tam, 'du_an', ma)
            if not os.path.exists(t):
                os.makedirs(t)
                with open(os.path.join(t, 'du_an.json'), 'w', encoding='utf-8') as f:
                    json.dump({'ma': ma, 'ten': ten}, f)

    def ghi(self, ma, ten, d):
        os.makedirs(os.path.join(self.tam, ma), exist_ok=True)
        with open(os.path.join(self.tam, ma, ten + '.json'), 'w', encoding='utf-8') as f:
            json.dump(d, f)

    def sql(self, kho, lenh, *a):
        c = sqlite3.connect(os.path.join(self.tam, 'trung-tam', kho), timeout=10)
        try:
            kq = c.execute(lenh, a).fetchall()
            c.commit()
            return kq
        finally:
            c.close()


with MayKS(0) as m:
    kt, chu, gd = m.kt, m.nguoi('chu'), m.nguoi('gd')

    def xem(n, da=''):
        d = n.get(A)[1]
        return d, {p['ma']: p for p in d['ds'] if (p.get('da') or '') == da}

    def chay():
        while chu.get(A)[1]['dang']:  # lượt trước chưa xong thì bấm Kiểm lại không mở thêm lượt nữa
            time.sleep(.2)
        chu.post(A + '/chay')
        for _ in range(150):
            time.sleep(.2)
            d = chu.get(A)[1]
            if not d['dang'] and d['luc']:
                return d
        raise SystemExit('Lượt kiểm không xong')

    def dong(n, ma, **q):
        return n.get(A + '/dong?ma=' + ma + ''.join(f'&{k}={v}' for k, v in q.items()))

    # ---------- 1. Quyền ----------
    for v in ('hr', 'tn', 'a'):
        n = m.nguoi(v)
        kt(f'{v} không xem được', n.get(A)[0] == 403 and dong(n, 'nghi_con_tk')[0] == 403 and n.post(A + '/chay')[0] == 403 and n.post(A + '/bo', {'ma': 'nghi_con_tk', 'khoa': 'x', 'ly_do': 'abc'})[0] == 403)
        kt(f'{v} không thấy màn trong menu', 'kiem-so' not in n.get('/tt/api/toi')[1]['user']['quyen'])
    kt('Chủ và lãnh đạo có màn', all('kiem-so' in n.get('/tt/api/toi')[1]['user']['quyen'] for n in (chu, gd)))

    # ---------- 2. Gom dự án ----------
    m.ghi('mot', 'kiem-so', {'luc': '2026-12-22T03:00:00', 'ds': [pd('chua_thu', 'co', 4, 900000), pd('kho_am', 'dat', 0, 0, 'kho'), pd('pos_lech', 'chua_nguon', None, None, 'pos'), pd('hu', 'hong', None, None, 'kho')]})
    m.ghi('mot', 'toan-canh', {'nay': {'hoa_hong': None}, 'nguoi': []})
    ids = {r[0]: r[1] for r in m.sql('crm.db', 'SELECT ma,id FROM du_an')}
    for _ in range(100):  # dự án giả mở chậm hơn Trung tâm một chút
        if any(x['ma'] == 'mot' and not x['loi'] for x in chu.get(A)[1]['du_an']):
            break
        time.sleep(.3)
    d = chay()
    p1 = {p['ma']: p for p in d['ds'] if p.get('da') == 'mot'}
    kt('gom đủ phép của dự án, giữ bốn trạng thái', [p1[k]['tt'] for k in ('chua_thu', 'kho_am', 'pos_lech', 'hu')] == ['co', 'dat', 'chua_nguon', 'hong'], p1)
    kt('chưa có nguồn, kiểm hỏng thì không có số 0', p1['pos_lech']['so'] is None and p1['hu']['so'] is None and p1['chua_thu']['tien'] == 900000)
    loi = {x['ma']: x['loi'] for x in d['du_an']}
    kt('dự án bản cũ thì ghi lý do, dự án khác vẫn có số', loi['mot'] == '' and 'bản cũ' in loi['hai'], loi)

    # ---------- 3. Chưa có nguồn khác với đạt ----------
    tt = xem(chu)[1]
    kt('chưa nhập lương, chưa ai chấm công, sổ mở màn chưa đủ ngày: chưa có nguồn', all(tt[k]['tt'] == 'chua_nguon' and tt[k]['so'] is None and tt[k]['loi'] for k in ('luong_thieu', 'luong_chua_tra', 'vang_khong_don', 'cong_chua_chot', 'man_khong_dung')), tt)
    kt('không ai nghỉ việc thì đạt', tt['nghi_con_tk']['tt'] == 'dat' and tt['nghi_con_tk']['so'] == 0)
    kt('hoa hồng: dự án không đọc được thì không báo đủ', tt['chua_hoa_hong']['tt'] == 'co' and 'Dự án Hai' in tt['chua_hoa_hong']['vi_sao'], tt['chua_hoa_hong'])

    # ---------- 4. Từng phép có dữ liệu sai cài sẵn ----------
    nv, ns = m.nv, lambda lenh, *a: m.sql('nhan-su.db', lenh, *a)
    ns("UPDATE nhan_vien SET nghi_viec=1,ngay_nghi='2026-12-01' WHERE id=?", nv['b'])
    ns("INSERT INTO tai_san(nv_id,ten,giao) VALUES(?,'Máy tính','2025-02-01'),(?,'Điện thoại','2025-02-01')", nv['b'], nv['a'])
    ns("INSERT INTO muc_luong(nv_id,tu,luong,tao) VALUES(?,'2025-01-01',98765432,'x')", nv['a'])
    ns("INSERT INTO cham(nv_id,ngay,luc,loai,tao) VALUES(?,'2026-12-21','2026-12-21T08:30:00','vao','x'),(?,'2026-11-03','2026-11-03T08:30:00','vao','x')", nv['a'], nv['a'])
    ns("INSERT INTO don(nv_id,loai,tu,den,tao) VALUES(?,'phep','2026-12-24','2026-12-24','2026-12-18T09:00:00'),(?,'phep','2026-12-25','2026-12-25','2026-12-22T08:00:00')", nv['a'], nv['c'])
    ns("INSERT INTO hop_dong(nv_id,loai,tu,den) VALUES(?,'Xác định thời hạn','2025-01-01','2027-01-05')", nv['a'])
    ns("INSERT INTO luong_chot(thang,luc,du_lieu) VALUES('2026-10','x','{\"nv\":[]}')")
    m.sql('crm.db', "UPDATE tai_khoan SET tao='2026-01-01T00:00:00' WHERE id=8")
    m.sql('crm.db', "INSERT INTO tai_khoan(ten,ten_dang_nhap,vai_he_thong,tao) VALUES('Chủ hai','chu2','chu','2026-12-20'),('Chủ ba','chu3','chu','2026-12-20')")
    m.sql('crm.db', 'INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(3,?,1,1)', ids['mot'])
    m.ghi('hai', 'kiem-so', {'luc': '', 'ds': [pd('chua_thu', 'hong', None, None)]})
    m.ghi('hai', 'toan-canh', {'nay': {'hoa_hong': 5}, 'nguoi': []})
    chay()
    d, tt = xem(chu)
    ds = {k: dong(chu, k)[1]['ds'] for k in tt}

    def khoa(k):
        return {r['khoa'] for r in ds[k]}
    kt('14: người đã nghỉ còn tài khoản, còn giữ đồ', khoa('nghi_con_tk') == {f"nv:{nv['b']}"} and [r['ten'] for r in ds['nghi_con_do']] == ['Người b: Máy tính'], ds['nghi_con_do'])
    kt('32: thiếu mức lương', {f"2026-12:{nv['c']}", f"2026-11:{nv['tn']}"} <= khoa('luong_thieu') and f"2026-12:{nv['a']}" not in khoa('luong_thieu'), ds['luong_thieu'])
    kt('32: công tháng trước chưa chốt', khoa('cong_chua_chot') == {'2026-11'}, ds['cong_chua_chot'])
    kt('32: lương đã chốt chưa trả', khoa('luong_chua_tra') == {'2026-10'})
    kt('32: vắng không đơn gộp theo người, không tính ngày đã chấm', any(r['khoa'] == f"2026-12:{nv['a']}" and '21' not in r['ct'].split('ngày ')[1].split(', ') for r in ds['vang_khong_don']), ds['vang_khong_don'])
    kt('32: chỉ đơn chờ quá 2 ngày', [r['ten'] for r in ds['don_cho_lau']] == ['Người a'], ds['don_cho_lau'])
    kt('32: hợp đồng tới hạn, thiếu hợp đồng', khoa('hop_dong_han') == {f"hd:{nv['a']}"} and f"nv:{nv['c']}" in khoa('hop_dong_thieu') and not {f"nv:{nv['a']}", f"nv:{nv['b']}"} & khoa('hop_dong_thieu'), ds['hop_dong_han'])
    kt('33: quá 2 Chủ hệ thống, tài khoản bỏ không', len(khoa('nhieu_chu')) == 3 and khoa('tk_bo_khong') == {'tk:8'}, ds['tk_bo_khong'])
    kt('33: hồ sơ chưa nối, tài khoản chưa có hồ sơ', khoa('ho_so_chua_noi') == {'mot:2', 'hai:1', 'hai:2'} and 'tk:8' in khoa('tk_khong_ho_so'), ds['ho_so_chua_noi'])
    kt('33: vai có sẵn xem cả đội không bị kể', tt['xem_ca_doi']['tt'] == 'dat', tt['xem_ca_doi'])
    kt('35: dự án tự nộp hoa hồng thì khỏi đặt', khoa('chua_hoa_hong') == {'mot'} and khoa('chua_muc_tieu') == {'mot', 'hai'}, ds['chua_hoa_hong'])
    kt('dự án chưa kiểm lần nào: giờ kiểm trống', xem(chu, 'hai')[1]['chua_thu']['luc'] == '')
    het = json.dumps([d, ds], ensure_ascii=False)
    kt('không số tiền lương nào lọt ra', '98765432' not in het and '98.765.432' not in het and all(p['tien'] in (0, None) for p in tt.values()))
    kt('không có ngày trống, không lộ số điện thoại', '//' not in ''.join(r['ct'] for v in ds.values() for r in v))

    # ---------- 5. Lãnh đạo chỉ thấy phần của mình ----------
    d, g = xem(gd)
    kt('lãnh đạo chỉ thấy dự án của mình', [x['ma'] for x in d['du_an']] == ['mot'] and {p.get('da') for p in d['ds']} == {None, 'mot'}, d['du_an'])
    kt('lãnh đạo không thấy phần phân quyền', not {'nhieu_chu', 'tk_bo_khong', 'ho_so_chua_noi', 'xem_ca_doi', 'tk_khong_ho_so'} & set(g) and dong(gd, 'nhieu_chu')[0] == 404)
    kt('lãnh đạo: mục tiêu chỉ tính dự án mình', g['chua_muc_tieu']['so'] == 1 and [r['khoa'] for r in dong(gd, 'chua_muc_tieu')[1]['ds']] == ['mot'])
    kt('lãnh đạo không bỏ qua được dòng của dự án khác', gd.post(A + '/bo', {'ma': 'chua_muc_tieu', 'khoa': 'hai', 'ly_do': 'thử xem'})[0] == 409)

    # ---------- 6. Đúng là vậy ----------
    b = {'ma': 'nghi_con_tk', 'khoa': f"nv:{nv['b']}"}
    kt('không ghi lý do thì không nhận', chu.post(A + '/bo', b | {'ly_do': ' '})[0] == 400 and chu.post(A + '/bo', b)[0] == 400)
    kt('dữ liệu gửi lên lạ thì báo lỗi gọn', all(chu.post(A + '/bo', x)[0] in (400, 404, 409) for x in ({}, {'ma': ['x']}, {'ma': 'nghi_con_tk', 'khoa': 'la', 'ly_do': 'abc'})) and dong(chu, 'khong_co')[0] == 404 and dong(chu, 'nghi_con_tk', trang='x')[0] == 400)
    kt('ghi lý do thì nhận', chu.post(A + '/bo', b | {'ly_do': 'Còn bàn giao tới cuối tháng'})[0] == 200)
    t = xem(chu)[1]['nghi_con_tk']
    r = dong(chu, 'nghi_con_tk', bo=1)[1]['ds']
    kt('dòng bỏ qua không còn tính, vẫn xem lại được', t['tt'] == 'dat' and t['so'] == 0 and t['bo'] == 1 and len(r) == 1 and r[0]['bo_ly_do'].startswith('Còn') and r[0]['bo_boi'] == 'Người chu', r)
    kt('hạn 90 ngày, có ghi nhật ký', r[0]['bo_den'] == (dt.date.today() + dt.timedelta(90)).isoformat() and m.sql('crm.db', "SELECT COUNT(*) FROM nhat_ky WHERE viec='Bỏ qua cảnh báo dữ liệu'")[0][0] == 1)
    ns("UPDATE nhan_vien SET ngay_nghi='2026-12-05' WHERE id=?", nv['b'])
    chay()
    kt('số đổi thì báo lại', xem(chu)[1]['nghi_con_tk']['tt'] == 'co')
    chu.post(A + '/bo', b | {'ly_do': 'Lần hai'})
    kt('gỡ bỏ qua thì báo lại', chu.post(A + '/bo-lai', b)[0] == 200 and xem(chu)[1]['nghi_con_tk']['so'] == 1 and chu.post(A + '/bo-lai', b)[0] == 409)
    chu.post(A + '/bo', b | {'ly_do': 'Lần ba'})
    bo = json.loads(m.sql('crm.db', "SELECT gia_tri FROM rieng WHERE khoa='kiem_so_bo'")[0][0])
    bo['nghi_con_tk'][b['khoa']]['den'] = '2026-01-01'
    m.sql('crm.db', "UPDATE rieng SET gia_tri=? WHERE khoa='kiem_so_bo'", json.dumps(bo))
    kt('hết hạn thì báo lại', xem(chu)[1]['nghi_con_tk']['so'] == 1)

    # ---------- 7. Màn chưa ai dùng, phép hỏng, chia trang: gọi thẳng hàm, trên dữ liệu tạm ----------
    os.environ['HP_DU_LIEU'], os.environ['HP_DU_AN'] = m.tam, os.path.join(m.tam, 'du_an')
    sys.path.insert(0, GOC)
    from trung_tam import kiem_so as K, kiem_so_phep as P  # noqa: E402
    xua, nay = (dt.date.today() - dt.timedelta(60)).isoformat(), dt.date.today().isoformat()
    m.sql('su-dung.db', "INSERT INTO dung VALUES(?,9,1,'mot','khach',1,5,0),(?,9,1,'tt','so-loi',1,5,0)", xua, nay)
    chay()
    r = dong(chu, 'man_khong_dung')[1]
    co = {x['khoa'] for t in range(1, 1 + -(-r['tong'] // 20)) for x in dong(chu, 'man_khong_dung', trang=t)[1]['ds']}
    kt('36: màn 60 ngày trước mới mở thì kể, hôm nay có mở thì không', 'mot:khach' in co and 'tt:so-loi' not in co and 'tt:nhat-ky' in co, sorted(co)[:20])
    kt('mỗi trang 20 dòng, đủ và không trùng', len(r['ds']) == 20 and len(co) == r['tong'])
    kt('lãnh đạo không thấy màn của Trung tâm và dự án khác', {x['khoa'].split(':')[0] for x in dong(gd, 'man_khong_dung')[1]['ds']} == {'mot'})
    thay = json.loads(m.sql('crm.db', "SELECT gia_tri FROM rieng WHERE khoa='kiem_so_man'")[0][0])
    del thay['mot']['khach']
    m.sql('crm.db', "UPDATE rieng SET gia_tri=? WHERE khoa='kiem_so_man'", json.dumps(thay))
    chay()
    kt('36: màn mới lên chưa đủ 30 ngày thì chưa kể', dong(chu, 'man_khong_dung')[1]['tong'] == r['tong'] - 1)
    p = P.SO['nghi_con_tk']
    cu, p.ham = p.ham, lambda: 1 / 0
    kq = K._tinh(p, {})
    p.ham = cu
    kt('phép hỏng ghi là hỏng, không thành đạt, không lộ chi tiết', kq['tt'] == 'hong' and not kq['ds'] and 'Zero' not in kq['loi'], kq)
