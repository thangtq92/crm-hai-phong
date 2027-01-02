"""Vòng thông báo không chết vì một việc lỗi và nói được mình còn sống; nhắc ca đọc một lượt cho mọi người; Vinh danh không bắt người xem kỳ đã tính phải chờ;
dự án mở lại mà khách còn đứng tên người đã khóa thì báo; dự báo cuối kỳ không tính hôm nay hai lần. Dữ liệu dựng trong kho tạm.
Chạy: python -X utf8 -B trung_tam/kiem/vong_tb_kiem.py"""
import datetime as dt
import logging
import os
import re
import sys
import threading
import time

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC  # noqa: E402
from ns_du_an import May360, goi, ng  # noqa: E402

I = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}
with May360(0) as m:
    kt = m.kt
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'x')]))
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    logging.disable(logging.CRITICAL)  # các lỗi dưới đây do bài kiểm cố tình tạo
    from trung_tam import mt_nhip, mt_so, nen, tai_khoan
    from trung_tam import ns_nen as N
    from trung_tam import thong_bao as TB
    from trung_tam import vinh_danh as VD

    # ---------- Nhắc ca: số câu truy vấn không theo số người, kết quả như cũ ----------
    d = m.db()

    def sua(lenh, *ts):
        d.execute(lenh, ts)
        d.commit()

    def nhac(gio):
        """(số câu đọc kho nhân sự, {(người, loại)} được nhắc)."""
        m.gio(gio)
        m.crm("DELETE FROM tb_tin WHERE loai='nhac_ca'")
        cau = []
        N.db().set_trace_callback(lambda s: cau.append(s) if s.lstrip().upper().startswith('SELECT') else None)
        TB._nhac_ca()
        N.db().set_trace_callback(None)
        return len(cau), {(i, k.split(':')[0]) for i, k in m.crm("SELECT tai_khoan_id,khoa FROM tb_tin WHERE loai='nhac_ca'")}
    NGAY = '2026-12-22'  # thứ Ba, ca Hành chính
    lich = N.lich_ngay(N.lich_ca()[1], NGAY)
    sau = lambda g, p: (dt.datetime.fromisoformat(f'{NGAY}T{g}:00') + dt.timedelta(minutes=p)).isoformat()  # noqa: E731
    sua("INSERT INTO cham(nv_id,ngay,luc,loai,nguon,tao) VALUES(?,?,?,'vao','web','x')", m.nv['a'], NGAY, sau(lich['vao'], -5))
    sua("INSERT INTO don(nv_id,loai,tu,den,trang_thai,tao) VALUES(?,'phep',?,?,'duyet','x')", m.nv['b'], NGAY, NGAY)
    sua("INSERT INTO don(nv_id,loai,tu,den,gio_vao,trang_thai,tao) VALUES(?,'muon',?,?,?,'duyet','x')", m.nv['c'], NGAY, NGAY, sau(lich['vao'], 60)[11:16])
    n1, r = nhac(sau(lich['vao'], 10))
    kt('đầu ca: nhắc người chưa bấm, không nhắc người đã bấm, nghỉ phép, xin đi muộn', r == {(I[t], 'ca-vao') for t in ('hr', 'gd', 'tn')}, r)
    kt('tới giờ xin đi muộn thì nhắc', (I['c'], 'ca-vao') in nhac(sau(lich['vao'], 70))[1])
    kt('cuối ca 20 phút: chỉ nhắc người đã vào mà chưa ra', nhac(sau(lich['ra'], 20))[1] == {(I['a'], 'ca-ra')})
    sua("INSERT INTO cham(nv_id,ngay,luc,loai,nguon,tao) VALUES(?,?,?,'ra','web','x')", m.nv['a'], NGAY, sau(lich['ra'], 1))
    kt('đã bấm ra thì thôi', nhac(sau(lich['ra'], 20))[1] == set())
    sua("INSERT INTO ngay_le VALUES(?,'Nghỉ')", NGAY)
    kt('ngày lễ không nhắc', nhac(sau(lich['vao'], 10))[1] == set())
    sua('DELETE FROM ngay_le')
    for i in range(45):
        m.crm("INSERT INTO tai_khoan(id,ten,ten_dang_nhap,mk,tao) VALUES(?,?,?,'x','x')", 100 + i, f'Người thử {i}', f'nguoithu{i}')
        d.execute("INSERT INTO nhan_vien(ma,ten,tai_khoan_id,ngay_vao,cham) VALUES(?,?,?,'2025-01-01',1)", (f'T{i}', f'Người thử {i}', 100 + i))
    d.commit()
    n2, r = nhac(NGAY + 'T03:00:00')
    kt('thêm 45 người, giữa đêm: số câu truy vấn một phút không tăng', n2 <= n1 <= 6 and r == set(), (n1, n2))

    # ---------- Một việc nền ném lỗi kiểu nào cũng không kéo theo vòng ----------
    thoat = []
    for loi in (AttributeError, IndexError, ZeroDivisionError, RuntimeError, ImportError, KeyError):
        def hong(loi=loi):
            raise loi('thử')
        try:
            TB._thu(hong)
        except Exception as e:  # noqa: BLE001
            thoat.append(type(e).__name__)
    kt('mọi kiểu lỗi đều bị giữ lại', thoat == [], thoat)
    with open(os.path.join(GOC, 'trung_tam', 'thong_bao.py'), encoding='utf-8') as f:
        than = f.read().split('def _vong():')[1]
    import importlib
    chay, dem = threading.Event(), {'hong': 0, 'sau': 0}
    for mod, ham in re.findall(r'\b([a-z_]+)\.([a-z_]+)', re.search(r'for viec in \((.*?)\):', than)[1]):
        setattr(importlib.import_module('trung_tam.' + mod), ham, lambda: None)
    for ham in ('_nhac_ca', '_soi_he_thong', '_nhac_hop_dong', '_nhac_khoa', '_don'):
        setattr(TB, ham, lambda: None)
    from trung_tam import gio_nghi, hoi_tham, yc_nhan

    def hong_():
        dem['hong'] += 1
        raise AttributeError('thử')

    def sau_():
        dem['sau'] += 1
        if dem['sau'] >= 3:
            chay.set()
            raise SystemExit  # dừng luồng thử
    hong_.__module__, hong_.__name__ = 'trung_tam.gio_nghi', 'bao_gop'
    gio_nghi.bao_gop, hoi_tham.soi, yc_nhan.soi = hong_, lambda: None, sau_
    getattr(TB, '_song', {'hong': set()})['hong'].clear()  # bỏ vết của các lần thử ở trên
    TB.NHIP, nghi_cu = .05, nen.nghi
    from trung_tam import so_loi
    so_loi.su_co.gan(m.tam)  # nơi nhận lỗi như lúc mở máy thật
    logging.disable(logging.NOTSET)
    nen.nghi = lambda s: time.sleep(.02)
    threading.excepthook = lambda a: None
    TB.chay()
    chay.wait(10)
    nen.nghi = nghi_cu
    logging.disable(logging.CRITICAL)
    tep = os.path.join(m.tam, so_loi.su_co.TEN)
    with open(tep, encoding='utf-8') if os.path.exists(tep) else open(os.devnull, encoding='utf-8') as f:
        dong = [d for d in f if 'AttributeError' in d]
    kt('lỗi lạ của một bước vào Sổ lỗi, nói rõ bước nào', len(dong) == 1 and 'gio_nghi.bao_gop' in dong[0], dong)
    kt('việc đầu vòng lỗi ba lượt liền, việc cuối vòng vẫn chạy đủ ba lượt', (dem['hong'], dem['sau']) == (3, 3), dem)
    tt = getattr(TB, 'tinh_trang', lambda: ('', ''))
    kt('đang có việc nền lỗi thì màn Sức khỏe báo nên xem', tt()[0] == 'canh' and '1 việc' in tt()[1], tt())
    if hasattr(TB, '_song'):
        TB._song['hong'].clear()
        kt('hết lỗi thì tốt', tt()[0] == 'tot', tt())
        TB._song['luc'] = time.monotonic() - 3600
        kt('vòng im một giờ thì báo nguy', tt()[0] == 'nguy' and '60 phút' in tt()[1], tt())
    muc = {k['ten']: k['muc'] for k in m.nguoi('chu').get('/tt/api/suc-khoe')[1]['kiem']}
    kt('Sức khỏe hệ thống có dòng Vòng thông báo, máy đang chạy thì tốt', muc.get('Vòng thông báo') == 'tot', muc)

    # ---------- Vinh danh: kỳ đã tính không phải chờ kỳ đang hỏi dự án ----------
    vao, tha = threading.Event(), threading.Event()
    tinh_cu, lan = VD._tinh, []

    def cham(db, ky):
        lan.append(ky)
        if ky == 'thang_truoc':
            vao.set()
            tha.wait(10)
        return {'ky': ky}
    VD._tinh = cham
    VD.tinh(None, 'thang')
    ds = [threading.Thread(target=VD.tinh, args=(None, 'thang_truoc')) for _ in range(2)]
    for t in ds:
        t.start()
    vao.wait(5)
    xong = {}

    def xem(ky):
        bd = time.monotonic()
        VD.tinh(None, ky)
        xong[ky] = time.monotonic() - bd
    ng_ = [threading.Thread(target=xem, args=(k,)) for k in ('thang', 'tuan')]
    for t in ng_:
        t.start()
    for t in ng_:
        t.join(1.5)
    kt('một dự án chậm ở kỳ tháng trước: người xem tháng này, tuần này có số ngay', set(xong) == {'thang', 'tuan'} and max(xong.values()) < 1, xong)
    tha.set()
    for t in (*ds, *ng_):
        t.join(5)
    kt('hai người cùng mở một kỳ thì chỉ hỏi dự án một lần', lan.count('thang_truoc') == 1, lan)
    VD._tinh = tinh_cu

    # ---------- Khóa bù lúc dự án mở lại ----------
    da = m.crm("SELECT id FROM du_an WHERE ma='mot'")[0][0]
    m.crm('DELETE FROM thanh_vien')
    for t, nid in (('a', 11), ('b', 12)):
        m.crm('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo,cho_khoa) VALUES(?,?,?,1,1)', I[t], da, nid)
        m.crm('UPDATE tai_khoan SET hoat_dong=0 WHERE id=?', I[t])
    gui, hoi = [], []
    ho_so = {11: {'id': 11, 'name': 'Người a', 'role': 'sale', 'active': 1, 'so_khach': 7}, 12: {'id': 12, 'name': 'Người b', 'role': 'sale', 'active': 1, 'so_khach': 0}}
    tai_khoan.nguoi_cua = lambda ma: hoi.append(ma) or {'ds': ho_so, 'vai_tro': []}
    tai_khoan.du_an.goi = lambda ma, pt, duong, b=None, **k: gui.append((b['id'], b['active'])) or {}
    tai_khoan.khoa_bu('mot')
    tai_khoan.khoa_bu('mot')
    bao = m.crm("SELECT tai_khoan_id,tieu,nd,duong FROM tb_tin WHERE khoa LIKE 'khach-khoa:%' ORDER BY 1")
    kt('khóa đủ hai hồ sơ, mỗi hồ sơ một lần', gui == [(11, 0), (12, 0)] and m.crm('SELECT SUM(cho_khoa) FROM thanh_vien')[0][0] == 0, gui)
    kt('còn 7 khách đứng tên người đã khóa: báo Chủ hệ thống và Quản trị nhân sự một lần, mở được màn Tài khoản', [x[0] for x in bao] == [I['chu'], I['hr']] and all('7 khách' in x[1] + x[2] and x[3] == 'nhan-su' for x in bao), bao)
    kt('hỏi danh sách người của dự án một lần cho cả lượt', len(hoi) == 1, hoi)
    m.crm('UPDATE thanh_vien SET cho_khoa=1 WHERE nguoi_id=11')
    m.crm('DELETE FROM tb_tin')
    tai_khoan.nguoi_cua = lambda ma: {'loi': 'Dự án đang tắt'}
    tai_khoan.khoa_bu('mot')
    kt('dự án vẫn chưa trả lời: giữ nguyên chờ khóa, chưa báo', m.crm('SELECT SUM(cho_khoa) FROM thanh_vien')[0][0] == 1 and not m.crm('SELECT 1 FROM tb_tin'))

    # ---------- Dự báo cuối kỳ ----------
    def du(nay, so):
        """Kết quả nhập tay, đích 90, mỗi ngày trong quý được 1."""
        m.gio(nay + 'T17:00:00')
        m.crm('DELETE FROM ket_qua_so')
        for i in range(40):
            n = (dt.date.fromisoformat(nay) - dt.timedelta(i)).isoformat()
            m.crm('INSERT INTO ket_qua_so(kq_id,ngay,gia_tri,luc) VALUES(900,?,?,?)', n, so - i, 'x')
        return mt_nhip.du_bao([{'id': 900, 'giu': 0, 'dich': 90, 'dau': 0, 'nguon': '', 'dv': 'việc', 'rieng': 0, 'ma': '', 'quy': '2031-1', 'nay': so}])[900]
    m.crm("INSERT INTO muc_tieu(id,quy,ten,ai,tao_boi,tao) VALUES(900,'2031-1','Thử',?,?,'x')", I['a'], I['chu'])
    m.crm("INSERT INTO ket_qua(id,muc_tieu_id,ten,nguon,dv,dau,dich,ai) VALUES(900,900,'Số thử','','việc',0,90,?)", I['a'])
    r = du(mt_so.khoang('2031-1')[1], 90)
    kt('ngày cuối quý đã đạt 90 trên 90: dự báo đúng 90, không cộng thêm hôm nay', (r['moi'], r['du'], r['du_p']) == (1, 90, 100), r)
    r = du('2031-03-21', 80)
    kt('còn 10 ngày sau hôm nay: dự báo 90, mỗi ngày cần vẫn chia cho cả hôm nay', r['du'] == 90 and r['con'] == 11, r)
