"""Kiểm màn Landing quảng cáo: chỉ Chủ hệ thống; việc máy tự xét không tích tay được; số khách đếm đúng nơi nhận, đúng camp, bỏ rác; giá mỗi khách không lệch kỳ; trang chỉ người đã đăng nhập mở được. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/landing_kiem.py   Thêm --giu <tệp> để giữ máy mở cho việc soi màn, ghi cổng ra tệp."""
import http.client
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

os.environ['HP_PROXY'] = '1'
G, CB, CHI, F, TRANG = '/tt/api/landing', '/tt/api/landing/chuan-bi', '/tt/api/landing/chi', '/tt/api/khach-web/form', 'https://trang.thu.vn'
THU = os.path.join(GOC, 'trung_tam', 'landing')

with May(8772) as m:
    kt = m.kt
    chu, a, gd = (m.nguoi(t) for t in ('chu', 'a', 'gd'))

    def tho(d, ck=''):
        c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20)
        c.request('GET', d, None, {'Cookie': ck})
        r = c.getresponse()
        t = r.read()
        c.close()
        return r.status, r.getheader('Content-Type') or '', t

    def trang(ma='khach-nguoi'):
        return next(t for t in chu.get(G)[1]['trang'] if t['ma'] == ma)

    # ---------- Quyền ----------
    for ten, u in (('nhân viên', a), ('lãnh đạo', gd)):
        kt(f'{ten} không xem, không ghi được', [u.get(G)[0], u.post(G, {})[0], u.post(CB, {})[0], u.get(CHI + '?ma=khach-nguoi')[0], u.post(CHI, {})[0]] == [403] * 5)
        kt(f'{ten} không có màn trong menu', 'landing' not in u.get('/tt/api/toi')[1]['user']['quyen'])
    kt('Chủ hệ thống có màn', 'landing' in chu.get('/tt/api/toi')[1]['user']['quyen'])
    ma, d = chu.get(G)
    kt('đủ năm trang, đúng thứ tự ưu tiên', ma == 200 and [t['uu_tien'] for t in d['trang']] == [1, 2, 3, 4, 5], d)
    kt('chưa chạy thì số chia là trống, không phải 0', all(t['so']['gia'] is None and t['so']['ti_bam'] is None and t['so']['ti_de_lai'] is None for t in d['trang']))

    # ---------- Tệp trang: có thật, cần đăng nhập, không lọt ra ngoài thư mục ----------
    for t in d['trang']:
        for duoi in ('.html', '.css', '.js'):
            s, loai, _ = tho(f"/tt/landing/{t['ma']}{duoi}", chu.ck)
            kt(f"mở được {t['ma']}{duoi}", s == 200 and ('html' in loai or 'css' in loai or 'javascript' in loai), (s, loai))
        h = open(os.path.join(THU, t['ma'] + '.html'), encoding='utf-8').read()
        kt(f"{t['ma']}: tiêu đề A, B trên trang khớp hồ sơ", re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h.split('<h1', 1)[1].split('>', 1)[1].split('</h1>')[0])).strip() == t['tieu_de']['a'] and t['tieu_de']['b'] in h.replace('&quot;', '"'))
        kt(f"{t['ma']}: không mã chạy ngay trong trang, không gọi nơi lạ", not re.search(r'<script(?![^>]*\bsrc=)|\son[a-z]+=|(?:src|href)="(?:https?:)?//', h))
        goi = set(re.findall(r'(?:src|href|srcset)="([^"#?: ]+)"', h)) | set(re.findall(r'url\([\'"]?([^\'")#:]+)', open(os.path.join(THU, t['ma'] + '.css'), encoding='utf-8').read()))
        kt(f"{t['ma']}: mọi tệp trang gọi tới đều có", not [g for g in goi if not os.path.isfile(os.path.join(THU, g))], [g for g in goi if not os.path.isfile(os.path.join(THU, g))])
        kt(f"{t['ma']}: có nơi để lại số và lời xin đồng ý", 'data-crm-nhan' in h)
        for anh in (f"xem-{t['ma']}.webp", f"xem-{t['ma']}-dt.webp"):
            kt(f'có ảnh xem trước {anh}', os.path.isfile(os.path.join(THU, 'anh', anh)))
    kt('chưa đăng nhập không mở được trang', tho('/tt/landing/khach-nguoi.html')[0] != 200 and tho('/tt/landing/anh/viec.webp')[0] != 200)
    for xau in ('/tt/landing/ho-so.json', '/tt/landing/DOC.md', '/tt/landing/../may_chu.py', '/tt/landing/anh/../ho-so.json', '/tt/landing/%2e%2e/nen.py', '/tt/landing/anh/../../web/js/core.js'):
        kt(f'không đưa ra {xau}', b'"trang"' not in tho(xau, chu.ck)[2] and tho(xau, chu.ck)[0] != 200)

    # ---------- Trạng thái ----------
    goc = {'ma': 'khach-nguoi', 'sua': 0, 'tt': 'san', 'link': '', 'form_id': None, 'ghi_chu': ''}
    f1, f2 = (chu.post(F, {'ten': t, 'trang': [TRANG], 'nguoi': []})[1]['id'] for t in ('Landing thử', 'Landing khác'))
    for xau in ({'ma': 'la'}, {'tt': 'la'}, {'link': 'http://a.vn'}, {'link': 'javascript:alert(1)'}, {'link': 'https://a.vn/"onclick'}, {'link': 'https://x@a.vn'}, {'form_id': 99999}, {'form_id': 'x'}, {'tt': 'chay'}, {'tt': 'chay', 'link': TRANG + '/crm'}, {'tt': 'chay', 'form_id': f1}):
        kt(f'từ chối {xau}', chu.post(G, {**goc, **xau})[0] == 400)
    kt('đủ link và nơi nhận thì chạy được', chu.post(G, {**goc, 'tt': 'chay', 'link': TRANG + '/crm', 'form_id': f1, 'ghi_chu': '<b>thử</b>'})[0] == 200)
    kt('cảnh báo địa chỉ đếm theo trang còn thiếu', [c['ten'] for c in chu.get(G)[1]['chung']['chan'] if c.get('khoa') == 'link'] == ['Còn 4 trang chưa có địa chỉ công khai'])
    t = trang()
    kt('giữ đúng điều vừa lưu', (t['tt'], t['link'], t['form_id'], t['ghi_chu'], t['sua']) == ('chay', TRANG + '/crm', f1, '<b>thử</b>', 1), t)
    kt('bản cũ không đè bản mới', chu.post(G, goc)[0] == 409)

    # ---------- Chuẩn bị ----------
    def xong(khoa):
        return next(v['xong'] for v in trang()['chuan_bi'] if v['khoa'] == khoa)
    kt('máy tự xét link, nơi nhận', xong('link') and xong('form'))
    kt('việc máy xét không tích tay được', chu.post(CB, {'ma': 'khach-nguoi', 'khoa': 'form', 'xong': False})[0] == 400)
    kt('tích, bỏ tích', chu.post(CB, {'ma': 'khach-nguoi', 'khoa': 'thu', 'xong': True})[0] == 200 and xong('thu') and chu.post(CB, {'ma': 'khach-nguoi', 'khoa': 'thu', 'xong': False})[0] == 200 and not xong('thu'))
    kt('từ chối việc lạ', [chu.post(CB, b)[0] for b in ({'ma': 'la', 'khoa': 'thu', 'xong': True}, {'ma': '', 'khoa': 'thu', 'xong': True}, {'ma': 'khach-nguoi', 'khoa': 'pixel', 'xong': True}, {'ma': 'khach-nguoi', 'khoa': 'thu', 'xong': 'x'})] == [400] * 4)
    kt('việc dùng chung ghi một lần cho cả năm trang', chu.post(CB, {'ma': '', 'khoa': 'pixel', 'xong': True})[0] == 200 and [v['xong'] for v in chu.get(G)[1]['chuan_bi_chung'] if v['khoa'] == 'pixel'] == [True])

    # ---------- Số chạy ----------
    nay = chu.get(G)[1]['hom_nay']
    mau = {'ma': 'khach-nguoi', 'ngay': nay, 'chi': 600000, 'xem': 20000, 'bam': 400}
    for xau in ({'ngay': '2099-01-01'}, {'ngay': '2020-01-01'}, {'ngay': '20270101'}, {'chi': -1}, {'chi': 1.5}, {'chi': True}, {'chi': 10**12}, {'bam': 20001}, {'ma': 'la'}):
        kt(f'từ chối số chạy {xau}', chu.post(CHI, {**mau, **xau})[0] == 400)
    kt('ghi số một ngày', chu.post(CHI, mau)[0] == 200 and chu.get(CHI + '?ma=khach-nguoi')[1]['ds'] == [{k: mau[k] for k in ('ngay', 'chi', 'xem', 'bam')}])
    s = trang()['so']
    kt('chưa có khách thì giá mỗi khách trống', s['gia'] is None and s['ti_bam'] == 2.0 and s['ti_de_lai'] == 0.0, s)

    mf = {f['id']: f['ma'] for f in chu.get(F)[1]['ds']}

    def gui(fid, camp, ban, so, bay=''):
        c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20)
        c.request('POST', f'/nhan/{mf[fid]}', json.dumps({'ten': 'Khách Thử', 'sdt': so, 'trang': TRANG + '/crm', 'dong_y': True, 'utm_campaign': camp, 'utm_content': ban, 'web': bay}).encode(),
                  {'X-Forwarded-For': '203.0.113.' + so[-2:].lstrip('0'), 'X-Forwarded-Proto': 'https', 'Content-Type': 'text/plain', 'User-Agent': 'Mozilla/5.0 Chrome/131.0', 'Origin': TRANG})
        r = c.getresponse().status
        c.close()
        return r
    kt('khách gửi từ trang được nhận', [gui(f1, 'crm-khach-nguoi', 'mau-1.ban-a', '0900000011'), gui(f1, 'crm-khach-nguoi', 'ban-b', '0900000012'), gui(f1, 'crm-khach-nguoi', 'ban-a', '0900000013'), gui(f1, 'crm-don-hoan', 'ban-a', '0900000014'), gui(f2, 'crm-khach-nguoi', 'ban-a', '0900000015')] == [200] * 5)
    s = trang()['so']
    kt('đếm đúng nơi nhận, đúng camp, tách A B', (s['tong'], s['a'], s['b']) == (3, 2, 1), s)
    kt('giá mỗi khách, tỷ lệ để lại số', s['gia'] == 200000 and s['ti_de_lai'] == 0.8, s)
    kh = chu.get('/tt/api/khach-web')[1]['ds']
    k = [x for x in kh if x['form'] == 'Landing thử']
    chu.post('/tt/api/khach-web', {'id': k[0]['id'], 'sua': k[0]['sua'], 'tt': 'rac', 'phu_trach': None, 'ghi_chu': ''})
    chu.post('/tt/api/khach-web', {'id': k[1]['id'], 'sua': k[1]['sua'], 'tt': 'hen', 'phu_trach': None, 'ghi_chu': ''})
    chu.post(G, {**goc, 'ma': 'don-hoan', 'form_id': f1})
    s, s2 = trang()['so'], trang('don-hoan')['so']
    kt('bỏ rác, tính người đã liên hệ', s['tong'] + s2['tong'] == 3 and s['da_goi'] + s2['da_goi'] == 1 and s['hen'] + s2['hen'] == 1, (s, s2))
    kt('ghi lại cùng ngày thì thay, bằng 0 hết thì bỏ', chu.post(CHI, {**mau, 'chi': 5})[0] == 200 and trang()['so']['chi'] == 5 and chu.post(CHI, {**mau, 'chi': 0, 'xem': 0, 'bam': 0})[0] == 200 and trang()['so']['ngay'] == 0)

    if '--giu' in sys.argv:
        chu.post(CHI, mau)
        with open(sys.argv[sys.argv.index('--giu') + 1], 'w') as f:
            json.dump({'cong': m.cong, 'ck': chu.ck}, f)
        while True:
            time.sleep(60)
