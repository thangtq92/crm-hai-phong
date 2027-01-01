"""Kiểm phần Đề xuất làm tiếp: không chứng cứ thì không đề xuất, mức quan trọng đúng luật, số đo khớp dữ liệu, nguồn hỏng thì nói chưa đo được, không lộ thông tin riêng, không đề xuất trùng việc đang mở, so được trước và sau.
Chạy: python3 -X utf8 -B trung_tam/kiem/de_xuat_kiem.py"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [GOC, os.path.dirname(os.path.abspath(__file__))]
from ns_chung import May  # noqa: E402

A, MUC = '/tt/api/suc-khoe/tri-thuc?phan=de-xuat', '/tt/api/so-yeu-cau/muc'

with May(1) as m:
    from trung_tam import dx_bai as D, dx_do as O, dx_xep as X, nen, so_loi, suc_khoe
    kt = m.kt
    tep = os.path.join(m.tam, 'trung-tam', 'crm.db')
    nen.DB_PATH, nen.DU_LIEU = tep, m.tam
    c = sqlite3.connect(tep, timeout=10, isolation_level=None)
    kt('người khác không xem được', [m.nguoi(t).get(A)[0] for t in ('chu', 'gd', 'hr', 'a')] == [403] * 4)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')

    # Danh mục khai đúng
    kt('đủ năm nhóm, nhóm nào cũng có ít nhất ba đề xuất', [t for _, t in D.NHOM] == ['Chức năng', 'Hệ thống', 'Code', 'Quy trình', 'Giao diện'] and all(sum(r['nhom'] == k for r in D.DE_XUAT) >= 3 for k, _ in D.NHOM))
    kt('mã, tiêu đề không trùng, tiêu đề vừa ô của Sổ', len({r['ma'] for r in D.DE_XUAT}) == len({r['ten'] for r in D.DE_XUAT}) == len(D.DE_XUAT) and all(3 <= len(r['ten']) <= 120 for r in D.DE_XUAT))
    kt('đề xuất nào cũng khai đủ lý do, cơ sở, cách nghiệm thu', not (hong := [r['ma'] for r in D.DE_XUAT if not all(r[k] for k in ('lam', 'duoc', 'rui', 'vi', 'dich')) or r['co'] not in D.CO_SO or r['ai'] not in D.AI or r['cong'] not in D.CONG or set(r['do']) - set(O.SO_DO) or not (r['do'] or r['hoi'])]), hong)
    kt('số đo nào cũng có người dùng, mốc nặng không thấp hơn mốc đầu, tên không chứa dấu chấm phẩy', set(O.SO_DO) == {k for r in D.DE_XUAT for k in r['do']} and all(0 < v[2] <= v[3] and ';' not in v[0] for v in O.SO_DO.values()))
    kt('cơ sở có link https', all(v[2].startswith('https://') and v[0] and v[1] for v in D.CO_SO.values()))

    # Luật xếp mức
    do, nang, hoi = ({'loai': 'do', 'nang': False}, {'loai': 'do', 'nang': True}, {'loai': 'hoi', 'nang': False})
    xet = lambda ai, *can: X.muc(ai, list(can))[0]  # noqa: E731
    kt('đúng luật Rất quan trọng', xet('dung', nang, hoi) == xet('chu', nang, nang) == 'rat' and xet('chu', nang, hoi) == 'quan')
    kt('chỉ đội chịu, hoặc mới một căn cứ thì không lên Rất quan trọng', xet('doi', nang, nang) == xet('dung', nang) == 'quan')
    kt('hai căn cứ có số đo, hoặc số đo người dùng đang chịu là Quan trọng; chỉ có câu hỏi thì Nên làm', xet('doi', do, hoi) == xet('dung', do) == 'quan' and xet('dung', hoi) == xet('doi', do) == 'nen')

    # Máy trống: số đo nào bằng 0 thì không thành chứng cứ
    d = q.get(A)[1]
    kt('mỗi đề xuất có ít nhất một căn cứ vượt mốc, kèm nguồn mở được', d['ds'] and all(r['can'] and all(k['so'] >= k['moc'] and k['nguon'] and k['link'].startswith('#') and k['vi'] for k in r['can']) for r in d['ds']))
    kt('đề xuất đưa ra cộng chưa đủ chứng cứ bằng cả danh mục', len(d['ds']) + len(d['chua']) == len(D.DE_XUAT) and all(r['ly'] for r in d['chua']))
    kt('chưa có lượt hỏng, lượt chậm thì không đề xuất sửa', 'nhanh-duong-cham' not in {r['ma'] for r in d['ds']})

    # Thêm số đo thật
    nay = dt.datetime.now()
    s = suc_khoe.mo()
    o = json.dumps([0, 0, 0, 0, 0, 0, 0, 40, 0, 0])
    for i in range(4):
        s.execute('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', ((nay - dt.timedelta(hours=2)).strftime('%Y-%m-%dT%H'), 'trung-tam', f'GET /tt/api/thu-{i}', 40, 100000, 2900, 4 if i < 2 else 0, o))
    s.execute('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', ((nay - dt.timedelta(days=20)).strftime('%Y-%m-%dT%H'), 'trung-tam', 'GET /tt/api/cu', 40, 100000, 2900, 40, o))
    s.executemany('INSERT INTO tu_choi VALUES(?,?,?,?)', [(nay.strftime('%Y-%m-%dT%H'), tk, duong, 3) for tk, duong in ((1, 'GET /tt/api/hai'), (2, 'GET /tt/api/hai'), (1, 'GET /tt/api/mot'))])
    s.close()
    k = O.do()
    kt('đếm đúng chức năng hỏng, chậm trong bảy ngày, không tính số cũ', (k['hong']['so'], k['cham']['so'], k['rat_cham']['so']) == (2, 4, 4), {i: k[i] for i in ('hong', 'cham', 'rat_cham')})
    kt('một người bị từ chối thì không tính, hai người thì tính', k['tu_choi']['so'] == 1 and '/hai' in k['tu_choi']['vd'][0], k['tu_choi'])
    l = so_loi.mo()
    luc = nay.strftime('%Y-%m-%dT%H:%M:%S')
    cot = [r[1] for r in l.execute('PRAGMA table_info(su_co)')]
    for i, (nguon, loai, loi) in enumerate((('may-chu', 'ValueError', 'Khách 0912345678'), ('trinh-duyet', 'TypeError', 'Khách 0912345678 x.y'), ('trinh-duyet', 'NetworkError', 'mất mạng'))):
        r = {'id': 900 + i, 'dau_vet': f'x{i}', 'ma': 'trung-tam', 'nguon': nguon, 'muc': 'loi', 'loai': loai, 'noi': '/tt/api/a', 'loi': loi, 'dau': '[]', 'kem': '{}', 'dau_tien': luc, 'cuoi': luc, 'lan': 3, 'tt': 'moi'}
        r = {a: b for a, b in r.items() if a in cot}
        thieu = {x[1]: f'z{i}' for x in l.execute('PRAGMA table_info(su_co)') if x[3] and x[4] is None and x[1] not in r and not x[5]}
        r |= thieu
        l.execute(f"INSERT INTO su_co({','.join(r)}) VALUES({','.join('?' * len(r))})", list(r.values()))
        l.executemany('INSERT INTO su_co_nguoi VALUES(?,?)', [(900 + i, t) for t in (1, 2, 3)])
    l.close()
    k = O.do()
    kt('lỗi máy chủ và lỗi màn tách riêng, lỗi do mạng người dùng không tính', (k['loi_mo']['so'], k['loi_nang']['so'], k['loi_man']['so'], k['loi_man_nhieu']['so']) == (1, 1, 1, 1), {i: k[i] for i in k if i.startswith('loi')})
    kt('câu lỗi từ máy người dùng không lọt vào chứng cứ', '0912345678' not in json.dumps(k))

    d = q.get(A)[1]
    theo = {r['ma']: r for r in d['ds']}
    kt('người dùng đang gặp lỗi nặng thì lên Rất quan trọng, đứng trước', theo['sua-duong-hong']['muc'] == 'rat' and [r['muc'] for r in d['ds']] == sorted((r['muc'] for r in d['ds']), key=['rat', 'quan', 'nen'].index), theo['sua-duong-hong']['ly'])
    kt('nhãn có chữ Người dùng đang gặp', 'Người dùng đang gặp' in [n[0] for n in theo['sua-duong-hong']['nhan']])
    kt('việc đụng quyền luôn có nhãn cần duyệt kỹ', all('Cần bạn duyệt kỹ' in [n[0] for n in r['nhan']] for r in d['ds'] if r['ma'] in ('quyen-ai-thay', 'nut-bi-tu-choi')) and 'nut-bi-tu-choi' in theo)
    het = json.dumps(d, ensure_ascii=False)
    kt('không lộ email, số điện thoại, khóa', not re.search(r'[\w.+-]+@[\w-]+\.\w+|(?<![\w.])(?:\+84|0)\d{9}(?!\d)|\bsk-[\w-]{16,}', het))
    kt('mô tả điền sẵn vừa ô, có lý do, chứng cứ, nghiệm thu, cơ sở', all(len(r['mo']) <= 1800 and all(t in r['mo'] for t in ('Vì sao: ', 'Nguồn: ', 'Xong khi: ', 'Cơ sở: ')) for r in d['ds']), max(len(r['mo']) for r in d['ds']))

    # Một nguồn hỏng: nói chưa đo được, không coi là 0, không trắng màn
    cu = O.NGUON
    def hong(_):
        raise OSError('thử')
    O.NGUON = (hong, *cu[1:])
    b = X.danh_sach()
    O.NGUON = cu
    con = next((r for r in b['ds'] if r['ma'] == 'sua-duong-hong'))
    kt('nguồn hỏng thì ghi chưa đo được', con['thieu'] == [O.SO_DO['hong'][0]] and any(r['ly'].startswith('Chưa đo được') for r in b['chua']), b['chua'])

    # Trùng việc đang mở
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(91000,'tay:t','tay','Sửa chỗ đang hỏng: Đơn hàng','hang',?)", (luc,))
    r = next(r for r in q.get(A)[1]['ds'] if r['ma'] == 'sua-duong-hong')
    kt('việc đang mở trùng ý thì nêu mã', [v['ma'] for v in r['trung']] == ['YC-91000'] and not r['viec'], r['trung'])

    # Đưa vào Sổ, rồi so trước và sau
    ma, kq = q.post(MUC, {'viec': 'them', 'tieu': r['ten'], 'mo': r['mo'], 'loai': 'de_xuat', 'uu': 1, 'tt': 'moi'})
    kt('đưa vào Sổ thì nằm ngăn Chờ duyệt, không tự giao', ma == 200 and c.execute('SELECT tt,gui FROM yc_muc WHERE id=?', (kq['id'],)).fetchone() == ('moi', ''), kq)
    s = suc_khoe.mo()
    s.execute("DELETE FROM duong WHERE duong='GET /tt/api/thu-1'")
    s.close()
    r = next(r for r in q.get(A)[1]['ds'] if r['ma'] == 'sua-duong-hong')
    kt('hiện mã và trạng thái, không mời đưa lần nữa', r['viec'] == {'ma': kq['ma'], 'tt': 'moi', 'ten': 'Chờ duyệt'} and not r['trung'], r['viec'])
    h = next(k for k in r['can'] if k['ten'] == O.SO_DO['hong'][0])
    kt('so được số lúc đề xuất với số bây giờ', (h['truoc'], h['so']) == (2, 1), h)
    X_cu, X.Y._da_xong = X.Y._da_xong, lambda: {kq['id']}
    c.execute("UPDATE yc_muc SET tt='gui' WHERE id=?", (kq['id'],))
    r = next(r for r in X.danh_sach()['ds'] if r['ma'] == 'sua-duong-hong')
    X.Y._da_xong = X_cu
    kt('làm xong mà số chưa hết thì báo', r['viec']['tt'] == 'xong' and r['nhan'][0][0] == 'Đã làm, số chưa hết', r['nhan'])
    s = suc_khoe.mo()
    s.execute("DELETE FROM duong")
    s.close()
    l = so_loi.mo()
    l.execute("UPDATE su_co SET tt='da_sua'")
    l.close()
    c.execute("UPDATE yc_muc SET tieu='Tên khác',hoi=replace(hoi,?,'Tên khác') WHERE id=?", (r['ten'], kq['id']))
    X.Y._da_xong = lambda: {kq['id']}
    r = next((r for r in X.danh_sach()['ds'] if r['ma'] == 'sua-duong-hong'), None)
    X.Y._da_xong = X_cu
    kt('số về 0, tiêu đề đã bị sửa, thẻ vẫn còn mã việc và số trước sau', r and r['viec']['ma'] == kq['ma'] and r['nhan'][0][0] == 'Đã làm, số đã hết' and r['muc'] == 'nen' and next(k for k in r['duoi'] if k['ten'] == O.SO_DO['hong'][0])['truoc'] == 2, r and (r['viec'], r['nhan'], r['duoi']))
    def hong(ten):
        raise OSError('thử')
    ng, O.NGUON = O.NGUON, (hong, *O.NGUON[1:])
    X.Y._da_xong = lambda: {kq['id']}
    r = next(r for r in X.danh_sach()['ds'] if r['ma'] == 'sua-duong-hong')
    X.Y._da_xong, O.NGUON = X_cu, ng
    kt('nguồn đo hỏng thì không kết luận là đã hết lỗi', r['nhan'][0][0] == 'Đã làm, chưa đo lại được' and r['ly'] == 'Chưa đo lại được', (r['nhan'], r['ly'], r['thieu']))
    kt('thẻ chưa vào Sổ không nói số đã xuống', not [r['ma'] for r in X.danh_sach()['ds'] if not r['viec'] and 'xuống' in r['ly']])
    T = X.T
    kt('làm lại vì giao diện không nhầm thợ với thô, rồi với rối', [bool(T.nguyen_nhan(v) == T.B.NGUYEN_NHAN[0][0]) for v in ('Thợ landing để sai phòng', 'Phải rời Quản trị', 'Báo lỗi rồi thôi', 'Khách gặp rắc rối', 'Bản đầu còn thô', 'Cảnh rối')] == [False, False, False, False, True, True])
    git, O.cau_truc.doc_git = O.cau_truc.doc_git, dict
    gia, O.cau_truc.doc = O.cau_truc.doc, lambda: ({'phep': [{'k': 'hay_loi', 'so': 0, 'ds': []}, {'k': 'dai', 'so': 2, 'ds': []}]}, False)
    kt('thiếu lịch sử Git thì chưa đo được, không coi là 0', set(O.ma_do({})) == {'dai'})
    O.cau_truc.doc_git, O.cau_truc.doc = git, gia
    c.execute("UPDATE yc_muc SET tt='loai' WHERE id=?", (kq['id'],))
    kt('việc đã loại trừ mà hết chứng cứ thì thôi, không nêu lại', 'sua-duong-hong' not in {r['ma'] for r in q.get(A)[1]['ds']})
    dem = c.execute('SELECT count(*) FROM yc_muc').fetchone()
    q.get(A)
    kt('mở xem không ghi thêm gì', dem == c.execute('SELECT count(*) FROM yc_muc').fetchone())
    kt('tệp giao diện tải được', q.get('/tt/js/de-xuat.js')[0] == 200)
