"""Kiểm Sổ thử nghiệm quảng cáo: ba mốc 1, 3, 7 ngày, hai loại ROAS, chưa có số thì trống, quyền ghi, chuông chi vượt. Dữ liệu bịa, thư mục tạm, cổng trống.
Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_so_thu_qc.py"""
import ast
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kiem_mau_qc as M  # noqa: E402
from kiem_msmile import DA, chay_ma, goi, ng, ok, so  # noqa: E402

A, B, C = '101-MSmile-BD522-An-Mess-CBO-Page1', '102-MSmile-BD577-An-Mess-CBO-Page2', '103-MSmile-BD600-An-Mess-CBO-Page1'
CHUONG = """import json
from crm import core, du_an, bao_tin as chung
du_an.nap_api()
from da import bao_tin, so_thu_qc as s
db = core.db()
tin = [t for t in bao_tin.tin(db, {}, chung.Nguoi(db))['tin'] if t['khoa'] == 'camp_vuot']
print(json.dumps(dict(vuot=s.vuot_ngan_sach(db), tin=tin)))
"""


def lenh(c, id_, ngay, loai, camp, **k):
    d = dict(id=id_, ma=f'ma-lenh-{id_}', loai=loai, cap='camp', doi_tuong=camp, ten=k.pop('ten', A), tk_id='111', tt='xong', user_id=3, luc=ngay + 'T09:00:00', xong_luc=ngay + 'T09:01:00') | k
    c.execute(f"INSERT INTO fb_lenh({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values()))


def doi(cu, moi, id_='90001'):
    return json.dumps([dict(cap='camp', id=id_, ten='', cu=dict(daily_budget=cu), moi=dict(daily_budget=moi))])


def gieo(c):
    """Mỗi ngày mười vận đơn mỗi camp, một đơn bom: hoàn 10% ở mọi kỳ. Ba đơn của ngày đầu tính mốc đã giao xong."""
    for d in range(-45, 0):
        c.executemany("INSERT INTO van_don(ma_vd,ngay,cod,thuc_thu,tt_goc,tinh_hoan,ma,camp,tk) VALUES(?,?,400000,400000,?,1,'BD522',?,'TK 1')",
                      [(f'V{d}-{i}', ng(d), 'Đang chuyển hoàn' if i == 0 else 'Giao thành công', A) for i in range(10)])
    c.execute("UPDATE orders SET status='Giao thành công' WHERE id IN(SELECT o.id FROM orders o JOIN don_pos p ON p.order_id=o.id WHERE p.quang_cao='800001' AND substr(o.created,1,10)=? LIMIT 3)", (ng(-7),))
    lenh(c, 1, ng(-8), 'ngan_sach', '90001', doi=doi(200000, 260000))
    lenh(c, 2, ng(-3), 'tat', '90002', ten=B)
    lenh(c, 3, ng(-8), 'nhan_ban', '90001', ten='Bản nhân chưa bật', moi_id='90009', tham_so=json.dumps(dict(chay='tat', ngan_sach=300000)))
    lenh(c, 4, ng(0), 'nhan_ban', '90001', ten='Đang chép', tt='dang', xong_luc='', tham_so=json.dumps(dict(chay='hen', ngay=ng(1), ngan_sach=300000)))
    lenh(c, 5, ng(-4), 'tat', '90003', ten=C, hoan_tac=6)
    lenh(c, 6, ng(-4), 'bat', '90003', ten=C)
    lenh(c, 7, ng(-5), 'tat', '90003', ten=C, tham_so=json.dumps(dict(danh_dau=[ng(-5), C, 'TK 1', 'tat'])))
    c.execute("INSERT INTO camp_lenh(ngay,camp,tk,hanh_dong,da_lam,user_id,luc) VALUES(?,?,'TK 1','tat',1,3,?)", (ng(-5), C, ng(-5) + 'T09:00:00'))  # cùng việc với lệnh 7
    c.execute("INSERT INTO camp_lenh(ngay,camp,tk,hanh_dong,da_lam,user_id,luc) VALUES(?,?,'TK 1','giam',1,3,?)", (ng(-6), A, ng(-6) + 'T09:00:00'))
    c.execute("INSERT INTO camp_ke_hoach(id,ngay,stt,ma,tk,ten_camp,tt,user_id,len_luc) VALUES(9,?,1,'BD577','TK 1',?,'da_len',4,?)", (ng(-8), B.replace('-', ' - ').upper(), ng(-9) + 'T20:00:00'))
    c.commit()


def sach(ai='mkt', them=''):
    return goi(ai, '/api/mau/so?moi_trang=100' + them)[1]


def dong(ma, ai='mkt'):
    return next((r for r in sach(ai)['ds'] if r['ma'] == ma), None)


def ghi(ai, ma, **k):
    return goi(ai, '/api/mau/so/ghi', dict(ma=ma, **k))[0]


def ba_moc():
    r = sach()
    ok('mỗi việc một dòng: không kể việc đang chạy, đã hoàn tác, lệnh trả lại, dấu trùng với lệnh', sorted((x['ma'].split('|')[0], x['viec']) for x in r['ds']) ==
       [('kh:9', 'len'), (f'lam:{ng(-6)}', 'giam'), ('lenh:1', 'tang'), ('lenh:2', 'tat'), ('lenh:3', 'nhan'), ('lenh:7', 'tat')] and r['tong'] == 6, [(x['ma'], x['viec']) for x in r['ds']])
    a = dong('lenh:1')
    m = {x['n']: x for x in a['moc']}
    ok('đủ ba mốc, tính từ ngày trọn sau khi làm', [(n, x['tu'], x['den'], x['co']) for n, x in m.items()] == [(1, ng(-7), ng(-7), True), (3, ng(-7), ng(-5), True), (7, ng(-7), ng(-1), True)], m)
    ok('tiền chi, đơn, ROAS đúng tính tay', [(x['chi'], x['don'], x['roas']) for x in m.values()] == [(200000, 12, 24), (600000, 36, 24), (1400000, 84, 24)], m)
    ok('ROAS ước tính sau hoàn 10%', [(x['hoan'], x['roas_sau_hoan']) for x in m.values()] == [(10, 21.6)] * 3, m)
    ok('ROAS đơn đã giao tách riêng, chỉ ba đơn đã giao', [(x['don_giao'], x['roas_giao']) for x in m.values()] == [(3, 6), (3, 2), (3, round(1200000 / 1400000, 4))], m)
    ok('ba ngày đầu đánh dấu đơn giao còn sớm', [x['giao_som'] for x in m.values()] == [True, True, False])
    ok('ngân sách cũ, mới và lần chỉnh chen ngang', (a['ngan_cu'], a['ngan_moi'], a['chen']) == (200000, 260000, 1), a)
    b = dong('lenh:2')
    ok('ngày chưa đủ số thì mốc để trống, không ghi 0', [x['co'] for x in b['moc']] == [True, False, False] and all(x[k] is None for x in b['moc'][1:] for k in ('chi', 'don', 'dt', 'roas', 'roas_sau_hoan', 'don_giao', 'roas_giao', 'hoan')), b['moc'])
    ok('chưa đơn nào giao xong thì ROAS đơn đã giao trống', b['moc'][0]['don'] == 0 and b['moc'][0]['roas'] == 0 and b['moc'][0]['roas_giao'] is None and b['moc'][0]['don_giao'] is None, b['moc'][0])
    ok('bản nhân đang tắt, chưa chi thì chưa đếm ngày', dong('lenh:3')['moc'] == [] and dong('lenh:3')['tu'] == '')
    k = dong('kh:9')
    ok('camp lên tay khớp tên dù gõ hoa, có dấu cách', k['camp'] == B and k['moc'][0]['tu'] == ng(-8) and k['moc'][0]['chi'] == 100000, k)


def khop_man(c):
    """Số của sổ bằng đúng số hai màn quảng cáo đang có."""
    m = dong('lenh:1')['moc'][2]
    d = next(x for x in goi('quanly', f"/api/ads/dao?tu={m['tu']}&den={m['den']}")[1]['camp'] if x['ten'] == A)
    ok('mốc 7 ngày khớp màn Tra cứu camp', (m['chi'], m['don'], m['dt']) == tuple(sum(d[k]) for k in ('chi', 'don', 'dt')), (m, d))
    c.execute("UPDATE fb_lenh SET xong_luc=? WHERE id=1", (ng(-4) + 'T09:00:00',)); c.commit()
    m, q = dong('lenh:1')['moc'][1], next(x for x in goi('mkt', '/api/camp/quyet_dinh')[1]['chay'] if x['camp'] == A)
    ok('mốc 3 ngày khớp thẻ Quyết định: chi, đơn, ROAS, hoàn, hòa vốn', m['co'] and (m['chi'], m['don'], m['roas'], m['hoan'], round(m['hoa_von'], 4)) == (q['chi3'], q['don3'], q['roas3'], q['hoan'], q['hoa_von']), (m, q))
    r = chay_ma(c.execute('PRAGMA database_list').fetchone()[2], "from crm import core, du_an\ndu_an.nap_api()\nfrom da import ads\nprint([x['roas_sau_hoan'] for x in ads.cham(core.db(),'camp') if x['camp']==" + repr(A) + "][0])", '2026-11-27')
    ok('ROAS sau hoàn bằng ads.cham', r.returncode == 0 and float(r.stdout.split()[-1]) == m['roas_sau_hoan'], (r.stdout[-200:], r.stderr[-400:]))
    c.execute("UPDATE fb_lenh SET xong_luc=? WHERE id=1", (ng(-8) + 'T09:01:00',)); c.commit()


def thieu_so(c):
    cu = c.execute("SELECT value FROM settings WHERE key='nguon_ads_that'").fetchone()[0]
    c.execute("UPDATE settings SET value=? WHERE key='nguon_ads_that'", (json.dumps(json.loads(cu) | dict(luc_tk={'111': ng(-5) + 'T08:00:00'})),)); c.commit()
    ok('tài khoản chưa lấy đủ số thì mốc đó chờ', [x['co'] for x in dong('lenh:1')['moc']] == [True, False, False])
    c.execute("UPDATE settings SET value=? WHERE key='nguon_ads_that'", (cu,)); c.commit()
    c.execute("UPDATE van_don SET tinh_hoan=0"); c.commit()
    m = dong('lenh:1')['moc'][0]
    ok('chưa có số hoàn thì ước tính sau hoàn trống, ROAS vẫn có', m['roas'] == 24 and m['hoan'] is None and m['roas_sau_hoan'] is None, m)
    c.execute("UPDATE van_don SET tinh_hoan=1"); c.commit()
    ok('có lại số hoàn thì ước tính lại có', dong('lenh:1')['moc'][0]['hoan'] == 10)


def ghi_so(c):
    ok('ghi giả thuyết rồi bài học', ghi('mkt', 'lenh:1', gia_thuyet='  Thêm 30%  thì ROAS vẫn trên 20 ') == 200 and ghi('mkt', 'lenh:1', bai_hoc='Đúng, lần sau tăng tiếp') == 200)
    a = dong('lenh:1')
    ok('một lần thử đủ ba mốc và bài học', all(x['co'] for x in a['moc']) and (a['gia_thuyet'], a['bai_hoc'], a['bh_nguoi']) == ('Thêm 30% thì ROAS vẫn trên 20', 'Đúng, lần sau tăng tiếp', 'Người thử 3'), a)
    ok('giả thuyết ghi sau khi đã có số thì nói rõ', a['gt_muon'] is True)
    ok('việc đang chạy vẫn ghi được giả thuyết, xong mới hiện trong sổ', ghi('mkt', 'lenh:4', gia_thuyet='Bài mới hợp khách cũ') == 200 and dong('lenh:4') is None)
    c.execute("UPDATE fb_lenh SET tt='xong',moi_id='90010',xong_luc=? WHERE id=4", (ng(0) + 'T10:00:00',)); c.commit()
    x = dong('lenh:4')
    ok('hẹn giờ thì đếm từ ngày hẹn, giả thuyết không bị coi là muộn', x['gia_thuyet'] == 'Bài mới hợp khách cũ' and x['tu'] == ng(1) and not x['gt_muon'] and not x['moc'][0]['co'], x)
    lam = f'lam:{ng(-6)}|{A}|TK 1|giam'
    ok('dấu Đã làm cũng ghi được', ghi('mkt', lam, gia_thuyet='Giảm để giữ lãi') == 200)
    c.execute("UPDATE camp_lenh SET da_lam=0 WHERE ngay=?", (ng(-6),)); c.commit()
    x = dong(lam)
    ok('bỏ dấu Đã làm thì chữ đã ghi vẫn còn, có báo', x and x['gia_thuyet'] == 'Giảm để giữ lãi' and x['con'] is False, x)
    c.execute("UPDATE camp_lenh SET da_lam=1 WHERE ngay=?", (ng(-6),)); c.commit()
    ok('người khác không ghi được, quản lý ghi được', [ghi('mkt2', 'lenh:1', bai_hoc='Sửa bậy'), ghi('quanly', 'lenh:2', bai_hoc='Tắt đúng lúc')] == [403, 200] and dong('lenh:1')['bai_hoc'] == 'Đúng, lần sau tăng tiếp' and not dong('lenh:1', 'mkt2')['sua'])
    cu = dong('lenh:2')
    ok('hai người cùng ghi: ô người kia vừa ghi không mất, ô khác vẫn ghi được', [
        ghi('quanly', 'lenh:2', bai_hoc='Đè lên', cu={'bai_hoc': 'chữ cũ lúc mở hộp'}), ghi('quanly', 'lenh:2', gia_thuyet='Giả thuyết mới', cu={'gia_thuyet': cu['gia_thuyet']})] == [409, 200]
        and (dong('lenh:2')['bai_hoc'], dong('lenh:2')['gia_thuyet']) == (cu['bai_hoc'], 'Giả thuyết mới'), dong('lenh:2'))
    ok('dữ liệu hỏng thì báo lỗi dễ hiểu', [ghi('mkt', 'lenh:999', bai_hoc='x'), ghi('mkt', "lenh:1' OR 1=1", bai_hoc='x'), ghi('mkt', 'lenh:1'), ghi('mkt', 'lenh:1', bai_hoc='x' * 501), ghi('mkt', 'lenh:1', bai_hoc=['x']), ghi('mkt', None, bai_hoc='x')] == [404, 404, 400, 400, 400, 404])
    n = sach()['dem']
    ok('đếm nhóm lọc khớp danh sách', all(sach(them='&loc=' + k)['tong'] == n[k] == len(sach(them='&loc=' + k)['ds']) for k in ('', 'gt', 'bh')) and n['bh'] == 1, n)
    t = [goi('mkt', f'/api/mau/so?moi_trang=2&trang={i}')[1]['ds'] for i in (1, 2, 3, 4, 5)]
    ok('phân trang không sót, không lặp', [len(x) for x in t[:3]] == [2, 2, 2] and len({r['ma'] for x in t for r in x}) == n[''] == sum(map(len, t)), [len(x) for x in t])
    ok('lọc, số dòng sai thì từ chối', [goi('mkt', '/api/mau/so?' + q)[0] for q in ('loc=la', 'moi_trang=1000', 'trang=x')] == [400] * 3)


def quyen():
    ok('sale bị chặn, chưa đăng nhập bị chặn', [goi('sale', '/api/mau/so')[0], ghi('sale', 'lenh:1', bai_hoc='x'), goi('la', '/api/mau/so')[0]] == [403, 403, 401])
    r = sach('gd')
    ok('giám đốc chỉ xem', r['ds'] and not any(x['sua'] for x in r['ds']) and ghi('gd', 'lenh:1', bai_hoc='x') == 403)
    ok('không lộ tên, số khách', not re.search(r'Khách thử|0900\d{6}', json.dumps(r, ensure_ascii=False)))


def chuong(c):
    db = c.execute('PRAGMA database_list').fetchone()[2]

    def chay():
        c.commit()
        r = chay_ma(db, CHUONG, '2026-11-27')
        if r.returncode:
            ok('chạy được chuông', False, r.stderr[-900:])
            return dict(vuot=[], tin=[])
        return json.loads(r.stdout.strip().split('\n')[-1])
    c.execute("INSERT INTO fb_qc_ngay(ngay,qc_id,camp_id,chi,nguon) VALUES(?,'800001','90001',300000,'fb'),(?,'800003','90002',300001,'fb')", (ng(0), ng(0)))
    k = chay()
    ok('đúng 150% chưa báo, quá 150% mới báo', [(v['camp'], v['chi'], v['ngan_sach']) for v in k['vuot']] == [(B, 300001, 200000)], k)
    ok('chuông dùng loại có sẵn, gửi người có quyền camp', len(k['tin']) == 1 and k['tin'][0]['loai'] == 'camp' and sorted(k['tin'][0]['ai']) == [1, 3, 4, 5] and k['tin'][0]['ids'] == [f'{ng(0)}|{B}|TK 1'], k['tin'])
    ok('màn sổ nêu tên camp chi vượt', [v['camp'] for v in sach()['vuot']] == [B])
    lenh(c, 20, ng(0), 'ngan_sach', '90002', ten=B, doi=doi(400000, 200000, '90002'))
    ok('vừa hạ ngân sách trong ngày thì không tính là vượt', chay()['vuot'] == [])
    c.execute('DELETE FROM fb_lenh WHERE id=20')
    c.execute('UPDATE fb_camp SET ngan_sach=0')
    ok('không biết ngân sách thì không báo', chay() == dict(vuot=[], tin=[]))
    c.execute("INSERT INTO fb_nhom(id,ten,camp_id,bat,ngan_sach) VALUES('n1','Nhóm','90002',1,100000),('n2','Nhóm','90002',0,500000)")
    ok('ngân sách ở nhóm: cộng nhóm đang bật', [v['ngan_sach'] for v in chay()['vuot']] == [100000])
    c.execute("UPDATE fb_camp SET bat=0")
    ok('camp đã tắt thì hết chuông', chay()['tin'] == [])


def khong_gui_lenh(c, truoc):
    """Không nạp phần gọi Facebook, không có câu sửa bảng quảng cáo; dùng xong cả sổ mà lệnh, camp vẫn y nguyên."""
    xau = []
    for t in ('so_thu_qc', 'api_so_thu_qc'):
        with open(os.path.join(DA, t + '.py'), encoding='utf-8') as f:
            chu = f.read()
        ten = [a.name for n in ast.walk(ast.parse(chu)) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names]
        xau += [(t, x) for x in ten if x.startswith('fb_') or x in ('facebook', 'GoiLenh', 'nguon')] + re.findall(r'(?:UPDATE|DELETE FROM|INSERT INTO) (?!so_thu_qc|SET)\w+', chu)
    ok('sổ không chạm phần gửi lệnh', not xau, xau)
    ok('không sinh lệnh, không đổi camp nào', bang(c) == truoc)


def bang(c):
    return c.execute('SELECT COUNT(*),MAX(id) FROM fb_lenh').fetchone(), c.execute('SELECT id,bat,ngan_sach FROM fb_camp ORDER BY id').fetchall()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
        db, c = M.dung(tam)
        gieo(c)
        truoc = bang(c)
        p = M.mo_may(db)
        try:
            ba_moc()
            khop_man(c)
            thieu_so(c)
            ghi_so(c)
            quyen()
            khong_gui_lenh(c, truoc)
            chuong(c)
        finally:
            c.close()
            p.kill()
            p.wait()
    print(f'Đúng {so[0]}, sai {so[1]}')
    sys.exit(bool(so[1]))
