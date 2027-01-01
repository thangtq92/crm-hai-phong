"""Số và câu màn Duyệt việc cần để nói đúng: mất câu trả lời sau khi giao thì hỏi lại được, đang chờ phiên nào, câu dừng cũ không nhắc nút đã mất. Không gọi mạng."""
import types

from ns_chung import May
from yc_giao_khung import dung


def main(m):
    k = dung(m)
    kt, LUOT, c, uid, G, T, sach, them, lui, tot = (k[x] for x in ('kt', 'LUOT', 'c', 'uid', 'G', 'T', 'sach', 'them', 'lui', 'tot'))
    G._doc = lambda: {'dia_chi': 'https://vi-du/fire', 'khoa': 'x', 'luc': ''}
    nguoi = {'id': uid, 'vai_he_thong': 'chu', 'ten_dang_nhap': 'quyetthang', 'ai': ''}

    def hoi(ids, user=nguoi):
        try:
            return G.xem(types.SimpleNamespace(user=user, q={'ids': ids}, body={}))
        except G.Loi as e:
            return e.msg

    kq = lambda ids: (r.get('kq'), r.get('phien')) if isinstance(r := hoi(ids), dict) else r  # noqa: E731

    # ---------- Hỏi lại sau khi mất câu trả lời ----------
    sach(bat=False)
    them(90301, 'don: một')
    them(90302, 'don: hai')
    kt('hỏi lại: lệnh chưa tới CRM thì nói chưa giao', kq('90301,90302') == ('chua', ''), kq('90301,90302'))
    giua = []
    G._goi = lambda d, ma: giua.append(kq('90301,90302')) or tot(d, ma)
    link = G.giao(uid, [90301, 90302])['phien']
    kt('hỏi lại: lúc đang chờ Claude thì nói đang giao', giua == [('dang', '')], giua)
    kt('hỏi lại: đã giao thì có link phiên và số việc', hoi('90301,90302') == {'kq': 'da_giao', 'so': 2, 'phien': link}, hoi('90301,90302'))
    kt('hỏi lại không mở thêm phiên', len(LUOT) == 1, LUOT)

    def mat(*a):
        raise G.ChuaRo('Mạng đứt giữa chừng')
    them(90303, 'kho: ba')
    G._goi = mat
    try:
        G.giao(uid, [90303])
    except G.LoiGiao:
        pass
    kt('hỏi lại: Claude không trả lời thì nói chưa rõ', kq('90303') == ('chua_ro', ''), kq('90303'))
    G._giu.clear()  # CRM mở lại, bộ nhớ trống
    kt('hỏi lại: CRM vừa mở lại vẫn nhớ là chưa rõ', kq('90303') == ('chua_ro', ''), kq('90303'))
    them(90304, 'kho: bốn')

    def hong(*a):
        raise G.LoiGiao('Khóa hỏng', 'khoa_hong')
    G._goi = hong
    try:
        G.giao(uid, [90304])
    except G.LoiGiao:
        pass
    kt('hỏi lại: chắc chắn không mở được thì nói chưa giao', kq('90304') == ('chua', ''), kq('90304'))
    for xau in ('', 'a', '1,', '1,1', '-1', '1' * 30, ','.join(map(str, range(1, 200))), "1);DROP TABLE yc_muc"):
        kt(f'hỏi lại: danh sách hỏng bị từ chối ({xau[:12]})', isinstance(hoi(xau), str), hoi(xau))
    kt('hỏi lại: người không được giao việc thì không xem được', isinstance(hoi('90301', nguoi | {'ten_dang_nhap': 'khac', 'id': 999}), str))
    kt('không kèm danh sách: trả như cũ', set(G.xem(types.SimpleNamespace(user=nguoi, q={}, body={}))) == {'noi', 'doc', 'luc', 'duoi', 'chan'})
    a = m.nguoi('a').get('/tt/api/so-yeu-cau/giao-doi?ids=90301')
    kt('qua mạng, thành viên thường bị chặn', a[0] == 403, a)

    # ---------- Đang chờ phiên nào ----------
    sach(cung=1)
    them(90311, 'don: một')
    lui()
    phien = T.mot_lan()
    them(90312, 'kho: hai')
    lui()
    d = T.tinh_trang()
    kt('đủ số phiên cùng lúc: nêu phiên đang chờ, kèm link', [(x['phien'], x['ma']) for x in d.get('doi', [])] == [(phien, ['YC-90311'])] and d['cho'] == 1, d)
    T._doi(cung=3)
    d = T.tinh_trang()
    kt('còn chỗ, khác chỗ sửa: không nói là đang chờ', d.get('doi') == [], d)
    c.execute('DELETE FROM yc_muc WHERE id=90312')
    them(90313, 'don: ba')
    lui()
    d = T.tinh_trang()
    kt('trùng chỗ sửa với phiên đang chạy: nêu phiên đó', T.mot_lan() == '' and [x['ma'] for x in d.get('doi', [])] == [['YC-90311']], d)
    T._doi(ngay=1)
    d = T.tinh_trang()
    kt('đủ số phiên trong ngày: không đổ cho phiên cũ', d['hom_nay'] >= d['ngay'] and d.get('doi') == [], d)
    sach()
    kt('không có gì chờ thì trống', T.tinh_trang().get('doi') == [])

    # ---------- Câu dừng cũ ----------
    sach()
    them(90321, 'don: một')
    lui()
    G._goi = mat
    T.mot_lan()
    d = T.tinh_trang()
    kt('còn việc chưa rõ: câu dừng chỉ tới nút Đã thấy phiên', d['treo'] == ['YC-90321'] and 'bấm Đã thấy phiên' in d['dung']['ly'], d)
    luc = d['dung']['luc']
    G._giu.clear()
    G.da_giao(uid, [90321])
    d = T.tinh_trang()
    kt('bấm xong: câu dừng không nhắc nút đã mất, vẫn nói cách chạy tiếp', d['treo'] == [] and 'Đã thấy phiên' not in d['dung']['ly'] and 'Bật lại' in d['dung']['ly'] and d['dung']['luc'] == luc, d)
    sach()
    T.dung('Gói Claude hết lượt')
    kt('dừng vì lý do khác: câu giữ nguyên', T.tinh_trang()['dung']['ly'] == 'Gói Claude hết lượt', T.tinh_trang()['dung'])
    k['nen'].nha()
    c.close()


with May(0) as m:
    main(m)
