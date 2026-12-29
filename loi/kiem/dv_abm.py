"""Khách mục tiêu (ABM): quyền xem theo người phụ trách, đổi giai đoạn, chấm điểm, hội đồng mua hàng, tiếp cận, chuỗi 90 ngày, ô đếm, các cách xem, bảng tra, nhập xlsx nhiều trang tính."""
import io
import zipfile
from xml.sax.saxutils import escape

from kiem.dich_vu import ng, sua_khai

LINK = 'https://vi.du/tai-lieu'


def xlsx(*trang):
    """Mỗi trang là {số dòng: {chữ cột: chữ}}, ghi đúng tọa độ nên ô trống bị bỏ hẳn như Excel thật."""
    f = io.BytesIO()
    R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    M = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    with zipfile.ZipFile(f, 'w') as z:
        z.writestr('_rels/.rels', f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="{R}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml', f'<workbook xmlns="{M}" xmlns:r="{R}"><sheets>{"".join(f"""<sheet name="T{i}" sheetId="{i}" r:id="r{i}"/>""" for i in range(1, len(trang) + 1))}</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{"".join(f"""<Relationship Id="r{i}" Type="{R}/worksheet" Target="worksheets/s{i}.xml"/>""" for i in range(1, len(trang) + 1))}</Relationships>')
        for i, t in enumerate(trang, 1):
            dong = ''.join(f'<row r="{n}">' + ''.join(f'<c r="{c}{n}" t="inlineStr"><is><t>{escape(v)}</t></is></c>' for c, v in o.items()) + '</row>' for n, o in t.items())
            z.writestr(f'xl/worksheets/s{i}.xml', f'<worksheet xmlns="{M}"><sheetData>{dong}</sheetData></worksheet>')
    return f.getvalue()


def kiem(t):
    ok, ql, a, b, A, B = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and isinstance(kq[1], dict) and kq[1].get('loi'), kq)

    def moi(m, **k):
        st, r = m.post('dv/abm', **k)
        ok('thêm được khách', st == 200 and r.get('id'), (st, r))
        return (r or {}).get('id')

    mot = lambda i, m=ql: m.get('dv/abm/mot', id=i)[1]  # noqa: E731
    ds = lambda m=ql, **k: m.get('dv/abm', **k)[1]  # noqa: E731
    _khach(t, ok, ko, moi, mot, ds, ql, a, b, A, B)
    i = _hoi_dong(ok, ko, moi, mot, ds, ql, a, b, A, B)
    _cham(t, ok, ko, mot, ds, ql, a, b, A, B, i)
    _xem(t, ok, ko, moi, ds, ql, a, A)
    _tra(ok, ko, ql, a)
    _nhap(t, ok, ko, ds, mot, ql, a)
    _sai_kieu(ok, ql, t.la)
    _mau(t, ok, ql)


def _khach(t, ok, ko, moi, mot, ds, ql, a, b, A, B):
    ko('chưa đăng nhập thì không xem được', t.la.get('dv/abm'), (401,))
    ok('chưa có khách nào', ds()['tong'] == 0 and ds()['so']['tong'] == 0)
    i = moi(ql, ten='Công ty mẫu A', hang='A', thi_truong='Đông Nam Á &  Việt Nam', nhom='Thép / Cảng', lam_id=A, ma_gui='abm-1')
    ok('bấm hai lần chỉ ra một', ql.post('dv/abm', ten='Công ty mẫu A', ma_gui='abm-1')[1].get('id') == i and ds()['tong'] == 1)
    d = mot(i)
    ok('tự đặt mã, tách nhóm, vào giai đoạn Nghiên cứu, có lịch sử', d['ma'] == 'KH-001' and d['nhom'] == 'Thép, Cảng' and d['thi_truong'] == 'Đông Nam Á & Việt Nam' and d['gd'] == 0 and len(d['gd_ls']) == 1 and d['lich_su'], d)
    for ten, k in (('thiếu tên', dict(ten='')), ('hạng lạ', dict(hang='D')), ('AVL lạ', dict(avl='x')), ('người lạ', dict(lam_id=99999)), ('chiến dịch lạ', dict(cd_id=99999)), ('người phía khách thuê lạ', dict(dt_id=99999)), ('trùng mã', dict(ma='kh-001'))):
        ko('khách sai bị chặn: ' + ten, ql.post('dv/abm', **{**dict(ten='Sai'), **k}), (400, 409))
    ok('người phụ trách thấy, người khác không', mot(i, a).get('ten') == 'Công ty mẫu A' and b.get('dv/abm/mot', id=i)[0] == 404 and ds(b)['tong'] == 0 and ds(b)['so']['tong'] == 0)
    for duong, k in (('abm', dict(ten='X')), ('abm/gd', dict(gd=1)), ('abm/diem', dict(diem={'qm': 1}, ly_do='thử xem sao')), ('abm/loi', dict(nd='x')), ('abm/bo', {}), ('abm/chuoi', {}), ('abm/nguoi', dict(abm_id=i, ten='N', vai='kt')), ('abm/cham', dict(abm_id=i, ngay=ng(0), kenh='in', nd='x'))):
        ko(f'người ngoài không ghi được: {duong}', b.post('dv/' + duong, **{**({} if 'abm_id' in k else {'id': i}), **k}), (403, 404))
    for r, thay in (('ke_toan', 0), ('dieu_phoi', 0), ('truong_nhom', 1), ('pho_ql', 1), ('cmo', 1)):  # cả danh sách chỉ cấp quản lý thấy
        t.sql('UPDATE users SET role=? WHERE id=?', r, B)
        ok(f'vai {r}: ' + ('thấy cả danh sách' if thay else 'không thấy khách của người khác'), ds(b)['tong'] == thay and b.get('dv/abm/mot', id=i)[0] == (200 if thay else 404), ds(b)['tong'])
        kq = b.post('dv/abm/tra', loai='td', ten=f'Vai thử {r}')
        ok(f'vai {r}: ' + ('sửa được bảng tra' if thay else 'không sửa được bảng tra'), kq[0] == (200 if thay else 403), kq)
        if thay:
            b.post('dv/abm/tra/bo', loai='td', id=kq[1]['id'])
    t.sql("UPDATE users SET role='nv' WHERE id=?", B)
    ok('người làm sửa nội dung, không tự giao cho người khác', a.post('dv/abm', id=i, nhu_cau='Cẩu cho nhà máy mới', lam_id=B)[0] == 200 and mot(i)['lam_id'] == A and mot(i)['nhu_cau'] == 'Cẩu cho nhà máy mới' and mot(i)['hang'] == 'A', mot(i))
    ko('người làm không bỏ được khách', a.post('dv/abm/bo', id=i), (403,))
    ko('hai người cùng sửa thì bản cũ bị chặn', ql.post('dv/abm', id=i, ten='Đè', updated='2020-01-01T00:00:00'), (409,))
    # giai đoạn
    ko('không đổi sang chính giai đoạn đang ở', a.post('dv/abm/gd', id=i, gd=0))
    ko('ngày không ở tương lai', a.post('dv/abm/gd', id=i, gd=1, ngay=ng(1)))
    ko('ngày không trước ngày vào giai đoạn cũ', a.post('dv/abm/gd', id=i, gd=1, ngay=ng(-3)))
    ko('giai đoạn lạ', a.post('dv/abm/gd', id=i, gd=8))
    for g in (5, 6, 7):
        ko(f'giai đoạn {g} phải có lý do', a.post('dv/abm/gd', id=i, gd=g, ly_do=' '))
    ok('không đổi giai đoạn qua đường sửa', a.post('dv/abm', id=i, gd=5)[0] == 200 and mot(i)['gd'] == 0)
    t.sql('UPDATE dv_abm SET gd_ngay=? WHERE id=?', ng(-10), i)
    t.sql('UPDATE dv_abm_gd SET ngay=? WHERE abm_id=?', ng(-10), i)
    ok('đổi giai đoạn', a.post('dv/abm/gd', id=i, gd=1, ngay=ng(-4)) == (200, {'gd': 1}))
    ok('tạm dừng có lý do', a.post('dv/abm/gd', id=i, gd=7, ly_do='Khách dời dự án')[0] == 200 and mot(i)['ly_do'] == 'Khách dời dự án')
    ok('mở lại', a.post('dv/abm/gd', id=i, gd=1)[0] == 200)
    ok('tính đúng số ngày ở từng giai đoạn', [(g['gd'], g['ngay_o']) for g in mot(i)['gd_ls']] == [(0, 6), (1, 4), (7, 0), (1, 0)], mot(i)['gd_ls'])
    # điểm
    cham = lambda **k: a.post('dv/abm/diem', id=i, **k)  # noqa: E731
    ko('điểm quá mức', cham(diem={'qm': 21}, ly_do='Dự án lớn'))
    ko('điểm lẻ, chữ', cham(diem={'qm': 'cao'}, ly_do='Dự án lớn'))
    ko('phần lạ', cham(diem={'xx': 2}, ly_do='Dự án lớn'))
    ko('chấm phải ghi lý do', cham(diem={'qm': 20}))
    ok('chấm thiếu thì chưa có tổng', cham(diem={'qm': 20, 'dn': 0}, ly_do='Dự án lớn')[1] == {'diem': None} and mot(i)['diem'] is None and mot(i)['diem_phan']['dn'] == 0 and mot(i)['diem_phan']['ct'] is None)
    ok('chấm đủ thì cộng đúng, không đổi hạng', cham(diem={'qm': 1, 'dn': 2, 'ct': 3, 'tc': 4, 'ln': 5}, ly_do='Dự án nhỏ')[1] == {'diem': 15} and mot(i)['hang'] == 'A' and mot(i)['diem_boi'] == A and mot(i)['diem_ly_do'] == 'Dự án nhỏ' and mot(i)['diem_luc'], mot(i))


def _hoi_dong(ok, ko, moi, mot, ds, ql, a, b, A, B):
    i = ds()['ds'][0]['id']
    them = lambda **k: a.post('dv/abm/nguoi', **{**dict(abm_id=i, ten='Người mẫu', vai='kt'), **k})  # noqa: E731
    ok('chưa có ai thì báo thiếu người quyết định', ds()['so']['thieu'] == 1 and ds()['ds'][0]['thieu'] and ds(tt='thieu')['tong'] == 1)
    for ten, k in (('vai lạ', dict(vai='x')), ('thiếu tên', dict(ten='')), ('link không phải LinkedIn', dict(link=LINK)), ('link giả LinkedIn', dict(link='https://linkedin.com.vi.du/in/x')), ('email trong ghi chú', dict(ghi_chu='thu@vi.du.vn')), ('số điện thoại', dict(ghi_chu='gọi 0900 000 111')), ('mức quan hệ lạ', dict(qh=4))):
        ko('người sai bị chặn: ' + ten, them(**k), (400,))
    n = them(link='https://www.linkedin.com/in/mau', qh=1)[1]['id']
    them(ten='Người hai', vai='kt'), them(ten='Người ba', vai='da')
    ok('ba người hai vai vẫn thiếu', ds()['ds'][0]['so_nguoi'] == 3 and ds()['ds'][0]['thieu'])
    m = them(ten='Người bốn', vai='ms')[1]['id']
    ok('đủ ba vai thì thôi báo', ds()['so']['thieu'] == 0 and not ds()['ds'][0]['thieu'])
    ko('người ngoài không sửa, không bỏ được', b.post('dv/abm/nguoi', id=n, ten='X', vai='kt'), (403, 404))
    ko('người ngoài không bỏ được', b.post('dv/abm/nguoi/bo', id=n), (403, 404))
    ok('bỏ một người thì đếm lại', a.post('dv/abm/nguoi/bo', id=m)[0] == 200 and ds()['so']['thieu'] == 1 and len(mot(i)['nguoi']) == 3)
    j = moi(ql, ten='Công ty mẫu B', hang='C', thi_truong='Mỹ', nhom='Cảng')
    ok('hạng C không báo thiếu; chưa giao được đếm', ds()['so']['thieu'] == 1 and ds()['so']['chua'] == 1 and ds(tt='chua')['ds'][0]['id'] == j)
    ko('người của khách khác không gắn vào lần tiếp cận được', ql.post('dv/abm/cham', abm_id=j, ngay=ng(0), kenh='in', nd='x', nguoi_id=n))
    return i


def _cham(t, ok, ko, mot, ds, ql, a, b, A, B, i):
    ghi = lambda m=a, **k: m.post('dv/abm/cham', **{**dict(abm_id=i, ngay=ng(0), kenh='mail', nd='Gửi thư giới thiệu'), **k})  # noqa: E731
    for ten, k in (('kênh lạ', dict(kenh='x')), ('thiếu nội dung', dict(nd='')), ('đã làm mà ở tương lai', dict(ngay=ng(1))), ('phản hồi lạ', dict(phan_hoi='x')), ('việc tiếp theo thiếu ngày', dict(tiep='Gọi lại')), ('link lạ', dict(link='javascript:alert(1)')), ('đến ngày ngược', dict(kh=1, ngay=ng(5), den=ng(2))), ('số điện thoại', dict(voi='+84 900 000 111'))):
        ko('lần tiếp cận sai bị chặn: ' + ten, ghi(**k), (400,))
    ok('số tiền, ngày tháng không bị nhầm là số điện thoại', ghi(nd='Gói 1.500.000.000 đồng, họp 25/12/2026 14:00')[0] == 200)
    c = ghi(tiep='Gửi báo giá', tiep_ngay=ng(2), phan_hoi='quan_tam', link=LINK, tiep_lam_id=B)[1]['id']
    r = next(x for x in mot(i)['cham'] if x['id'] == c)
    ok('người làm ghi thì việc tiếp theo về chính mình', r['tiep_lam_id'] == A and r['lam_id'] == A and ds()['ds'][0]['tiep']['nd'] == 'Gửi báo giá' and ds()['so']['qua'] == 0, r)
    ok('quản lý giao việc tiếp theo cho người khác, người đó thấy khách', ql.post('dv/abm/cham', id=c, ngay=ng(-3), kenh='mail', nd='Thư', tiep='Gửi báo giá', tiep_ngay=ng(-1), tiep_lam_id=B, phan_hoi='quan_tam')[0] == 200 and ds(b)['tong'] == 1)
    ok('việc tiếp theo quá hạn được đếm', ds()['so']['qua'] == 1 and ds(tt='qua')['ds'][0]['tiep']['qua'] is True)
    ko('người được giao một việc không sửa được khách', b.post('dv/abm', id=i, ten='X'), (403,))
    ok('người được giao đánh dấu xong, rồi thôi thấy khách', b.post('dv/abm/cham/xong', id=c)[0] == 200 and ds()['so']['qua'] == 0 and ds(b)['tong'] == 0)
    ko('xong rồi thì không bấm lại', a.post('dv/abm/cham/xong', id=c), (409,))
    # chuỗi 90 ngày
    ok('tạo chuỗi 5 bước', a.post('dv/abm/chuoi', id=i, ngay=ng(-30))[1] == {'moi': 5})
    ok('bấm lại không sinh trùng, đổi ngày cũng vậy khi chuỗi chưa xong', a.post('dv/abm/chuoi', id=i, ngay=ng(-30))[1] == {'moi': 0} and a.post('dv/abm/chuoi', id=i, ngay=ng(0))[1] == {'moi': 0})
    kh = [x for x in mot(i)['cham'] if x['kh']]
    ok('đủ 5 bước, có khoảng ngày, ghi là mẫu', len(kh) == 5 and all(x['nd'].startswith('Mẫu gợi ý, sửa được') and x['den'] > x['ngay'] for x in kh) and {(x['ngay'], x['den']) for x in kh} >= {(ng(-30), ng(-17)), (ng(-30), ng(59)), (ng(19), ng(53))}, kh)
    ok('bước quá hạn tính theo ngày cuối', sum(x['qua'] for x in kh) == 2 and ds()['so']['qua'] == 1)
    k0 = min(kh, key=lambda x: x['den'])
    ok('ghi đã làm một bước kế hoạch', a.post('dv/abm/cham', id=k0['id'], kh=0, ngay=ng(-1), kenh='gap', nd='Đã gặp', phan_hoi='hen_gap')[0] == 200 and sum(x['kh'] for x in mot(i)['cham']) == 4)
    ko('đã làm rồi thì không lùi về kế hoạch', a.post('dv/abm/cham', id=k0['id'], kh=1, ngay=ng(1), kenh='gap', nd='x'))
    ok('chuỗi vẫn không sinh lại', a.post('dv/abm/chuoi', id=i, ngay=ng(0))[1] == {'moi': 0})
    ok('bỏ một bước', a.post('dv/abm/cham/bo', id=kh[-1]['id'])[0] == 200)
    # lâu chưa chạm
    ok('vừa chạm thì không báo lâu', ds()['so']['lau'] == 0)
    t.sql('UPDATE dv_abm_cham SET ngay=? WHERE kh=0 AND abm_id=?', ng(-31), i)
    ok('31 ngày chưa chạm thì báo', ds()['so']['lau'] == 1 and ds(tt='lau')['ds'][0]['id'] == i and ds()['ds'][0]['lau'])
    t.sql('UPDATE dv_abm_cham SET ngay=? WHERE kh=0 AND abm_id=?', ng(-30), i)
    ok('đúng 30 ngày thì chưa báo', ds()['so']['lau'] == 0)
    t.sql('UPDATE dv_abm_cham SET ngay=? WHERE kh=0 AND abm_id=?', ng(-1), i)


def _xem(t, ok, ko, moi, ds, ql, a, A):
    i = ds()['ds'][0]['id']
    for m, k in ((1, dict(q='cong ty mau a')), (1, dict(hang='A')), (1, dict(thi_truong='viet nam')), (2, dict(nhom='Cảng')), (1, dict(nhom='Thép')), (0, dict(nhom='Thé')), (2, dict(avl='-')), (1, dict(ai='-')), (1, dict(ai=A)), (1, dict(gd=1)), (0, dict(ai='toi')), (0, dict(thi_truong='-'))):
        ok(f'lọc {k}', ds(**k)['tong'] == m, ds(**k)['tong'])
    for k in (dict(tt='x'), dict(hang='X'), dict(avl='x'), dict(gd='9')):
        ko(f'lọc sai {k}', ql.get('dv/abm', **k), (400,))
    ok('phân trang', len(ds(moi_trang=1, trang=2)['ds']) == 1 and ds(moi_trang=1)['tong'] == 2)
    c = ql.get('dv/abm/bang')[1]['cot']
    ok('theo giai đoạn đủ 8 cột, đúng số', len(c) == 8 and c['0']['so'] == 1 and [k['id'] for k in c['1']['ds']] == [i], c)
    ok('lấy tiếp một cột', ql.get('dv/abm/bang', cot=1, tu=1)[1]['cot']['1']['ds'] == [])
    ko('cột lạ', ql.get('dv/abm/bang', cot='x'), (400,))
    g = ql.get('dv/abm/thi-truong')[1]['gom']
    ok('theo thị trường đủ số', sorted((x['ten'], x['tong'], len(x['ds'])) for x in g) == [('Mỹ', 1, 1), ('Đông Nam Á & Việt Nam', 1, 1)], g)
    ok('lấy tiếp một cụm', [x['ds'] for x in ql.get('dv/abm/thi-truong', cum='my', tu=1)[1]['gom']] == [[]])
    ql.post('dv/abm/gd', id=i, gd=3), ql.post('dv/abm/gd', id=i, gd=4), ql.post('dv/abm/gd', id=i, gd=5, ly_do='Đủ năng lực')
    pheu = lambda **k: {r['khoa']: r['so'] for r in ql.get('dv/abm/pheu', **k)[1]['ds']}  # noqa: E731
    ok('phễu đếm khách, không đếm lượt', pheu() == dict(nguoi=1, cham=1, phan_hoi=1, hop=1, bao_gia=1, thang=1), pheu())
    ok('phễu theo kỳ', pheu(tg='2020') == dict(nguoi=0, cham=0, phan_hoi=0, hop=0, bao_gia=0, thang=0) and pheu(tg=f'{ng(-1)}..{ng(0)}')['thang'] == 1, pheu(tg='2020'))
    ok('khách đã thắng không còn báo quá hạn, thiếu người', ds()['so']['qua'] == 0 and ds()['so']['thieu'] == 0)
    ko('đã thắng thì không lên chuỗi mới', ql.post('dv/abm/chuoi', id=i))
    k = ql.get('dv/abm/khai')[1]
    ok('danh mục tách thị trường, nhóm', [x['ten'] for x in k['thi_truong']] == ['Đông Nam Á', 'Mỹ', 'Việt Nam'] and {x['ten']: x['so'] for x in k['nhom']} == {'Cảng': 2, 'Thép': 1}, k)
    ok('người làm không có danh sách người, chiến dịch để giao', a.get('dv/abm/khai')[1]['dt'] == [] and a.get('dv/abm/khai')[1]['cd'] == [])
    # người nghỉ, bỏ chiến dịch
    cd = ql.post('dv/cd', ten='Chiến dịch mẫu')[1]['id']
    j = moi(ql, ten='Công ty mẫu N', cd_id=cd, lam_id=t.id2)
    ql.post('dv/cd/bo', id=cd)
    ok('bỏ chiến dịch thì gỡ liên kết', ql.get('dv/abm/mot', id=j)[1]['cd_id'] is None)
    ql.post('nhan_vien/luu', id=t.id2, active=False, giao_cho=A)
    ok('người nghỉ thì khách chuyển cho người nhận', ql.get('dv/abm/mot', id=j)[1]['lam_id'] == A, ql.get('dv/abm/mot', id=j)[1]['lam_id'])
    ok('bỏ khách', ql.post('dv/abm/bo', id=j)[0] == 200 and ql.get('dv/abm/mot', id=j)[0] == 404 and ds()['tong'] == 2)


def _tra(ok, ko, ql, a):
    td = ql.post('dv/abm/tra', loai='td', ten='Trưởng phòng mua sắm', ap_luc='Giữ chi phí', cau_chot='Tính đủ trước khi chọn')[1]['id']
    d = ql.get('dv/abm/tra', loai='td')[1]
    ok('thêm thông điệp, tự hiểu vai', d['tong'] == 1 and d['ds'][0]['vai'] == 'ms' and d['sua'], d)
    ko('nhân viên không sửa bảng tra', a.post('dv/abm/tra', loai='td', id=td, ten='X'), (403,))
    ko('bảng lạ', ql.get('dv/abm/tra', loai='x'), (400,))
    ko('thiếu tên', ql.post('dv/abm/tra', loai='tc', ten=''), (400,))
    ok('nhân viên đọc được, không có nút sửa', a.get('dv/abm/tra', loai='td')[1]['tong'] == 1 and a.get('dv/abm/tra', loai='td')[1]['sua'] is False)
    ok('sửa một ô giữ các ô khác', ql.post('dv/abm/tra', loai='td', id=td, ap_luc='Mới')[0] == 200 and ql.get('dv/abm/tra', loai='td')[1]['ds'][0]['cau_chot'] == 'Tính đủ trước khi chọn')
    i = ql.get('dv/abm')[1]['ds'][0]['id']
    ql.post('dv/abm/nguoi', abm_id=i, ten='Người mẫu mua sắm', vai='ms')
    ok('ngăn chi tiết có thông điệp đúng vai', [m['vai'] for m in ql.get('dv/abm/mot', id=i)[1]['thong_diep']] == ['ms'])
    ok('bỏ được', ql.post('dv/abm/tra/bo', loai='td', id=td)[0] == 200 and ql.get('dv/abm/tra', loai='td')[1]['tong'] == 0)


KH_COT = dict(zip('ABCDEFGHIJKLM', ('Mã KH', 'Phân hạng ABM', 'Tên Tập đoàn / Tổng thầu', 'Quốc gia Trụ sở', 'Cụm Thị trường Mục tiêu', 'Trụ cột Sản phẩm Ưu tiên', 'Vai trò Chuỗi giá trị', 'Nhu cầu Thiết bị', 'Đặc thù Tiêu chuẩn & Rào cản', 'Trạng thái Phê duyệt AVL', 'Chiến lược Tiếp cận ABM', 'H/ảnh Lãnh đạo', 'Bằng chứng Tham chiếu')))


def _nhap(t, ok, ko, ds, mot, ql, a):
    xem = lambda raw, m=ql: m.goi('POST', '/api/dv/abm/nhap/xem', raw=raw)  # noqa: E731
    ghi = lambda b, dong, **k: ql.post('dv/abm/nhap', bang=b, ds=[r['v'] for r in dong], **k)  # noqa: E731
    t.sql("INSERT INTO dv_dt(ten,created,updated) VALUES('Người mẫu đại diện','2026-01-01','2026-01-01')")
    kh = {1: {'A': 'DANH SÁCH KHÁCH MẪU'}, 2: {'A': 'Ghi chú: lọc ở dòng 4'}, 4: {**KH_COT, 'N': 'Cột lạ'},
          5: {'A': 'acc-001', 'B': 'Nhóm A (Top 20)', 'C': 'Tập đoàn mẫu X', 'D': 'Việt Nam', 'E': 'Đông Nam Á & Việt Nam', 'F': 'Thép / Cảng', 'K': 'Mức 1: Strategic ABM (1:1)', 'L': 'Người mẫu đại diện (GĐKD)', 'M': 'Dự án mẫu', 'N': 'giữ lại'},
          6: {'A': 'ACC-002', 'B': 'Nhóm B (30)', 'C': 'Tập đoàn mẫu Y', 'J': 'Đang thẩm định PQQ', 'K': 'Mức 2: Scale ABM (1:Few)', 'L': 'Đội kinh doanh'},
          7: {'A': 'ACC-003', 'C': 'Tập đoàn mẫu Z', 'J': 'Đã duyệt AVL (Dự án cũ)', 'K': 'Mức 3: Programmatic ABM (1:Many)'},
          8: {'A': 'ACC-002', 'B': 'Nhóm B', 'C': 'Trùng mã'}, 9: {'A': 'ACC-005', 'B': 'Hạng Z', 'C': 'Hạng sai'}, 10: {'A': 'ACC-006', 'B': 'Nhóm C'}, 11: {'A': 'ACC-007', 'C': 'Công ty mẫu A'}}
    td = {1: {'A': 'MA TRẬN MẪU'}, 4: {'A': 'Vai trò trong Hội đồng Mua hàng', 'B': 'KPI & Áp lực Pháp lý', 'C': 'Nỗi đau & rào cản', 'D': 'Vũ khí Công nghệ & Giải pháp của đơn vị', 'E': 'Bằng chứng Thực chứng', 'F': 'Tài liệu Sales', 'G': 'Thông điệp Chốt hạ'},
          5: {'A': '1. Giám đốc Kỹ thuật\n(CTO)', 'B': 'An toàn', 'D': 'Đồng bộ', 'G': 'Một đầu mối'}, 6: {'A': '2. Giám đốc Dự án', 'B': 'Tiến độ'}}
    tc = {3: {'A': 'Mã Tiêu chuẩn / Quy chuẩn', 'B': 'Thị trường / Hãng Áp dụng', 'C': 'Yêu cầu Cốt lõi', 'D': 'Năng lực Đáp ứng Hiện tại của đơn vị', 'E': 'Điều kiện Bắt buộc', 'F': 'Tình trạng Sẵn sàng'}, 4: {'A': 'Chuẩn mẫu 1', 'B': 'Châu Âu', 'F': 'Sẵn sàng'}}
    truoc, tep = ds()['tong'], xlsx(kh, td, tc)
    ko('nhân viên không nhập được', xem(tep, a), (403,))
    ko('tệp rỗng', xem(b''), (400,))
    ko('tệp hỏng', xem(b'PK\x03\x04 hong'), (400,))
    ko('tệp không có bảng nào', xem(xlsx({1: {'A': 'Abc', 'B': 'Xyz'}})), (400,))
    st, r = xem(tep)
    b = {x['ma']: x for x in r.get('bang', [])}
    ok('nhận đủ ba bảng', st == 200 and list(b) == ['kh', 'td', 'tc'], r)
    k = b['kh']
    ok('đếm đúng, chỉ rõ dòng lỗi', (k['moi'], k['loi']) == (3, 4) and [(d['hang'], d['kieu']) for d in k['dong']][3:] == [(8, 'loi'), (9, 'loi'), (10, 'loi'), (11, 'loi')] and 'dòng 6' in k['dong'][3]['loi'], k)
    ok('ô trống giữ đúng cột', 'avl' not in k['dong'][0]['v'] and k['dong'][0]['v']['cap'].startswith('Mức 1') and k['dong'][0]['v']['bang_chung'] == 'Dự án mẫu', k['dong'][0])
    ok('xem trước không ghi gì', ds()['tong'] == truoc)
    tot = [d for d in k['dong'] if d['kieu'] != 'loi']
    ko('loạt có dòng lỗi thì không ghi dòng nào', ghi('kh', k['dong']))
    ok('chưa ghi dòng nào', ds()['tong'] == truoc)
    ok('ghi ba khách', ghi('kh', tot)[1] == dict(moi=3, cap_nhat=0, giu=0) and ds()['tong'] == truoc + 3)
    x, y, z = (mot(ds(q=q)['ds'][0]['id']) for q in ('acc-001', 'acc-002', 'acc-003'))
    ok('hạng, AVL, người đại diện, cột lạ vào ghi chú', x['hang'] == 'A' and x['avl'] == '' and x['dt_ten'] == 'Người mẫu đại diện' and x['nhom'] == 'Thép, Cảng' and 'Cột lạ: giữ lại' in x['ghi_chu'] and y['avl'] == 'nop' and y['avl_chu'] == 'Đang thẩm định PQQ' and y['dt_id'] is None and y['dt_chu'] == 'Đội kinh doanh' and z['hang'] == 'C' and z['avl'] == 'duyet', (x, y, z))
    ok('ghi hai bảng tra', ghi('td', b['td']['dong'])[1]['moi'] == 2 and ghi('tc', b['tc']['dong'])[1]['moi'] == 1)
    d = ql.get('dv/abm/tra', loai='td')[1]['ds']
    ok('thông điệp đúng vai, đúng cột', [(m['ten'], m['vai'], m['giai_phap']) for m in d] == [('Giám đốc Kỹ thuật (CTO)', 'kt', 'Đồng bộ'), ('Giám đốc Dự án', 'da', '')] and d[0]['noi_dau'] == '', d)
    n = {m['ma']: m for m in xem(tep)[1]['bang']}
    ok('nhập lại không có gì mới, không có gì đổi', all(m['moi'] == 0 and m['sua'] == 0 for m in n.values()), [(m['ma'], m['moi'], m['sua'], [e['doi'] for e in m['dong']]) for m in n.values()])
    ok('ghi lại cũng không nhân đôi', ghi('kh', tot, cap_nhat=True)[1] == dict(moi=0, cap_nhat=0, giu=3) and ds()['tong'] == truoc + 3)
    kh2 = {1: KH_COT, 2: {'A': 'ACC-002', 'C': 'Tập đoàn mẫu Y', 'J': 'Đã duyệt AVL', 'H': 'Cẩu 50 tấn'}}
    s = xem(xlsx(kh2))[1]['bang'][0]
    ok('xem trước nói rõ đổi gì', s['sua'] == 1 and {c['muc'] for c in s['dong'][0]['doi']} == {'Nhu cầu', 'Danh sách nhà cung cấp (AVL)', 'Ghi thêm về AVL'}, s)
    ok('không bật cập nhật thì giữ nguyên', ghi('kh', s['dong'])[1]['giu'] == 1 and mot(y['id'])['avl'] == 'nop')
    ok('bật cập nhật thì đổi, ô trống không xóa', ghi('kh', s['dong'], cap_nhat=True)[1]['cap_nhat'] == 1 and mot(y['id'])['avl'] == 'duyet' and mot(y['id'])['hang'] == 'B' and mot(y['id'])['nhu_cau'] == 'Cẩu 50 tấn', mot(y['id']))
    ok('CSV cũng nhận', xem('Mã KH;Tên công ty;Thị trường\nACC-009;Công ty mẫu CSV;Mỹ\n'.encode())[1]['bang'][0]['moi'] == 1)
    ko('quá 500 khách', xem(xlsx({1: KH_COT, **{n: {'A': f'Q-{n}', 'C': f'Khách {n}'} for n in range(2, 503)}})), (400,))
    ok('đúng 500 khách thì được', xem(xlsx({1: KH_COT, **{n: {'A': f'Q-{n}', 'C': f'Khách {n}'} for n in range(2, 502)}}))[1]['bang'][0]['moi'] == 500)
    for ten, k in (('bảng lạ', dict(bang='x', ds=[{}])), ('quá 50 dòng', dict(bang='kh', ds=[{'ten': 'x'}] * 51)), ('dòng không phải bản ghi', dict(bang='kh', ds=['x']))):
        ko('ghi sai bị chặn: ' + ten, ql.post('dv/abm/nhap', **k), (400,))


def _sai_kieu(ok, ql, la):
    GET, POST = ('', '/khai', '/bang', '/thi-truong', '/pheu', '/mot', '/tra'), ('', '/gd', '/diem', '/bo', '/loi', '/nguoi', '/nguoi/bo', '/cham', '/cham/xong', '/cham/bo', '/chuoi', '/tra', '/tra/bo', '/nhap')
    ok('chưa đăng nhập thì không vào được đường nào', all(la.get('dv/abm' + p)[0] == 401 for p in GET) and all(la.post('dv/abm' + p)[0] in (401, 403) for p in POST))
    i = ql.get('dv/abm')[1]['ds'][0]['id']
    khoa = ('ten', 'ma', 'hang', 'nhom', 'thi_truong', 'avl', 'lam_id', 'dt_id', 'cd_id', 'gd', 'ngay', 'ly_do', 'diem', 'vai', 'link', 'qh', 'kh', 'den', 'kenh', 'nguoi_id', 'nd', 'phan_hoi', 'tiep', 'tiep_ngay', 'tiep_lam_id', 'bang', 'ds', 'updated')
    sai = [(p, k, v) for p in POST for k in khoa for v in ('x', -1, 1.5, [], {}, [1], True, '9' * 30) if ql.post('dv/abm' + p, **{**dict(id=i, abm_id=i, ten='Thử', loai='td', kenh='in', vai='kt', ngay=ng(0), nd='x', bang='kh', ds=[{}]), k: v})[0] >= 500 or ql.post('dv/abm' + p, **{'id': v, 'abm_id': v, 'loai': v})[0] >= 500]
    ok('gửi sai kiểu không làm hỏng máy chủ', not sai, sai[:5])
    sai = [(p, v) for p in GET for v in ('x', '-1', "'", '%', '9' * 30) for k in ('id', 'q', 'tt', 'hang', 'thi_truong', 'nhom', 'gd', 'ai', 'avl', 'trang', 'cot', 'cum', 'tu', 'tg', 'loai') if ql.get('dv/abm' + p, **{k: v})[0] >= 500]
    ok('lọc sai không làm hỏng máy chủ', not sai, sai[:5])


def _mau(t, ok, ql):
    import sqlite3
    from crm import core, mau_dv_abm, mau_dv_mkt
    c = sqlite3.connect(t.db_path, timeout=20)
    c.row_factory = sqlite3.Row
    core._bo_dau_bang(c)
    try:
        dem = lambda: [c.execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in ('dv_abm', 'dv_abm_gd', 'dv_abm_nguoi', 'dv_abm_cham', 'dv_abm_td', 'dv_abm_tc', 'dv_nk')]  # noqa: E731
        truoc = dem()
        mau_dv_abm.tao(c, 1, [t.id1, t.id2, 1])
        co = dem()
        mau_dv_abm.tao(c, 1, [t.id1, t.id2, 1])
        ok('tạo mẫu một lần, đủ các bảng', all(s > d for s, d in zip(co, truoc)) and dem() == co, (truoc, co))
        c.commit()
        d = ql.get('dv/abm')[1]
        ok('màn đọc được dữ liệu mẫu, có đủ tình huống', d['tong'] >= 10 and all(d['so'][k] for k in ('dang', 'bao_gia', 'qua', 'lau', 'thieu', 'chua')), d['so'])
        mau_dv_abm.xoa(c)
        mau_dv_mkt.xoa(c)
        c.commit()
        ok('xóa mẫu sạch, dòng thật còn nguyên', dem() == truoc, (truoc, dem()))
    finally:
        c.close()


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
