"""Kiểm báo do Chủ hệ thống thêm ở Tin tức ngoài giờ: quyền, địa chỉ xấu, lấy thử, tìm link RSS, thêm, sửa, tắt, bỏ, bộ lọc từ áp dụng như báo có sẵn. Mọi tin đều bịa.
Phần chống gọi vào mạng nội bộ kiểm riêng ở tai_ngoai_kiem.py. Chạy: python -X utf8 -B trung_tam/kiem/tin_bao_kiem.py"""
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tin_gia as G  # noqa: E402

bao = G.Bao()
os.environ['HP_TIN_GIA'] = str(bao.cong)
from ns_chung import May, Nguoi  # noqa: E402

A = '/tt/api/tin-tuc'
MOI = {'ten': 'Báo Mới', 'may': 'https://www.baomoi-gia.vn/trang-chu', 'kenh': [{'chu_de': 'kinh-te', 'link': 'baomoi-gia.vn/kinh-te.rss'}, {'chu_de': 'van-hoa', 'link': '/van-hoa.rss'}]}
ATOM = f'''<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>x</title><entry><title type="html">Hội sách &lt;b&gt;mở cửa&lt;/b&gt;</title><id>tag:1</id><updated>{time.strftime('%Y-%m-%dT%H:%M:%S+07:00', time.gmtime(time.time() + 7 * 3600 - 600))}</updated><summary>Ba ngày</summary><link href="https://x.vn/1"/></entry></feed>'''.encode()
with May(0) as m:
    kt = m.kt
    chu, a, hr, gd = (m.nguoi(t) for t in ('chu', 'a', 'hr', 'gd'))
    m.gio('2026-12-22T19:00:00')
    to = G.png(300, 169, (30, 90, 150))
    bao.tra.update({
        ('baomoi-gia.vn', '/kinh-te.rss'): G.rss(G.tin('Chợ hoa xuân đông khách', phut=5, anh='https://anh.kho-khac.vn/a.png'), G.tin('Cháy lớn ở kho hàng', phut=6), G.tin('Gạo Việt sang thị trường mới', phut=9, ma='trung-ma')),
        ('baomoi-gia.vn', '/van-hoa.rss'): ATOM, ('anh.kho-khac.vn', '/a.png'): to,
        ('baomoi-gia.vn', '/'): (200, {'Content-Type': 'text/html; charset=utf-8'}, '<!doctype html><html><head><link rel="alternate" type="application/rss+xml" title="Tin <mới>" href="/kinh-te.rss"><link rel="stylesheet" href="/a.css"><link rel="alternate" type="application/rss+xml" href="https://noi-khac.vn/x.rss"></head><body><a href="/van-hoa.rss">Văn hóa</a></body></html>'.encode()),
        ('baomoi-gia.vn', '/trong'): (200, {'Content-Type': 'text/html'}, b'<html><body>x</body></html>'), ('baomoi-gia.vn', '/xau.rss'): G.rss(G.tin('x &b;'), dau='<!DOCTYPE r [<!ENTITY b SYSTEM "file:///etc/passwd">]>'),
        ('baomoi-gia.vn', '/cu.rss'): G.rss(G.tin('Tin cũ', phut=60 * 24 * 9)), ('baomoi-gia.vn', '/nang.rss'): b'x' * 1_600_000, ('baomoi-gia.vn', '/ra.rss'): (302, {'Location': 'https://169.254.169.254/x'}, b''),
        ('vtv.vn', '/rss/chinh-tri.rss'): G.rss(G.tin('Khánh thành cầu mới', phut=5, ma='trung-ma'))})

    # ---------- Quyền ----------
    duong = [('', MOI), ('/bat', {'ma': 'vtv', 'bat': False}), ('/bo', {'ma': 'x'}), ('/thu', {'may': 'baomoi-gia.vn', 'link': '/kinh-te.rss'})]
    kt('chỉ Chủ hệ thống thêm, sửa, tắt, bỏ, lấy thử', [u.post(f'{A}/nguon{d}', b)[0] for d, b in duong for u in (a, hr, gd)] == [403] * 12 and [Nguoi(m.cong).post(f'{A}/nguon{d}', b)[0] for d, b in duong] == [401] * 4 and not bao.goi)

    # ---------- Địa chỉ nhập ----------
    xau = lambda **k: chu.post(A + '/nguon', MOI | k)  # noqa: E731
    mot = lambda link, cd='kinh-te': [{'chu_de': cd, 'link': link}]  # noqa: E731
    r = [xau(may=v) for v in ('', 'localhost', '127.0.0.1', '169.254.169.254', '[::1]', 'a.vn:8080', 'u@a.vn', '10.0.0.1/x', 'khong dau', None, 5, ['a.vn'], 'x' * 400)]
    kt('tên miền xấu bị từ chối, câu báo dễ hiểu', all(s == 400 and k['loi'].startswith('Tên miền chưa đúng') for s, k in r), r)
    r = [xau(kenh=mot(v)) for v in ('', 'http://baomoi-gia.vn/a.rss', 'https://baomoi-gia.vn:8443/a', 'https://noi-khac.vn/a.rss', 'https://baomoi-gia.vn@127.0.0.1/', 'https://127.0.0.1/a.rss', 'file:///etc/passwd', 'https://baomoi-gia.vn.noi-khac.vn/', 'ftp://baomoi-gia.vn/', None, 5)]
    kt('link xấu, link ngoài tên miền bị từ chối', all(s == 400 and 'ink' in k['loi'] for s, k in r), r)
    r = [xau(**k)[0] for k in ({'ten': ''}, {'ten': 'x' * 41}, {'ten': 5}, {'ten': 'vtv'}, {'kenh': []}, {'kenh': 'x'}, {'kenh': ['x']}, {'kenh': mot('/a', 'la')}, {'kenh': mot('/a', None)}, {'kenh': mot('/a') * 2}, {'kenh': [{'chu_de': 'kinh-te', 'link': f'/{i}'} for i in range(9)]}, {'ma': 5}, {'ma': 'khong-co'}, {'ma': 'vtv'})]
    kt('tên trùng, thiếu link, chủ đề lạ, mã lạ, sửa báo có sẵn bị từ chối', r == [400] * 12 + [404, 400], r)
    kt('chưa lưu gì, chưa gọi ra ngoài', len(chu.get(A + '/cai-dat')[1]['bao']) == 6 and not bao.goi)

    # ---------- Lấy thử ----------
    thu = lambda link, may='baomoi-gia.vn': chu.post(A + '/nguon/thu', {'may': may, 'link': link})[1]  # noqa: E731
    r = thu('/kinh-te.rss')
    kt('lấy thử nói rõ số tin, tin nào bị lọc', (r['so'], r['loc'], r['vi']) == (3, 1, '') and [t['bo'] for t in r['ds']] == ['', 'cháy', ''], r)
    kt('đọc được cả kiểu Atom', (lambda t: t['so'] == 1 and t['ds'][0]['tieu'] == 'Hội sách mở cửa')(thu('/van-hoa.rss')), thu('/van-hoa.rss'))
    r = thu('https://baomoi-gia.vn/')
    kt('dán link trang chủ thì chỉ ra link RSS cùng tên miền', 'không phải link RSS' in r['vi'] and [g['link'] for g in r['goi_y']] == ['https://baomoi-gia.vn/kinh-te.rss', 'https://baomoi-gia.vn/van-hoa.rss'], r)
    r = {d: thu(d)['vi'] for d in ('/trong', '/xau.rss', '/cu.rss', '/nang.rss', '/ra.rss', '/khong-co')}
    kt('mỗi kiểu hỏng có câu báo riêng', len(set(r.values())) == 6 and all(r.values()) and '404' in r['/khong-co'] and 'cũ' in r['/cu.rss'] and 'nặng' in r['/nang.rss'], r)
    kt('lấy thử không lưu gì', len(chu.get(A + '/cai-dat')[1]['bao']) == 6)

    # ---------- Thêm ----------
    chu.post(A + '/cai-dat', {'bat': True})

    def cho(dk, lau=100):
        for _ in range(lau):
            t = chu.get(A + '/cai-dat')[1]
            if not t['dang'] and dk(t):
                break
            time.sleep(.1)
        return t
    cho(lambda t: t['luc'])
    s, r = chu.post(A + '/nguon', MOI)
    n = r['bao'][-1]
    kt('thêm được, tên miền và link tự gọn lại', s == 200 and (n['ten'], n['may'], n['them'], n['bat'], n['kenh']) == ('Báo Mới', 'baomoi-gia.vn', True, True, [['kinh-te', 'https://baomoi-gia.vn/kinh-te.rss'], ['van-hoa', 'https://baomoi-gia.vn/van-hoa.rss']]), n)
    lay = lambda: next((b for b in chu.get(A + '/cai-dat')[1]['bao'] if b['ma'] == n['ma']), {})  # noqa: E731
    cho(lambda t: lay()['so'])
    d = a.get(A)[1]
    tieu = {t['tieu']: t for t in d['ds']}
    kt('tin của báo mới hiện ngay, từ lọc áp dụng như báo có sẵn', {'Chợ hoa xuân đông khách', 'Hội sách mở cửa'} <= set(tieu) and 'Cháy lớn' not in str(d) and lay()['bo'] == 1, (tieu, lay()))
    kt('ảnh ở máy khác vẫn tải qua máy chủ', a.get(f"{A}/anh?ma={tieu['Chợ hoa xuân đông khách']['anh']}")[1] == to and 'http' not in str(d), tieu['Chợ hoa xuân đông khách'])
    kt('báo thêm khai trùng mã tin không sửa được tin của báo khác', 'Khánh thành cầu mới' in tieu and 'Gạo Việt' not in str(tieu), list(tieu))
    kt('người xem chọn được báo mới', n['ma'] in [b[0] for b in d['bao']] and a.post(A + '/chon', {'chu_de': ['kinh-te'], 'bao': [n['ma']]})[0] == 200 and [t['bao'] for t in a.get(A)[1]['ds']] == ['Báo Mới'])

    # ---------- Tắt, sửa, bỏ ----------
    kt('tắt thì tin thôi hiện, người đã chọn riêng báo đó vẫn có tin', chu.post(A + '/nguon/bat', {'ma': n['ma'], 'bat': False})[0] == 200 and 'Báo Mới' not in str(hr.get(A)[1]) and a.get(A)[1]['hien'] and 'Báo Mới' not in str(a.get(A)[1]['ds']))
    kt('tắt được cả báo có sẵn, bật lại được', [b['ten'] for b in chu.post(A + '/nguon/bat', {'ma': 'vtv', 'bat': False})[1]['bao'] if not b['bat']] == ['VTV', 'Báo Mới'] and 'VTV' not in str(hr.get(A)[1]) and all(b['bat'] or b['them'] for b in chu.post(A + '/nguon/bat', {'ma': 'vtv', 'bat': True})[1]['bao']))
    kt('mã lạ, giá trị lạ bị từ chối', [chu.post(A + '/nguon/bat', b)[0] for b in ({}, {'ma': 'la', 'bat': True}, {'ma': 'vtv', 'bat': 1}, {'ma': ['vtv'], 'bat': True})] == [404] * 4 and [chu.post(A + '/nguon/bo', b)[0] for b in ({}, {'ma': 'la'}, {'ma': 'vtv'}, {'ma': {}})] == [404, 404, 400, 404])
    ds = [b['ma'] for b in chu.get(A + '/cai-dat')[1]['bao'] if b['bat']]
    r = [chu.post(A + '/nguon/bat', {'ma': k, 'bat': False})[0] for k in ds]
    kt('luôn còn ít nhất một báo', r == [200] * 5 + [400], r)
    for k in ds:
        chu.post(A + '/nguon/bat', {'ma': k, 'bat': True})
    s, r = chu.post(A + '/nguon', {'ma': n['ma'], 'ten': 'Báo Mới', 'may': 'baomoi-gia.vn', 'kenh': mot('/van-hoa.rss', 'the-thao')})
    kt('sửa được, tin cũ của báo bị thay', s == 200 and r['bao'][-1]['kenh'] == [['the-thao', 'https://baomoi-gia.vn/van-hoa.rss']] and r['bao'][-1]['so'] == 0, r['bao'][-1])
    s, r = chu.post(A + '/nguon/bo', {'ma': n['ma']})
    kt('bỏ thì mất cả tin', s == 200 and len(r['bao']) == 6 and n['ma'] not in str(a.get(A)[1]['bao']))
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'))
    nk = str(c.execute("SELECT chi_tiet FROM nhat_ky WHERE viec='Cài đặt hệ thống'").fetchall())
    c.close()
    kt('có ghi nhật ký từng việc', all(f'Báo cho Tin tức ngoài giờ: {v}' in nk for v in ('thêm Báo Mới', 'sửa Báo Mới', 'tắt Báo Mới', 'bỏ Báo Mới', 'tắt VTV')))
    kt('lấy thử dồn dập thì phải chờ, không khóa phần gửi tin', 429 in [chu.post(A + '/nguon/thu', {'may': 'a.vn', 'link': '/x'})[0] for _ in range(22)] and chu.post('/tt/api/tc/rieng', {'nguoi': 2})[0] == 200)
