"""Kinh doanh, khách 360 của Vinalift qua máy chủ thật với dữ liệu bịa: ai thấy gì, bàn giao, cơ hội, báo giá, tài liệu, thiết bị, phân tích, xóa mẫu.
Chạy: python -X utf8 -B du_an/vinalift/kiem/kiem_kinh_doanh.py"""
import atexit
import os
import shutil
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
# Màn này chưa khai trong du_an.json để bản mới lên được từ GitHub: kiểm trên bản sao đã chạy đúng tệp khai sẽ dùng ở máy chủ
_tam = tempfile.mkdtemp(prefix='vinalift-kd-')
atexit.register(shutil.rmtree, _tam, ignore_errors=True)
DAY = shutil.copytree(os.path.join(GOC, 'du_an', 'vinalift'), os.path.join(_tam, 'vinalift'))
subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(GOC, 'ban-cat', 'cau-hinh-vinalift-kd.py'), os.path.join(_tam, 'msmile')], check=True, stdout=subprocess.DEVNULL)
os.environ['KIEM_DU_AN'] = DAY
sys.path.insert(0, os.path.join(GOC, 'loi'))
import kiem_tra as kt  # noqa: E402
from kiem_tra import May, Nhom, ng  # noqa: E402


def bi_chan(r, *ma):
    return r[0] in ma and isinstance(r[1], dict) and bool(r[1].get('loi'))


def them_nguoi(t, ten, vai):
    m = May(t.port)
    st, d = t.ql.post('nhan_vien/luu', name=ten, username=ten, role=vai, active=True, password=t.mk)
    t.ok(f'tạo được người vai {vai}', st == 200, d)
    m.post('login', username=ten, password=t.mk)
    m.id = m.get('me')[1]['user']['id']
    return m


def dung(t):
    """Marketing: hai vai nv được mở màn Kinh doanh. Kinh doanh: trưởng phòng và hai người bán."""
    r = t.sql("SELECT quyen FROM vai_tro WHERE id='nv'")[0][0]
    import json
    t.sql("UPDATE vai_tro SET quyen=? WHERE id='nv'", json.dumps([*json.loads(r), 'kinh-doanh']))
    t.tp, t.b1, t.b2 = them_nguoi(t, 'truongkd', 'truong_kd'), them_nguoi(t, 'ban1', 'kinh_doanh'), them_nguoi(t, 'ban2', 'kinh_doanh')
    t.mkt = t.s1
    t.kh = t.ql.post('dv/abm', ten='Cảng mẫu A', nuoc='Nhật Bản', hang='A', thi_truong='Đông Bắc Á', nhom='Cảng', lam_id=t.id1)[1]['id']
    t.kh2 = t.ql.post('dv/abm', ten='Thép mẫu B', nuoc='Việt Nam', hang='B', lam_id=t.id2)[1]['id']


def quyen(t):
    ok = t.ok
    ok('hai vai trò kinh doanh có sẵn', {'kinh_doanh', 'truong_kd'} <= {v['id'] for v in t.ql.get('meta')[1]['vai_tro']})
    ok('có màn Kinh doanh', t.ql.co_man('kinh-doanh'))
    t.sql("UPDATE vai_tro SET quyen=REPLACE(quyen,'\"kinh-doanh\"','\"x\"') WHERE id='nv'")
    for d in ('khai', 'luong', 'giao', 'ch', 'ch/bang', 'khach', 'khach/chon', 'phan-tich', 'bc'):
        ok(f'chưa mở quyền thì không vào được: {d}', t.s2.get('dv/kd/' + d)[0] == 403 and t.la.get('dv/kd/' + d)[0] == 401)
        ok(f'mở được: {d}', t.tp.get('dv/kd/' + d)[0] == 200 and t.b1.get('dv/kd/' + d)[0] == 200, t.b1.get('dv/kd/' + d))
    t.sql("UPDATE vai_tro SET quyen=REPLACE(quyen,'\"x\"','\"kinh-doanh\"') WHERE id='nv'")
    ok('người bán chưa có khách nào', t.b1.get('dv/kd/khach')[1]['tong'] == 0 and bi_chan(t.b1.get('dv/kd/khach/mot', id=t.kh), 404))
    ok('marketing chỉ thấy khách mình giữ', [k['id'] for k in t.mkt.get('dv/kd/khach')[1]['ds']] == [t.kh])
    ok('trưởng phòng thấy hết', t.tp.get('dv/kd/khach')[1]['tong'] == 2)


def ban_giao(t):
    ok, g = t.ok, dict(abm_id=t.kh, ten='Cổng trục 50 tấn', tom_tat='Khách cần cổng trục cho bãi container mới', den_id=t.b1.id)
    ok('người bán không bàn giao hộ marketing', bi_chan(t.b1.post('dv/kd/giao', **g), 404))
    for ten, k in (('thiếu tên', dict(ten='')), ('tóm tắt quá ngắn', dict(tom_tat='gấp')), ('người lạ', dict(den_id=9999)), ('khách lạ', dict(abm_id=9999))):
        ok('phiếu sai bị chặn: ' + ten, bi_chan(t.mkt.post('dv/kd/giao', **{**g, **k}), 400, 404))
    i = t.mkt.post('dv/kd/giao', **g, ma_gui='g1')[1].get('id')
    ok('gửi lại không ra phiếu thứ hai', i and t.mkt.post('dv/kd/giao', **g, ma_gui='g1')[1].get('id') == i)
    ok('một khách một phiếu chờ', bi_chan(t.mkt.post('dv/kd/giao', **g), 409))
    p = t.b1.get('dv/kd/giao')[1]['ds'][0]
    ok('người nhận thấy phiếu kèm phần còn thiếu', p['id'] == i and len(p['thieu']) == 5 and set(p['nut']) == {'nhan', 'tra'}, p)
    ok('người bán khác không thấy', t.b2.get('dv/kd/giao')[1]['tong'] == 0 and bi_chan(t.b2.post('dv/kd/giao/tra-loi', id=i, viec='nhan'), 404))
    ok('hiện ở việc chờ của người nhận', any(v['loai'] == 'Nhận bàn giao' for v in t.b1.get('dv/kd/luong')[1]['viec']))
    ok('trả lại phải nói thiếu gì', bi_chan(t.b1.post('dv/kd/giao/tra-loi', id=i, viec='tra', ma_tra='thieu_tin', ly_do=''), 400) and bi_chan(t.b1.post('dv/kd/giao/tra-loi', id=i, viec='tra', ma_tra='x', ly_do='thiếu bản vẽ'), 400))
    ok('marketing không tự nhận', bi_chan(t.mkt.post('dv/kd/giao/tra-loi', id=i, viec='nhan'), 403))
    ok('trả lại được', t.b1.post('dv/kd/giao/tra-loi', id=i, viec='tra', ma_tra='thieu_tin', ly_do='Chưa có bản vẽ mặt bằng')[1].get('tt') == 2)
    ok('trả lại rồi thì không nhận nữa', bi_chan(t.b1.post('dv/kd/giao/tra-loi', id=i, viec='nhan'), 404, 409))
    ok('trả lại rồi người bán thôi thấy khách', bi_chan(t.b1.get('dv/kd/khach/mot', id=t.kh), 404))
    nk = t.mkt.get('dv/abm/mot', id=t.kh)[1]['lich_su']
    ok('lịch sử bên marketing ghi lý do trả', any('Chưa có bản vẽ' in n['nd'] for n in nk), nk)
    # nuôi thêm cho đủ chín
    t.mkt.post('dv/abm', id=t.kh, nhu_cau='Cổng trục 50 tấn', tieu_chuan='JIS')
    for v in ('kt', 'da', 'ms'):
        t.mkt.post('dv/abm/nguoi', abm_id=t.kh, ten='Người ' + v, vai=v)
    t.mkt.post('dv/abm/cham', abm_id=t.kh, kh=0, kenh='mail', ngay=ng(0), nd='Khách hỏi giá', phan_hoi='quan_tam')
    t.mkt.post('dv/abm/diem', id=t.kh, diem=dict(qm=15, dn=20, ct=10, tc=15, ln=10), ly_do='Đúng nhóm hàng')
    ok('đủ năm điều thì báo đủ chín', t.mkt.get('dv/kd/khach/mot', id=t.kh)[1]['thieu'] == [], t.mkt.get('dv/kd/khach/mot', id=t.kh)[1]['thieu'])
    i = t.mkt.post('dv/kd/giao', **{**g, 'den_id': ''})[1]['id']
    ok('chưa chia thì trưởng phòng thấy ở việc chờ', any(v['loai'] == 'Chia người nhận' for v in t.tp.get('dv/kd/luong')[1]['viec']))
    ok('trưởng phòng chia được, người bán thì không', bi_chan(t.b1.post('dv/kd/giao/tra-loi', id=i, viec='chia', den_id=t.b1.id), 404) and t.tp.post('dv/kd/giao/tra-loi', id=i, viec='chia', den_id=t.b1.id)[0] == 200)
    r = t.b1.post('dv/kd/giao/tra-loi', id=i, viec='nhan')[1]
    ok('nhận thì mở cơ hội cho đúng người', r.get('ch_id') and t.b1.get('dv/kd/ch/mot', id=r['ch_id'])[1]['lam_id'] == t.b1.id, r)
    ok('lọc phiếu theo tình trạng', [[p['tt'] for p in t.tp.get('dv/kd/giao', tt=n)[1]['ds']] for n in (0, 1, 2)] == [[], [1], [2]])
    ok('bấm nhận hai lần không ra hai cơ hội', bi_chan(t.b1.post('dv/kd/giao/tra-loi', id=i, viec='nhan'), 409) and t.tp.get('dv/kd/ch')[1]['tong'] == 1)
    t.ch = r['ch_id']


def co_hoi(t):
    ok, mot = t.ok, lambda m=t.b1: m.get('dv/kd/ch/mot', id=t.ch)[1]
    ok('người bán khác không thấy, không sửa', bi_chan(t.b2.get('dv/kd/ch/mot', id=t.ch), 404) and bi_chan(t.b2.post('dv/kd/ch', id=t.ch, ten='x'), 404))
    ok('marketing theo dõi được nhưng không sửa', mot(t.mkt).get('ten') and bi_chan(t.mkt.post('dv/kd/ch', id=t.ch, ten='x'), 403) and bi_chan(t.mkt.post('dv/kd/ch/buoc', id=t.ch, buoc=1), 403))
    ok('không có quyền tiền thì không có số tiền', not {'gia_tri', 'vnd', 'ty_gia', 'tien_te'} & set(mot(t.mkt)) and mot(t.mkt)['bg'] is None and 'du_bao' not in t.mkt.get('dv/kd/phan-tich')[1] and 'tien' not in t.mkt.get('dv/kd/khach/mot', id=t.kh)[1])
    for ten, k in (('Incoterms lạ', dict(incoterms='ABC')), ('tiền lạ', dict(tien_te='XXX')), ('giá âm', dict(gia_tri='-5')), ('khả năng quá 100', dict(xac_suat=120)), ('ngày sai', dict(han_nop='2026-13-01')), ('việc thiếu ngày', dict(tiep='Gọi lại')), ('cách mua lạ', dict(kieu_mua='x'))):
        ok('cơ hội sai bị chặn: ' + ten, bi_chan(t.b1.post('dv/kd/ch', id=t.ch, **k), 400), t.b1.post('dv/kd/ch', id=t.ch, **k))
    st, r = t.b1.post('dv/kd/ch', id=t.ch, gia_tri='1.200.000', tien_te='USD', tai='50,5', thiet_bi='Cổng trục', chot_ngay=ng(40), xac_suat=50, lam_id=t.b2.id, doi_thu='Hãng X, Hãng Y')
    d = mot()
    ok('lưu được, số lẻ đúng, không tự chuyển người', st == 200 and d['gia_tri'] == 1200000 and d['tai'] == 50.5 and d['lam_id'] == t.b1.id, d)
    ok('chưa có tỷ giá thì không quy đổi', d['vnd'] is None and t.b1.get('dv/kd/phan-tich')[1]['thieu_so']['ty_gia'] == 1)
    t.b1.post('dv/kd/ch', id=t.ch, ty_gia='26.000')
    ok('có tỷ giá thì quy đổi, dự báo nhân khả năng', mot()['vnd'] == 31200000000 and t.b1.get('dv/kd/phan-tich')[1]['du_bao'][0]['can'] == 15600000000, t.b1.get('dv/kd/phan-tich')[1]['du_bao'])
    ok('người không xem tiền lưu thì tiền giữ nguyên', t.sql("UPDATE vai_tro SET quyen=REPLACE(quyen,'kd_tien','kd_tienx') WHERE id='kinh_doanh'") == [] and t.b1.post('dv/kd/ch', id=t.ch, gia_tri='1', ghi_chu='đổi')[0] == 200)
    t.sql("UPDATE vai_tro SET quyen=REPLACE(quyen,'kd_tienx','kd_tien') WHERE id='kinh_doanh'")
    ok('tiền vẫn như cũ', mot()['gia_tri'] == 1200000 and mot()['ghi_chu'] == 'đổi')
    ok('hai người cùng sửa thì bản cũ bị chặn', bi_chan(t.b1.post('dv/kd/ch', id=t.ch, ten='Đè', updated='2020-01-01T00:00:00'), 409))
    ok('đánh giá phải có căn cứ', bi_chan(t.b1.post('dv/kd/ch/danh-gia', id=t.ch, dg={'ns': {'m': 2, 'nd': ''}}), 400) and bi_chan(t.b1.post('dv/kd/ch/danh-gia', id=t.ch, dg={'la': {'m': 1}}), 400))
    ok('đánh giá cộng đúng', t.b1.post('dv/kd/ch/danh-gia', id=t.ch, dg={'ns': {'m': 2, 'nd': 'Đã duyệt'}, 'dt': {'m': 1, 'nd': 'Nghe nói'}})[1].get('diem') == 3)
    # báo giá
    bg = dict(ch_id=t.ch, gia='1.150.000', tien_te='USD')
    ok('báo giá sai bị chặn', bi_chan(t.b1.post('dv/kd/bg', **{**bg, 'gia': ''}), 400) and bi_chan(t.b1.post('dv/kd/bg', **bg, hieu_luc=ng(-3)), 400) and bi_chan(t.b1.post('dv/kd/bg', **bg, link='javascript:1'), 400))
    i = t.b1.post('dv/kd/bg', **bg)[1]['id']
    ok('chưa duyệt thì không gửi, người bán không duyệt', bi_chan(t.b1.post('dv/kd/bg/buoc', id=i, viec='gui'), 409) and bi_chan(t.b1.post('dv/kd/bg/buoc', id=i, viec='duyet'), 403))
    ok('báo giá hiện ở việc chờ của người duyệt', any(v['loai'] == 'Duyệt báo giá' for v in t.tp.get('dv/kd/luong')[1]['viec']))
    ok('duyệt rồi gửi', t.tp.post('dv/kd/bg/buoc', id=i, viec='duyet')[0] == 200 and t.b1.post('dv/kd/bg/buoc', id=i, viec='gui')[0] == 200)
    d = mot()
    ok('gửi thì giá và bước đi theo, khách bên marketing lên Có yêu cầu báo giá', d['gia_tri'] == 1150000 and d['ty_gia'] == 26000 and d['buoc'] == 2 and t.mkt.get('dv/abm/mot', id=t.kh)[1]['gd'] == 3, (d['gia_tri'], d['buoc']))
    ok('cảnh báo bán ra nước ngoài thiếu điều kiện', any('Incoterms' in c['t'] for c in d['canh']) and d['ngoai'], d['canh'])
    j = t.tp.post('dv/kd/bg', **bg)[1].get('id')
    ok('không tự duyệt báo giá mình lập', bi_chan(t.tp.post('dv/kd/bg/buoc', id=j, viec='duyet'), 403) and t.ql.post('dv/kd/bg/buoc', id=j, viec='tra', tra='Giảm phí giao')[1].get('tt') == 4)
    # tài liệu
    y = t.b1.post('dv/kd/yc', ch_id=t.ch, loai='datasheet', nd='Bảng thông số tiếng Nhật', han=ng(3))[1]['id']
    ok('mặc định giao người giữ khách bên marketing', mot()['yc'][0]['lam_id'] == t.id1 and any(v.get('yc') for v in t.mkt.get('dv/kd/luong')[1]['viec']))
    ok('người ngoài không đụng được', bi_chan(t.b2.post('dv/kd/yc/buoc', id=y, viec='xong', link='https://vi.du/a'), 404) and bi_chan(t.b1.post('dv/kd/yc/buoc', id=y, viec='xong', link='https://vi.du/a'), 403))
    ok('xong phải có link hoặc ghi chú', bi_chan(t.mkt.post('dv/kd/yc/buoc', id=y, viec='xong'), 400) and t.mkt.post('dv/kd/yc/buoc', id=y, viec='xong', link='https://vi.du/a')[1].get('tt') == 2)
    # đóng
    ok('thắng phải có lý do chính và ghi rõ', bi_chan(t.b1.post('dv/kd/ch/buoc', id=t.ch, buoc=4, ly_do='Khách chọn'), 400) and bi_chan(t.b1.post('dv/kd/ch/buoc', id=t.ch, buoc=4, ma_ly_do='gia'), 400))
    r = t.b1.post('dv/kd/ch/buoc', id=t.ch, buoc=4, ma_ly_do='ky_thuat', ly_do='Giải pháp chạy êm hơn')
    ok('thắng thì khách bên marketing cũng Thắng', r[1].get('len') is True and t.mkt.get('dv/abm/mot', id=t.kh)[1]['gd'] == 5, r)
    ok('đã đóng thì người bán không mở lại, trưởng phòng mở được', bi_chan(t.b1.post('dv/kd/ch/buoc', id=t.ch, buoc=2, ly_do='nhầm rồi'), 403) and t.tp.post('dv/kd/ch/buoc', id=t.ch, buoc=2, ly_do='Khách xem lại')[0] == 200)
    ok('mở lại không kéo lùi bên marketing', t.mkt.get('dv/abm/mot', id=t.kh)[1]['gd'] == 5)
    t.b1.post('dv/kd/ch/buoc', id=t.ch, buoc=4, ma_ly_do='ky_thuat', ly_do='Đã ký hợp đồng')
    p = t.tp.get('dv/kd/phan-tich')[1]
    ok('phân tích: đúng số, ít quá thì không ra tỷ lệ', p['pheu'] == [dict(ten='Marketing bàn giao', so=2), dict(ten='Kinh doanh nhận', so=1), dict(ten='Tới bước báo giá', so=1), dict(ten='Thắng', so=1)] and p['chot']['du'] is False and p['giao']['tra'] == [dict(ten='Thiếu thông tin kỹ thuật', so=1)], p)
    ok('thắng tính tiền theo thị trường', p['thi_truong'][0] == dict(ten='Đông Bắc Á', mo=0, thang=1, thua=0, vnd=29900000000, du=False), p['thi_truong'])


def khach(t):
    ok, mot = t.ok, lambda: t.b1.get('dv/kd/khach/mot', id=t.kh)[1]
    d = mot()
    ok('360 gộp việc hai phòng', {'cham', 'giao', 'buoc', 'gia'} == {v['k'] for v in d['dong']} and len(d['nguoi']) == 3, {v['k'] for v in d['dong']})
    ok('đã thắng thì nhắc làm bài dự án', any('dự án đã làm' in n['t'] for n in d['nen']), d['nen'])
    ok('lưu hồ sơ công ty', t.b1.post('dv/kd/khach/ho-so', abm_id=t.kh, ten_qt='Sample Port A', quoc_gia='JP', ma_thue='0101234567', web='https://vi.du')[0] == 200 and mot()['ct']['quoc_gia'] == 'JP')
    ok('chặn số điện thoại, nước lạ', bi_chan(t.b1.post('dv/kd/khach/ho-so', abm_id=t.kh, ghi_chu='gọi 0912345678'), 400) and bi_chan(t.b1.post('dv/kd/khach/ho-so', abm_id=t.kh, quoc_gia='ZZ'), 400))
    ok('công ty mẹ không vòng', t.tp.post('dv/kd/khach/ho-so', abm_id=t.kh2, me_id=t.kh)[0] == 200 and bi_chan(t.tp.post('dv/kd/khach/ho-so', abm_id=t.kh, me_id=t.kh2), 400) and bi_chan(t.tp.post('dv/kd/khach/ho-so', abm_id=t.kh, me_id=t.kh), 400))
    ok('công ty con chỉ hiện với người được xem', mot()['nhom_ct'] == [] and [n['id'] for n in t.tp.get('dv/kd/khach/mot', id=t.kh)[1]['nhom_ct']] == [t.kh2])
    ok('không gắn công ty mẹ mình không được xem', bi_chan(t.b1.post('dv/kd/khach/ho-so', abm_id=t.kh, me_id=t.kh2), 404))
    tb = dict(abm_id=t.kh, ten='Cổng trục số 1', ngay=ng(-400), chu_ky=12, bao_hanh=ng(20))
    i = t.b1.post('dv/kd/tb', **tb)[1].get('id')
    ok('thiết bị: tự tính kỳ bảo trì, nhắc bảo hành', mot()['tb'][0]['nhac'] == ['Quá kỳ bảo trì', 'Sắp hết bảo hành'], mot()['tb'])
    ok('thiết bị sai bị chặn', bi_chan(t.b1.post('dv/kd/tb', **{**tb, 'ten': ''}), 400) and bi_chan(t.b1.post('dv/kd/tb', **{**tb, 'bao_hanh': ng(-500)}), 400) and bi_chan(t.b1.post('dv/kd/tb', **{**tb, 'ngay': ''}), 400) and bi_chan(t.b2.post('dv/kd/tb', id=i, ten='x'), 404))
    ok('bán ghi lần làm việc, marketing thấy', t.b1.post('dv/kd/cham', abm_id=t.kh, kenh='gap', ngay=ng(0), nd='Khảo sát mặt bằng')[0] == 200 and any(c['nd'] == 'Khảo sát mặt bằng' and c['lam_id'] == t.b1.id for c in t.mkt.get('dv/abm/mot', id=t.kh)[1]['cham']))
    ok('không ghi, không thêm người ở khách của người khác', all(bi_chan(t.b2.post('dv/kd/' + p, abm_id=t.kh, ten='x', vai='kt', kenh='gap', ngay=ng(0), nd='x'), 404) for p in ('cham', 'nguoi', 'khach/ho-so', 'ch', 'tb')))
    ng1 = mot()['nguoi'][0]['id']
    ok('người bán khác không sửa được người bên khách', bi_chan(t.b2.post('dv/kd/nguoi', id=ng1, ten='Đè', vai='kt'), 404) and t.b1.post('dv/kd/nguoi', id=ng1, ten='Người kt', vai='kt', qh=3)[0] == 200)
    k3 = t.b2.post('dv/kd/khach', ten='Đóng tàu mẫu C', nuoc='Việt Nam')[1].get('id')
    ok('kinh doanh thêm khách vào chung danh sách', k3 and t.ql.get('dv/abm/mot', id=k3)[1]['lam_id'] == t.b2.id)
    ok('trùng tên thì báo, không lộ mã', bi_chan(t.b2.post('dv/kd/khach', ten='cảng mẫu a'), 409) and 'KH-' not in t.b2.post('dv/kd/khach', ten='cảng mẫu a')[1]['loi'])
    loc = lambda **q: {k['id'] for k in t.tp.get('dv/kd/khach', **q)[1]['ds']}  # noqa: E731
    ok('lọc khách đúng', loc(nuoc='trong') == {t.kh2, k3} and loc(nuoc='ngoai') == {t.kh} and loc(loc='da_mua') == {t.kh} and loc(q='sample port') == {t.kh} and loc(loc='dang_ban') == set(), (loc(nuoc='trong'), loc(loc='da_mua')))
    # xóa hẳn khách (dữ liệu mẫu) thì phần con đi theo, mã cấp lại không dính cơ hội cũ
    t.sql('DELETE FROM dv_abm WHERE id=?', t.kh)
    ok('xóa khách thì phần con đi theo', not any(t.sql(f'SELECT 1 FROM {b}') for b in ('vl_giao', 'vl_ch', 'vl_buoc', 'vl_bg', 'vl_yc', 'vl_tb', 'vl_pts')))
    ok('chỉ xem thì không ghi được', t.sql("UPDATE vai_tro SET quyen=REPLACE(quyen,'\"ghi\"','\"x\"') WHERE id='kinh_doanh'") == [] and all(t.b2.post('dv/kd/' + p, abm_id=k3, id=1, ten='xxx', tom_tat='x' * 20, viec='nhan', nd='xxxxx', vai='kt', kenh='gap', ngay=ng(0))[0] in (403, 404) for p in ('giao', 'giao/tra-loi', 'ch', 'cham', 'nguoi', 'tb', 'khach', 'khach/ho-so')))


def phieu(t):
    """Phiếu thông số của cơ hội: đếm mục thiếu, cảnh báo theo bước, quyền sửa, hai người cùng sửa."""
    ok = t.ok
    c = t.b1.post('dv/kd/ch', abm_id=t.kh, ten='Cẩu rác mẫu', tai=8, khau_do=22)[1].get('id')
    mot = lambda m=t.b1: m.get('dv/kd/ch/mot', id=c)[1]  # noqa: E731
    r = mot()
    ok('chưa lập phiếu: bước đầu chưa nhắc', r['pts'] is None and not any('thông số' in i['t'] for i in r['canh']), r['canh'])
    t.b1.post('dv/kd/ch/buoc', id=c, updated=r['updated'], buoc=1)
    ok('sang Giải pháp mà chưa có phiếu thì nhắc', any(i['t'] == 'Chưa có phiếu thông số kỹ thuật' for i in mot()['canh']), mot()['canh'])
    gui = lambda m=t.b1, **b: m.post('dv/kd/pts', **{**dict(ch_id=c, loai='rac', nd={}), **b})  # noqa: E731
    ok('loại lạ, mục lạ, dữ liệu sai kiểu bị chặn', bi_chan(gui(loai='xx'), 400) and bi_chan(gui(nd={'la': {'v': '1'}}), 400) and bi_chan(gui(nd={'gau': 'chữ'}), 400) and bi_chan(gui(nd=[1]), 400) and mot()['pts'] is None)
    ok('người bán khác không lập được phiếu', bi_chan(gui(t.b2), 404) and mot()['pts'] is None)
    st, d = gui(nd={'dung_trong': {'v': '0,35 tấn/m³'}, 'ho_rac': {'v': '', 'cho': 1}, 'gau': {'v': ''}})
    p = mot()['pts']
    ok('đếm đúng mục có, mục khách chưa chốt, mục thiếu', st == 200 and p['du'] == 3 and p['cho'] == ['Kích thước hố rác'] and {'Số lượng', 'Nơi lắp đặt', 'Công suất nhà máy'} <= set(p['thieu']) and p['du'] + 1 + len(p['thieu']) == p['bat'] == d['bat'] and 'gau' not in p['nd'], p)
    ok('mục không bắt buộc không bị tính thiếu', not {'Dung tích gầu', 'Kiểu điều khiển'} & set(p['thieu']))
    ok('thiếu mục bắt buộc thì cảnh báo', any(i['t'].startswith('Thiếu ') and i['m'] == 'cam' for i in mot()['canh']))
    ok('gửi lần đầu hai lần, bản cũ đè bản mới đều bị chặn', bi_chan(gui(), 409) and bi_chan(gui(updated='2020-01-01 00:00:00'), 409) and mot()['pts']['nd'] == p['nd'])
    ok('đổi loại: mục chung giữ, mục riêng loại cũ bị từ chối', bi_chan(gui(loai='cang', updated=p['updated'], nd={'ho_rac': {'v': '1'}}), 400) and gui(loai='cang', updated=p['updated'], nd={'che_do': {'v': 'M8'}})[0] == 200 and mot()['pts']['loai'] == 'cang')
    ok('danh mục phiếu ra màn, có câu tiếng Anh', all(m['en'] for lo in t.b1.get('dv/kd/khai')[1]['phieu']['loai'].values() for m in lo['muc']))
    r = mot()
    t.b1.post('dv/kd/ch/buoc', id=c, updated=r['updated'], buoc=2)
    ok('đã báo giá mà còn thiếu thì báo đỏ, đứng đầu', mot()['canh'][0]['m'] == 'do' and any(i['t'].startswith('Thiếu ') and i['m'] == 'do' for i in mot()['canh']), mot()['canh'])
    ok('bỏ cơ hội thử', t.tp.post('dv/kd/ch/bo', id=c)[0] == 200)


def bang_chung(t):
    """Sổ bằng chứng: điều kiện công khai, ai được cho dùng, sửa thì chốt lại, hết hạn, việc của người giữ."""
    ok = t.ok
    ds = lambda m=t.tp, **q: m.get('dv/kd/bc', **q)[1]  # noqa: E731
    mot = lambda i, m=t.tp: next(r for r in ds(m)['ds'] if r['id'] == i)  # noqa: E731
    luu = lambda m=t.b1, **b: m.post('dv/kd/bc', **b)  # noqa: E731
    dat = lambda i, tt, m=t.tp: m.post('dv/kd/bc/dat', id=i, tt=tt)  # noqa: E731
    cc = luu(loai='chung_chi', ten='Chứng chỉ mẫu', giu_id=t.b1.id, han=ng(3))[1].get('id')
    da = luu(loai='du_an', ten='Dự án mẫu', link='https://example.com/a')[1].get('id')
    ok('mới ghi thì Cần chốt, nói rõ còn thiếu gì', mot(cc)['tt'] == 0 and mot(cc)['thieu'] == ['Chưa có link chứng từ', 'Chưa ghi số chứng chỉ', 'Chưa ghi ngày hết hạn'] and mot(da)['thieu'] == ['Chưa hỏi khách có được nêu tên không'], (mot(cc), mot(da)))
    ok('thiếu điều kiện thì không công khai được', bi_chan(dat(cc, 2), 400) and bi_chan(dat(da, 2), 400) and mot(cc)['tt'] == mot(da)['tt'] == 0)
    ok('nhập sai bị chặn', bi_chan(luu(loai='xx', ten='a'), 400) and bi_chan(luu(loai='du_an', ten=''), 400) and bi_chan(luu(loai='du_an', ten='a', link='javascript:alert(1)'), 400) and bi_chan(luu(loai='chung_chi', ten='a', het_han='31/31/2026'), 400) and ds()['so']['het'] == 2)
    ok('việc chờ của người giữ có hạn chốt', any(v.get('bc') and v['ten'] == 'Chứng chỉ mẫu' for v in t.b1.get('dv/kd/luong')[1]['viec']) and not any(v.get('bc') for v in t.b2.get('dv/kd/luong')[1]['viec']))
    ok('người không giữ, không ghi thì không sửa, không bỏ được', bi_chan(luu(t.b2, id=cc, ten='Đè'), 403) and bi_chan(t.b2.post('dv/kd/bc/bo', id=cc), 403) and mot(cc)['ten'] == 'Chứng chỉ mẫu')
    luu(id=cc, ma_so='CC-01', het_han=ng(400), link='https://example.com/b')
    ok('người bán không tự cho dùng được', bi_chan(dat(cc, 1, t.b1), 403) and bi_chan(dat(cc, 2, t.b1), 403) and not mot(cc, t.b1)['nut'] and mot(cc)['tt'] == 0)
    ok('đủ điều kiện thì trưởng phòng cho công khai', dat(cc, 2)[0] == 200 and mot(cc)['tt'] == 2 and ds(loc='dung')['tong'] == 1)
    ok('đổi người giữ thì không phải chốt lại', luu(t.tp, id=cc, giu_id=t.b2.id)[0] == 200 and mot(cc)['tt'] == 2)
    ok('sửa số chứng chỉ thì về lại Cần chốt', luu(id=cc, ma_so='CC-02')[0] == 200 and mot(cc)['tt'] == 0)
    dat(cc, 2)
    t.sql('UPDATE vl_bc SET het_han=? WHERE id=?', ng(-1), cc)
    ok('hết hạn thì ra khỏi nhóm được công khai, người giữ thấy việc đỏ', ds(loc='dung')['tong'] == 0 and ds(loc='han')['tong'] == 1 and mot(cc)['het'] and any(v.get('bc') and v['m'] == 'do' for v in t.b2.get('dv/kd/luong')[1]['viec']))
    ok('đã cho dùng thì người ghi không tự bỏ được', bi_chan(t.b1.post('dv/kd/bc/bo', id=cc), 403) and t.tp.post('dv/kd/bc/bo', id=cc)[0] == 200 and ds()['so']['het'] == 1)
    ok('khách chỉ cho nói ẩn danh thì vẫn dùng được, có ghi rõ', luu(id=da, quyen='an')[0] == 200 and dat(da, 2)[0] == 200 and mot(da)['quyen'] == 'an')
    ok('tìm và lọc đúng, ô lọc lạ bị chặn', ds(q='du an mau')['tong'] == 1 and ds(loai='chung_chi')['tong'] == 0 and bi_chan(t.tp.get('dv/kd/bc', loc='xx'), 400))
    a = t.tp.get('dv/kd/phan-tich')[1]['avl']
    ok('bảng AVL cộng đủ số khách', a and all(g['tong'] == g['trong'] + g['chua'] + g['nop'] + g['duyet'] + g['tu_choi'] for g in a) and sum(g['tong'] for g in a) == t.sql('SELECT COUNT(*) FROM dv_abm WHERE bo=0')[0][0], a)


def so_lon(t):
    """600 khách, 600 cơ hội: mọi màn vẫn dưới một giây."""
    import time
    t.sql("INSERT INTO dv_abm(ma,ten,hang,nuoc,gd,gd_ngay,created,updated) WITH RECURSIVE n(i) AS(SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<600) SELECT 'M'||i,'Khách '||i,'A','Úc',1,date('now'),datetime('now'),datetime('now') FROM n")
    t.sql("INSERT INTO vl_ch(ma,abm_id,ten,buoc,buoc_ngay,gia_tri,created,updated,lam_id,chot_ngay,dong_ngay) SELECT 'CH-9'||id,id,'Cơ hội '||id,id%6,date('now'),1000000,datetime('now'),datetime('now'),?,date('now','+30 day'),CASE WHEN id%6>3 THEN date('now') ELSE '' END FROM dv_abm WHERE ma LIKE 'M%'", t.b1.id)
    for d in ('luong', 'giao', 'ch', 'ch/bang', 'khach', 'phan-tich', 'bc'):
        b = time.perf_counter()
        st = t.tp.get('dv/kd/' + d)[0]
        g = time.perf_counter() - b
        t.ok(f'600 khách: {d} dưới 1 giây', st == 200 and g < 1, f'{g:.2f}s')
    t.ok('bảng tính đủ tổng dù chỉ hiện 60', t.tp.get('dv/kd/ch/bang')[1]['cot'][0]['so'] == 100 and len(t.tp.get('dv/kd/ch/bang')[1]['cot'][0]['ds']) == 60)


if __name__ == '__main__':
    with Nhom('vinalift_kinh_doanh') as t:
        for f in (dung, quyen, ban_giao, co_hoi, phieu, bang_chung, khach, so_lon):
            f(t)
    print(f'{t.dat} đạt, {len(t.hong)} hỏng')
    for h in t.hong:
        print('HỎNG', h)
    sys.exit(bool(t.hong))
