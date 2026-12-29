"""Kiểm Lịch sử duyệt lệnh: mỗi lần đổi ngăn ghi đúng người, ngăn trước, ngăn sau; bộ lọc, phân trang; dựng lại phần cũ từ nhật ký.
Chạy: python -X utf8 -B trung_tam/kiem/yc_lich_su_kiem.py"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import yc_duyet as Y, yc_lich_su as L, yc_sua as YS  # noqa: E402

D, M = '/tt/api/so-yeu-cau/duyet', '/tt/api/so-yeu-cau/muc'
LS = D + '/lich-su'


def muc(i, khoa, luc, tt='moi', doi='', boi=None, gui='', nguon='doc'):
    return {'id': i, 'khoa': khoa, 'nguon': nguon, 'luc': luc, 'tt': tt, 'doi': doi, 'doi_boi': boi, 'gui': gui}


with May(8758) as m:
    kt = m.kt
    # ---------- Dựng phần cũ ----------
    g = '2026-12-2'
    nk = [{'boi': b, 'chu': t, 'luc': g + luc} for b, t, luc in (
        (1, 'Chờ gọi Claude: YC-1, YC-2', '0T08:00:00'), (1, 'Mức Gấp: YC-1', '0T08:01:00'), (2, 'Lấy lệnh gửi Claude: YC-1', '0T09:00:00'), (1, 'Sửa YC-1, mức Cao', '0T10:00:00'),
        (1, 'Lưu tạm: YC-1', '0T11:00:00'), (1, 'Lưu tạm: YC-1', '0T11:30:00'), (1, 'Thêm YC-3, mức Thường', '1T08:00:00'), (1, 'Loại trừ: YC-3', '1T08:30:00'), (1, 'Xóa YC-4', '1T09:00:00'), (1, 'Tổng hợp yêu cầu: 5 mới, 1 không còn', '1T09:30:00'))]
    ds = L.dung_cu(nk, {1: muc(1, 'doc:a', g + '0T07:00:00', 'tam', g + '0T11:30:00', 1), 2: muc(2, 'doc:b', g + '0T07:00:00', 'gui', g + '0T08:00:01', 1, g + '0T12:00:00'),
                        3: muc(3, 'tay:c', g + '2T07:00:00', 'hang', g + '2T07:00:00', 1, nguon='tay'), 5: muc(5, 'doc:e', g + '0T07:00:00', 'loai', g + '0T13:00:00', 1)})
    gon = [(r[0], r[1], r[3], r[4], r[5], r[6][9:16]) for r in ds]
    kt('duyệt, gửi lấy đúng người, ngăn trước', gon[:3] == [('doc:a', 1, 'moi', 'hang', 1, '0T08:00'), ('doc:b', 2, 'moi', 'hang', 1, '0T08:00'), ('doc:a', 1, 'hang', 'gui', 2, '0T09:00')], gon)
    kt('sửa sau khi gửi thì không đoán ngăn trước; bấm lại cùng ngăn không thành hai lượt', [x for x in gon if x[3] == 'tam'] == [('doc:a', 1, '', 'tam', 1, '0T11:00')], gon)
    kt('mã dùng lại: việc cũ không gán cho mục mới', ('', 3, '', 'loai', 1, '1T08:30') in gon and ('tay:c', 3, '', 'hang', 1, '2T07:00') in gon, gon)
    kt('mục đã xóa hẳn vẫn còn lượt xóa', ('', 4, '', 'xoa', 1, '1T09:00') in gon, gon)
    kt('dấu trên mục mà nhật ký không có thì bù vào, không tên thì để trống', ('doc:b', 2, 'hang', 'gui', None, '0T12:00') in gon and ('doc:e', 5, '', 'loai', 1, '0T13:00') in gon and len(gon) == 9, gon)
    kt('đọc được cả tên ngăn cũ và tên mới', L._doc_nhat_ky('Chờ gọi Claude: YC-7') == L._doc_nhat_ky('Chờ đội nhận: YC-7') == ('hang', [7]))
    kt('nhật ký bị cắt thì bỏ mã cuối', L._doc_nhat_ky(('Loại trừ: ' + ', '.join(f'YC-{i}' for i in range(1000, 1300)))[:1000])[1][-1] == 1000 + len(('Loại trừ: ' + ', '.join(f'YC-{i}' for i in range(1000, 1300)))[:1000].rsplit(',', 1)[0].split(',')) - 1)

    # ---------- Quyền ----------
    chu = m.nguoi('chu')
    kt('người khác không xem được', [n.get(LS)[0] for n in (m.nguoi('a'), chu)] == [403, 403])
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    ls = lambda s='': q.get(LS + '?moi=100' + s)[1]  # noqa: E731
    d = ls()
    kt('chưa có gì thì trống, không ghi chú phần cũ', d['tong'] == 0 and d['ds'] == [] and d['co_cu'] is False and d['tu_luc'], d)

    # ---------- Ghi từng lần ----------
    v = lambda **k: q.post(M, k)  # noqa: E731
    dat = lambda ids, tt: q.post(D, {'viec': 'dat', 'ids': ids, 'tt': tt})  # noqa: E731
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,luc) VALUES(900001,'doc:x','doc','Đổi màu nút Lưu','2026-12-20T08:00:00')")
    x = 900001
    t = v(viec='them', hoi='Thêm ô lọc ngày', uu=3, tt='moi')[1]['id']
    dat([x, t], 'hang')
    dat([x], 'hang')
    q.post(D, {'viec': 'gui', 'ids': [x, t]})
    q.post(D, {'viec': 'gui', 'ids': [t]})
    v(viec='uu', ids=[t], uu=1)
    v(viec='sua', id=t, hoi='Thêm ô lọc tháng', uu=1)
    d = ls()
    di = [(r['ma'], r['tu'], r['den']) for r in d['ds']][::-1]
    T, X = f'YC-{t}', f'YC-{x}'
    kt('đủ từng lượt, đúng ngăn trước, ngăn sau; bấm lại cùng ngăn, đổi mức thì không ghi', sorted(di) == sorted([(T, '', 'moi'), (X, 'moi', 'hang'), (T, 'moi', 'hang'), (X, 'hang', 'gui'), (T, 'hang', 'gui'), (T, 'gui', 'gui'), (T, 'gui', 'hang')]), di)
    kt('có tên người, câu chữ hiện nay, chưa xóa', all(r['boi_ten'] and r['boi'] and not r['cu'] and r['con'] for r in d['ds']) and {r['hoi'] for r in d['ds']} == {'Đổi màu nút Lưu', 'Thêm ô lọc tháng'}, d['ds'][:2])
    kt('lần bấm hỏng không để lại lượt', dat([x, 999999], 'loai')[0] == 400 and ls()['tong'] == 7)

    # ---------- Lọc ----------
    kt('số trên ngăn khớp và không đổi khi chọn ngăn', d['dem'] == ls('&ngan=gui')['dem'] and ls('&ngan=gui')['tong'] == d['dem']['gui'] == 3 and sum(d['dem'].values()) == d['tong'], d['dem'])
    kt('lọc từ ngăn, nơi yêu cầu, người', (ls('&tu_ngan=gui')['tong'], ls('&nguon=doc')['tong'], ls(f"&nguoi={d['nguoi'][0]['id']}")['tong'], ls('&nguoi=999999')['tong']) == (2, 2, 7, 0))
    kt('tìm không dấu trong câu, tìm theo mã', (ls('&tim=mau+nut')['tong'], ls(f'&tim=yc-{t}')['tong'], ls('&tim=khong-co')['tong']) == (2, 5, 0))
    nay = d['ds'][0]['luc'][:10]
    kt('lọc ngày tính cả ngày cuối', (ls(f'&tu={nay}&den={nay}')['tong'], ls('&den=2026-01-01')['tong']) == (7, 0))
    trang = [q.get(LS + f'?moi=3&trang={i}')[1]['ds'] for i in (1, 2, 3)]
    kt('phân trang đủ, đúng thứ tự', [len(p) for p in trang] == [3, 3, 1] and sum(trang, []) == d['ds'])
    kt('tham số sai báo 400', [q.get(LS + s)[0] for s in ('?ngan=la', '?tu_ngan=la', '?nguon=la', '?nguoi=x', '?tu=2026-13-40', '?den=x', '?moi=101', '?trang=0')] == [400] * 8)

    # ---------- Xóa, xong ----------
    v(viec='xoa', ids=[x, t])
    d = ls()
    kt('xóa rồi thì còn lượt, không còn câu chữ', d['dem']['xoa'] == 2 and d['tong'] == 9 and all(not r['con'] and r['hoi'] == '' for r in d['ds']), d['ds'][:3])
    Y.nen.DB_PATH = os.path.join(m.tam, 'trung-tam', 'crm.db')
    n = YS.them(1, 'Việc sẽ xong', 3, 'hang')['id']
    L._xong = lambda: [[n, '2099-01-01T08:00'], [x, '2099-01-01T08:00']]
    kq = L.danh_sach({k: '' for k in ('tu', 'den', 'ngan', 'tu_ngan', 'nguoi', 'nguon', 'tim')}, 1, 5)
    kt('sổ ghi xong thì thành một lượt, không có người bấm; mục đã xóa thì không', kq['dem']['xong'] == 1 and (kq['ds'][0]['ma'], kq['ds'][0]['tu'], kq['ds'][0]['den'], kq['ds'][0]['boi_ten']) == (f'YC-{n}', 'hang', 'xong', None), kq['ds'][:2])

    # ---------- Nâng từ bản trước ----------
    c.execute('DELETE FROM yc_ls')
    c.execute("DELETE FROM rieng WHERE khoa='yc_ls_tu'")
    L.khoi_tao()
    d1 = ls()
    L.khoi_tao()
    kt('nâng bản: dựng lại từ nhật ký thật, có tên người, chỉ một lần', d1['co_cu'] and d1['dem']['gui'] >= 3 and d1['dem']['xoa'] == 2 and d1['nguoi'] and ls()['tong'] == d1['tong'], d1['dem'])
    c.close()
