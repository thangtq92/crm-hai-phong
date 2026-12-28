"""Khách thuê: khách mẫu tách hẳn khách thật, lọc và đếm danh sách, gợi ý theo lĩnh vực, mô hình, hàng mẫu theo ngành.
Chạy: python -X utf8 -B trung_tam/kiem/khach_mau_kiem.py. Mọi thứ nằm trong thư mục tạm."""
import datetime as dt
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from ns_chung import May  # noqa: E402
from trung_tam import goi_ban, hang_mau, khach_mau, linh_vuc, mo_hinh, tinh_nang  # noqa: E402

D = '/tt/api/khach-thue'
ngay = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()  # noqa: E731

with May(8791) as m:
    kt, chu = m.kt, m.nguoi('chu')
    tep = os.path.join(m.tam, 'trung-tam', 'crm.db')

    def sql(s, *a):
        c = sqlite3.connect(tep, timeout=20)
        try:
            kq = c.execute(s, a).fetchall()
            c.commit()
            return kq
        finally:
            c.close()

    lay = lambda **q: chu.get(D + '?' + '&'.join(f'{k}={v}' for k, v in q.items()))[1]  # noqa: E731
    for i, (ma, con, lv, mh) in enumerate((('that-mot', 3, 'thuc_pham', 'online'), ('that-hai', -2, 'thoi_trang', ''), ('that-ba', 90, 'thuc_pham', 'chuoi'))):
        sql('INSERT INTO khach_thue(ma,ten,mien,goi,so_nguoi,het_han,linh_vuc,mo_hinh,tao) VALUES(?,?,?,?,?,?,?,?,?)', ma, f'Công ty {ma}', f'{ma}.haiphongglobal.com', 'co_ban', 5, ngay(con), lv, mh, ngay(0))
    that = sql('SELECT * FROM khach_thue ORDER BY id')
    noi_yc = os.path.join(os.path.dirname(m.tam), 'khach', 'yeu-cau')
    co_yc = lambda: sorted(os.listdir(noi_yc)) if os.path.isdir(noi_yc) else []  # noqa: E731
    yc = co_yc()

    # Danh sách thật: lọc, đếm
    r = lay()
    kt('sắp hết hạn trước, chưa có khách mẫu nào', [k['ma'] for k in r['ds']] == ['that-hai', 'that-mot', 'that-ba'] and not r['mau'] and not lay(mau=1)['co'], r['ds'])
    kt('đếm đúng từng ô', (r['dem']['tat'], r['dem']['han'], r['dem']['qua'], r['dem']['chay']) == (3, 1, 1, 0), r['dem'])
    q = lay(loc='qua')
    kt('bấm ô thì lọc danh sách, số trên ô giữ nguyên', [k['ma'] for k in q['ds']] == ['that-hai'] and q['tong'] == 1 and q['dem'] == r['dem'], q)
    kt('lọc theo lĩnh vực, mô hình', len(lay(linh_vuc='thuc_pham')['ds']) == 2 and [k['ma'] for k in lay(mo_hinh='chuoi')['ds']] == ['that-ba'])
    kt('lọc lạ thì báo', all(chu.get(f'{D}?{x}')[0] == 400 for x in ('loc=la', 'linh_vuc=la', 'mo_hinh=la', 'trang=a')))

    # Khách mẫu
    kt('chỉ Chủ hệ thống', all(m.nguoi(t).post(D + '/mau/' + v)[0] == 403 and m.nguoi(t).get(D + '?mau=1')[0] == 403 for t in ('hr', 'gd', 'a') for v in ('tao', 'xoa', 'sua', 'viec')))
    kt('thêm bộ mẫu một lần', chu.post(D + '/mau/tao')[1].get('so') == len(khach_mau.DS) and chu.post(D + '/mau/tao')[0] == 409)
    r = lay(mau=1)
    ds = {k['ma']: k for k in r['ds']}
    kt('mọi khách mẫu ghi rõ là mẫu, tên miền không có thật', len(ds) == len(khach_mau.DS) and all(k['ten'].endswith('(mẫu)') and k['mien'].endswith('.example') for k in ds.values()))
    kt('đủ mọi lĩnh vực, mô hình, tình trạng', {k['linh_vuc'] for k in ds.values()} == set(linh_vuc.DS) and {k['mo_hinh'] for k in ds.values()} == set(mo_hinh.DS) and {k['tt'] for k in ds.values()} == {'chay', 'khoa', 'dung', 'hong'})
    kt('ô nào cũng có khách để xem', all(r['dem'][o] for o in ('chay', 'xem', 'han', 'qua', 'byte')), r['dem'])
    kt('khách cần xem có câu nói rõ', 'kích hoạt' in ds['mau-dao-tao']['can'][0] and 'sao lưu' in ds['mau-spa']['can'][0] and ds['mau-may-moc']['can'] and not ds['mau-thoi-trang']['can'])
    s = json.dumps(lay(), ensure_ascii=False)
    kt('danh sách thật không lẫn khách mẫu, số đếm không đổi', '(mẫu)' not in s and json.loads(s)['dem']['tat'] == 3)
    k = ds['mau-tra']
    chung = {'id': k['id'], 'goi': k['goi'], 'so_nguoi': 40, 'het_han': ngay(200), 'linh_vuc': 'thuc_pham', 'mo_hinh': 'chuoi'}
    kt('sửa khách mẫu, bỏ chữ mẫu cũng không mất', chu.post(D + '/mau/sua', chung | {'ten': 'Đổi tên'})[0] == 200 and next(x for x in lay(mau=1)['ds'] if x['id'] == k['id'])['ten'] == 'Đổi tên (mẫu)')
    kt('tên dài nhất vẫn còn chữ mẫu', chu.post(D + '/mau/sua', chung | {'ten': 'A' * 40})[0] == 200 and next(x for x in lay(mau=1)['ds'] if x['id'] == k['id'])['ten'].endswith('A (mẫu)'))
    kt('sửa sai thì báo', all(chu.post(D + '/mau/sua', chung | {'ten': 'Thử'} | o)[0] == 400 for o in ({'mo_hinh': 'la'}, {'mo_hinh': 5}, {'so_nguoi': 0}, {'ten': ''}, {'ten': '(mẫu)'})))
    v = lambda ma, viec: chu.post(D + '/mau/viec', {'id': ds[ma]['id'], 'viec': viec})[0]  # noqa: E731
    kt('khóa, mở, sao lưu, khởi tạo lại', [v('mau-tra', 'khoa'), v('mau-tra', 'khoa'), v('mau-tra', 'mo'), v('mau-spa', 'sao'), v('mau-may-moc', 'lam_lai'), v('mau-tra', 'xoa')] == [200, 400, 200, 200, 200, 400])
    x = {k['ma']: k for k in lay(mau=1)['ds']}
    kt('thao tác đổi đúng dòng mẫu', x['mau-tra']['tt'] == 'chay' and not x['mau-spa']['can'] and x['mau-may-moc']['tt'] == 'chay' and not x['mau-may-moc']['loi'])
    kt('không gửi gì sang máy chủ, khách thật y nguyên', co_yc() == yc and sql('SELECT * FROM khach_thue ORDER BY id') == that)
    kt('xóa hết một lần, khách thật còn đủ', chu.post(D + '/mau/xoa')[1]['so'] == len(ds) and not lay(mau=1)['co'] and sql('SELECT * FROM khach_thue ORDER BY id') == that and co_yc() == yc)
    kt('xóa lúc đã trống không báo lỗi, thêm lại được', chu.post(D + '/mau/xoa')[1]['so'] == 0 and chu.post(D + '/mau/tao')[0] == 200)
    kt('nhật ký có việc thêm, xóa', {'Thêm khách thuê mẫu', 'Xóa hết khách thuê mẫu'} <= {r_[0] for r_ in sql('SELECT viec FROM nhat_ky')})

    # Gợi ý
    kt('gợi ý chỉ dùng tính năng có thật, đủ phần đi kèm', all(set(v_[2]) == set(mo_hinh.goi_y('', k_)) for k_, v_ in mo_hinh.DS.items()) and all(set(t) <= set(tinh_nang.DS) for t in mo_hinh.THEM.values()) and set(mo_hinh.THEM) <= set(linh_vuc.DS))
    kt('lĩnh vực cộng thêm vào mô hình', 'media' in mo_hinh.goi_y('thoi_trang', 'cua_hang') and 'media' not in mo_hinh.goi_y('', 'cua_hang') and mo_hinh.goi_y('khac', '') == {})
    kt('mọi cách ghép đều có một gói đủ', all(any(set(mo_hinh.goi_y(a, b)) <= set(g[4]) for g in goi_ban.GIEO if g[0] != 'dung_thu') for a in linh_vuc.DS for b in mo_hinh.DS))
    kt('gói gieo sẵn không bị đổi, giá để trống', [(g['ma'], g['gia'], g['so_nguoi'], g['so_du_an']) for g in chu.get(D + '/goi')[1]['ds']] == [(g[0], '', g[2], g[3]) for g in goi_ban.GIEO])
    kt('lĩnh vực nào cũng có hàng mẫu, trừ Khác', set(hang_mau.DS) == set(linh_vuc.DS) - {'khac'} and all(3 <= len(h) <= 9 for h in hang_mau.DS.values()))
