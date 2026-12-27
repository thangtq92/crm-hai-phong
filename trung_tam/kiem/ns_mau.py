"""Mở bản mẫu phần Nhân sự: chép dữ liệu CRM mẫu (tên bịa), nạp nghiệp vụ hai dự án (mau_nghiep_vu.py), thêm 17 nhân viên bịa cùng công, đơn, hợp đồng, lương của ba tháng, rồi chạy Trung tâm.
Tháng trước nữa: lương đã duyệt, đã trả. Tháng trước: đã chốt công, Kế toán đã trình, chờ Giám đốc duyệt. Tháng này: đang làm.
Chạy: python -X utf8 -B trung_tam/kiem/ns_mau.py <thư mục tạm> <cổng> [giờ giả, ví dụ 2026-12-25T15:00:00]
Tài khoản: quantri (Chủ), mau-ns (Quản trị nhân sự), mau-kt (Kế toán), mau-gd (Giám đốc), mau-tn (trưởng phòng Sale), mau-a, mau-b (Sale), mau-c (Sale Msmile, Marketing), mau-d (Marketing Msmile, Vận hành),
mau-mk (Marketing An Cung), mau-cs (CSKH hai dự án), mau-md (Media), mau-it (IT), mau-tt (thực tập): ba tài khoản sau không có dự án. mau-nghi đã nghỉ việc, đã khóa. Mật khẩu trong slide-crm-hai-phong/mat-khau-thu.txt, không in ra."""
import datetime as dt
import json
import os
import random
import shutil
import subprocess
import sys
import time
import urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAU = os.path.join(os.path.dirname(GOC), 'slide-crm-hai-phong', 'du-lieu')


def nap(N, chen, HS, tk):
    d, nay, r = N.db(), N.gio(), random.Random(7)
    kt = tk['mau-kt']
    ph = {x['ten']: x['id'] for x in d.execute('SELECT id,ten FROM phong')}
    ds = [  # ma, tên, tài khoản, phòng, chức danh, quản lý, loại, vào làm, sinh
        ('HP01', 'Quản trị mẫu', 1, 'Vận hành', 'Giám đốc điều hành', None, 'chinh_thuc', '2020-03-02', '1988-05-12'),
        ('HP02', 'Giám đốc mẫu', 7, 'Vận hành', 'Giám đốc kinh doanh', 'HP01', 'chinh_thuc', '2021-06-01', '1990-09-03'),
        ('HP03', 'Trưởng nhóm mẫu', 6, 'Sale', 'Trưởng phòng Sale', 'HP02', 'chinh_thuc', '2022-02-14', '1994-12-29'),
        ('HP04', 'Nhân viên mẫu A', 2, 'Sale', 'Nhân viên Sale', 'HP03', 'chinh_thuc', '2024-04-01', '1998-01-20'),
        ('HP05', 'Nhân viên mẫu B', 3, 'Sale', 'Nhân viên Sale', 'HP03', 'thu_viec', '2026-11-02', '2001-07-08'),
        ('HP06', 'Nhân viên mẫu C', 4, 'Marketing', 'Chạy quảng cáo', 'HP02', 'chinh_thuc', '2023-08-15', '1997-03-17'),
        ('HP07', 'Nhân viên mẫu D', 5, 'Vận hành', 'Kho và giao hàng', 'HP02', 'chinh_thuc', '2025-01-06', '1995-11-11'),
        ('HP08', 'Media mẫu', tk['mau-md'], 'Media', 'Quay dựng video', 'HP06', 'chinh_thuc', '2025-05-19', '1999-02-25'),
        ('HP09', 'Nhân viên mẫu G', None, 'Media', 'Thiết kế', 'HP06', 'ban_tg', '2026-03-02', '2003-10-30'),
        ('HP10', 'Kỹ thuật mẫu', tk['mau-it'], 'IT', 'Kỹ thuật', 'HP01', 'chinh_thuc', '2024-09-09', '1996-06-06'),
        ('HP11', 'Kế toán mẫu', kt, 'Vận hành', 'Kế toán', 'HP01', 'chinh_thuc', '2023-02-06', '1992-08-15'),
        ('HP12', 'Quản trị nhân sự mẫu', tk['mau-ns'], 'Vận hành', 'Hành chính nhân sự', 'HP01', 'chinh_thuc', '2022-07-04', '1993-04-22'),
        ('HP13', 'Thực tập mẫu', tk['mau-tt'], 'Marketing', 'Thực tập nội dung', 'HP06', 'thuc_tap', nay.strftime('%Y-%m-01'), '2004-12-30'),
        ('HP14', 'Cộng tác viên mẫu', None, 'Media', 'Người mẫu ảnh', 'HP08', 'ctv', '2026-06-01', '2000-05-05'),
        ('HP15', 'Nhân viên đã nghỉ mẫu', tk['mau-nghi'], 'Sale', 'Nhân viên Sale', 'HP03', 'chinh_thuc', '2025-03-03', '1999-09-09'),
        ('HP16', 'Chăm sóc khách mẫu', tk['mau-cs'], 'Sale', 'Chăm sóc khách', 'HP03', 'chinh_thuc', '2024-11-04', '1997-10-10'),
        ('HP17', 'Marketing mẫu', tk['mau-mk'], 'Marketing', 'Nội dung An Cung', 'HP06', 'chinh_thuc', '2025-02-10', '1996-02-14')]
    ma = {}
    for i, (m, ten, tk, p, cd, ql, loai, vao, sinh) in enumerate(ds):
        ma[m] = chen(d, 'nhan_vien', {'ma': m, 'ten': ten, 'tai_khoan_id': tk, 'phong_id': ph[p], 'chuc_danh': cd, 'quan_ly_id': ma.get(ql), 'loai': loai, 'ngay_vao': vao, 'ngay_sinh': sinh,
                                      'cham': int(loai != 'ctv'), 'ngay_chinh': vao if loai == 'chinh_thuc' else '', 'sdt': f'09000000{i:02d}', 'tao': nay.isoformat()})
        chen(d, 'hop_dong', {'nv_id': ma[m], 'loai': {'thu_viec': 'Thử việc', 'thuc_tap': 'Thực tập', 'ctv': 'Cộng tác viên'}.get(loai, 'Xác định thời hạn'), 'so': f'HD-{m}', 'tu': vao, 'den': {'HP05': (nay + dt.timedelta(8)).date().isoformat(), 'HP07': (nay + dt.timedelta(20)).date().isoformat()}.get(m, '2027-12-31'), 'tao': nay.isoformat()})
    for p, m in (('Sale', 'HP03'), ('Marketing', 'HP06'), ('Vận hành', 'HP02')):
        d.execute('UPDATE phong SET truong_id=? WHERE ten=?', (ma[m], p))
    d.execute("INSERT OR IGNORE INTO ngay_le VALUES('2027-01-01','Tết Dương lịch')")
    chen(d, 'tai_san', {'nv_id': ma['HP08'], 'ten': 'Máy ảnh mẫu', 'ma': 'TS-01', 'giao': '2025-05-19'})
    chen(d, 'tai_san', {'nv_id': ma['HP04'], 'ten': 'Laptop mẫu', 'ma': 'TS-02', 'giao': '2024-04-01'})

    truoc = (nay.replace(day=1) - dt.timedelta(1)).strftime('%Y-%m')
    truoc2 = (dt.date.fromisoformat(truoc + '-01') - dt.timedelta(1)).strftime('%Y-%m')

    def ngay(t, n):
        i = dt.date.fromisoformat(f'{t}-{n:02d}')
        return (i + dt.timedelta(i.isoweekday() == 7)).isoformat()
    # Nhận việc, nghỉ việc, ca riêng, sửa phép
    d.execute('UPDATE nhan_vien SET nghi_viec=1,ngay_nghi=?,ly_do_nghi=? WHERE id=?', (ngay(truoc, 20), 'Chuyển chỗ ở (mẫu)', ma['HP15']))
    HS._them_viec(d, ma['HP13'], 'vao', HS.VIEC['vao'][:2], 1)
    HS._them_viec(d, ma['HP15'], 'nghi', HS.VIEC['nghi'][1:3], 1)
    chen(d, 'tai_san', {'nv_id': ma['HP15'], 'ten': 'Điện thoại gọi khách mẫu', 'ma': 'TS-03', 'giao': '2025-03-03', 'ghi_chu': 'Chưa thu hồi'})
    chen(d, 'phep_sua', {'nv_id': ma['HP03'], 'nam': nay.year, 'so': 2, 'ly_do': 'Phép chuyển từ năm trước (mẫu)', 'boi': 1, 'luc': nay.isoformat()})
    ca_som = {k: {**v, 'vao': '08:00', 'ra': '17:00'} for k, v in json.loads(d.execute('SELECT lich FROM ca ORDER BY id').fetchone()[0]).items()}
    d.execute('UPDATE nhan_vien SET ca_id=? WHERE id=?', (chen(d, 'ca', {'ten': 'Ca kho', 'lich': json.dumps(ca_som)}), ma['HP07']))

    # Lương bịa để thử, số tròn cho dễ nhẩm
    an, xang = {'ten': 'Ăn trưa', 'tien': 780000, 'loai': 'an_ca', 'theo_cong': 1}, {'ten': 'Điện thoại, xăng xe', 'tien': 500000, 'loai': 'chiu_thue', 'theo_cong': 0}
    for m, luong, npt in (('HP01', 40, 2), ('HP02', 32, 1), ('HP03', 20, 1), ('HP04', 10, 0), ('HP05', 8, 0), ('HP06', 15, 0), ('HP07', 9, 1), ('HP08', 12, 0), ('HP09', 7, 0), ('HP10', 16, 0), ('HP11', 14, 0), ('HP12', 13, 1), ('HP14', 5, 0), ('HP15', 9, 0), ('HP16', 9, 0), ('HP17', 12, 0)):  # HP13 để trống: xem cảnh báo thiếu mức lương
        vao, thu = d.execute('SELECT ngay_vao,loai FROM nhan_vien WHERE id=?', (ma[m],)).fetchone()
        chen(d, 'muc_luong', {'nv_id': ma[m], 'tu': max(vao, '2026-01-01'), 'luong': luong * 1000000, 'pc': json.dumps([an, xang] if m in ('HP03', 'HP04', 'HP05') else [an], ensure_ascii=False), 'bh': int(thu == 'chinh_thuc'), 'luong_bh': 0, 'npt': npt, 'thue': 'muoi_pt' if thu in ('thu_viec', 'ctv') else 'luy_tien', 'boi': 1, 'tao': nay.isoformat()})
    for m, loai, ten, tien in (('HP03', 'hoa_hong', 'Hoa hồng đội Sale', 4500000), ('HP04', 'hoa_hong', 'Hoa hồng đơn đã thu tiền', 3200000), ('HP05', 'hoa_hong', 'Hoa hồng đơn đã thu tiền', 1100000), ('HP06', 'thuong', 'Thưởng đạt mục tiêu', 1000000), ('HP07', 'tam_ung', 'Tạm ứng giữa tháng', 2000000)):
        for t in (truoc2, truoc, nay.strftime('%Y-%m')):
            if t < d.execute('SELECT ngay_vao FROM nhan_vien WHERE id=?', (ma[m],)).fetchone()[0][:7]:
                continue
            chen(d, 'khoan_luong', {'nv_id': ma[m], 'thang': t, 'loai': loai, 'ten': ten, 'tien': tien, 'boi': 1, 'tao': nay.isoformat()})

    nghi, gio_rieng = set(), {}  # ngày nghỉ hẳn; giờ vào, ra khớp với đơn

    def don(m, loai, tu, den, tt, ly, **k):
        n = N.nhan_vien(ma[m])
        if tt == 'duyet' and not k.get('buoi') and (N.LOAI_DON[loai].get('nghi') or loai == 'ngoai'):
            nghi.update((ma[m], i) for i in N.cac_ngay(tu, den))
        chen(d, 'don', {'nv_id': ma[m], 'loai': loai, 'tu': tu, 'den': den, 'ly_do': ly, 'trang_thai': tt, 'tao': nay.isoformat(), 'so_ngay': N.so_cong_nghi(n, tu, den, k.get('buoi', '')) if N.LOAI_DON[loai].get('nghi') else 0,
                        **({'duyet_boi': 1, 'duyet_luc': nay.isoformat()} if tt in ('duyet', 'tu_choi') else {}), **k})

    def lui(n):
        return (nay - dt.timedelta(n)).date().isoformat()
    don('HP04', 'phep', lui(9), lui(8), 'duyet', 'Về quê')
    don('HP06', 'ngoai', lui(7), lui(7), 'duyet', 'Gặp đối tác quay phim')
    don('HP09', 'khong_luong', lui(4), lui(4), 'duyet', 'Việc riêng', buoi='sang')
    don('HP05', 'phep', lui(-4), lui(-4), 'cho', 'Khám sức khỏe', buoi='sang')
    don('HP04', 'sua_cong', lui(1), lui(1), 'cho', 'Quên bấm ra ca', gio_ra='17:40')
    don('HP08', 'them_gio', lui(2), lui(2), 'cho', 'Dựng video cho đợt hàng mới', phut=120)
    don('HP07', 'phep', lui(-5), lui(-6), 'cho', 'Việc gia đình')
    don('HP16', 'phep', ngay(truoc, 11), ngay(truoc, 11), 'duyet', 'Đưa con đi khám')
    don('HP10', 'che_do', ngay(truoc, 16), ngay(truoc, 18), 'duyet', 'Nghỉ cưới (mẫu)')
    don('HP12', 'phep', ngay(truoc2, 13), ngay(truoc2, 14), 'duyet', 'Việc gia đình')
    don('HP11', 'muon', lui(3), lui(3), 'duyet', 'Đi ngân hàng cho công ty', gio_vao='09:30')
    don('HP12', 'som', lui(2), lui(2), 'duyet', 'Họp phụ huynh', gio_ra='16:00')
    don('HP07', 'them_gio', lui(3), lui(3), 'duyet', 'Đóng đơn cuối ngày', phut=90)
    don('HP05', 'muon', lui(2), lui(2), 'tu_choi', 'Ngủ quên', gio_vao='09:00', tra_loi='Lý do chưa hợp lý, lần sau báo trước')
    don('HP17', 'khong_luong', lui(-3), lui(-4), 'tu_choi', 'Đi du lịch', tra_loi='Đúng đợt chạy quảng cáo, chọn ngày khác')
    don('HP06', 'phep', lui(-6), lui(-6), 'huy', 'Đổi kế hoạch')
    don('HP16', 'che_do', lui(-10), lui(-11), 'cho', 'Khám thai')
    don('HP17', 'ngoai', lui(-1), lui(-1), 'cho', 'Quay hình ở xưởng')
    gio_rieng.update({(ma['HP11'], lui(3)): (568, 1055), (ma['HP12'], lui(2)): (506, 961), (ma['HP07'], lui(3)): (476, 1112), (ma['HP05'], lui(2)): (541, 1052)})
    dau = dt.date.fromisoformat(truoc2 + '-01')
    for i in N.cac_ngay(dau.isoformat(), nay.date().isoformat()):
        if dt.date.fromisoformat(i).isoweekday() == 7:
            continue
        for m, n in ma.items():
            if (n, i) in nghi or m == 'HP14' or not N.dang_lam(N.nhan_vien(n), i) or (n, i) not in gio_rieng and r.random() < .015:
                continue
            v = 510 + r.choice([-9, -6, -4, -2, 1, 3, 4, -7, -3, 0, 17 if m == 'HP05' else -5, 38 if r.random() < .2 else -1])
            a = 1050 + r.choice([1, 3, 6, 12, 20, 35, 2, 8, -25 if r.random() < .2 else 5])
            if m == 'HP07':
                v, a = v - 30, a - 30
            v, a = gio_rieng.get((n, i), (v, a))
            quen = (m, i) == ('HP04', lui(1)) or i[:7] == nay.strftime('%Y-%m') and r.random() < .012
            for loai, p in (('vao', v), ('ra', a)):
                luc = f'{i}T{p // 60:02d}:{p % 60:02d}:{r.randrange(60):02d}'
                if luc <= nay.isoformat() and not (loai == 'ra' and quen) and not (i == nay.date().isoformat() and m in ('HP01', 'HP05', 'HP10')):
                    if loai == 'vao' and m in ('HP06', 'HP08') and i >= lui(1):  # tạm dừng mẫu: hôm qua một lần, hôm nay HP08 đang dừng
                        dung = (nay - dt.timedelta(minutes=12)).isoformat() if i == nay.date().isoformat() else f'{i}T15:10:00'
                        if dung > luc and (i != nay.date().isoformat() or m == 'HP08'):
                            chen(d, 'tam_dung', {'nv_id': n, 'ngay': i, 'tu': dung, 'den': '' if i == nay.date().isoformat() else f'{i}T15:35:00'})
                    chen(d, 'cham', {'nv_id': n, 'ngay': i, 'luc': luc, 'loai': loai, 'vp': int(r.random() > .1), 'tao': luc})


def chot_so(nen, N, BC, L, tk):
    """Chốt công, trình, duyệt, trả lương bằng đúng hàm của phần mềm, mỗi việc do đúng vai làm."""
    nay = N.gio()
    truoc = (nay.replace(day=1) - dt.timedelta(1)).strftime('%Y-%m')
    truoc2 = (dt.date.fromisoformat(truoc + '-01') - dt.timedelta(1)).strftime('%Y-%m')

    def x(ten, **b):
        return nen.Ctx(dict(nen.db().execute('SELECT * FROM tai_khoan WHERE id=?', (tk[ten],)).fetchone()), b, {}, b'', '127.0.0.1')
    for t in (truoc2, truoc):
        BC.chot(x('mau-ns', thang=t, van_chot=True, ly_do='Dữ liệu mẫu'))
        L.trinh(x('mau-kt', thang=t, tong=L._tong(L.bang(t, het=True)[0])['thuc_linh']))
    L.chot(x('mau-gd', thang=truoc2, tong=L._tong(L.bang(truoc2, het=True)[0])['thuc_linh']))
    L.da_tra(x('mau-kt', thang=truoc2, ngay=truoc + '-05'))
    with N.ghi() as d:  # cho giờ ghi hợp với tháng, không phải cùng một phút hôm nay
        nay_t = nay.strftime('%Y-%m')
        d.execute('UPDATE chot SET luc=? WHERE thang=?', (truoc + '-02T10:15:00', truoc2))
        d.execute('UPDATE luong_chot SET luc=? WHERE thang=?', (truoc + '-04T16:20:00', truoc2))
        if nay.day > 3:
            d.execute('UPDATE chot SET luc=? WHERE thang=?', (nay_t + '-02T10:40:00', truoc))
            d.execute('UPDATE luong_trinh SET luc=? WHERE thang=?', (nay_t + '-03T15:05:00', truoc))


def cho_mo(cong):
    for _ in range(120):
        try:
            if all(urllib.request.urlopen(f'http://127.0.0.1:{cong}{d}', timeout=5).status == 200 for d in ('/', '/an-cung/', '/msmile/')):
                return
        except OSError:
            pass
        time.sleep(.5)
    raise SystemExit('Bản mẫu không mở được')


def main():
    tam, cong = os.path.abspath(sys.argv[1]), sys.argv[2]
    gia = sys.argv[3] if len(sys.argv) > 3 else ''
    dl = os.path.join(tam, 'du-lieu')
    if os.path.exists(os.path.join(dl, 'trung-tam')):
        shutil.rmtree(dl)
    shutil.copytree(MAU, dl)
    os.environ.update(HP_DU_LIEU=dl, HP_DU_AN=os.path.join(GOC, 'du_an'), HP_PORT=cong, HP_HOST='127.0.0.1', PYTHONUTF8='1', **({'HP_NS_KIEM': '1'} if gia else {}))
    if gia:
        with open(os.path.join(dl, 'trung-tam', 'gio-gia.txt'), 'w') as f:
            f.write(gia)
    sys.path.insert(0, GOC)
    from trung_tam import nen, ns_bang_cong, ns_ho_so, ns_luong, ns_nen
    import mau_nghiep_vu
    nen.khoi_tao()
    nen.db().execute("INSERT INTO tai_khoan(ten,ten_dang_nhap,mk,vai_he_thong,tao) SELECT 'Quản trị nhân sự mẫu','mau-ns',mk,'nhan_su',tao FROM tai_khoan WHERE ten_dang_nhap='quantri' UNION ALL SELECT 'Kế toán mẫu','mau-kt',mk,'ke_toan',tao FROM tai_khoan WHERE ten_dang_nhap='quantri'")
    chay = [sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'chay.py')]
    # Lượt mở đầu chỉ để nạp nghiệp vụ hai dự án: gọi thẳng máy chủ nên không vướng màn Bắt đầu làm việc
    p = subprocess.Popen(chay, cwd=GOC)
    try:
        cho_mo(cong)
        sai = mau_nghiep_vu.nap(int(cong), dl)
    finally:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], stdout=subprocess.DEVNULL)
        p.wait()
    ns_nen.db().execute('DELETE FROM nhan_vien')  # hồ sơ tự tạo cùng tài khoản mẫu, bộ 17 người dưới đây thay vào
    print('CRM mẫu:', f'{len(sai)} bước hỏng' if sai else 'nạp đủ', *sai[:25], sep='\n  ', flush=True)
    ns_nen.khoi_tao()
    ns_luong.khoi_tao()
    tk = {r['ten_dang_nhap']: r['id'] for r in nen.db().execute('SELECT id,ten_dang_nhap FROM tai_khoan')}
    with ns_nen.ghi():
        nap(ns_nen, nen.chen, ns_ho_so, tk)
    chot_so(nen, ns_nen, ns_bang_cong, ns_luong, tk)
    print(json.dumps({b: ns_nen.db().execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in ('nhan_vien', 'cham', 'don', 'chot', 'luong_trinh', 'luong_chot')}), flush=True)
    sys.exit(subprocess.call(chay, cwd=GOC))


if __name__ == '__main__':
    main()
