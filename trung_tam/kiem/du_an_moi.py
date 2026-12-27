"""Kiểm tạo và thiết lập dự án với lõi thật. Chạy: python -X utf8 -B trung_tam/kiem/du_an_moi.py [cổng, mặc định 8720] [--giu]
Tự mở một Trung tâm trong thư mục tạm (đặt HP_TAM để chọn nơi). --giu: xong thì để Trung tâm chạy tiếp cho tới khi bấm Enter hoặc bị tắt."""
import json
import os
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time
import zlib

GIU = '--giu' in sys.argv
sys.argv = [a for a in sys.argv if a != '--giu']
if len(sys.argv) < 2:
    sys.argv.append('8720')
KIEM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(KIEM))
from kiem_tra import CONG, Nguoi, cho, _sai, kt  # noqa: E402

H = os.path.dirname(os.path.dirname(KIEM))
MK = 'mat-khau-thu-2026'  # chỉ dùng trong thư mục tạm


def anh_png(n=8):
    khuc = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + khuc(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 2, 0, 0, 0)) + khuc(b'IDAT', zlib.compress((b'\0' + b'\x1b\x3a\x6b' * n) * n)) + khuc(b'IEND', b'')


def mo_may(goc, them=None):
    ma = os.path.join(goc, 'ma')  # xếp như máy chủ thật: thư mục mã không có du_an, các dự án nằm nơi khác
    if not os.path.isdir(ma):
        for t in ('loi', 'trung_tam'):
            shutil.copytree(os.path.join(H, t), os.path.join(ma, t), ignore=shutil.ignore_patterns('__pycache__', 'kiem'))
        shutil.copyfile(os.path.join(H, 'chay.py'), os.path.join(ma, 'chay.py'))
    mt = {**os.environ, 'HP_PORT': str(CONG), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': os.path.join(goc, 'dl'), 'HP_DU_AN': os.path.join(goc, 'du_an'), 'HP_NHIP_GOM': '3600', **(them or {})}
    with open(os.path.join(goc, 'ra.log'), 'ab') as f:
        p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(ma, 'chay.py')], env=mt, stdout=f, stderr=f)
    la = Nguoi()

    def len_chua():
        try:
            return la.get('/tt/api/toi')[0] == 200
        except OSError:
            return False
    if not cho(len_chua, 20):
        p.kill()
        raise SystemExit('Trung tâm không mở được, xem ' + goc)
    return p


def main():
    goc = tempfile.mkdtemp(prefix='da-', dir=os.environ.get('HP_TAM'))
    da, dl = os.path.join(goc, 'du_an'), os.path.join(goc, 'dl')
    shutil.copytree(os.path.join(H, 'du_an', '_mau'), os.path.join(da, '_mau'))
    # Dự án nguồn có đủ thứ không được chép: api, quyền riêng, tệp py
    os.makedirs(os.path.join(da, 'nguon'))
    ghi = lambda tep, d: open(os.path.join(da, *tep.split('/')), 'w', encoding='utf-8').write(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False))
    doc = lambda tep: json.load(open(os.path.join(da, *tep.split('/')), encoding='utf-8'))
    ghi('nguon/du_an.json', {'ma': 'nguon', 'ten': 'Nhà Nguồn', 'don_vi': 'hộp', 'bien_the': ['size'], 'san_pham': [{'ma': 'x', 'ten': 'Trà X', 'gia': 5000, 'size': ['S']}],
        'combo': [{'ten': 'Đôi', 'dong': {'x': 2}}], 'truong': [{'khoa': 'gu', 'ten': 'Gu uống', 'kieu': 'nhieu', 'lua_chon': {'dam': 'Đậm', 'nhat': 'Nhạt'}, 'loc': True, 'nhom': 'Gu'}],
        'quyen': [['Riêng', [['rieng_xem', 'Xem riêng', '']]]], 'vai_tro': {'sale': {'them': ['rieng_xem']}}, 'api': ['rieng'], 'nhom_khach': {'khoa': 'gu', 'ten': 'Gu'}})
    ghi('nguon/rieng.py', 'KQ = 1\n')
    kb = doc('_mau/kich_ban.json')
    kb['buoc'][0]['loi'] = 'Em gọi từ Nhà Nguồn ạ.'
    ghi('nguon/kich_ban.json', kb)
    # Dấu vết lần tạo bị ngắt ngang: phải được dọn khi mở
    os.makedirs(os.path.join(da, 'do-dang'))
    ghi('do-dang/du_an.json', {'ma': 'do-dang', 'ten': 'Dở dang'})
    os.makedirs(os.path.join(dl, 'trung-tam'))
    os.makedirs(os.path.join(dl, 'do-dang'))
    os.makedirs(os.path.join(da, '_tam-0123456789ab'))
    with open(os.path.join(dl, 'trung-tam', 'dang-tao.json'), 'w') as f:
        f.write('{"ma": "do-dang"}')

    with sqlite3.connect(os.path.join(dl, 'trung-tam', 'crm.db')) as c:  # dữ liệu bản trước: chưa có cột avatar, giới tính, cho_gui
        c.executescript("""CREATE TABLE tai_khoan(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, ten_dang_nhap TEXT NOT NULL UNIQUE, mk TEXT,
              vai_he_thong TEXT NOT NULL DEFAULT 'thanh_vien', hoat_dong INTEGER NOT NULL DEFAULT 1, tao TEXT, vao_luc TEXT);
            CREATE TABLE thanh_vien(tai_khoan_id INTEGER NOT NULL, du_an_id INTEGER NOT NULL, nguoi_id INTEGER, mo INTEGER NOT NULL DEFAULT 1,
              cho_khoa INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(tai_khoan_id, du_an_id)) WITHOUT ROWID;""")
    c.close()

    p = mo_may(goc)
    try:
        kt('Dọn lần tạo dở lúc mở', not any(os.path.exists(os.path.join(a, b)) for a, b in ((da, 'do-dang'), (dl, 'do-dang'), (da, '_tam-0123456789ab'), (dl, 'trung-tam/dang-tao.json'))))
        chu, nv, la = Nguoi(), Nguoi(), Nguoi()
        chu.c.timeout = 120
        assert chu.post('/tt/api/cai', {'ten': 'Chủ Thử', 'ten_dang_nhap': 'chu', 'mat_khau': MK})[0] == 200
        i_chu = chu.get('/tt/api/toi')[1]['user']['id']
        i_ql = chu.post('/tt/api/nhan-su/luu', {'ten': 'Quản Lý Thử', 'ten_dang_nhap': 'quanly1', 'mat_khau': MK})[1]['id']
        nv.vao('quanly1@thu.vn', MK)
        kt('Chỉ Chủ dùng được', nv.get('/tt/api/du-an/ds')[0] == 403 and nv.post('/tt/api/du-an/tao', {})[0] == 403 and nv.post('/tt/api/du-an/logo', b'x')[0] == 403 and la.post('/tt/api/du-an/sua')[0] == 401)
        kt('Dự án nguồn chạy', cho(lambda: any(d['ma'] == 'nguon' and d['trang_thai'] == 'chay' for d in chu.get('/tt/api/du-an/ds')[1]['ds']), 60), chu.get('/tt/api/du-an/ds'))

        # ---- Logo
        png = anh_png()
        lg = lambda ten, d: chu.post('/tt/api/du-an/logo?ten=' + ten, d)
        kt('Logo sai loại, quá nặng bị chặn', [lg('a.png', b'<svg onload=x>')[0], lg('a.svg', png)[0], lg('a.png', png + b'0' * (2 << 20))[0], lg('a.png', png[:20])[0]] == [400] * 4)
        m, d = lg('..%5C..%5Ca.png', png)
        the = d.get('the', '')
        kt('Tên logo do máy chủ đặt', m == 200 and len(the) == 36 and the.endswith('.png'), d)

        # ---- Tạo từ khung chung
        kh = chu.get('/tt/api/du-an/khung')[1]['khung']
        thu = {**kh, 'ten': 'Khách thử', 'ma': 'khach-thu', 'mo_ta': 'Để thử', 'don_vi': 'hộp', 'logo': the, 'khung': '', 'bien_the': ['mau_sac', 'size'], 'quan_ly': i_ql, 'kem_toi': True,
               'san_pham': [{'k': 1, 'ten': 'Áo thun', 'gia': 150000, 'mau_sac': ['Đỏ', 'Xanh'], 'size': ['M', 'L']}, {'k': 2, 'ten': 'Áo thun', 'gia': 0}],
               'combo': [{'ten': 'Cặp', 'dong': [{'k': 1, 'so': 1}, {'k': 2, 'so': 1}]}],
               'truong': [{'ten': 'Order', 'kieu': 'chu', 'nhap': True}, {'ten': 'Hay mặc', 'kieu': 'nhieu', 'lua_chon': [{'ten': 'Đi làm'}, {'ten': 'Ở nhà'}], 'loc': True},
                          {'ten': 'Tên', 'kieu': 'chon', 'lua_chon': [{'ten': 'Một'}, {'ten': 'Hai'}], 'loc': True, 'nhap': True}, {'ten': 'Chiều cao', 'kieu': 'so'}, {'ten': 'Đã xem', 'kieu': 'co'}],
               'moc_follow': [{'n': 2, 'ten': 'Gửi hình'}, {'n': 9, 'ten': 'Hỏi lại'}]}
        tao = lambda **k: chu.post('/tt/api/du-an/tao', {**thu, **k})
        sai = [tao(ma=m)[0] for m in ('A', 'a', '../x', 'tt', 'api', '_mau', 'con', 'a' * 40, 'a b', None, ['x'], 'a-')]
        kt('Mã sai bị chặn', sai == [400] * len(sai), sai)
        o = lambda **k: [{'ten': 'Ô', 'kieu': 'chu', **k}]
        sai = [tao(**k) for k in ({'truong': o(khoa='name; DROP TABLE x')}, {'truong': o(kieu='TEXT')}, {'truong': o(kieu='chon')}, {'truong': [{'ten': f'Ô {i}', 'kieu': 'chu'} for i in range(41)]},
                                  {'truong': o() + o()}, {'ten': ''}, {'ten': 'x' * 61}, {'logo': '../../a.png'}, {'logo': 'f' * 32 + '.png'}, {'san_pham': [{'ten': 'A', 'gia': -1}]}, {'san_pham': [{'ten': 'A', 'gia': 1.5}]},
                                  {'combo': [{'ten': 'C', 'dong': [{'k': 9, 'so': 1}]}]}, {'moc_follow': []}, {'moc_follow': [{'n': 0, 'ten': 'x'}]}, {'moc_cskh': [{'n': 1, 'ten': 'Gửi hình'}]},
                                  {'quan_ly': 999}, {'truong': 'x'}, {'san_pham': [1]}, {'nguon': []}, {'khung': 'khong-co'}, {'khung': '../_mau'})]
        kt('Nội dung sai bị chặn, có câu báo', all(m in (400, 404) and d.get('loi') for m, d in sai), [(m, d) for m, d in sai if m not in (400, 404)])
        kt('Chặn xong không sót gì', sorted(os.listdir(da)) == ['_mau', 'nguon'] and not os.path.exists(os.path.join(dl, 'khach-thu')), os.listdir(da))
        t0 = time.time()
        m, d = tao()
        kt('Tạo dự án', m == 200 and d.get('ma') == 'khach-thu', d)
        print(f'  Tạo mất {time.time() - t0:.1f} giây')
        khai = doc('khach-thu/du_an.json')
        khoa = [t['khoa'] for t in khai['truong']]
        kt('Khóa ô do máy chủ đặt, có tiền tố', khoa == ['o_order', 'o_hay_mac', 'o_ten', 'o_chieu_cao', 'o_da_xem'], khoa)
        kt('Mã sản phẩm không trùng, combo đúng', [s['ma'] for s in khai['san_pham']] == ['ao_thun', 'ao_thun_2'] and khai['combo'][0]['dong'] == {'ao_thun': 1, 'ao_thun_2': 1}, khai['san_pham'])
        with open(os.path.join(da, 'khach-thu', 'kich_ban.json'), encoding='utf-8') as f:
            chu_kb = f.read()
        kbm = json.loads(chu_kb)
        kt('Kịch bản mang tên mới, mốc khớp', '[Tên thương hiệu]' not in chu_kb and 'bên Khách thử' in chu_kb and [c['moc'] for c in kbm['follow'] if c['moc'] is not None] == [0, 2, 9])
        kt('Logo hiện được, tệp tạm đã xóa', chu.get('/tt/logo/khach-thu', tho=True) == (200, png) and not os.listdir(os.path.join(dl, 'trung-tam', 'tam-logo')))
        me = nv.get('/khach-thu/api/me')
        kt('Quản lý và Chủ đều vào được', me[0] == 200 and chu.get('/khach-thu/api/me')[0] == 200 and nv.get('/khach-thu/')[0] == 200, me)
        # ---- Dùng thật: thêm khách, tạo đơn
        m, k = nv.post('/khach-thu/api/khach/luu', {'xung_ho': 'Chị', 'name': 'Khách A', 'phone': '0901234567', 'o_order': 'thử', 'o_hay_mac': ['di_lam'], 'o_ten': 'Hai', 'o_chieu_cao': 160, 'o_da_xem': True})
        kt('Thêm khách kèm ô riêng', m == 200 and k.get('id'), k)
        with sqlite3.connect(os.path.join(dl, 'khach-thu', 'crm.db')) as c:
            c.row_factory = sqlite3.Row
            r = dict(c.execute('SELECT * FROM customers').fetchone() or {})
            kt('Ô riêng lưu đúng cột', (r.get('o_order'), r.get('o_hay_mac'), r.get('o_ten'), r.get('o_chieu_cao'), r.get('o_da_xem')) == ('thử', '["di_lam"]', 'Hai', 160, 1), {k: v for k, v in r.items() if k.startswith('o_')})
            # Ghi thẳng để các phép kiểm sau không phụ thuộc màn Khách
            c.execute("UPDATE customers SET o_order='thử', o_hay_mac='[\"di_lam\"]', o_ten='Hai', o_chieu_cao=160, o_da_xem=1")
            c.execute('UPDATE san_pham SET gia_duyet=1')
        c.close()
        m, d = nv.post('/khach-thu/api/don/tao', {'customer_id': k.get('id'), 'dong': [{'ma': 'ao_thun', 'mau_sac': 'Đỏ', 'size': 'M', 'so_luong': 2}], 'discount': 0, 'ship': 0, 'receiver': 'Khách A', 'phone': '0901234567',
                          'address': 'Số 1 đường Thử, Hà Nội', 'pay': 'COD', 'eta': time.strftime('%Y-%m-%d', time.localtime(time.time() + 3 * 86400)), 'note': '', 'checklist': [True] * len(khai['checklist'])})
        kt('Tạo đơn', m == 200 and d.get('id'), d)

        # ---- Trùng mã, còn dữ liệu cũ
        kt('Mã trùng: báo 409, dự án cũ còn nguyên', tao()[0] == 409 and nv.get('/khach-thu/api/me')[0] == 200)
        os.makedirs(os.path.join(dl, 'con-cu'))
        kt('Mã còn dữ liệu cũ: báo 409, không đụng', tao(ma='con-cu')[0] == 409 and os.path.isdir(os.path.join(dl, 'con-cu')) and not os.path.exists(os.path.join(da, 'con-cu')))

        # ---- Chép từ dự án khác
        kn = chu.get('/tt/api/du-an/khung?ma=nguon')[1]['khung']
        m, d = chu.post('/tt/api/du-an/tao', {**kn, 'ten': 'Bản Chép', 'ma': 'ban-chep', 'khung': 'nguon', 'quan_ly': i_chu, 'logo': ''})
        kt('Chép từ dự án đang có', m == 200, d)
        kc = doc('ban-chep/du_an.json')
        kt('Không chép phần riêng', not any(x in kc for x in ('api', 'js', 'css', 'quyen', 'vai_tro')) and sorted(os.listdir(os.path.join(da, 'ban-chep'))) == ['du_an.json', 'hinh', 'kich_ban.json'], list(kc))
        kt('Chép đủ ô, nhóm, sản phẩm, combo', kc['truong'][0] | {'loc': True} == {'khoa': 'gu', 'ten': 'Gu uống', 'kieu': 'nhieu', 'lua_chon': {'dam': 'Đậm', 'nhat': 'Nhạt'}, 'loc': True, 'nhom': 'Gu'}
           and kc['nhom_khach']['khoa'] == 'gu' and kc['combo'][0]['dong'] == {'tra_x': 2} and kc['san_pham'][0]['size'] == ['S'], kc)
        kt('Kịch bản đổi tên thương hiệu cũ', doc('ban-chep/kich_ban.json')['buoc'][0]['loi'] == 'Em gọi từ Bản Chép ạ.')
        kt('Không có khách nào chép sang', next(d for d in chu.get('/tt/api/du-an/ds')[1]['ds'] if d['ma'] == 'ban-chep')['khach'] == 0)

        # ---- Thiết lập
        x_ = lambda ma='khach-thu': chu.get('/tt/api/du-an/xem?ma=' + ma)[1]
        sua = lambda d, **k: chu.post('/tt/api/du-an/sua', {**d, 'logo': '', **k})
        d = x_()
        kt('Biết ô nào đã có dữ liệu', all(t['giu'] == 'du_lieu' for t in d['truong']), [(t['ten'], t['giu']) for t in d['truong']])
        tr = d['truong']
        kt('Ô có dữ liệu: không xóa, đổi kiểu, bỏ lựa chọn', [sua(d, truong=tr[1:])[0], sua(d, truong=[{**tr[0], 'kieu': 'so'}, *tr[1:]])[0], sua(d, truong=[tr[0], {**tr[1], 'lua_chon': tr[1]['lua_chon'][:1]}, *tr[2:]])[0]] == [400] * 3)
        moi = [{**tr[0], 'an': True}, {**tr[1], 'lua_chon': [{**tr[1]['lua_chon'][0], 'ten': 'Đi làm hằng ngày'}, tr[1]['lua_chon'][1], {'ten': 'Đi chơi'}]}, *tr[2:], {'ten': 'Ghi thêm', 'kieu': 'dai'}]
        m, k2 = sua(d, ten='Khách thử 2', truong=moi, moc_cskh=[{'n': 0, 'ten': 'Hướng dẫn'}, {'n': 77, 'ten': 'Mốc mới'}], bien_the=[])
        khai = doc('khach-thu/du_an.json')
        kt('Lưu thiết lập', m == 200 and khai['ten'] == 'Khách thử 2' and khai['truong'][0]['an'] and khai['truong'][1]['lua_chon'] == {'di_lam': 'Đi làm hằng ngày', 'o_nha': 'Ở nhà', 'di_choi': 'Đi chơi'}
           and khai['truong'][5]['khoa'] == 'o_ghi_them' and khai['ma'] == 'khach-thu' and khai['bien_the'] == ['mau_sac', 'size'], (k2, khai))
        kt('Dự án chạy lại với thiết lập mới', nv.get('/khach-thu/api/me')[0] == 200 and nv.post('/khach-thu/api/khach/luu', {'id': k['id'], 'o_ghi_them': 'dài'})[0] == 200)
        ls = os.listdir(os.path.join(da, 'khach-thu', 'lich-su'))
        kt('Có bản cũ trong lịch sử', len(ls) == 1 and doc(f'khach-thu/lich-su/{ls[0]}/du_an.json')['ten'] == 'Khách thử', ls)
        kt('Mốc mới có câu nhắn', any(c['moc'] == 77 and c['muc_tieu'] == 'Mốc mới' for c in doc('khach-thu/kich_ban.json')['cskh']))
        kt('Sửa trên bản cũ: báo 409', sua(d, ten='Khác')[0] == 409)
        d = x_()
        kt('Lưu không đổi gì thì không mở lại', sua(d)[1].get('doi') is False)
        kt('Dự án có phần riêng: không xóa ô', sua(x_('nguon'), truong=[])[0] == 400)
        # Bỏ ô chưa có dữ liệu rồi thêm lại tên đó với kiểu khác: phải ra cột mới
        chu.post('/tt/api/du-an/sua', {**d, 'logo': '', 'truong': d['truong'] + [{'ten': 'Tạm', 'kieu': 'so'}]})
        d = x_()
        m, _ = sua(d, truong=[t for t in d['truong'] if t['ten'] != 'Tạm'] + [{'ten': 'Tạm', 'kieu': 'chu'}])
        kt('Ô cùng tên khác kiểu dùng cột mới', m == 200 and doc('khach-thu/du_an.json')['truong'][-1]['khoa'] == 'o_tam_2')

        # ---- Thiết lập hỏng thì tự trả bản cũ
        d = x_()
        ghi('khach-thu/luat.py', "from crm import du_an, luat\nif du_an.TEN == 'Tên Hỏng':\n    raise RuntimeError('Cố ý hỏng để thử')\nclass Luat(luat.Luat):\n    pass\n")
        truoc = {t: open(os.path.join(da, 'khach-thu', t), 'rb').read() for t in ('du_an.json', 'kich_ban.json')}
        m, k2 = sua(d, ten='Tên Hỏng')
        kt('Thiết lập hỏng: báo lỗi', m == 502 and 'trả lại bản cũ' in k2.get('loi', ''), (m, k2))
        kt('Trả đúng bản cũ và chạy lại', all(open(os.path.join(da, 'khach-thu', t), 'rb').read() == v for t, v in truoc.items()) and nv.get('/khach-thu/api/me')[0] == 200
           and next(x for x in chu.get('/tt/api/du-an/ds')[1]['ds'] if x['ma'] == 'khach-thu')['ten'] == 'Khách thử 2')
        os.remove(os.path.join(da, 'khach-thu', 'luat.py'))

        # ---- Tắt, bật
        kt('Tắt dự án: không vào được, dữ liệu còn', chu.post('/tt/api/du-an/bat', {'ma': 'khach-thu', 'bat': False})[0] == 200 and nv.get('/khach-thu/api/me')[0] == 503 and os.path.isfile(os.path.join(dl, 'khach-thu', 'crm.db')))
        kt('Sửa lúc đang tắt: xong vẫn tắt', sua(x_(), mo_ta='Sửa khi tắt')[0] == 200 and nv.get('/khach-thu/api/me')[0] == 503)
        kt('Bật lại', chu.post('/tt/api/du-an/bat', {'ma': 'khach-thu', 'bat': True})[0] == 200 and nv.get('/khach-thu/api/me')[0] == 200)
        with sqlite3.connect(os.path.join(dl, 'khach-thu', 'crm.db')) as c:
            kt('Khách và đơn còn đủ sau mọi lần sửa', (c.execute('SELECT COUNT(*) FROM customers').fetchone()[0], c.execute('SELECT COUNT(*) FROM orders').fetchone()[0]) == (1, 1))
        c.close()
        # ---- Avatar sang lõi thật, gộp hồ sơ trùng
        tep_db = os.path.join(dl, 'khach-thu', 'crm.db')

        def sql(cau, a=()):
            c = sqlite3.connect(tep_db, timeout=10)
            try:
                with c:
                    return c.execute(cau, a).fetchall()
            finally:
                c.close()
        ma = chu.post('/tt/api/anh', png)[1]['ma']
        m, d = chu.post('/tt/api/nhan-su/luu', {'id': i_ql, 'ten': 'Quản Lý Mới', 'ten_dang_nhap': 'quanly1', 'anh': 'tt:' + ma, 'gioi': 'nu'})
        uid = sql("SELECT id FROM users WHERE name='Quản Lý Mới'")
        kt('Tên, avatar, giới tính sang dự án', m == 200 and d['loi'] == [] and nv.get('/khach-thu/api/me')[1]['user']['anh'] == 'tt:' + ma and sql('SELECT gioi FROM users WHERE id=?', uid[0]) == [('nu',)], d)
        uid = uid[0][0]
        cot = 'name,phone,status,owner_id,created,updated,trong_kho'
        sql("INSERT INTO users(id,name,role) VALUES(90,'Quản Lý Mới','quanly')")
        for i, kho in ((901, 0), (902, 1)):
            sql(f"INSERT INTO customers(id,{cot}) VALUES(?,'K',?,'Data mới',90,'2026-01-01T00:00:00','2026-01-01T00:00:00',?)", (i, f'09{i:08}', kho))
        sql("INSERT INTO tasks(id,customer_id,owner_id,kind,title,due,created,status) VALUES(901,901,90,'goi','g','2026-01-01','2026-01-01','cho'),(902,901,90,'su_co','s','2026-01-01','2026-01-01','cho'),"
            "(903,1,90,'khac','k','2026-01-01','2026-01-01','cho'),(904,901,90,'goi','x','2026-01-01','2026-01-01','xong')")
        sql("INSERT INTO activities(id,customer_id,user_id,type,created) VALUES(901,901,90,'ghi_chu','2026-01-01')")
        d = chu.get('/tt/api/nhan-su/cu?ma=khach-thu')[1]
        kt('Thấy hồ sơ trùng và hồ sơ đang dùng', [k['id'] for k in d['ds']] == [90] and next(t for t in d['tai_khoan'] if t['id'] == i_ql)['ho_so']['dung'] is True, d)
        gop = lambda ai, **k: ai.post('/tt/api/nhan-su/gop', {'ma': 'khach-thu', 'nguoi_id': 90, 'tai_khoan_id': i_ql, **k})
        kt('Gộp: sai quyền, chưa đăng nhập, hồ sơ lạ', [gop(nv)[0], gop(la)[0], gop(chu, nguoi_id=uid)[0], gop(chu, tai_khoan_id=999)[0]] == [403, 401, 400, 404] and sql('SELECT active FROM users WHERE id=90') == [(1,)])
        m, d = gop(chu)
        kt('Gộp hồ sơ trùng', m == 200 and sql('SELECT active FROM users WHERE id=90') == [(0,)], d)
        kt('Khách và việc dang dở sang hồ sơ đang dùng, khách trong kho vẫn ở kho', sql('SELECT id,owner_id,trong_kho FROM customers WHERE id>900 ORDER BY id') == [(901, uid, 0), (902, uid, 1)]
           and sql("SELECT COUNT(*) FROM tasks WHERE owner_id=90 AND status='cho'") == [(0,)])
        kt('Lịch sử giữ nguyên', sql('SELECT user_id FROM activities WHERE id=901') == [(90,)] and sql('SELECT owner_id FROM tasks WHERE id=904') == [(90,)])
        kt('Gộp rồi thì hết trong danh sách, không gộp lại được', not chu.get('/tt/api/nhan-su/cu?ma=khach-thu')[1]['ds'] and gop(chu)[0] == 400)
        nk = json.dumps(chu.get('/tt/api/nhat-ky?moi=50')[1], ensure_ascii=False)
        # ---- Tạo kèm dữ liệu mẫu
        t0 = time.time()
        m, d = tao(ma='thu-mau', ten='Thử mẫu', logo='', mau=True)
        kt('Tạo kèm dữ liệu mẫu', m == 200 and d.get('mau', 0) > 500 and 'mau_loi' not in d, (m, d))
        print(f'  Tạo kèm mẫu mất {time.time() - t0:.1f} giây')
        r = next(r for r in chu.get('/tt/api/mau')[1]['ds'] if r['ma'] == 'thu-mau')
        kt('Mẫu có đủ khách, đơn, nhân viên, chưa lẫn khách thật', r['khach'] == d['mau'] and r['don'] > 200 and r['nv'] == 3 and r['that'] == 0, r)
        kt('Không chọn thì không có mẫu', next(r for r in chu.get('/tt/api/mau')[1]['ds'] if r['ma'] == 'khach-thu')['nv'] == 0)
        kt('Vào dự án thấy khách mẫu', chu.get('/thu-mau/api/me')[0] == 200 and chu.get('/thu-mau/api/mau/co')[1]['co'] is True, chu.get('/thu-mau/api/mau/co'))
        m, d = chu.post('/tt/api/mau/xoa', {'ma': 'thu-mau', 'go': 'XÓA'})
        r = next(r for r in chu.get('/tt/api/mau')[1]['ds'] if r['ma'] == 'thu-mau')
        kt('Một nút xóa sạch', m == 200 and not (r['khach'] or r['don'] or r['nv'] or r['phieu']), (m, d, r))
        kt('Nhật ký có ghi', all(v in nk for v in ('Tạo dự án', 'Sửa thiết lập dự án', 'Tắt dự án')))

        # ---- Hỏng giữa chừng khi tạo: dự án không mở được
        if not GIU:
            p.terminate()
            p.wait(20)
            hong = os.path.join(goc, 'hong.py')
            that = os.path.join(H, 'loi', 'server.py')
            with open(hong, 'w', encoding='utf-8') as f:
                f.write(f"import os, runpy, sys\nif os.environ['CRM_DU_AN'].endswith('hong-mo'):\n    open(os.environ['CRM_DB'], 'w').close()\n    print('Cố ý hỏng để thử'); sys.exit(3)\n"
                        f"sys.path.insert(0, {os.path.dirname(that)!r})\nif os.environ['CRM_DU_AN'].endswith('hong-nguoi'):\n    from crm import noi_bo\n    def _h(*a):\n        raise noi_bo.Loi('Cố ý không thêm được người')\n"
                        f"    noi_bo.DUONG[('POST', '/noi-bo/nguoi')] = _h\n"
                        f"if os.environ['CRM_DU_AN'].endswith('hong-mau'):\n    from crm import noi_bo\n    def _m(*a):\n        raise noi_bo.Loi('Cố ý không nhập được mẫu')\n    noi_bo.DUONG[('POST', '/noi-bo/mau/tao')] = _m\nrunpy.run_path({that!r}, run_name='__main__')\n")
            p = mo_may(goc, {'HP_MAY_DU_AN': hong})
            chu.c.close()
            for ma, vi in (('hong-mo', 'Cố ý hỏng để thử'), ('hong-nguoi', 'Cố ý không thêm được người')):
                m, d = tao(ma=ma, logo='')
                kt(f'Tạo hỏng ({ma}): báo rõ lý do', m == 502 and vi in d.get('loi', ''), (m, d))
                kt(f'Tạo hỏng ({ma}): không sót thư mục, dữ liệu, dòng trong bảng', not os.path.exists(os.path.join(da, ma)) and not os.path.exists(os.path.join(dl, ma)) and not [t for g in (da, dl) for t in os.listdir(g) if t.startswith('_tam')]
                   and not os.path.exists(os.path.join(dl, 'trung-tam', 'dang-tao.json')) and ma not in [x['ma'] for x in chu.get('/tt/api/du-an/ds')[1]['ds']], (os.listdir(da), os.listdir(dl)))
            m, d = tao(ma='hong-mau', ten='Hỏng mẫu', logo='', mau=True)
            kt('Nhập mẫu hỏng: vẫn có dự án, báo rõ lý do', m == 200 and 'Cố ý không nhập được mẫu' in d.get('mau_loi', '') and chu.get('/hong-mau/api/me')[0] == 200, (m, d))
            kt('Dự án khác không bị ảnh hưởng', cho(lambda: nv.get('/khach-thu/api/me')[0] == 200, 20))
        from kiem_tra import _so
        print(f'{_so - len(_sai)}/{_so} phép kiểm đạt. Thư mục thử: {goc}')
        if GIU:
            print('Đang giữ Trung tâm ở cổng', CONG, flush=True)
            p.wait()
        return 1 if _sai else 0
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(20)
        if not GIU and not _sai:
            shutil.rmtree(goc, ignore_errors=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
