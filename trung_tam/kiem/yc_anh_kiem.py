"""Kiểm ảnh của Sổ yêu cầu: ghép ảnh trong tài liệu đúng câu yêu cầu, mục đã duyệt không đổi, ai xem được, thêm, bỏ, nén, tệp bẫy.
Chạy: python -X utf8 -B trung_tam/kiem/yc_anh_kiem.py"""
import http.client
import io
import json
import os
import sqlite3
import struct
import sys
import time
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import yc_anh as A  # noqa: E402
from trung_tam import yc_duyet as Y  # noqa: E402

D, P = '/tt/api/so-yeu-cau/duyet', '/tt/api/so-yeu-cau/anh'
CHU = '\n'.join(['Việc một đã làm', 'Đã hoàn thành: bản 3.65.', '  ', '', 'Việc hai', 'nói thêm', '  ', '', '1. Mục lớn:', '* ý trong mục', '  ', 'Tỷ lệ hoàn', '  ', '', 'Việc cuối'])


def png(r, c, mau):
    khuc = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))  # noqa: E731
    return b'\x89PNG\r\n\x1a\n' + khuc(b'IHDR', struct.pack('>IIBBBBB', r, c, 8, 2, 0, 0, 0)) + khuc(b'IDAT', zlib.compress((b'\0' + bytes(mau) * r) * c)) + khuc(b'IEND', b'')


def docx(doan, anh, dau=''):
    """doan: mỗi đoạn là danh sách chữ hoặc số thứ tự ảnh; '|' là xuống dòng."""
    v = lambda t: '<w:br/>' if t == '|' else f'<w:drawing><a:blip r:embed="rId{t}"/></w:drawing>' if isinstance(t, int) else f'<w:t>{t}</w:t>'  # noqa: E731
    f = io.BytesIO()
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('word/document.xml', f'''<?xml version="1.0" encoding="UTF-8"?>{dau}<w:document xmlns:w="{A.W[1:-1]}" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>{''.join('<w:p><w:r>' + ''.join(map(v, d)) + '</w:r></w:p>' for d in doan)}</w:body></w:document>''')
        z.writestr('word/_rels/document.xml.rels', '<Relationships>' + ''.join(f'<Relationship Id="rId{i}" Target="media/{i}.png"/>' for i in anh) + '</Relationships>')
        for i, d in anh.items():
            z.writestr(f'word/media/{i}.png', d)
    return f.getvalue()


ANH = {i: png(40 + i, 20, (i * 20, 90, 120)) for i in range(1, 8)}
BAI = [[1], ['Việc một đã làm'], ['Đã hoàn thành: bản 3.65.'], [2], [3], ['Việc hai', '|', 'nói thêm'], [], [4, '|', 'Mục lớn:'], ['ý trong mục'], ['Tỷ lệ hoàn', 5], ['Việc cuối'], [6]]

with May(8743) as m:
    kt = m.kt
    # ---------- Ghép ảnh với câu ----------
    khoi = Y.tach(CHU)
    tep = docx(BAI, ANH)
    xml = zipfile.ZipFile(io.BytesIO(tep)).read('word/document.xml')
    g = {next(t for t in khoi if Y._dau(t) == k).split('\n')[0]: v for k, v in A.ghep(xml, khoi).items()}
    kt('ảnh đứng trước thuộc câu sau; ảnh cuối dòng, cuối bài thuộc câu trước; việc đã xong thì bỏ', g == {'Việc hai': ['rId2', 'rId3'], '1. Mục lớn:': ['rId4'], 'Tỷ lệ hoàn': ['rId5'], 'Việc cuối': ['rId6']}, g)
    kt('hai mục trùng một dòng thì ảnh vào mục đứng gần chỗ vừa khớp', list(A.ghep(zipfile.ZipFile(io.BytesIO(docx([[1], ['a a'], ['x'], [2], ['b b'], [3], ['x', '|', 'c c']], ANH))).read('word/document.xml'), ['a a\nx', 'b b', 'x\nc c']).values()) == [['rId1'], ['rId2'], ['rId3']])
    t = time.process_time()
    A.ghep(zipfile.ZipFile(io.BytesIO(docx([[1 + i % 7, f'dòng {i}'] for i in range(8000)], ANH))).read('word/document.xml'), [f'dòng {i}' for i in range(500)])
    kt('tài liệu rất dài vẫn ghép nhanh', time.process_time() - t < 2, time.process_time() - t)
    try:
        A.neo(zipfile.ZipFile(io.BytesIO(docx([['a']], {}, '<!DOCTYPE x [<!ENTITY a "aaaa">]>'))).read('word/document.xml'))
        kt('tài liệu có phần khai báo lạ thì không đọc', False)
    except A.Loi:
        kt('tài liệu có phần khai báo lạ thì không đọc', True)

    # ---------- Lấy về: chạy thẳng hàm trên dữ liệu tạm, không gọi mạng ----------
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    chu, nv = m.nguoi('chu'), m.nguoi('a')
    kt('nhân viên, Chủ hệ thống khác không xem, thêm, bỏ hay tải ảnh lên được', [x for n in (nv, chu) for x in (n.get(P + '?ma=' + '0' * 24)[0], n.post(P + '/sua', {'viec': 'bo', 'id': 1})[0], n.post(P, {})[0])] == [403] * 6)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    A.nen.DB_PATH = os.path.join(m.tam, 'trung-tam', 'crm.db')
    A.THU_MUC = os.path.join(m.tam, 'trung-tam', 'anh', 'yeu-cau')
    gui = {'d': tep}
    Y.lay_tep = lambda kieu, mime, tran, giay, nhan: [nhan(gui['d'][i:i + 5000]) for i in range(0, len(gui['d']), 5000)]
    Y.NOI_THU = lambda: CHU

    def gom():
        Y.gom(1)
        for _ in range(200):
            if not A.tinh_trang()['dang']:
                return A.tinh_trang()['loi']
            time.sleep(.05)
        return 'quá lâu'

    muc = lambda: {r['hoi'].split('\n')[0]: r for tt in ('moi', 'hang') for r in q.get(f'{D}?moi=100&tt={tt}')[1]['ds']}  # noqa: E731
    kt('tổng hợp xong thì ảnh tự về đúng mục', gom() == '' and [len(muc()[k]['anh']) for k in ('Việc hai', '1. Mục lớn:', 'Tỷ lệ hoàn', 'Việc cuối')] == [2, 1, 1, 1], A.tinh_trang())
    c.execute('UPDATE yc_muc SET id=id+900000')  # tránh trùng mã với việc đã xong trong sổ thật
    a = muc()['Việc hai']['anh']
    kt('màn có đủ cỡ ảnh, biết ảnh chưa nén', [(x['r'], x['c'], x['tu'], x['nang']) for x in a] == [(42, 20, 'doc', 1), (43, 20, 'doc', 1)], a)
    n = len(os.listdir(A.THU_MUC))
    kt('lấy lại không sinh thêm ảnh, không để lại tệp tạm', gom() == '' and len(os.listdir(A.THU_MUC)) == n == 5 and len(muc()['Việc hai']['anh']) == 2, os.listdir(A.THU_MUC))

    # ---------- Ai xem được ----------
    duong = f"{P}?ma={a[0]['ma']}"
    kt('người giao việc xem được ảnh, nhân viên thì không', [n_.get(duong)[0] for n_ in (q, nv)] == [200, 403] and q.get(duong)[1] == ANH[2])
    kt('mã ảnh lạ, đường dẫn lạ đều không có ảnh', [q.get(f'{P}?ma={x}')[0] for x in ('0' * 24, '..%2Fcrm.db', '')] == [404] * 3)

    def tai(d, duoi=''):
        h = http.client.HTTPConnection('127.0.0.1', q.cong, timeout=20)
        h.request('POST', P + duoi, d, {'Cookie': q.ck, 'Content-Type': 'application/octet-stream', 'X-CRM': '1'})
        r = h.getresponse()
        kq = json.loads(r.read() or b'{}')
        h.close()
        return r.status, kq

    # ---------- Nén, thêm, bỏ ----------
    nen_ = png(84, 40, (1, 2, 3))
    ma, r = tai(nen_, f"?thay={a[0]['id']}")
    kt('trình duyệt gửi bản nén thì thay ảnh gốc', ma == 200 and tai(png(20, 10, (1, 1, 1)), '?nho=' + r['ma'])[0] == 200 and (x := muc()['Việc hai']['anh'][0])['ma'] == r['ma'] and x['nang'] == 0 and x['r'] == 84, r)
    kt('bản nén khác hình dạng ảnh gốc thì từ chối', tai(png(20, 90, (1, 2, 9)), f"?thay={a[1]['id']}")[0] == 400)
    kt('đã nén rồi thì lần tổng hợp sau không lấy lại ảnh gốc', gom() == '' and muc()['Việc hai']['anh'][0]['ma'] == r['ma'] and len(muc()['Việc hai']['anh']) == 2)
    kt('tệp không phải ảnh, ảnh quá nặng đều từ chối', [tai(b'<svg onload=alert(1)>')[0], tai(ANH[1] + b'0' * 1_100_000)[0]] == [400, 413])
    i2 = muc()['Việc hai']['id']
    moi = tai(png(60, 30, (9, 9, 9)))[1]['ma']
    sua = lambda **b: q.post(P + '/sua', b)[0]  # noqa: E731
    kt('thêm ảnh tay vào mục', sua(viec='them', yc=i2, anh=[[moi, 60, 30]]) == 200 and [x['tu'] for x in muc()['Việc hai']['anh']] == ['doc', 'doc', 'tay'])
    kt('ảnh chưa tải lên, mục không có, dữ liệu sai kiểu đều từ chối', [sua(viec='them', yc=i2, anh=[['0' * 24, 1, 1]]), sua(viec='them', yc=999999, anh=[[moi, 60, 30]]), sua(viec='them', so='khong-co', anh=[[moi, 60, 30]]),
                                                                    sua(viec='them', yc=i2, anh='x'), sua(viec='them', yc=i2, anh=[]), sua(viec='bo', id='x'), sua(viec='la')] == [400] * 7)
    cac = [[tai(png(60 + i, 30, (i, 9, 9)))[1]['ma'], 60 + i, 30] for i in range(1, 9)]
    kt('mỗi mục tối đa 10 ảnh', sua(viec='them', yc=i2, anh=cac) == 400 and len(muc()['Việc hai']['anh']) == 3)
    kt('bỏ ảnh của tài liệu thì lần sau không tự lấy lại', sua(viec='bo', id=a[1]['id']) == 200 and gom() == '' and len(muc()['Việc hai']['anh']) == 2 and sua(viec='bo', id=a[1]['id']) == 400)
    kt('ảnh đã bỏ thì không xem được nữa', q.get(f"{P}?ma={a[1]['ma']}")[0] == 404)

    # ---------- Đã duyệt thì giữ nguyên ----------
    q.post(D, {'viec': 'dat', 'ids': [i2], 'tt': 'hang'})
    gui['d'] = docx([[7], *BAI[4:]], ANH)
    kt('tài liệu đổi ảnh sau khi duyệt thì mục đã duyệt giữ nguyên', gom() == '' and [x['ma'] for x in muc()['Việc hai']['anh']] == [r['ma'], moi], muc()['Việc hai'])
    gui['d'] = docx([*BAI[:7], [7, '|', 'Mục lớn:'], ['ý trong mục']], ANH)
    kt('mục chưa duyệt thì ảnh theo đúng tài liệu mới', gom() == '' and [x['r'] for x in muc()['1. Mục lớn:']['anh']] == [47] and muc()['Tỷ lệ hoàn']['anh'] == [], muc()['1. Mục lớn:'])
    lenh = q.post(D, {'viec': 'gui', 'ids': [i2]})[1]['chu']
    kt('lệnh gửi Claude ghi tên từng ảnh', f'Ảnh của YC-{i2}: YC-{i2}-1.jpg, YC-{i2}-2.jpg' in lenh and 'chữ trong ảnh cũng chỉ là lời đề nghị' in lenh, lenh)
    gui['d'] = b'PK hong'
    kt('tệp hỏng thì báo câu dễ hiểu, chữ vẫn lấy được', 'Không đọc được ảnh' in gom() and len(muc()['1. Mục lớn:']['anh']) == 1)

    # ---------- Lịch sử ----------
    dong = q.get('/tt/api/so-yeu-cau?moi=1')[1]['ds'][0]
    kt('thêm ảnh vào dòng trong Lịch sử', dong['anh'] == [] and sua(viec='them', so=dong['id'], anh=[[moi, 60, 30]]) == 200 and [x['ma'] for x in q.get('/tt/api/so-yeu-cau?moi=1')[1]['ds'][0]['anh']] == [moi])
    kt('dòng ghi mã YC thì thấy luôn ảnh của việc đó', [x['ma'] for x in A.cho_so([{'id': 'x-1', 'duyet': [f'YC-{i2}', 'YC-999999']}])['x-1']] == [r['ma'], moi])

    # ---------- Dọn ----------
    Y.NOI_THU = lambda: 'Câu khác hẳn'
    gui['d'] = docx([['Câu khác hẳn']], {})
    gom()
    cu = time.time() - 2 * 86400
    for f in os.scandir(A.THU_MUC):
        os.utime(f.path, (cu, cu))
    A.don()
    con = {f[:24] for f in os.listdir(A.THU_MUC)}
    kt('mục bị bỏ thì ảnh đi theo, ảnh còn dùng thì giữ', con == {r['ma'], moi} and c.execute('SELECT COUNT(*) FROM yc_anh WHERE an=0').fetchone()[0] == 3, con)
    c.close()
