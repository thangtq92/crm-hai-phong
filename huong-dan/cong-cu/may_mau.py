"""Mở CRM MẪU để chụp ảnh cho tài liệu: python -X utf8 -B huong-dan/cong-cu/may_mau.py <cổng 8800-8899> <thư mục tạm>
Chạy nền, dừng đúng tác vụ nền đó khi xong. Dữ liệu bịa được chép ra, đổi hết tên dự án, tên hàng, giá, rồi dời ngày cho khớp hôm nay.
Hai dự án: "Dự án mẫu" (đường dẫn /an-cung/, khung chung) và "Dự án mẫu 2" (/msmile/, có màn quảng cáo, hoàn hàng, khai thác khách).
Màn nào thiếu dữ liệu thì thêm tệp gieo/<tên>.py có hàm gieo(du_lieu), chỉ chèn dữ liệu bịa."""
import datetime
import glob
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import zlib

DAY = os.path.dirname(os.path.abspath(__file__))
KHO = os.path.dirname(os.path.dirname(DAY))
GOC_MAU = '2026-12-25'  # ngày dựng bộ dữ liệu bịa
MA = {'goi': 'SP01', 'xa': 'SP02', 'xit': 'SP03'}
GIA = {320000: 250000, 299000: 200000}
DOI = (('Dầu gội', 'Sản phẩm A'), ('Dầu xả', 'Sản phẩm B'), ('Xịt dưỡng', 'Sản phẩm C'), ('Bộ lụa mẫu', 'Mẫu áo'), ('(mẫu)', ''), ('An Cung', 'sản phẩm'), ('Msmile', 'Dự án mẫu 2'), ('Thezela', 'Dự án mẫu 3'),
       ('Bộ ba', 'Combo 3 món'), ('bộ ba', 'combo 3 món'))
LO = re.compile(r'(?i)\b(gội|xả|xịt|tóc|da đầu|thảo mộc|cung đình|chai|gàu|dưỡng|chải|lụa|đồ bộ|huế|bồ kết|gáy)\b')
CAU = ('Khách quan tâm, đã gửi thông tin qua Zalo', 'Khách muốn hỏi thêm người nhà, hẹn gọi lại', 'Khách hỏi giá và phí giao hàng', 'Khách đang dùng loại khác, muốn so sánh', 'Khách hài lòng với đơn trước')
RIENG = {'campaign': ('Quảng cáo tháng 12', 'Video giới thiệu', 'Tin nhắn Zalo', 'Livestream tối thứ Năm'), 'ad_content': ('Video khách chia sẻ', 'Clip 30 giây', 'Bài viết hướng dẫn', 'Ảnh sản phẩm'),
         'title': ('Gọi hỏi thăm sau mua', 'Gửi thông tin sản phẩm', 'Hẹn gọi tư vấn thêm'), 'hang': ('Sản phẩm A x1',), 'solution': ('Mua lẻ', 'Combo 2 món', 'Combo 3 món'), 'wish': ('hàng tốt, giao nhanh', 'dùng thử trước khi mua nhiều'),
         'description': ('Hàng móp hộp khi nhận', 'Khách nhận thiếu một món', 'Khách muốn đổi loại khác'), 'resolution': ('Đã gửi bù cho khách', 'Đã đổi món khác, khách hài lòng'), 'current_product': ('Loại mua ở siêu thị', 'Loại mua gần nhà')}


def sach(cot, v):
    for a, b in DOI:
        v = v.replace(a, b)
    v = v.strip()
    if not LO.search(v):
        return v
    ds = RIENG.get(cot, CAU)
    return ds[zlib.crc32(v.encode()) % len(ds)]


def che(tep, ngay):
    c = sqlite3.connect(tep)
    c.execute('PRAGMA foreign_keys=OFF')
    for t in ('t_tre_doi', 't_tre_huy'):  # dời cả bộ dữ liệu, không phải ai dời việc: đừng để máy ghi mọi việc là trễ. CRM tự tạo lại khi mở
        c.execute(f'DROP TRIGGER IF EXISTS {t}')
    for (b,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
        for _, k, *_x in c.execute(f'PRAGMA table_info("{b}")').fetchall():
            if k in ('mk', 'quyen') or b == 'phien':
                continue
            for (v,) in c.execute(f'''SELECT DISTINCT "{k}" FROM "{b}" WHERE typeof("{k}")='text' AND "{k}"!='' ''').fetchall():
                moi = MA.get(v, v) if k == 'ma' else v if re.match(r'\d{4}-\d\d', v) else sach(k, v)
                if moi != v:
                    c.execute(f'UPDATE OR IGNORE "{b}" SET "{k}"=? WHERE "{k}"=?', (moi, v))
            if ngay and c.execute(f'''SELECT 1 FROM "{b}" WHERE "{k}" GLOB '20[0-9][0-9]-[01][0-9]-[0-3][0-9]*' LIMIT 1''').fetchone():
                c.execute(f'''UPDATE "{b}" SET "{k}"='~'||"{k}" WHERE "{k}" GLOB '20[0-9][0-9]-[01][0-9]-[0-3][0-9]*' ''')
                c.execute(f'''UPDATE "{b}" SET "{k}"=date(substr("{k}",2,10),?)||substr("{k}",12) WHERE "{k}" LIKE '~20%' ''', (f'+{ngay} day',))
    co = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if 'don_dong' in co:
        for a, b in GIA.items():
            c.execute('UPDATE don_dong SET gia=? WHERE gia=?', (b, a))
            c.execute('UPDATE san_pham SET gia=? WHERE gia=?', (b, a))
        c.execute('UPDATE orders SET subtotal=(SELECT SUM(so_luong*gia) FROM don_dong WHERE order_id=orders.id) WHERE id IN (SELECT order_id FROM don_dong)')
        c.execute('UPDATE orders SET discount=MIN(ROUND(discount*0.7/10000)*10000,subtotal), total=subtotal-MIN(ROUND(discount*0.7/10000)*10000,subtotal)+ship')
    if 'thanh_vien' in co:
        c.execute("UPDATE du_an SET ten=CASE ma WHEN 'an-cung' THEN 'Dự án mẫu' ELSE 'Dự án mẫu 2' END, logo='hinh/logo.png'")
    c.commit()
    c.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    c.close()


def du_an(noi):
    mau = os.path.join(KHO, 'du_an', '_mau')
    a, b = os.path.join(noi, 'an-cung'), os.path.join(noi, 'msmile')
    shutil.copytree(mau, a)
    shutil.copytree(os.path.join(KHO, 'du_an', 'msmile'), b, ignore=shutil.ignore_patterns('__pycache__', 'kiem', 'lich-su'))
    shutil.copyfile(os.path.join(mau, 'kich_ban.json'), os.path.join(b, 'kich_ban.json'))
    shutil.copyfile(os.path.join(mau, 'hinh', 'logo.png'), os.path.join(b, 'hinh', 'logo.png'))
    sp = [dict(ma=m, ten='Sản phẩm ' + c, ngan=c, gia=g) for m, c, g in (('SP01', 'A', 250000), ('SP02', 'B', 250000), ('SP03', 'C', 200000))]
    combo = [dict(ten='Combo 2 món', dong=dict(SP01=1, SP02=1)), dict(ten='Combo 3 món', dong=dict(SP01=1, SP02=1, SP03=1))]
    truong = [dict(khoa='nhu_cau', ten='Nhu cầu', kieu='nhieu', lua_chon=dict(thu='Muốn dùng thử', nha='Dùng cho cả nhà', qua='Mua làm quà'), nhom='Nhu cầu', loc=True, nhap=True)]
    for d, them in ((a, dict(ma='an-cung', ten='Dự án mẫu', mo_ta='Bán hàng qua điện thoại', san_pham=sp, combo=combo, truong=truong, ket_noi=dict(pancake=dict(shop='', day=True)))),
                    (b, dict(ten='Dự án mẫu 2', mo_ta='Bán hàng qua tin nhắn', logo='hinh/logo.png', don_vi='cái'))):
        p = os.path.join(d, 'du_an.json')
        with open(p, encoding='utf-8') as f:
            j = {**json.load(f), **them}
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(j, f, ensure_ascii=False, indent=1)
    c = os.path.join(noi, 'mau-dv')  # loại Dịch vụ, người và trạng thái do gieo/viec_dv.py điền
    os.makedirs(os.path.join(c, 'hinh'))
    shutil.copyfile(os.path.join(mau, 'hinh', 'logo-dich-vu.png'), os.path.join(c, 'hinh', 'logo.png'))
    hm = (('Hồ sơ giới thiệu công ty', 'Tài liệu', 0), ('Video giới thiệu nhà máy', 'Video', 0), ('Trang chủ website', 'Website', 0), ('Bộ câu hỏi thường gặp', 'Tài liệu', 0), ('Mười bài giới thiệu dịch vụ', 'Nội dung', 1), ('Kịch bản gọi khách cũ', 'Bán hàng', 1), ('Kế hoạch giai đoạn sau', 'Kế hoạch', 1))
    with open(os.path.join(c, 'du_an.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'ma': 'mau-dv', 'ten': 'Dự án mẫu 3', 'loai': 'dich_vu', 'mo_ta': 'Làm marketing cho khách', 'logo': 'hinh/logo.png', 'mau': '#1b3a6b', 'dich_vu': {
            'khach': 'Khách mẫu', 'doi_lam': '', 'nhom': sorted({x[1] for x in hm}), 'giai_doan': [{'ten': 'Nền tảng'}, {'ten': 'Mở rộng'}],
            'hang_muc': [{'ten': a, 'nhom': b, 'gd': g} for a, b, g in hm], 'cau_cam': ['tốt nhất', 'số 1']}}, f, ensure_ascii=False, indent=1)


def cho_san(dl, ds, giay=150):
    """Chờ tới khi mỗi dự án tạo xong bảng của bản mới. Máy bận thì lâu hơn, nên không chờ cứng một số giây."""
    het, truoc = time.time() + giay, None
    while True:
        so = {}
        for ma in ds:
            if not os.path.isfile(os.path.join(dl, ma, 'crm.db')):  # dự án không có dữ liệu chép sẵn: máy đang tạo
                so[ma] = (0, 0)
                continue
            c = sqlite3.connect(os.path.join(dl, ma, 'crm.db'), timeout=10)
            so[ma] = c.execute("SELECT COUNT(*), SUM(name IN('pos_kho','dv_tri')) FROM sqlite_master").fetchone()
            c.close()
        if so == truoc and all(x[1] for x in so.values()):
            return
        if time.time() > het:
            raise SystemExit(f'Dự án mẫu chưa tạo đủ bảng sau {giay} giây: {so}')
        truoc = so
        time.sleep(1.5)


def main():
    cong, tam = sys.argv[1], os.path.abspath(sys.argv[2])
    assert 8800 <= int(cong) < 8900 and 'scratchpad' in tam.lower(), 'chỉ dựng trong thư mục tạm, cổng 8800 đến 8899'
    dl, da = os.path.join(tam, 'du-lieu'), os.path.join(tam, 'du_an')
    for d in (dl, da):
        shutil.rmtree(d, ignore_errors=True)
    goc = os.environ.get('MAU_GOC') or os.path.join(os.path.dirname(os.path.dirname(KHO)), 'slide-crm-hai-phong', 'du-lieu')
    shutil.copytree(goc, dl, ignore=shutil.ignore_patterns('sao-luu', '*.log', 'nhat-ky-chay'))
    du_an(da)
    ngay = (datetime.date.today() - datetime.date.fromisoformat(os.environ.get('MAU_NGAY') or GOC_MAU)).days  # MAU_NGAY: ngày dựng bộ dữ liệu ở MAU_GOC, khi không dùng bộ có sẵn
    for t in glob.glob(os.path.join(dl, '*', 'crm.db')):
        che(t, ngay)
    env = {**os.environ, 'HP_PORT': cong, 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': dl, 'HP_DU_AN': da, 'PYTHONUTF8': '1'}
    # Chạy một lần cho máy tự thêm cột, bảng mới rồi mới gieo
    p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(KHO, 'chay.py')], cwd=KHO, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        cho_san(dl, [os.path.basename(d) for d in glob.glob(os.path.join(da, '*')) if os.path.isfile(os.path.join(d, 'du_an.json'))])
    finally:
        if os.name == 'nt':
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
        else:
            p.terminate()
        p.wait(30)
    for t in sorted(glob.glob(os.path.join(DAY, 'gieo', '*.py'))):
        s = importlib.util.spec_from_file_location(os.path.basename(t)[:-3], t)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        m.gieo(dl)
        print('gieo', s.name, flush=True)
    print('Mở ở cổng', cong, flush=True)
    sys.exit(subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(KHO, 'chay.py')], cwd=KHO, env=env).returncode)


if __name__ == '__main__':
    main()