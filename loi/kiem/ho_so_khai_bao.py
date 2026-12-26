"""Hồ sơ theo khai báo: một dự án thử có đủ mọi kiểu ô, kịch bản rỗng, không có luật riêng. Chạy máy chủ thứ hai cạnh máy chủ của nhóm."""
import json
import os
import socket
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KHAI = {
    'ma': 'thu-ho-so', 'ten': 'Dự án thử', 'don_vi': 'bộ',
    'san_pham': [{'ma': 'A1', 'ten': 'Áo một', 'ngan': 'áo', 'gia': 100000}, {'ma': 'Q1', 'ten': 'Quần một', 'ngan': 'quần', 'gia': 50000}],
    'combo': [{'ten': 'Cả bộ', 'dong': {'A1': 1, 'Q1': 1}}],
    'truong': [
        {'khoa': 'chat_lieu', 'ten': 'Chất liệu', 'kieu': 'chu', 'nhom': 'Sở thích', 'loc': True, 'nhap': True, 'goi_y': ['Lụa', 'Đũi']},
        {'khoa': 'mo_ta_them', 'ten': 'Mô tả thêm', 'kieu': 'dai', 'nhom': 'Sở thích'},
        {'khoa': 'co_ao', 'ten': 'Cỡ hay mặc', 'kieu': 'chon', 'lua_chon': ['S', 'M', 'L'], 'nhom': 'Số đo', 'loc': True, 'nhap': True},
        {'khoa': 'mau_thich', 'ten': 'Màu thích', 'kieu': 'nhieu', 'lua_chon': {'do': 'Đỏ', 'den': 'Đen / than', 'xanh': 'Xanh'}, 'nhom': 'Sở thích', 'loc': True, 'nhap': True},
        {'khoa': 'sinh_nhat', 'ten': 'Sinh nhật', 'kieu': 'ngay', 'loc': True, 'nhap': True},
        {'khoa': 'chieu_cao', 'ten': 'Chiều cao', 'kieu': 'so', 'nhom': 'Số đo', 'loc': True, 'nhap': True},
        {'khoa': 'khach_si', 'ten': 'Khách sỉ', 'kieu': 'co', 'loc': True, 'nhap': True},
        {'khoa': 'noi_bo', 'ten': 'Ghi ngầm', 'kieu': 'chu', 'an': True}],
    'nhom_khach': {'khoa': 'co_ao', 'ten': 'Cỡ hay mặc'}}


def tao_du_an(goc):
    """Viết dự án thử vào goc/thu-ho-so, trả đường dẫn. Dùng được cả khi mở thử bằng tay."""
    d = os.path.join(goc, KHAI['ma'])
    os.makedirs(d, exist_ok=True)
    for ten, nd in (('du_an.json', KHAI), ('kich_ban.json', {})):
        with open(os.path.join(d, ten), 'w', encoding='utf-8') as f:
            json.dump(nd, f, ensure_ascii=False)
    return d


def kiem(t):
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        cong = s.getsockname()[1]
    env = {**os.environ, 'CRM_DU_AN': tao_du_an(t.tmp.name), 'CRM_DB': os.path.join(t.tmp.name, 'hs', 't.db'), 'CRM_PORT': str(cong), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1'}
    os.makedirs(os.path.dirname(env['CRM_DB']))
    sv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'server.py')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        _kiem(t, type(t.ql)(cong), env['CRM_DB'])
    finally:
        sv.terminate()
        sv.wait()


def _kiem(t, m, db):
    import sqlite3
    ok = t.ok
    for _ in range(150):
        try:
            m.get('me')
            break
        except OSError:
            time.sleep(.1)
    m.post('setup', name='Quản lý', username='quanly', password=t.mk)
    meta = m.get('meta')[1]
    ok('khai báo ra giao diện', [o['khoa'] for o in meta['du_an']['truong']] == [o['khoa'] for o in KHAI['truong']] and meta['du_an']['ten'] == 'Dự án thử', meta.get('du_an'))

    day = dict(chat_lieu=' Lụa tơ ', mo_ta_them='Dòng một\nDòng hai', co_ao='M', mau_thich=['xanh', 'do'], sinh_nhat='1990-05-20', chieu_cao=158, khach_si=True)
    st, r = m.post('khach/luu', name='Khách A', phone='0900000001', **day)
    ok('thêm khách đủ mọi kiểu ô', st == 200, r)
    a = r['id']
    c = m.get('khach/xem', id=a)[1]['khach']
    ok('đọc lại đúng kiểu', [c[k] for k in day] == ['Lụa tơ', 'Dòng một\nDòng hai', 'M', ['do', 'xanh'], '1990-05-20', 158, 1], {k: c[k] for k in day})
    for k, v in (('co_ao', 'XXL'), ('mau_thich', ['tím']), ('mau_thich', 'do'), ('mau_thich', [1]), ('sinh_nhat', '1990-13-40'), ('chieu_cao', 'cao')):
        ok(f'chặn giá trị sai: {k}={v}', m.post('khach/luu', id=a, **{k: v})[0] == 400)
    ok('khóa lạ bị bỏ qua', m.post('khach/luu', id=a, trong_kho=1, dnc=1, la_lam='x')[0] == 200 and m.get('khach/xem', id=a)[1]['khach']['trong_kho'] == 0)
    b = m.post('khach/luu', name='Khách B', phone='0900000002', co_ao='L', mau_thich=['den'])[1]['id']

    def loc(**q):
        s, d = m.get('khach', **q)
        return sorted(x['id'] for x in d['ds']) if s == 200 else s
    for q, dung in (({'o_co_ao': 'M'}, [a]), ({'o_mau_thich': 'den'}, [b]), ({'o_chat_lieu': 'lua'}, [a]), ({'o_sinh_nhat': '1990-05-20'}, [a]), ({'o_chieu_cao': 158}, [a]),
                    ({'o_khach_si': 1}, [a]), ({'o_khach_si': 0}, [b]), ({'o_co_ao': 'M', 'o_mau_thich': 'den'}, []), ({'o_noi_bo': 'x'}, [a, b]),
                    ({'o_co_ao': "M' OR 1=1"}, 400), ({'o_mau_thich': 'tím'}, 400), ({"o_x) OR 1=1--": '1'}, [a, b])):
        ok(f'lọc {q}', loc(**q) == dung, loc(**q))
    d0 = next(x for x in m.get('khach')[1]['ds'] if x['id'] == a)
    ok('danh sách kèm ô, không kèm ô ẩn', d0['o'].get('mau_thich') == ['do', 'xanh'] and 'noi_bo' not in d0['o'], d0.get('o'))

    # Hai người sửa cùng ô
    ok('sửa cùng ô thì báo', m.post('khach/luu', id=a, mau_thich=['den'], goc={'mau_thich': ['do']})[0] == 409)
    ok('thứ tự lựa chọn khác vẫn sửa được', m.post('khach/luu', id=a, mau_thich=['den'], goc={'mau_thich': ['xanh', 'do']})[0] == 200)
    nk = m.get('nhat_ky')
    ok('nhật ký ghi chữ, không ghi mã', nk[0] != 200 or 'Đen / than' in json.dumps(nk[1], ensure_ascii=False), nk[1])

    # Nhập từ tệp
    tep = ('Họ tên,SĐT,Cỡ hay mặc,Màu thích,Sinh nhật,Chiều cao,Khách sỉ,Chất liệu\n'
           'Khách C,0900000003,l,"đỏ; than",25/12/1988,160,có,Đũi\nKhách D,0900000004,XXL,"đỏ, tím",hôm qua,cao,,\n').encode()
    st, x = m.goi('POST', '/api/nhap/xem?ten=a.csv', raw=tep)
    ok('đọc tệp', st == 200 and not x['bo_cot'], x)
    c1, d1 = x['dong']
    ok('hiểu đủ mọi kiểu', c1['o'] == dict(co_ao='L', mau_thich=['do', 'den'], sinh_nhat='1988-12-25', chieu_cao=160, khach_si=1, chat_lieu='Đũi') and not c1['note'], c1)
    ok('chữ không khớp giữ vào ghi chú', d1['o'] == {'mau_thich': ['do']} and all(s in d1['note'] for s in ('Cỡ hay mặc: XXL', 'tím', 'Sinh nhật: hôm qua', 'Chiều cao: cao')), d1)
    ok('nhập', m.post('nhap/luu', dong=x['dong'])[1].get('so') == 2)
    ok('khách nhập có ô riêng', len(loc(o_co_ao='L')) == 2)
    ok('dòng nhập sai kiểu bị chặn', m.post('nhap/luu', dong=[dict(phone='0900000009', o={'co_ao': 'XXL'})])[0] == 400)
    s, tep = m.goi('GET', '/api/xuat/khach')
    ok('xuất có ô riêng', s == 200 and tep[:2] == b'PK')

    # Khách cũ chưa chăm
    q = sqlite3.connect(db)
    q.execute('UPDATE customers SET trong_kho=1, owner_id=NULL WHERE id=?', (b,))
    q.execute("UPDATE tasks SET status='huy' WHERE customer_id=?", (b,))
    q.commit()
    q.close()
    d = m.get('khach', dem=1)[1]
    ok('danh sách không hiện khách cũ', b not in [x['id'] for x in d['ds']] and d['kho'] == 1 and d['tat_ca'] == d['tong'] == 3, d)
    d = m.get('khach', dem=1, kho=1)[1]
    ok('mục khách cũ chưa chăm', [x['id'] for x in d['ds']] == [b] and d['tong'] == 1 and d['tat_ca'] == 3, d)
    ok('tìm theo số vẫn thấy khách cũ', loc(q='0900000002') == [b])
    ok('bảng tiến trình không tính khách cũ', sum(c['tong'] for c in m.get('bang')[1]['cot']) == 3)
    v = m.get('viec/hom_nay')[1]
    ok('không tính là chưa giao, chưa lịch', v['chua_giao'] == 3 and v['chua_lich'] == 0, (v['chua_giao'], v['chua_lich']))
    k = m.get('bao_cao/khach_hang')[1]
    ok('báo cáo chia theo ô đã khai, không tính khách cũ', k['nay']['moi'] == 3 and {x['ten']: x['so'] for x in k['chia']['nhom_khach']} == {'M': 1, 'L': 1, 'Chưa hỏi': 1}, k['chia'].get('nhom_khach'))
    ok('hiệu quả chia theo ô đã khai', 'nhom_khach' in m.get('bao_cao/hieu_qua')[1]['chot'])
    u = m.get('me')[1]['user']['id']
    ok('giao khách cũ là đem ra chăm', m.post('khach/giao', ids=[b], owner_id=u)[0] == 200 and m.get('khach/xem', id=b)[1]['khach']['trong_kho'] == 0 and m.get('khach', dem=1)[1]['kho'] == 0)
    for p in ('bao_cao/hoi_thoai', 'bao_cao/nhan_su', 'viec', 'viec/dem'):
        s, r = m.get(p)
        ok(f'{p} chạy với kịch bản rỗng', s == 200, r)
