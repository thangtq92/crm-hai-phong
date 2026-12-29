"""Cổng đối tác với lõi thật: link mời, đăng nhập, thu hồi, nhiều dự án, đổi mã trên đường dẫn, cookie hai phía, dò mật khẩu, và quét mọi câu trả lời xem có lọt chuyện trong nhà.
Từng vai phía khách thấy gì, bấm được gì: loi/kiem/dv_cong.py. Chạy: python -X utf8 -B trung_tam/kiem/doi_tac_kiem.py"""
import concurrent.futures as cf
import datetime as dt
import http.client
import json
import os
import re
import secrets
import sqlite3
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['HP_PROXY'] = '1'  # giả như đứng sau máy chủ web https, để thử được cờ Secure và nhiều địa chỉ máy
from ns_chung import May, Nguoi  # noqa: E402

MAT, TIEN = 'BIMATNOIBO', 77123000
MK, MK2 = secrets.token_hex(9), secrets.token_hex(9)


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


with May(8733) as m:
    kt, thay = m.kt, []

    class Khach(Nguoi):
        """Trình duyệt của một người phía khách: máy riêng, nhớ lại mọi câu trả lời để quét ở cuối."""
        def __init__(self, ip='203.0.113.9'):
            super().__init__(m.cong)
            self.ip = ip

        def goi(self, method, d, body=None, dau=None):
            r = super().goi(method, d, body, {'X-Forwarded-For': self.ip, 'X-Forwarded-Proto': 'https', **(dau or {})})
            thay.append((method, d[:90], r[0], json.dumps(r[1], ensure_ascii=False) if not isinstance(r[1], bytes) else r[1].decode('utf-8', 'replace')))
            return r

        def xem(self, viec, da='khach-a', /, **b):
            return self.get(f'/dt/api/xem?da={da}&viec={viec}&b=' + quote(json.dumps(b)))

        def bam(self, viec, da='khach-a', /, **b):
            return self.post('/dt/api/bam', {'da': da, 'viec': viec, 'b': b})

        def nhan(self, ma, ten, mk=MK):
            return self.post('/dt/api/moi/nhan', {'ma': ma, 'ten_dang_nhap': ten, 'mat_khau': mk})

        def vao(self, ten, mk=MK):
            return self.post('/dt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': mk})

    chu, tn, a, b, c = (m.nguoi(t) for t in ('chu', 'tn', 'a', 'b', 'c'))
    I = {t: n.get('/tt/api/toi')[1]['user']['id'] for t, n in (('chu', chu), ('tn', tn), ('a', a), ('b', b), ('c', c))}

    def sql(tep, s, *t):
        d = sqlite3.connect(os.path.join(m.tam, *tep), timeout=20)
        kq = d.execute(s, t).fetchall()
        d.commit()
        d.close()
        return kq
    TT = ('trung-tam', 'trung-tam.db') if os.path.exists(os.path.join(m.tam, 'trung-tam', 'trung-tam.db')) else ('trung-tam', 'crm.db')

    # ---------- Dựng hai dự án, người phía khách, hạng mục ----------
    def tao(ma, ql, nguoi):
        r = chu.post('/tt/api/du-an/tao', {'loai': 'dich_vu', 'ma': ma, 'ten': f'Dự án {ma}', 'khach': 'Khách A', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': I[ql], 'giai_doan': [{'ten': 'Nền tảng', 'tu': ng(-9), 'den': ng(60)}],
                                           'hang_muc': [{'ten': f'{MAT} việc trong nhà', 'gd': 0}], 'cau_cam': [], 'nguoi': [{'id': I[t], 'vai': v} for t, v in nguoi]})
        kt('tạo dự án ' + ma, r[0] == 200, r)
    tao('khach-a', 'tn', [('b', 'pho_ql'), ('a', 'nv')])
    tao('khach-b', 'c', [('a', 'nv')])
    kt('không đặt được dự án trùng tên cổng', all(chu.post('/tt/api/du-an/tao', {'loai': 'dich_vu', 'ma': ma, 'ten': 'x', 'khach': 'x', 'quan_ly': I['tn'], 'giai_doan': [], 'hang_muc': [], 'nguoi': []})[0] == 400 for ma in ('doi-tac', 'dt')))

    def nguoi_khach(n, da, ten, vai):
        r = n.post(f'/{da}/api/dv/phoi/dt', {'ten': ten, 'chuc': 'Giám đốc', 'vai': vai, 'phan': MAT})
        assert r[0] == 200, r
        return next(p['id'] for p in n.get(f'/{da}/api/dv/phoi/nguoi')[1]['khach'] if p['ten'] == ten)
    QA, DA, XA = (nguoi_khach(tn, 'khach-a', t, v) for t, v in (('Lê Quyết', 'quyet'), ('Lê Đầu Mối', 'dau_moi'), ('Lê Chỉ Xem', 'xem')))
    QB = nguoi_khach(c, 'khach-b', 'Lê Quyết', 'quyet')

    def hm(n, da, ten, **k):
        r = n.post(f'/{da}/api/dv/hm', {'ten': ten, 'han': ng(5), 'chia': True, 'khach_duyet': True, 'ma_gui': secrets.token_hex(6), **k})
        assert r[0] == 200, r
        return next(h['id'] for h in n.get(f'/{da}/api/dv/hm')[1]['ds'] if h['ten'] == ten)
    A1, B1, KIN = hm(tn, 'khach-a', 'Duyệt trang chủ'), hm(c, 'khach-b', 'Duyệt bài B'), hm(tn, 'khach-a', f'{MAT} chưa chia', chia=False)
    for da, i in (('khach-a', A1), ('khach-b', B1), ('khach-a', KIN)):
        sql((da, 'crm.db'), "UPDATE dv_hm SET tt=2,lam_id=(SELECT id FROM users WHERE name='Người a'),duyet_id=1,link=?,khach_han=? WHERE id=?", f'https://x.vn/{i}', ng(2), i)
        sql((da, 'crm.db'), "INSERT INTO dv_buoc(hm_id,user_id,viec,nd,link,luc,chung) VALUES(?,1,'Ghi chú',?,'',?,0)", i, f'{MAT} Người a làm chậm', dt.datetime.now().isoformat(timespec='seconds'))
    sql(('khach-a', 'crm.db'), "INSERT INTO dv_hd(ten,chia,tt,tien,ghi_chu,boi,created,updated) VALUES('Hợp đồng dịch vụ',1,1,?,?,1,'2026-12-01T08:00:00','2026-12-01T08:00:00')", TIEN, MAT)

    # ---------- Ai mời được ----------
    def tt(n, d, da='khach-a'):
        return n.get(f'/tt/api/doi-tac?da={da}&dt={d}')

    def moi(n, d, da='khach-a'):
        return n.post('/tt/api/doi-tac/moi', {'da': da, 'dt': d})
    kt('Quản lý dự án và Chủ hệ thống quản được', tt(tn, QA)[1].get('duoc') and tt(chu, QA)[1].get('duoc'), (tt(tn, QA), tt(chu, QA)))
    kt('điều phối, nhân viên chỉ biết là không được quyền', tt(b, QA)[1] == tt(a, QA)[1] == {'duoc': False}, (tt(b, QA), tt(a, QA)))
    kt('người ngoài dự án không biết có dự án này', tt(c, QA)[0] == 404 and moi(c, QA)[0] == 404)
    kt('không được quyền thì mọi nút đều bị chặn ở máy chủ', all(n.post('/tt/api/doi-tac/' + v, {'da': 'khach-a', 'dt': QA, 'bat': True})[0] == 403 for n in (a, b) for v in ('moi', 'thu-hoi', 'tien')) and a.get(f'/tt/api/doi-tac/xem?da=khach-a&dt={QA}&viec=tong')[0] == 403)
    kt('mã người lạ, mã dự án lạ', moi(tn, 9999)[0] in (403, 404) and moi(tn, QA, 'khong-co')[0] == 404 and moi(tn, 'x')[0] == 400 and moi(tn, QA, [1])[0] == 404 and moi(tn, None)[0] == 400, (moi(tn, 9999), moi(tn, 'x')))
    r = tn.get(f'/tt/api/doi-tac/xem?da=khach-a&dt={QA}&viec=tong')
    kt('xem như khách trước khi mời', r[0] == 200 and r[1]['toi']['ten'] == 'Lê Quyết' and [h['id'] for h in r[1]['can']] == [A1] and MAT not in json.dumps(r[1]), r)

    # ---------- Công tắc chung, mặc định tắt ----------
    q = Khach()
    kt('mới cài thì cổng tắt: không đường nào của khách chạy, không tạo được link', all(q.goi(me, p)[0] == 404 for me, p in (('GET', '/dt/api/toi'), ('POST', '/dt/api/vao'), ('POST', '/dt/api/moi/xem'), ('POST', '/dt/api/moi/nhan'), ('GET', '/dt/api/xem?da=khach-a&viec=tong'))) and moi(tn, QA)[0] == 409 and tt(tn, QA)[1]['mo'] is False)
    kt('chỉ Chủ hệ thống bật được cổng', all(n.post('/tt/api/doi-tac/cong', {'bat': True})[0] == 403 for n in (tn, a, b, c)) and chu.post('/tt/api/doi-tac/cong', {'bat': True})[1] == {'mo': True})

    # ---------- Link mời ----------
    r = moi(tn, QA)
    L1 = r[1]['ma']
    kt('tạo link', r[0] == 200 and len(L1) > 30 and r[1]['gio'] == 72, r[0])
    kt('chỉ lưu mã băm', not any(L1 in str(d) for d in sql(TT, 'SELECT * FROM dt_moi')) and not any(L1 in str(d) for d in sql(TT, 'SELECT * FROM nhat_ky')))
    L2 = moi(tn, QA)[1]['ma']
    q = Khach()
    kt('tạo lại thì link cũ chết', q.post('/dt/api/moi/xem', {'ma': L1})[0] == 404 and q.nhan(L1, 'quyet@khach.test')[0] == 404)
    r = q.post('/dt/api/moi/xem', {'ma': L2})
    kt('mở link thấy tên mình, tên dự án, chưa có phiên', r[0] == 200 and r[1]['ten'] == 'Lê Quyết' and r[1]['dat_lai'] == '' and 'set-cookie' not in q.td and q.xem('tong')[0] == 401, r)
    sql(TT, "UPDATE dt_moi SET het_han='2026-01-01T00:00:00' WHERE dung='' AND huy=''")
    kt('link hết hạn', q.nhan(L2, 'quyet@khach.test')[0] == 404)
    L3 = moi(tn, QA)[1]['ma']
    kt('luật mật khẩu và tên như nhân viên', q.nhan(L3, 'quyet@khach.test', '123')[0] == 400 and q.nhan(L3, 'quyet@khach.test', '12345678')[0] == 400 and q.nhan(L3, 'ten la')[0] == 400)
    kt('gửi sai kiểu', all(q.post('/dt/api/moi/nhan', {'ma': v, 'ten_dang_nhap': v, 'mat_khau': v})[0] in (400, 404) for v in (None, 1, [], {}, True, 'x')) and q.post('/dt/api/moi/nhan', {'ma': L3, 'ten_dang_nhap': [1], 'mat_khau': {}})[0] == 400)
    may = [Khach(f'203.0.113.{i}') for i in range(20, 26)]
    with cf.ThreadPoolExecutor(6) as ex:
        ds = list(ex.map(lambda i: may[i].nhan(L3, f'quyet{i}@khach.test')[0], range(6)))
    kt('sáu máy cùng bấm một link thì chỉ một máy được', sorted(ds) == [200, 404, 404, 404, 404, 404] and sql(TT, 'SELECT COUNT(*) FROM dt_tk')[0][0] == 1, ds)
    q = may[ds.index(200)]
    TEN = f'quyet{ds.index(200)}@khach.test'
    ck = q.td['set-cookie']
    kt('cookie chỉ gửi tới cổng, không cho mã trên trang đọc', all(s in ck for s in ('HttpOnly', 'SameSite=Strict', 'Path=/dt/;', 'Secure', 'Max-Age=259200')), re.sub('=[^;]{20,}', '=...', ck))
    kt('phiên cũng chỉ lưu mã băm', q.ck.split('=')[1] not in str(sql(TT, 'SELECT * FROM dt_phien')))
    kt('link đã dùng thì hết dùng được', Khach().nhan(L3, 'khac@khach.test')[0] == 404)
    r = tt(tn, QA)[1]
    kt('người quản lý thấy đã vào, không thấy mật khẩu', r['vao']['ten_dang_nhap'] == TEN and not r['moi'] and 'mk' not in r['vao'], r)

    # ---------- Vào rồi thấy gì ----------
    r = q.get('/dt/api/toi')
    kt('biết mình là ai, ở dự án nào', r[1] == {'user': {'ten': 'Lê Quyết', 'ten_dang_nhap': TEN}, 'du_an': [{'ma': 'khach-a', 'ten': 'Dự án khach-a'}]}, r)
    T = q.xem('tong')[1]
    kt('trang chính đúng phần của mình', [h['id'] for h in T['can']] == [A1] and T['so']['tong'] == 1 and T['co'] == {'yeu_cau': True, 'hop_dong': True, 'chi_so': False, 'ho_so': False}, T)
    kt('đổi mã hạng mục sang mục chưa chia', q.xem('mot', id=KIN)[0] == 404 and q.bam('buoc', id=KIN, viec='khach_duyet')[0] == 404)
    kt('đổi mã dự án sang dự án khác', all(q.xem(v, 'khach-b')[0] == 404 for v in ('tong', 'ds', 'hop_dong')) and q.xem('mot', 'khach-b', id=B1)[0] == 404 and q.bam('loi', 'khach-b', id=B1, nd='xin chào')[0] == 404)
    kt('dự án có thật và không có thật trả lời y như nhau', q.xem('tong', 'khach-b') == q.xem('tong', 'khong-he-co'))
    kt('mã người gửi kèm bị bỏ qua', q.get(f'/dt/api/xem?da=khach-a&viec=tong&dt={XA}&nguoi=1&chu=1')[1]['toi']['ten'] == 'Lê Quyết' and q.post('/dt/api/bam', {'da': 'khach-a', 'viec': 'loi', 'dt': XA, 'b': {'id': A1, 'nd': 'Nhắn thử', 'dt': XA, 'dt_id': XA}})[0] == 200
       and sql(('khach-a', 'crm.db'), "SELECT dt_id,user_id,chung FROM dv_buoc WHERE nd='Nhắn thử'") == [(QA, None, 1)])
    kt('gửi sai kiểu không ra 500', all(q.get('/dt/api/xem?' + s)[0] in (400, 404) for s in ('', 'da=khach-a', 'da=khach-a&viec=../quyen', 'da=khach-a&viec=tong&b=[1]', 'da=khach-a&viec=tong&b={', 'da=khach-a%27--&viec=tong', 'da=khach-a&viec=mot&b=%7B%22id%22:%5B1%5D%7D'))
       and all(q.post('/dt/api/bam', v)[0] in (400, 403, 404, 409) for v in ({}, {'da': 'khach-a'}, {'da': [1], 'viec': 'loi'}, {'da': 'khach-a', 'viec': 5, 'b': {}}, {'da': 'khach-a', 'viec': 'loi', 'b': 'x'}, {'da': 'khach-a', 'viec': 'loi', 'b': {'id': {}, 'nd': []}})))
    r = q.xem('hop_dong')
    kt('hợp đồng không có tiền', r[0] == 200 and len(r[1]['hd']) == 1 and r[1]['tien'] is False and str(TIEN) not in json.dumps(r[1]), r)
    kt('bật phần tiền: Quản lý dự án bật được, khách thấy ngay; tắt là mất ngay', tn.post('/tt/api/doi-tac/tien', {'da': 'khach-a', 'dt': QA, 'bat': True})[1] == {'tien': True} and str(TIEN) in json.dumps(q.xem('hop_dong')[1]) and thay.pop()
       and tn.post('/tt/api/doi-tac/tien', {'da': 'khach-a', 'dt': QA, 'bat': False})[1] == {'tien': False} and str(TIEN) not in json.dumps(q.xem('hop_dong')[1]))

    # ---------- Duyệt, báo về cho nhân viên ----------
    d = q.xem('mot', id=A1)[1]
    kt('duyệt không kèm bản đang xem thì không nhận', q.bam('buoc', id=A1, viec='khach_duyet')[0] == 409)
    kt('duyệt', q.bam('buoc', id=A1, viec='khach_duyet', ban=d['ban'], ma_gui='d1')[0] == 200 and q.xem('mot', id=A1)[1]['tt'] == 'xong')
    r = q.bam('gui_yc', ten='Sửa bảng giá', nd='Ba dòng đầu', ma_gui='y1')
    kt('gửi yêu cầu', r[0] == 200 and q.xem('yeu_cau')[1]['ds'][0]['ten'] == 'Sửa bảng giá', r)
    tb = sql(TT, "SELECT tai_khoan_id,tieu,nd,duong FROM tb_tin WHERE loai='dv_doi_tac'")
    kt('người giữ hạng mục có chuông khi khách bấm, bấm vào là mở đúng hạng mục', any(i == I['a'] and f'hm={A1}' in d for i, _, _, d in tb) and not any(i == I['c'] for i, *_ in tb), tb)

    # ---------- Hai phía không lẫn cookie ----------
    lac = Khach()
    lac.ck = q.ck
    kt('cookie khách không mở được gì của nhân viên', lac.get('/tt/api/toi')[1]['user'] is None and all(lac.get(p)[0] in (401, 403, 404) for p in ('/tt/api/doi-tac?da=khach-a&dt=1', '/khach-a/api/dv/hm', '/khach-a/api/dv/phoi/nguoi', '/khach-a/noi-bo/dv/cong?dt=1&viec=tong', '/tt/api/tong-quan', '/dt/noi-bo/dv/cong')))
    tk = q.ck.split('=', 1)[1]
    lac.ck = '; '.join(f'{k.split("=")[0]}={tk}' for k in chu.ck.split('; '))
    kt('chép mã phiên khách sang tên cookie nhân viên cũng không được', lac.get('/tt/api/toi')[1]['user'] is None and lac.get('/khach-a/api/dv/hm')[0] in (401, 403, 404))
    lac.ck = chu.ck
    kt('cookie nhân viên không vào cổng', lac.get('/dt/api/toi')[1] == {'user': None, 'du_an': []} and lac.xem('tong')[0] == 401)
    lac.ck = q.ck.split('=')[0] + '=' + next(v.split('=', 1)[1] for v in chu.ck.split('; ') if 'may' not in v.split('=')[0])
    kt('chép mã phiên nhân viên sang tên cookie cổng cũng không được', lac.get('/dt/api/toi')[1]['user'] is None)
    kt('tài khoản nhân viên không đăng nhập được ở cổng, và ngược lại', Khach().vao('chu', m.mk)[0] == 401 and Khach().post('/tt/api/vao', {'ten_dang_nhap': TEN, 'mat_khau': MK})[0] == 401)
    h = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20)
    h.request('POST', '/dt/api/ra', b'{}', {'Cookie': q.ck, 'Content-Type': 'text/plain'})
    r = h.getresponse()
    r.read()
    kt('lệnh gửi lên thiếu dấu của trang thì bị từ chối', r.status in (400, 403) and q.get('/dt/api/toi')[1]['user'], r.status)
    kt('chưa đăng nhập thì mọi đường đều 401, đường lạ 404', all(Khach().goi(me, p)[0] == 401 for me, p in (('GET', '/dt/api/xem?da=khach-a&viec=tong'), ('POST', '/dt/api/bam'), ('POST', '/dt/api/ra'), ('POST', '/dt/api/doi-mk'))) and Khach().get('/dt/api/abc')[0] == 404 and Khach().get('/dt/')[0] == 404)

    # ---------- Một người nhiều dự án ----------
    r = Khach().nhan(moi(c, QB, 'khach-b')[1]['ma'], TEN, MK2)
    kt('link mời không đổi được mật khẩu tài khoản có sẵn', r[0] == 409, r)
    LB = moi(c, QB, 'khach-b')[1]['ma']
    r = q.nhan(LB, TEN)
    kt('đúng mật khẩu thì thêm dự án vào cùng tài khoản', r[0] == 200 and [x['ma'] for x in q.get('/dt/api/toi')[1]['du_an']] == ['khach-a', 'khach-b'] and q.xem('mot', 'khach-b', id=B1)[0] == 200, r)
    r = moi(tn, QA)
    kt('quản lý một dự án không đặt lại được mật khẩu của người còn ở dự án khác', r[0] == 403, r)
    r = moi(chu, QA)
    kt('Chủ hệ thống tạo được link đặt lại', r[0] == 200 and r[1]['dat_lai'] is True, r[0])
    k2 = Khach('203.0.113.77')
    kt('link đặt lại nói rõ tài khoản nào', k2.post('/dt/api/moi/xem', {'ma': r[1]['ma']})[1]['dat_lai'] == TEN)
    kt('đặt lại xong thì phiên cũ mất, mật khẩu cũ hết dùng', k2.nhan(r[1]['ma'], '', MK2)[0] == 200 and q.get('/dt/api/toi')[1]['user'] is None and Khach('203.0.113.78').vao(TEN, MK)[0] == 401 and q.vao(TEN, MK2)[0] == 200)
    r = q.post('/dt/api/doi-mk', {'cu': 'sai', 'moi': MK})
    kt('đổi mật khẩu phải đúng mật khẩu cũ', r[0] == 400 and q.post('/dt/api/doi-mk', {'cu': MK2, 'moi': MK})[0] == 200 and q.get('/dt/api/toi')[1]['user'] and k2.get('/dt/api/toi')[1]['user'] is None, r)

    # ---------- Thu hồi ----------
    x = Khach('203.0.113.50')
    LX = moi(tn, XA)[1]['ma']
    tn.post('/tt/api/doi-tac/thu-hoi', {'da': 'khach-a', 'dt': XA})
    kt('thu hồi khi chưa vào thì link chết', x.nhan(LX, '0912345678')[0] == 404)
    x.nhan(moi(tn, XA)[1]['ma'], '+84 912 345 678')
    kt('số điện thoại gõ kiểu nào cũng là một tên', x.get('/dt/api/toi')[1]['user']['ten_dang_nhap'] == '0912345678')
    kt('người chỉ xem không bấm được', x.bam('loi', id=A1, nd='xin chào')[0] == 403 and x.xem('hop_dong')[0] == 403)
    tn.post('/tt/api/doi-tac/thu-hoi', {'da': 'khach-a', 'dt': XA})
    kt('thu hồi là mất phiên ngay, không đăng nhập lại được', x.xem('tong')[0] == 401 and x.vao('0912345678')[0] == 403, x.vao('0912345678'))
    kt('mở lại quyền cho người đã thu hồi', x.nhan(moi(tn, XA)[1]['ma'], '0912345678')[0] == 200 and x.xem('tong')[0] == 200)
    tn.post('/khach-a/api/dv/phoi/dt/bo', {'id': XA})
    kt('bỏ người khỏi danh sách phía khách là hết xem ngay', x.xem('tong')[0] == 403 and x.bam('gui_yc', ten='Việc mới')[0] == 403)
    tn.post('/tt/api/doi-tac/thu-hoi', {'da': 'khach-a', 'dt': QA})
    kt('thu hồi ở dự án A thì B vẫn còn sau khi đăng nhập lại', q.get('/dt/api/toi')[1]['user'] is None and q.vao(TEN)[0] == 200 and q.xem('tong')[0] == 404 and q.xem('tong', 'khach-b')[0] == 200)
    moc = sql(('khach-b', 'crm.db'), 'SELECT created FROM dv_dt WHERE id=?', QB)[0][0]
    sql(('khach-b', 'crm.db'), "UPDATE dv_dt SET ten='Người mới',created='2026-12-28T09:09:09' WHERE id=?", QB)
    kt('mã số trong dự án đổi sang người khác thì tài khoản cũ không đi theo', q.xem('tong', 'khach-b')[0] == 403)
    sql(('khach-b', 'crm.db'), "UPDATE dv_dt SET ten='Lê Quyết',created=? WHERE id=?", moc, QB)
    chu.post('/tt/api/du-an/bat', {'ma': 'khach-b', 'bat': False})
    r = q.xem('tong', 'khach-b')
    kt('dự án tạm tắt thì không lộ gì', r[0] == 404 and q.get('/dt/api/toi')[1]['du_an'] == [], r)
    chu.post('/tt/api/du-an/bat', {'ma': 'khach-b', 'bat': True})
    sql(TT, "UPDATE dt_phien SET het_han='2026-01-01T00:00:00'")
    kt('lâu không dùng thì hết phiên', q.xem('tong', 'khach-b')[0] == 401)
    q.vao(TEN)
    q.post('/dt/api/ra')
    kt('đăng xuất là xóa phiên ở máy chủ', sql(TT, 'SELECT COUNT(*) FROM dt_phien')[0][0] == 0 and 'Max-Age=0' in q.td['set-cookie'])

    q.vao(TEN)
    chu.post('/tt/api/doi-tac/cong', {'bat': False})
    dong = q.get('/dt/api/toi')[0], q.vao(TEN)[0]
    chu.post('/tt/api/doi-tac/cong', {'bat': True})
    kt('tắt cổng là mọi người ra hết, bật lại phải đăng nhập lại', dong == (404, 404) and q.get('/dt/api/toi')[1]['user'] is None, dong)

    # ---------- Dò mật khẩu, thử link bừa ----------
    do = Khach('198.51.100.5')
    ds = [do.vao(TEN, f'sai-{i}')[0] for i in range(10)]
    kt('dò mật khẩu bị chặn sau 8 lần', ds == [401] * 8 + [429] * 2, ds)
    kt('đang bị chặn thì mật khẩu đúng cũng phải chờ, máy khác vẫn vào được', do.vao(TEN)[0] == 429 and Khach('198.51.100.6').vao(TEN)[0] == 200)
    kt('tên không có và sai mật khẩu trả lời y như nhau', Khach('198.51.100.7').vao('khong@co.test', 'x') == Khach('198.51.100.7').vao(TEN, 'x'))
    kt('dò ở cổng không khóa tên của nhân viên', m.nguoi('chu').get('/tt/api/toi')[1]['user'] is not None)
    ds = [do.post('/dt/api/moi/xem', {'ma': secrets.token_urlsafe(32)})[0] for _ in range(32)]
    kt('thử link bừa bị chặn', ds[:30] == [404] * 30 and ds[-1] == 429, ds)

    # ---------- Trang, quét lộ tin ----------
    r = Khach().get('/doi-tac')
    k = Khach()
    k.get('/doi-tac')
    kt('trang mở được, Google không ghi lại', r[0] == 200 and b'doi-tac-man.js' in r[1] and b'noindex' in r[1] and 'noindex' in k.td.get('x-robots-tag', '') and "default-src 'self'" in k.td.get('content-security-policy', ''), k.td)
    goc_mau = set(re.findall(r'(--[\w-]+):', k.get('/tt/css/doi-tac.css')[1].decode().split('}', 1)[0]))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'loi', 'crm', 'nhan_dien.py'), encoding='utf-8') as f:
        cua_bo = set(re.findall(r"'(--[\w-]+)'", re.search(r'\nCONG = \((.+?)\)', f.read())[1])) | {'--mo'}
    kt('màu của bộ nhận diện gửi sang cổng đều là biến có ở đây', len(cua_bo) > 10 and cua_bo <= goc_mau, cua_bo - goc_mau)
    kt('trang không có mã viết thẳng', not re.search(rb'<script(?![^>]*\ssrc=)', r[1]) and not re.search(rb'\son\w+=', r[1]))
    kt('phiên khách không được nhớ đệm ở máy trung gian', 'no-store' in q.td.get('cache-control', '') or 'private' in q.td.get('cache-control', ''), q.td)
    ten_nv = re.compile(r'Người (chu|tn|a|b|c)\b')
    lot = [t for t in thay if MAT in t[3] or str(TIEN) in t[3] or '77.123.000' in t[3] or ten_nv.search(t[3]) or re.search(r'(?<!\d)0\d{9}(?!\d)', t[3].replace('0912345678', ''))]
    kt(f'quét {len(thay)} câu trả lời của cổng: không tên nhân viên, số điện thoại, ghi chú trong nhà, số tiền', not lot, lot[:2])
    kt('không câu nào ra 500', not [t for t in thay if t[2] >= 500], [t for t in thay if t[2] >= 500][:3])
