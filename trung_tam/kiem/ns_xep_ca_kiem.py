"""Bài kiểm Gợi ý xếp ca: luật thừa thiếu, quyền xem, chỉ đọc. Dự án giả trả số đếm. Chạy: python -X utf8 -B trung_tam/kiem/ns_xep_ca_kiem.py"""
import hashlib
import json
import os
import sqlite3
import sys

from ns_chung import GOC, May

DAY = os.path.dirname(os.path.abspath(__file__))
X = '/tt/api/ns/xep-ca'
GIA = f"""import json, os, sys
sys.path.insert(0, {DAY!r})
import du_an_gia as g
T = os.path.join(os.path.dirname(os.environ['CRM_DB']), 'gio-nhan.json')
cu = g.H.lam
def lam(self, than):
    o = self.ai()
    if o and o.get('nb') and self.path == '/noi-bo/gio-nhan':
        if not os.path.exists(T):
            return self.json({{'loi': 'Không có'}}, 404)
        with open(T, encoding='utf-8') as f:
            return self.json(json.load(f))
    return cu(self, than)
g.H.lam = lam
s = g.ThreadingHTTPServer(('127.0.0.1', int(os.environ['CRM_PORT'])), g.H)
s.daemon_threads = True
s.serve_forever()
"""
DU_AN = (('mot', 'Dự án Một', True), ('hai', 'Dự án Hai', True), ('ba', 'Dự án Ba', True), ('khong', 'Dự án không nối tin', False))
CHUNG = {'co': True, 'tuan': 8, 'tuan_it': 4, 'phut_lau': 15, 'page_loi': 0}


def so(o, nguoi, **k):
    return CHUNG | {'tu': '2026-10-27', 'den': '2026-12-21', 'bo': 12, 'o': o, 'nguoi': nguoi} | k


class MayCa(May):
    def gio(self, s):  # chạy lần đầu trước khi máy chủ mở: đặt sẵn các dự án
        super().gio(s)
        os.environ['HP_MAY_DU_AN'] = tep = os.path.join(self.tam, 'gia.py')
        with open(tep, 'w', encoding='utf-8') as f:
            f.write(GIA)
        for ma, ten, chat in DU_AN:
            t = os.path.join(self.tam, 'du_an', ma)
            if not os.path.exists(t):
                os.makedirs(t)
                with open(os.path.join(t, 'du_an.json'), 'w', encoding='utf-8') as f:
                    json.dump({'ma': ma, 'ten': ten, 'ket_noi': {'chat': {}} if chat else {}}, f)

    def ghi_so(self, ma, d):
        os.makedirs(os.path.join(self.tam, ma), exist_ok=True)
        with open(os.path.join(self.tam, ma, 'gio-nhan.json'), 'w', encoding='utf-8') as f:
            json.dump(d, f)

    def crm(self, lenh, *a):
        c = sqlite3.connect(os.path.join(self.tam, 'trung-tam', 'crm.db'), timeout=10)
        try:
            kq = c.execute(lenh, a).fetchall()
            c.commit()
            return kq
        finally:
            c.close()

    def vao(self, ten, ma, nguoi_id):
        """Cho tài khoản vào dự án, là người nguoi_id bên đó."""
        self.crm("INSERT OR REPLACE INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) SELECT t.id,d.id,? FROM tai_khoan t,du_an d WHERE t.ten_dang_nhap=? AND d.ma=?", nguoi_id, ten, ma)

    def dau_ns(self):
        """Dấu của mọi dòng trong kho Nhân sự."""
        c = self.db()
        try:
            return hashlib.sha256('\n'.join(c.iterdump()).encode()).hexdigest()
        finally:
            c.close()


def luat(kt):
    sys.path.insert(0, GOC)
    from trung_tam import ns_xep_ca as C
    ca = lambda **k: {'lich': {'1': {'vao': '08:30', 'ra': '17:30', 'nghi_tu': '12:00', 'nghi_den': '13:30', 'cong': 1} | k}}  # noqa: E731
    t = C.so_truc([ca(), ca()])
    kt('số người trực: nửa giờ tính nửa người, nghỉ trưa không tính', (t[1, 8], t[1, 9], t.get((1, 12)), t[1, 13], t[1, 17], t.get((1, 18))) == (1, 2, None, 1, 1, None), t)
    kt('ca liền buổi, không nghỉ trưa', C.so_truc([ca(nghi_tu='', nghi_den='')])[1, 12] == 1)
    kt('chưa ai có ca thì không gợi ý gì', C.so_sanh([[1, 9, 50, 0, 0]], [])['goi_y'] == [])
    kt('mức chung chỉ tính giờ có người trực', C.muc_chung({(1, 9): 20, (1, 22): 99}, {(1, 9): 2, (1, 10): 2}) == 5)
    kt('chưa có ai trực mà khách nhắn đủ nhiều thì cần người', C.xet(3, 0, 10, 0, 0) == ('thieu', 1) and C.xet(24, 0, 10, 0, 0) == ('thieu', 2) and C.xet(2.5, 0, 10, 0, 0) == ('', 0))
    kt('lệch dưới một người thì thôi', C.xet(29, 2, 10, 0, 0) == ('', 0) and C.xet(30, 2, 10, 0, 0) == ('thieu', 1) and C.xet(11, 2, 10, 0, 0) == ('', 0))
    kt('thừa: luôn để lại một người, kể cả giờ không có tin', C.xet(0, 3, 10, 0, 0) == ('thua', 2) and C.xet(0, 1, 10, 0, 0) == ('', 0))
    kt('khách đang phải chờ lâu thì không nói là thừa', C.xet(5, 3, 10, 10, 2) == ('', 0) and C.xet(5, 3, 10, 10, 1) == ('thua', 2))
    r = C.so_sanh([[1, 9, 2, 3, 0], [1, 20, 4, 4, 0], [1, 21, 2, 2, 0]], [ca()] * 3)
    kt('khách nhắn quá ít: nói rõ, không đòi thêm cả trăm người, không bảo thừa; giờ chưa ai trực vẫn nêu một người', r.get('it_tin') is True and [(x['loai'], x['trong'], x['tu'], x['den'], x['nguoi']) for x in r['goi_y']] == [('thieu', True, 20, 21, 1)], r['goi_y'])
    kt('không có tin nào thì không bảo bớt người; đủ tin thì so như thường', C.so_sanh([], [ca()] * 3)['goi_y'] == [] and C.so_sanh([[1, 9, 60, 3, 0]], [ca()] * 3).get('it_tin') is False)
    o = lambda thu, gio, loai='thieu', truc=0, tin=6, nguoi=1: {'thu': thu, 'gio': gio, 'loai': loai, 'truc': truc, 'tin': tin, 'nguoi': nguoi, 'cho': 4, 'lau': 1}  # noqa: E731
    g = C.gom([o(1, 20), o(1, 21, tin=8, nguoi=2), o(2, 20), o(2, 21), o(3, 9, 'thua', 3), o(4, 9, 'thieu', 2, 60), o(5, 20), o(5, 22)])
    kt('gộp giờ liền nhau, gộp các thứ giống nhau', g[0] == {'loai': 'thieu', 'trong': True, 'tu': 20, 'den': 22, 'thu': [1, 2], 'it': 1, 'nguoi': 2, 'tin': 6.5, 'truc': 0, 'cho': 16, 'lau': 4}, g)
    kt('chưa có ai trực lên đầu, thừa xuống cuối', [(x['loai'], x['trong']) for x in g] == [('thieu', True)] * 3 + [('thieu', False), ('thua', False)], g)


def quyen(m):
    kt = m.kt
    ng = {t: m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'c', 'la')}
    man = lambda t: 'xep-ca' in ng[t].get('/tt/api/toi')[1]['user']['quyen']  # noqa: E731
    cac = lambda t: [d['ma'] for d in ng[t].get(X)[1].get('du_an', [])]  # noqa: E731
    kt('chưa đăng nhập thì không xem được', type(ng['a'])(m.cong).get(X)[0] == 401)
    kt('Chủ hệ thống, Nhân sự thấy mọi dự án có nối tin nhắn', cac('chu') == cac('hr') == ['ba', 'hai', 'mot'] and man('chu') and man('hr'), (cac('chu'), cac('hr')))
    kt('Lãnh đạo chưa được giao dự án thì không thấy', ng['gd'].get(X)[0] == 403 and not man('gd'))
    kt('quản lý chưa ở trong dự án thì không thấy', ng['tn'].get(X)[0] == 403 and not man('tn'))
    m.vao('gd', 'mot', 51), m.vao('tn', 'mot', 52), m.vao('a', 'mot', 53), m.vao('b', 'mot', 54), m.vao('c', 'mot', 55), m.vao('la', 'mot', 56), m.vao('tn', 'hai', 52), m.vao('c', 'hai', 55), m.vao('a', 'ba', 53)
    kt('Lãnh đạo thấy đúng dự án được giao', cac('gd') == ['mot'] and man('gd'), cac('gd'))
    kt('quản lý chỉ thấy dự án mình ở và có người dưới quyền làm', cac('tn') == ['mot'] and man('tn'), cac('tn'))
    kt('nhân viên thường không xem được, dù ở trong dự án', all(ng[t].get(X)[0] == 403 and ng[t].get(X + '?ma=mot')[0] == 403 and not man(t) for t in ('a', 'c', 'la')))
    kt('gửi mã dự án khác thì không lấy được', ng['tn'].get(X + '?ma=hai')[0] == 404 and ng['tn'].get(X + '?ma=ba')[0] == 404 and ng['gd'].get(X + '?ma=hai')[0] == 404)
    kt('mã lạ, dự án không nối tin nhắn', ng['chu'].get(X + '?ma=../mot')[0] == 404 and ng['chu'].get(X + '?ma=khong')[0] == 404)
    m.crm("UPDATE thanh_vien SET mo=0 WHERE nguoi_id=52")
    kt('rút khỏi dự án thì thôi thấy ngay', ng['tn'].get(X)[0] == 403)
    m.crm("UPDATE thanh_vien SET mo=1 WHERE nguoi_id=52")
    kt('không có đường ghi', ng['chu'].post(X, {'ma': 'mot'})[0] in (404, 405))
    return ng


def so_lieu(m, ng):
    kt, chu = m.kt, ng['chu']
    kt('dự án bản cũ: báo dễ hiểu, vẫn chọn được dự án khác', (r := chu.get(X + '?ma=ba'))[0] == 200 and 'bản cũ' in r[1]['loi'] and not r[1]['du'] and len(r[1]['du_an']) == 3, r)
    m.ghi_so('hai', CHUNG | {'tuan': 2})
    r = chu.get(X + '?ma=hai')[1]
    kt('chưa đủ tuần: nói có mấy tuần, cần mấy tuần, không gợi ý', (r['du'], r['tuan'], r['tuan_it']) == (False, 2, 4) and 'goi_y' not in r and 'o' not in r, r)
    # Ba người (a, b, c) ca Hành chính 08:30 tới 17:30; 99 là người chưa có hồ sơ
    o = [[t, g, 30 if g == 9 else 9, 40, 10 if g == 9 else 0] for t in range(1, 6) for g in (9, 10, 11, 14, 15, 16)] + [[t, 20, 12, 24, 20] for t in range(1, 6)] + [[7, 10, 2, 0, 0]]
    m.ghi_so('mot', so(o, [53, 54, 55, 99]))
    dau = m.dau_ns()
    ma, r = chu.get(X + '?ma=mot')
    kt('đủ tuần thì có số', ma == 200 and r['du'] and (r['truc'], r['thieu_hs'], r['chung']) == (3, 1, 2), r)
    g = r['goi_y']
    kt('buổi tối chưa có ai trực lên đầu, gộp Thứ Hai tới Thứ Sáu, kèm số khách chờ lâu', (g[0]['loai'], g[0]['trong'], g[0]['tu'], g[0]['den'], g[0]['thu'], g[0]['cho'], g[0]['lau']) == ('thieu', True, 20, 21, [1, 2, 3, 4, 5], 120, 100), g)
    kt('9 giờ đông khách thì thiếu người', any(x['loai'] == 'thieu' and not x['trong'] and (x['tu'], x['den']) == (9, 10) for x in g), (r['muc'], g))
    kt('có giờ thừa người, không gợi ý bớt hết', any(x['loai'] == 'thua' for x in g) and all(x['truc'] - x['nguoi'] >= 1 for x in g if x['loai'] == 'thua'), g)
    kt('Chủ nhật hai tin, không ai trực: không đòi người', not any(7 in x['thu'] for x in g), g)
    chuoi = json.dumps(r, ensure_ascii=False)
    kt('chỉ có số người, không có tên hay mã ai', 'Người' not in chuoi and not {'nguoi_ds', 'nv', 'nguoi'} & set(r), list(r))
    kt('quản lý thấy cùng số với Chủ, không có lối sửa ca', (q := ng['tn'].get(X)[1])['goi_y'] == g and q['sua_ca'] is False and r['sua_ca'] is True, q)
    kt('xem xong kho Nhân sự không đổi một dòng', m.dau_ns() == dau)
    c = m.db()
    c.execute('UPDATE nhan_vien SET nghi_viec=1,ngay_nghi=? WHERE id=?', ('2026-12-01', m.nv['b']))
    c.commit(), c.close()
    kt('người đã nghỉ việc không còn tính là trực', chu.get(X + '?ma=mot')[1]['truc'] == 2)


if __name__ == '__main__':
    with MayCa(8741) as may:
        luat(may.kt)
        so_lieu(may, quyen(may))
