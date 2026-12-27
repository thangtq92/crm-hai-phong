"""Kiểm Gửi tin, giao việc, trả lời ngay trên tin, bảng theo dõi. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/gui_giao_kiem.py"""
import datetime as dt
import os
import sqlite3
import sys
import time

os.environ['HP_TB_NHIP'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402

T, G = '/tt/api/', '/tt/api/gui-tb'
with May(0) as m:
    kt = m.kt
    NAY = dt.date.today()
    m.gio(NAY.isoformat() + 'T07:00:00')
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in dict(chu=chu, hr=hr, gd=gd, tn=tn, a=a, b=b, c=c, la=la).items()}
    ng = lambda n: (NAY + dt.timedelta(days=n)).isoformat()  # noqa: E731

    def sql(lenh, *ts):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
        try:
            return d.execute(lenh, ts).fetchall()
        finally:
            d.close()

    def tin(u, loai=''):
        return [i for i in u.get(T + 'tb?loc=chua&moi=100')[1]['ds'] if not loai or i['loai'] == loai]

    def doi(fn, cho=12):
        het = time.time() + cho
        while time.time() < het:
            if kq := fn():
                return kq
            time.sleep(.3)
        return fn()

    def giao(u, chon, tieu='Gọi lại 40 khách cũ', **k):
        return u.post(G, {'kieu': 'viec', 'pham_vi': 'nguoi', 'chon': [I[i] for i in chon], 'tieu': tieu, 'xong_khi': 'Đủ 40 cuộc có ghi chú', 'han': ng(2), **k})
    dong = lambda u, q='': u.get(G + '/theo-doi?moi=100' + q)[1]  # noqa: E731
    # ---------- Quyền ----------
    kt('nhân viên, trưởng phòng không vào được màn gửi', [u.get(d)[0] for u in (a, tn, la) for d in (G, G + '/theo-doi')] == [403] * 6)
    kt('nhân viên không gửi, giao, nhắc, lưu mẫu được', [a.post(G + d, {})[0] for d in ('', '/nhac', '/mau', '/huy')] == [403] * 4)
    kt('Nhân sự không quản lý ai thì không giao việc được', giao(hr, ['a'])[0] == 403)
    kt('màn cho biết giao được cho ai', gd.get(G)[1]['giao'] == sorted(v for k, v in I.items() if k != 'gd') and hr.get(G)[1]['giao'] == [])
    # ---------- Giao cho nhiều người ----------
    r = giao(gd, ['a', 'b', 'c'], uu=True, muc='gap')
    kt('một lần giao, mỗi người một việc riêng', r == (200, {'nguoi': 3, 'ha': 0, 'bo': 0}) and sql('SELECT COUNT(*),COUNT(DISTINCT ai),MIN(giao) FROM giao_viec') == [(3, 3, I['gd'])], r)
    kt('bấm đúp chỉ giao một', giao(gd, ['a', 'b', 'c'], uu=True)[0] == 409)
    t = tin(a, 'viec_moi')
    kt('người làm thấy việc kèm nút ngay trên tin', len(t) == 1 and t[0]['muc'] == 'gap' and t[0]['viec']['lam'] == ['nhan', 'hoi', 'lui'] and 'khoa' not in t[0], t)
    for ten, k in (('hạn đã qua', {'han': ng(-1)}), ('thiếu thế nào là xong', {'xong_khi': ''}), ('hạn bậy', {'han': 'x'}), ('mức bậy', {'muc': 'xx'}), ('lặp bậy', {'lap': 'gio'}), ('link lạ', {'link': 'javascript:alert(1)'})):
        kt('từ chối ' + ten, giao(gd, ['a'], 'Việc sai ' + ten, **k)[0] == 400)
    for i in (1, 2):
        giao(gd, ['b'], f'Ưu tiên {i}', uu=True)
    r = giao(gd, ['b', 'c'], 'Ưu tiên thứ tư', uu=True)
    kt('đủ 3 việc ưu tiên trong tuần thì nhận ở mức bình thường, có báo', r[1]['ha'] == 1 and sql("SELECT ai,uu FROM giao_viec WHERE ten='Ưu tiên thứ tư' ORDER BY ai") == [(I['b'], 0), (I['c'], 1)], r)
    # ---------- Mốc nhận, xem, xử lý ----------
    d = {(i['ai'], i['tieu']): i for i in dong(gd)['ds']}
    k = 'Gọi lại 40 khách cũ'
    kt('người mở danh sách là đã xem, người chưa mở máy là chưa nhận', (d[I['a'], k]['muc'], d[I['c'], k]['muc'], d[I['b'], k]['muc']) == ('xem', 'cho', 'cho'), d)
    c.get(T + 'tb/dem')
    kt('chuông vừa hỏi thì là đã nhận', next(i for i in dong(gd)['ds'] if (i['ai'], i['tieu']) == (I['c'], k))['muc'] == 'nhan')
    va = t[0]['viec']['id']
    a.post(T + 'viec/buoc', {'id': va, 'viec': 'nhan'})
    x = next(i for i in dong(gd)['ds'] if i['viec'] == va)
    kt('nhận việc thì đang làm, có giờ', x['muc'] == 'lam' and x['lam_luc'] and x['nguoi_gui'] == 'Người gd', x)
    D = dong(gd)
    kt('ô số cộng đúng bằng số dòng, bằng tổng theo người, theo phòng', D['tong']['tong'] == D['dem'] == len(D['ds']) == sum(D['tong'][i] for i in ('cho', 'nhan', 'xem', 'lam', 'xong')) == sum(i['tong'] for i in D['nguoi']) == sum(i['tong'] for i in D['phong']), D['tong'])
    for q in ('cho', 'nhan', 'xem', 'lam', 'xong'):
        kt('lọc mức ' + q, dong(gd, '&muc=' + q)['dem'] == D['tong'][q])
    kt('lọc theo người, theo phòng, theo loại', dong(gd, f"&ai={I['a']}")['dem'] == 1 and dong(gd, '&kieu=tin')['dem'] == 0 and {i['ai'] for i in dong(gd, f"&phong={next(p['id'] for p in D['cac_phong'] if p['ten'] == 'Marketing')}")['ds']} == {I['c']})
    kt('ngày khác thì trống, ngày bậy bị từ chối', dong(gd, f'&tu={ng(-9)}&den={ng(-8)}')['dem'] == 0 and gd.get(G + '/theo-doi?tu=xx')[0] == 400 and gd.get(G + "/theo-doi?ai=1'%20OR%201=1--")[0] == 400)
    # ---------- Hỏi lại, trả lời ----------
    kt('hỏi lại về việc', a.post(T + 'tb/hoi', {'viec': va, 'nd': 'Danh sách khách ở đâu?'})[0] == 200)
    h = tin(gd, 'hoi_dap')
    kt('người giao nhận câu hỏi, trả lời được ngay trên tin', len(h) == 1 and h[0]['hoi'] and next(i for i in dong(gd)['ds'] if i['viec'] == va)['hoi'] == 1, h)
    kt('người khác không trả lời thay, không hỏi việc của người khác', chu.post(T + 'tb/tra-loi', {'id': h[0]['hoi'], 'nd': 'x'})[0] == 404 and b.post(T + 'tb/hoi', {'viec': va, 'nd': 'cho hỏi'})[0] == 404)
    kt('trả lời', gd.post(T + 'tb/tra-loi', {'id': h[0]['hoi'], 'nd': 'Ở màn Khách'})[0] == 200 and 'Ở màn Khách' in str(tin(a, 'hoi_dap')) and not tin(gd, 'hoi_dap'))
    kt('chỉ trả lời một lần', gd.post(T + 'tb/tra-loi', {'id': h[0]['hoi'], 'nd': 'lần hai'})[0] == 409)
    # ---------- Xin lùi hạn ----------
    kt('xin lùi phải có lý do, sau hạn cũ', a.post(T + 'viec/lui', {'viec': va, 'han': ng(4)})[0] == 400 and a.post(T + 'viec/lui', {'viec': va, 'han': ng(1), 'ly_do': 'bận việc'})[0] == 400)
    kt('xin lùi', a.post(T + 'viec/lui', {'viec': va, 'han': ng(4), 'ly_do': 'Chờ danh sách'})[0] == 200 and a.post(T + 'viec/lui', {'viec': va, 'han': ng(5), 'ly_do': 'Chờ thêm'})[0] == 200)
    h = tin(gd, 'hoi_dap')
    lui = h[0]['viec']['lui']
    kt('xin lại thì chỉ còn lần sau', len(h) == 1 and lui['han'] == ng(5) and h[0]['viec']['lam'] == ['lui_duoc', 'lui_khong'], h)
    kt('người làm không tự duyệt lùi hạn, người ngoài cũng không', [u.post(T + 'viec/lui-duyet', {'id': lui['id'], 'dong_y': True})[0] for u in (a, b, c, hr)] == [404] * 4)
    kt('đồng ý thì đổi hạn, báo người làm', gd.post(T + 'viec/lui-duyet', {'id': lui['id'], 'dong_y': True})[0] == 200 and sql('SELECT han FROM giao_viec WHERE id=?', va) == [(ng(5),)] and 'Đã lùi hạn' in str(tin(a, 'hoi_dap')) and not tin(gd, 'hoi_dap'))
    kt('không duyệt hai lần', gd.post(T + 'viec/lui-duyet', {'id': lui['id'], 'dong_y': False})[0] == 409)
    v = a.get(T + f'viec/mot?id={va}')[1]
    kt('mọi bước đều có trong lịch sử', [i['viec'] for i in v['buoc']][::-1] == ['giao', 'nhan', 'hoi', 'dap', 'xin_lui', 'xin_lui', 'lui_duoc'] and v['nhanh']['lam'] == ['xong', 'hoi', 'lui'], v)
    a.post(T + 'viec/buoc', {'id': va, 'viec': 'xong', 'ly_do': 'Xong 40'})
    kt('đã gửi duyệt thì thôi xin lùi', a.post(T + 'viec/lui', {'viec': va, 'han': ng(9), 'ly_do': 'muộn rồi'})[0] == 409)
    gd.post(T + 'viec/buoc', {'id': va, 'viec': 'duyet'})
    D = dong(gd)
    kt('duyệt xong, đúng hạn được đếm', D['tong']['xong'] == 1 and next(i for i in D['nguoi'] if i['id'] == I['a'])['dung_han'] == 1, D['nguoi'])
    # ---------- Nhắc ----------
    kt('nhắc đúng dòng đã chọn, không nhắc dồn', gd.post(G + '/nhac', {'dong': [i['id'] for i in D['ds'] if i['ai'] == I['c'] and i['tieu'] == k]})[1] == {'nguoi': 1} and 'Người gd nhắc' in str(tin(c, 'viec_han')))
    kt('không nhắc được dòng của người khác', hr.post(G + '/nhac', {'dong': [i['id'] for i in D['ds']]})[0] == 400 and [gd.post(G + '/nhac', {'dong': i})[0] for i in ([], ['1'], 'x', [1] * 201)] == [400] * 4)
    # ---------- Tin thường ----------
    hr.post(G, {'pham_vi': 'cong-ty', 'tieu': 'Nộp bảng công', 'muc': 'gap'})
    i = tin(a, 'cong_ty')[0]
    kt('tin gửi có nút hỏi lại, câu hỏi về đúng người gửi', i['hoi_lai'] and a.post(T + 'tb/hoi', {'tin': i['id'], 'nd': 'Nộp ở đâu?'})[0] == 200 and tin(hr, 'hoi_dap') and not tin(gd, 'hoi_dap'))
    kt('không hỏi qua tin của người khác', b.post(T + 'tb/hoi', {'tin': i['id'], 'nd': 'xin chào'})[0] == 404)
    kt('Giám đốc không thấy tin do Nhân sự gửi, Chủ thấy hết', dong(gd, '&kieu=tin')['dem'] == 0 and dong(chu, '&kieu=tin')['dem'] == 7 and dong(hr)['dem'] == 7)
    sql("UPDATE tb_ban_tin SET gui_luc=? WHERE tieu='Nộp bảng công'", (dt.datetime.now() - dt.timedelta(minutes=40)).isoformat(timespec='seconds'))
    if (dt.datetime.now() - dt.timedelta(minutes=41)).date() == NAY:
        kt('tin gấp quá 30 phút: tự nhắc, báo người gửi một lần', doi(lambda: tin(hr, 'gui_cham')) and 'Còn 5 người' in str(tin(hr, 'gui_cham')) and not [i for i in tin(a, 'cong_ty') if 'tự nhắc' in i['noi']], tin(hr, 'gui_cham'))
    # ---------- Phiên đăng nhập ----------
    het = lambda: sql('SELECT het_han FROM phien WHERE tai_khoan_id=?', I['la'])[0][0]  # noqa: E731
    gan = (dt.datetime.now() + dt.timedelta(minutes=20)).isoformat(timespec='seconds')
    sql('UPDATE phien SET het_han=? WHERE tai_khoan_id=?', gan, I['la'])
    la.get(T + 'tb/dem?an=1')
    kt('chuông của thẻ đang ẩn không kéo dài phiên', het() == gan)
    la.get(T + 'tb/dem')
    kt('đang dùng thì vẫn gia hạn', het() > gan)
    # ---------- Hẹn, lặp ----------
    mai = (dt.datetime.now() + dt.timedelta(days=1)).strftime('%Y-%m-%dT08:00')
    kt('hẹn giao việc lặp mỗi tuần', giao(gd, ['c'], 'Báo cáo tuần', hen=mai, lap='tuan', han=ng(3))[0] == 200 and 'Báo cáo tuần' not in str(tin(c)))
    cu = (dt.datetime.now() - dt.timedelta(minutes=2)).strftime('%Y-%m-%dT%H:%M')
    sql("UPDATE tb_ban_tin SET hen=? WHERE tieu='Báo cáo tuần'", cu)
    kt('tới giờ thì giao, hạn tính từ ngày gửi', doi(lambda: sql("SELECT han FROM giao_viec WHERE ten='Báo cáo tuần'")) == [(ng(2),)])
    hen = sql("SELECT hen FROM tb_ban_tin WHERE tieu='Báo cáo tuần' AND gui_luc=''")
    kt('hẹn sẵn đúng một lần sau, cách bảy ngày', hen == [((dt.datetime.fromisoformat(cu) + dt.timedelta(days=7)).isoformat(timespec='minutes'),)], hen)
    # ---------- Mẫu ----------
    kt('lưu mẫu, cùng tên thì thay', [gd.post(G + '/mau', {'ten': 'Họp tuần', 'tieu': i, 'kieu': 'tin'})[0] for i in ('Họp 1', 'Họp 2')] == [200, 200] and [i['tieu'] for i in gd.get(G)[1]['mau']] == ['Họp 2'] and hr.get(G)[1]['mau'] == [])
    id_ = gd.get(G)[1]['mau'][0]['id']
    hr.post(G + '/mau', {'id': id_, 'xoa': True})
    kt('không xóa được mẫu của người khác', len(gd.get(G)[1]['mau']) == 1 and gd.post(G + '/mau', {'id': id_, 'xoa': True})[0] == 200 and not gd.get(G)[1]['mau'])
    # ---------- Hỏi dồn ----------
    ma = [a.post(T + 'tb/hoi', {'tin': i['id'], 'nd': f'câu {n}'})[0] for n in range(20)]
    kt('hỏi dồn thì bị chặn', 429 in ma, ma)
