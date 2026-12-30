"""Tệp Word, Excel, PDF của dự án Dịch vụ: loại và dung lượng, ai xem được tệp hợp đồng, tệp hồ sơ, tải về đúng nội dung, bỏ, chế độ xem mẫu, kho trên đĩa."""
import io
import json
import os
import sys
import zipfile
from urllib.parse import quote

F = sys.modules[__name__]  # các hàm dựng tệp thử ngay dưới đây, trung_tam/kiem/ns_tep_kiem.py cũng dùng

MB = 1024 * 1024


def _zip(*ten, dem=0):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        for t in ten:
            z.writestr(zipfile.ZipInfo(t), '<x/>')  # ZipInfo giữ giờ cố định: dựng hai lần ra đúng một nội dung
        if dem:
            z.writestr('docProps/dem.bin', b'0' * dem)
    return b.getvalue()


def _ole(*dong):
    return b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + b'\0' * 504 + b''.join(d.encode('utf-16-le') + b'\0' * 8 for d in dong)


def docx(chu='a', dem=0):
    return _zip('[Content_Types].xml', 'word/document.xml', f'docProps/{chu}.xml', dem=dem)


def xlsx():
    return _zip('[Content_Types].xml', 'xl/workbook.xml')


def docm():
    return _zip('[Content_Types].xml', 'word/document.xml', 'word/vbaProject.bin')


def pdf(nang=0, chu=b''):
    d = b'%PDF-1.4\n' + chu + b'\n%%EOF'
    return d + b' ' * max(0, nang - len(d))


doc, xls, doc_macro, khoa = _ole('WordDocument'), _ole('Workbook'), _ole('WordDocument', '_VBA_PROJECT'), _ole('EncryptedPackage')


def gui(m, ten, d, **q):
    return m.goi('POST', '/api/dv/tep?' + '&'.join(f'{k}={v}' for k, v in q.items()) + '&ten=' + quote(ten), raw=d, dau={'Content-Type': 'application/octet-stream'})


def kiem(t):
    from crm import core, dv_quyen, kho_tep
    ok, ql, a, b = t.ok, t.ql, t.s1, t.s2

    def ko(ten, kq, ma, chu=''):
        ok(ten, kq[0] == ma and chu in str(kq[1].get('loi')), kq)

    def vai(uid, v):
        if not t.sql('SELECT COUNT(*) FROM vai_tro WHERE id=?', v)[0][0]:
            t.sql('INSERT INTO vai_tro(id,ten,mo_ta,quyen,thu_tu) VALUES(?,?,?,?,99)', v, 'Vai ' + v, '', json.dumps(sorted(dv_quyen.CO_SAN[v][2])))
        t.sql('UPDATE users SET role=? WHERE id=?', v, uid)

    # ---------- Nhận đúng loại, đúng dung lượng ----------
    n = 0
    for ten, d in (('Kế hoạch.docx', F.docx()), ('Dự toán.xlsx', F.xlsx()), ('Đề xuất.PDF', F.pdf()), ('cũ.doc', F.doc), ('cũ.xls', F.xls)):
        r = gui(ql, ten, d, loai='hs')
        n += r[0] == 200
        ok(f'nhận {ten}', r[0] == 200 and r[1].get('id'), r)
    ok('đúng 10 MB thì nhận', gui(ql, 'vừa đủ.pdf', F.pdf(10 * F.MB), loai='hs')[0] == 200)
    ko('hơn 10 MB một byte thì từ chối, nói rõ mức', gui(ql, 'nặng.pdf', F.pdf(10 * F.MB + 1), loai='hs'), 413, '10 MB')
    ko('11 MB: báo đúng dung lượng', gui(ql, 'nặng.pdf', F.pdf(11 * F.MB), loai='hs'), 413, '11,0 MB')
    ko('loại khác bị từ chối', gui(ql, 'a.html', b'<script>', loai='hs'), 400, 'Word')
    ko('không có đuôi', gui(ql, 'hopdong', F.pdf(), loai='hs'), 400, 'Word')
    ko('đuôi PDF mà bên trong là trang web', gui(ql, 'a.pdf', b'<html><script>alert(1)</script>', loai='hs'), 400, 'không phải')
    ko('đuôi Excel mà bên trong là Word', gui(ql, 'a.xlsx', F.docx(), loai='hs'), 400, 'không phải')
    ko('nén thường đội lốt Word', gui(ql, 'a.docx', F._zip('x.txt'), loai='hs'), 400, 'không phải')
    ko('tệp nén hỏng', gui(ql, 'a.docx', b'PK\x03\x04' + b'\xff' * 60, loai='hs'), 400, 'không phải')
    ko('macro trong Word mới', gui(ql, 'a.docx', F.docm(), loai='hs'), 400, 'macro')
    ko('macro trong Word cũ', gui(ql, 'a.doc', F.doc_macro, loai='hs'), 400, 'macro')
    ko('tệp đặt mật khẩu', gui(ql, 'a.xlsx', F.khoa, loai='hs'), 400, 'mật khẩu')
    ko('tệp trống', gui(ql, 'a.pdf', b'', loai='hs'), 400, 'trống')
    ko('loại nơi gắn lạ', gui(ql, 'a.pdf', F.pdf(), loai='la'), 400)
    ok('tên tệp bỏ đường dẫn, ký tự đảo chiều, xuống dòng', kho_tep.ten_sach('C:\\x\\..\\Hợp\u202e đồng\r\n A.PDF') == ('Hợp đồng A', 'pdf'), kho_tep.ten_sach('C:\\x\\..\\Hợp\u202e đồng\r\n A.PDF'))

    # ---------- Hồ sơ dự án ----------
    d = ql.get('dv/tep')[1]
    ok('danh sách đủ, mới nhất trước, có số trên tab, không lộ mã nội dung', d['tong'] == 6 == d['tab']['tep'] and d['ds'][0]['ten'] == 'vừa đủ.pdf' and d['sua'] and 'ma' not in d['ds'][0], d)
    ok('phân trang, tìm không dấu', len(ql.get('dv/tep', moi_trang=2, trang=3)[1]['ds']) == 2 and [r['ten'] for r in ql.get('dv/tep', q='ke hoach')[1]['ds']] == ['Kế hoạch.docx'])
    r = gui(ql, 'Kế hoạch.docx', F.docx(), loai='hs')
    ok('gửi lại đúng tệp đó thì không thành hai dòng', r[0] == 200 and r[1].get('da_co') and ql.get('dv/tep')[1]['tong'] == 6, r)
    id_ = next(r['id'] for r in d['ds'] if r['ten'] == 'Kế hoạch.docx')
    st, tai = ql.get('dv/tep/tai', id=id_)
    ok('tải về y nguyên nội dung', st == 200 and tai == F.docx(), st)
    vai(t.id1, 'nv')
    ok('nhân viên xem được tệp hồ sơ, không có nút sửa', a.get('dv/tep')[1]['tong'] == 6 and not a.get('dv/tep')[1]['sua'] and a.get('dv/tep/tai', id=id_)[0] == 200)
    ko('nhân viên không tải lên được', gui(a, 'a.pdf', F.pdf(), loai='hs'), 403)
    ok('nhân viên không bỏ được', a.post('dv/tep/bo', id=id_)[0] == 403)

    # ---------- Hợp đồng ----------
    hd = ql.post('dv/hd', ten='Hợp đồng khung', loai='hd', tien=1000)[1]['id']
    r = gui(ql, 'Hợp đồng đã ký.pdf', F.pdf(chu=b'hd'), loai='hd', id=hd)
    ok('gắn tệp vào hợp đồng', r[0] == 200, r)
    tep = r[1]['id']
    m = ql.get('dv/hd/mot', id=hd)[1]
    ok('ngăn chi tiết có tệp và có dòng lịch sử', [x['id'] for x in m['tep']['ds']] == [tep] and m['tep']['sua'] and any(x['viec'] == 'Tải tệp lên' for x in m['lich_su']), m.get('tep'))
    ok('tệp hợp đồng không lẫn vào hồ sơ dự án', all(x['id'] != tep for x in ql.get('dv/tep')[1]['ds']))
    ko('hợp đồng không có', gui(ql, 'a.pdf', F.pdf(), loai='hd', id=99999), 404)
    ok('nhân viên không có quyền hợp đồng: không tải về được', a.get('dv/tep/tai', id=tep)[0] == 404 and a.get('dv/tep/tai', id=99999)[0] == 404)
    for v in ('cmo', 'pho_ql', 'dieu_phoi', 'ke_toan', 'truong_nhom'):
        q = set(dv_quyen.CO_SAN[v][2])
        vai(t.id2, v)
        thay = {'hop-dong', 'hd_tien'} <= q
        ok(f'{v}: tải tệp hợp đồng đúng theo quyền xem tiền', (b.get('dv/tep/tai', id=tep)[0] == 200) == thay)
        if 'hop-dong' in q:
            ok(f'{v}: ngăn chi tiết không để lộ tên tệp khi không được xem tiền', bool(b.get('dv/hd/mot', id=hd)[1]['tep']) == thay)
        ok(f'{v}: tải lên, bỏ tệp hợp đồng đúng quyền', (gui(b, 'b.pdf', F.pdf(chu=v.encode()), loai='hd', id=hd)[0] == 200) == (thay and {'hd_sua', 'ghi'} <= q))
        if not (thay and {'hd_sua', 'ghi'} <= q):
            ok(f'{v}: không bỏ được tệp hợp đồng', b.post('dv/tep/bo', id=tep)[0] in (403, 404))
    vai(t.id2, 'nv')
    ok('nhật ký ghi lượt tải lên, tải về', {'Tải tệp lên', 'Tải tệp về'} <= {r[0] for r in t.sql('SELECT viec FROM nhat_ky')})

    # ---------- Xem mẫu, bỏ, kho ----------
    ql.post('dv/mau')
    r = ql.goi('POST', '/api/dv/tep?loai=hs&ten=m.pdf', raw=F.pdf(chu=b'mau'), dau={'X-Mau': '1'})
    ok('đang xem dữ liệu mẫu thì không tải lên được', r[0] == 403 and 'dữ liệu mẫu' in r[1]['loi'], r)
    kho = os.path.join(os.path.dirname(core.DB_PATH) if os.path.isdir(os.path.join(os.path.dirname(core.DB_PATH), 'anh', 'tai-lieu')) else t.tmp.name, 'anh', 'tai-lieu')
    ok('tệp nằm trong thư mục dữ liệu, tên không lộ gì, không sót tệp tạm', os.path.isdir(kho) and all(kho_tep.MA.fullmatch(f) for f in os.listdir(kho)), kho)
    ok('không lấy được qua đường ảnh', all(ql.goi('GET', f'/api/anh?ma={quote(m, safe="")}')[0] in (400, 404) for m in ('tai-lieu/' + os.listdir(kho)[0], os.listdir(kho)[0][:24])))
    ok('bỏ tệp thì hết hiện, không tải về được, vẫn còn trên đĩa', ql.post('dv/tep/bo', id=id_)[0] == 200 and ql.get('dv/tep')[1]['tong'] == 5 and ql.get('dv/tep/tai', id=id_)[0] == 404 and len(os.listdir(kho)) >= 6)
    ql.post('dv/hd/bo', id=hd)
    ok('bỏ hợp đồng thì tệp của nó cũng không lấy được', ql.get('dv/tep/tai', id=tep)[0] == 404)
    k, cu = kho_tep.Kho(core.Loi), kho_tep.O_TRONG
    kho_tep.O_TRONG = 1 << 62
    try:
        k.ghi(kho, F.pdf(chu=b'day'), 1)
        ok('ổ sắp đầy thì ngừng nhận', False)
    except core.Loi as e:
        ok('ổ sắp đầy thì ngừng nhận', 'Ổ đĩa' in e.msg)
    kho_tep.O_TRONG = cu
    k._ngay, k._dem = __import__('time').strftime('%Y-%m-%d'), {1: kho_tep.MOI_NGAY}
    try:
        k.ghi(kho, F.pdf(chu=b'luot'), 1)
        ok('quá số tệp mỗi ngày thì dừng', False)
    except core.Loi as e:
        ok('quá số tệp mỗi ngày thì dừng', e.code == 429)


from kiem.dich_vu import sua_khai  # noqa: E402  để cuối: bài của Trung tâm chỉ mượn hàm dựng tệp
kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
