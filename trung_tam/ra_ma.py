"""Chất lượng mã: đọc chính mã của phần mềm, đếm chỗ trái quy tắc trong CLAUDE.md. Chỉ trả tệp:dòng, không bao giờ trả nội dung dòng.

Đọc mã chạy trong một tiến trình con rồi thoát (python ra_ma.py <thư mục>...), nên không giữ RAM và không giành lượt với người đang dùng.
ra_sql.py: lần dữ liệu người dùng gửi vào câu SQL. ra_cay.py: quyền, vòng lặp, cột dùng để tìm. Giới hạn: không theo được giá trị cất vào thuộc tính của lớp."""
import ast
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys

if __package__:
    from . import uu_tien
else:  # chạy thẳng tệp này, hoặc ct_quet.py nạp
    import uu_tien

DAI, NHIEU_DONG, TOI_DA = 300, 1000, 10
BO = {'kiem', 'de-sau', '__pycache__', 'node_modules', 'du-lieu'}
# Khóa có dạng riêng của từng hãng, hoặc gán thẳng một chuỗi dài lẫn chữ và số cho tên nghe như khóa
_HANG = re.compile(r'sk-(?:ant|proj|live)-[\w-]{16,}|\bEAA[A-Za-z0-9]{40,}|\bAIza[\w-]{30,}|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{30,}|\bxox[abpr]-[\w-]{20,}|\bAKIA[A-Z0-9]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----\s*(?:\\n)?[A-Za-z0-9+/]{20,}|\beyJ[\w-]{15,}\.eyJ[\w-]{15,}\.[\w-]{10,}')
_GAN = re.compile(r'''(?i)(?:^|[^a-z])(?:mat_?khau|password|passwd|pwd|secret|token|api_?key|access_?key|private_?key|khoa_?(?:api|bi_mat|rieng)|mk|pw)\w{0,12}["']?\]?\s*(?:=|:)\s*[rbf]?(["'])([^"'\s{}<>]{8,})\1''')


def la_khoa(dong):
    if _HANG.search(dong):
        return True
    return any(re.search(r'\d', m[2]) and re.search(r'[A-Za-z]', m[2]) and not re.search(r'[/().,%$]|^#', m[2]) and len(set(m[2])) > 5 for m in _GAN.finditer(dong))


def cac_tep(goc):
    """[(đường dẫn, tên gọn)] tệp .py, .js của các thư mục mã, bỏ bài kiểm và phần cất lại."""
    kq = []
    for g in goc:
        for d, con, ten in os.walk(g):
            con[:] = sorted(c for c in con if c not in BO and not c.startswith('.'))
            kq += [(os.path.join(d, t), os.path.relpath(os.path.join(d, t), os.path.dirname(g)).replace('\\', '/')) for t in sorted(ten) if t.endswith(('.py', '.js')) and t != 'kiem_tra.py']  # kiem_so.py, kiem_dem.py chạy thật, không phải bài kiểm
    return kq


def dau(goc):
    """Dấu của mã: đổi khi có tệp thêm, bớt, sửa. Chỉ hỏi ngày giờ và cỡ tệp, không đọc."""
    h = hashlib.sha256()
    for t in [*cac_tep(goc), *((os.path.join(os.path.dirname(os.path.abspath(__file__)), f), f) for f in ('ra_ma.py', 'ra_sql.py', 'ra_nhan.py', 'ra_cay.py'))]:
        s = os.stat(t[0])
        h.update(f'{t[1]}|{s.st_size}|{s.st_mtime_ns}\n'.encode())
    return h.hexdigest()[:16]


# ---------- Gộp ----------
def ra(goc):
    """{phép: {so, muc, cho: [tối đa 10 'tệp:dòng'], ...}}. Chạy trong tiến trình con."""
    import ra_cay
    import ra_sql
    cay, khoa, dai, so_dong = {}, [], [], 0
    for t, ten in cac_tep(goc):
        with open(t, encoding='utf-8') as f:
            chu = f.read()
        dong = chu.splitlines()
        so_dong += len(dong)
        khoa += [f'{ten}:{i}' for i, d in enumerate(dong, 1) if la_khoa(d)]
        if len(dong) > DAI:
            dai.append((len(dong), ten))
        if ten.endswith('.py'):
            cay[ten] = ast.parse(chu)
    q, sql, lap = ra_cay.quyen(cay), ra_sql.soi(cay), ra_cay.vong_lap(cay)

    def gon(ds, muc):
        return dict(so=len(ds), muc=muc if ds else 'tot', cho=ds[:TOI_DA])
    return dict(tep=len(cac_tep(goc)), dong=so_dong, tim=ra_cay.cot_tim(cay), phep=dict(
        sql=gon([f'{t}:{d}' for t, d in sql], 'nguy'), khoa=gon(khoa, 'nguy'),
        quyen=gon([f'{t}:{d}' for t, d, _ in sorted(q, key=lambda r: r[2] != 'nguy')], 'nguy' if any(r[2] == 'nguy' for r in q) else 'canh'),
        vong=gon([f'{t}:{d}' for t, d in lap], 'canh'), dai=gon([f'{t}: {n} dòng' for n, t in sorted(dai, reverse=True)], 'canh')))


def chay_rieng(goc, tat_theo=None):
    """Đọc mã trong tiến trình con, nhường máy cho việc khác. Hỏng thì None. tat_theo(tiến trình): gắn vào nhóm tắt cùng Trung tâm, để không chạy sót."""
    try:
        with subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.abspath(__file__), *goc], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, **uu_tien.MO) as p:
            try:
                if tat_theo:
                    tat_theo(p)
                return json.loads(p.communicate(timeout=400)[0])
            finally:
                p.kill()
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


# ---------- Chỉ mục ----------
def thieu_chi_muc(c, tim=None):
    """['bảng.cột'] tham chiếu ở bảng trên 1.000 dòng mà không chỉ mục nào bắt đầu bằng cột đó. tim: chỉ xét các cột mã có dùng để tìm."""
    ds = c.execute("""SELECT b.name, t.name FROM sqlite_master b, pragma_table_info(b.name) t WHERE b.type='table' AND b.name NOT LIKE 'sqlite_%' AND b.sql NOT LIKE 'CREATE VIRTUAL%'
        AND t.name LIKE '%\\_id' ESCAPE '\\' AND t.pk<>1 AND NOT EXISTS(SELECT 1 FROM pragma_index_list(b.name) l, pragma_index_info(l.name) i WHERE i.seqno=0 AND i.name=t.name) ORDER BY 1,2""").fetchall()
    ds = [d for d in ds if tim is None or '.'.join(d) in tim]
    bang = sorted({b for b, _ in ds})
    if not bang:
        return []
    ten = ['"' + b.replace('"', '""') + '"' for b in bang]  # tên lấy từ chính tệp dữ liệu, vẫn bọc lại
    lon = c.execute(' UNION ALL '.join(f'SELECT EXISTS(SELECT 1 FROM {t} LIMIT 1 OFFSET {NHIEU_DONG})' for t in ten)).fetchall()
    to = {b for b, (co,) in zip(bang, lon) if co}
    return [f'{b}.{x}' for b, x in ds if b in to]


def chi_muc(du_lieu, mo, tim=None):
    """Soi crm.db của từng dự án và nhan-su.db, chỉ đọc. mo(tệp) trả kết nối."""
    ds = []
    for ma in sorted(os.listdir(du_lieu)):
        for t in ('crm.db', 'nhan-su.db'):
            f = os.path.join(du_lieu, ma, t)
            if os.path.isfile(f):
                try:
                    c = mo(f)
                    try:
                        ds += [f'{ma}: {x}' for x in thieu_chi_muc(c, tim)]
                    finally:
                        c.close()
                except sqlite3.Error:
                    continue  # tệp hỏng đã có mục Dữ liệu báo
    return dict(so=len(ds), muc='canh' if ds else 'tot', cho=ds[:TOI_DA])


# ---------- Đưa ra màn Sức khỏe ----------
# phép: (nhóm trong Sức khỏe, tên, câu khi tốt, câu khi có chỗ sai, nên làm)
PHEP = {
    'sql': ('bao_mat', 'Dữ liệu người dùng ghép vào câu lệnh', 'Không thấy chỗ nào', '{so} chỗ. Kẻ xấu có thể lợi dụng để đọc hoặc xóa dữ liệu', 'Dừng đưa bản mới lên, nhờ kỹ thuật chuyển sang tham số ? ngay.'),
    'khoa': ('bao_mat', 'Khóa, mật khẩu nằm trong mã', 'Không thấy chỗ nào', '{so} chỗ nghi có. Ai xem được mã là dùng được khóa', 'Đổi khóa đó trước, rồi chuyển sang kho khóa của CRM.'),
    'quyen': ('bao_mat', 'Chức năng chưa kiểm quyền', 'Chức năng nào cũng kiểm người gọi', '{so} chức năng không xét người gọi là ai, có thể bị xem hoặc sửa ngoài phận sự', 'Khai quyền cho từng chức năng, hoặc ghi rõ là cố ý mở.'),
    'chi_muc': ('toc_do', 'Cột hay tìm chưa có chỉ mục', 'Bảng lớn đều đủ', '{so} cột ở bảng lớn. Càng nhiều đơn, khách thì tìm càng chậm', 'Nhờ kỹ thuật thêm chỉ mục, làm nhanh và không đổi dữ liệu.'),
    'vong': ('toc_do', 'Hỏi dữ liệu lặp từng dòng', 'Không thấy chỗ nào', '{so} chỗ. Danh sách càng dài thì chờ càng lâu', 'Gộp thành một lần hỏi, bắt đầu từ màn đang chậm nhất.'),
    'dai': ('', f'Tệp mã dài quá {DAI} dòng', 'Không có tệp nào', '{so} tệp. Khó sửa, dễ sửa chỗ này hỏng chỗ kia', 'Tách dần khi có việc phải sửa tệp đó, không cần làm ngay.')}


def bang(kq, cham):
    """[{k, nhom, ten, muc, so, ct, lam, cho}] từ kết quả đã lưu. cham: có dự án đang chậm thật thì hỏi lặp mới đáng báo, còn không chỉ liệt kê."""
    ds = []
    for k, (nhom, ten, tot, xau, lam) in PHEP.items():
        r = kq.get('phep', {}).get(k)
        if r:
            nhe = k == 'vong' and r['so'] and not cham
            ds.append(dict(k=k, nhom=nhom, ten=ten, muc='tot' if nhe else r['muc'], so=r['so'], ct=(f"{r['so']} chỗ, hiện chưa làm màn nào chậm" if nhe else xau.format(so=r['so'])) if r['so'] else tot, lam=lam if r['so'] else '', cho=r['cho']))
    return ds


if __name__ == '__main__':
    uu_tien.nhuong()
    print(json.dumps(ra(sys.argv[1:])))
