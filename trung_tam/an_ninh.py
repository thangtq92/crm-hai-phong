"""Dấu hiệu bị dò phá: xếp loại từng lượt bị từ chối, cộng theo giờ và địa chỉ, tóm lại cho màn Sức khỏe. Số nằm ở suc-khoe.db cùng số đo tốc độ.
Tách hai chuyện hay bị lẫn: người ĐANG đăng nhập mở phần chưa có quyền (thường do giao diện hỏi thừa, ghi rõ đường nào để sửa) và người lạ thật."""
import re
import time

from . import cai_dat_ht, cua_vao, dai_nuoc, nen

SCHEMA = """
CREATE TABLE IF NOT EXISTS an_ninh(gio TEXT NOT NULL, loai TEXT NOT NULL, ip TEXT NOT NULL, lan INTEGER NOT NULL, PRIMARY KEY(gio, loai, ip)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS tu_choi(gio TEXT NOT NULL, tk INTEGER NOT NULL, duong TEXT NOT NULL, lan INTEGER NOT NULL, PRIMARY KEY(gio, tk, duong)) WITHOUT ROWID;
"""
LOAI = {'sai_mk': 'Sai mật khẩu', 'bi_chan': 'Bị chặn vì thử quá nhiều', 'cam': 'Gọi chức năng khi chưa đăng nhập', 'cam_nha': 'Người trong công ty mở phần chưa có quyền', 'do_duong': 'Dò đường dẫn lạ', 'do_ma': 'Tải mã giao diện khi chưa đăng nhập',
        'nuoc': 'Bị chặn vì ở ngoài Việt Nam', 'nuoc_ghi': 'Vào từ ngoài Việt Nam', 'nuoc_dt': 'Khách đối tác vào từ ngoài Việt Nam', 'cam_dt': 'Khách đối tác mở phần không được xem', 'may_quet': 'Máy quét, máy AI', 'khoa': 'Bị khóa tạm vì dò phá', 'cam_tay': 'Bị Chủ hệ thống chặn',
        'may_ghi': 'Máy quét, máy AI (mới ghi lại)', 'khoa_ghi': 'Dò phá tới mức phải khóa (mới ghi lại)'}
GHI = ('nuoc_ghi', 'nuoc_dt', 'may_ghi', 'khoa_ghi')  # dấu của mức chỉ ghi lại: lượt gọi vẫn được phục vụ như thường, đếm thêm bên cạnh loại của nó
CHAN = ('nuoc', 'may_quet', 'khoa', 'cam_tay', 'bi_chan')  # loại đã chặn ngay ở cửa
NGHI = {'sai_mk': 3, 'bi_chan': 8, 'cam': 2, 'do_duong': 5, 'do_ma': 1, 'nuoc': 1, 'may_quet': 2, 'khoa': 2, 'cam_tay': 1, 'may_ghi': 2, 'khoa_ghi': 2}  # sức nặng khi xếp địa chỉ đáng ngờ
QUET = 15  # một tài khoản bị từ chối ở từng này đường khác nhau trong một giờ thì là đang quét, không phải giao diện hỏi thừa
TOI_DA = 600  # số dòng giữ trong bộ nhớ giữa hai lần ghi
_dem, _duong = {}, {}


def loai(duong, code, co_nguoi, cua_da, ly_do=''):
    """Lượt này là dấu hiệu gì, '' nếu bình thường."""
    if ly_do in cua_vao.LY_DO:
        return ly_do
    if duong in ('/tt/api/vao', '/dt/api/vao') and code in (401, 429):
        return 'sai_mk' if code == 401 else 'bi_chan'
    if duong and duong.startswith('/dt/') and code in (403, 429):
        return 'cam_dt' if code == 403 else '' if co_nguoi else 'bi_chan'  # chưa đăng nhập mà gọi dồn: đang thử link mời bừa
    if not duong or not co_nguoi and (code == 400 or code in (401, 404) and not cua_da and not duong.startswith(('/tt/', '/dt/'))):
        return 'do_duong'
    if code == 401 and not co_nguoi and duong.startswith('/tt/') and not duong.startswith('/tt/api/'):
        return 'do_ma'
    return ('cam_nha' if co_nguoi else 'cam') if code == 403 else ''


def cong(gio, method, duong, ip, co_nguoi, loai_, ly_do):
    """Gọi trong khóa của suc_khoe. co_nguoi: id tài khoản."""
    for k in ({loai_} | set(ly_do.split(',')) & set(GHI)) - {''}:
        k = (gio, k, ip) if (gio, k, ip) in _dem or len(_dem) < TOI_DA else (gio, k, 'nhiều nơi')
        _dem[k] = _dem.get(k, 0) + 1
    if loai_ == 'cam_nha':
        k = (gio, int(co_nguoi), method + ' ' + re.sub(r'\d+', '#', duong)[:120])
        if k in _duong or len(_duong) < TOI_DA:
            _duong[k] = _duong.get(k, 0) + 1


def lay_ra():
    a, d = dict(_dem), dict(_duong)
    _dem.clear()
    _duong.clear()
    return a, d


def ghi(c, a, d):
    for k, n in a.items():
        c.execute('INSERT INTO an_ninh VALUES(?,?,?,?) ON CONFLICT DO UPDATE SET lan=lan+excluded.lan', (*k, n))
    for k, n in d.items():
        c.execute('INSERT INTO tu_choi VALUES(?,?,?,?) ON CONFLICT DO UPDATE SET lan=lan+excluded.lan', (*k, n))


# ---------- Tóm lại ----------
def _nuoc(ip):
    """(loại, tên) của một địa chỉ, ('', '') khi chưa có bảng địa chỉ hoặc dòng gộp nhiều nơi."""
    if not dai_nuoc.CO or ip == 'nhiều nơi':
        return '', ''
    l, ma = dai_nuoc.nuoc(ip)
    return l, 'Trong nước' if l == dai_nuoc.TRONG else 'Mạng nội bộ' if l == dai_nuoc.NHA else dai_nuoc.ten(ma)


def quet_quyen(c, tu):
    """[(tài khoản, số đường)] người bị từ chối ở quá nhiều đường khác nhau trong cùng một giờ."""
    return [(r[0], r[1]) for r in c.execute('SELECT tk, MAX(n) FROM (SELECT gio, tk, COUNT(*) n FROM tu_choi WHERE gio>=? GROUP BY gio, tk) GROUP BY tk HAVING MAX(n)>=? ORDER BY 2 DESC LIMIT 20', (tu, QUET))]


def tom(c, tu):
    """Số cho khối Bảo mật, từ giờ `tu`: chặn bao nhiêu, từ đâu, mười địa chỉ đáng ngờ nhất."""
    dem, theo, khach, dia = dict.fromkeys(LOAI, 0), {}, {}, {}
    for r in c.execute('SELECT loai, ip, SUM(lan) lan, MAX(gio) cuoi FROM an_ninh WHERE gio>=? GROUP BY loai, ip ORDER BY lan DESC LIMIT 3000', (tu,)):
        l, ip, n, cuoi = r['loai'], r['ip'], r['lan'], r['cuoi']
        dem[l] = dem.get(l, 0) + n
        vung, ten = _nuoc(ip)
        if ten and (l == 'nuoc_ghi' or l in CHAN and not (l == 'bi_chan' and vung == dai_nuoc.NGOAI)):  # lượt sai mật khẩu từ nước ngoài đã được đếm ở nuoc_ghi
            theo[ten] = theo.get(ten, 0) + n
        if ten and l == 'nuoc_dt':
            khach[ten] = khach.get(ten, 0) + n
        if l in NGHI:
            d = dia.setdefault(ip, dict(ip=ip, vung=vung, nuoc=ten, diem=0, lan=0, cuoi='', loai=[]))
            d['diem'] += NGHI[l] * min(n, 200)
            d['lan'] += n
            d['cuoi'] = max(d['cuoi'], cuoi)
            d['loai'].append(LOAI[l])
    dau = sorted(dia.values(), key=lambda d: -d['diem'])[:10]
    return dict(dem=dem, chan=sum(dem[k] for k in CHAN), nuoc=sorted(theo.items(), key=lambda i: -i[1])[:8], nuoc_dt=sorted(khach.items(), key=lambda i: -i[1])[:3], dia=dau, so_dia=len(dia))


def trong_nha(c, tu, ten_tk, ten_da):
    """Đường mà người đang đăng nhập bị từ chối, nhiều lượt nhất trước: chỗ giao diện hỏi thừa hoặc thiếu quyền."""
    kq = {}
    for r in c.execute('SELECT duong, tk, SUM(lan) lan FROM tu_choi WHERE gio>=? GROUP BY duong, tk ORDER BY lan DESC LIMIT 300', (tu,)):
        d = kq.setdefault(r['duong'], dict(duong=r['duong'], lan=0, ai=[]))
        d['lan'] += r['lan']
        d['ai'].append(ten_tk.get(r['tk'], 'Tài khoản đã xóa'))
    for d in kq.values():
        ma = d['duong'].split(' ', 1)[-1].split('/')[1]
        d |= dict(noi=ten_da.get(ma, 'Trung tâm'), so_ai=len(d['ai']), ai=d['ai'][:3])
    return sorted(kq.values(), key=lambda d: -d['lan'])[:10]


def muc_kiem(c, tu):
    """Các dòng của phần Bảo mật trong danh sách mục đã kiểm: (mức, tên, chi tiết, nên làm, màn mở)."""
    an = {r[0]: (r[1], r[2]) for r in c.execute('SELECT loai,SUM(lan),COUNT(DISTINCT ip) FROM an_ninh WHERE gio>=? GROUP BY loai', (tu,))}
    so = lambda k: an.get(k, (0, 0))
    n, ip = so('bi_chan')
    yield 'canh' if n else 'tot', 'Dò mật khẩu', f'{n} lượt bị chặn từ {ip} địa chỉ trong 24 giờ' if n else 'Không có ai bị chặn trong 24 giờ', 'Xem khối Bảo mật. Trùng địa chỉ văn phòng thì hỏi xem ai quên mật khẩu.', ''
    n, ip = so('cam')
    yield 'canh' if n >= 50 else 'tot', 'Người lạ gọi chức năng', f'{n} lượt từ {ip} địa chỉ trong 24 giờ, đều bị từ chối' if n else 'Không có trong 24 giờ', 'Xem địa chỉ gọi nhiều nhất ở khối Bảo mật, chặn nếu không phải của mình.', ''
    q, (n, _) = quet_quyen(c, tu), so('cam_nha')
    ten = dict(nen.db().execute('SELECT id,ten FROM tai_khoan').fetchall()) if q else {}
    yield ('canh', 'Tài khoản thử nhiều phần chưa có quyền', ', '.join(f"{ten.get(i, 'Tài khoản đã xóa')} thử {s} đường khác nhau trong một giờ" for i, s in q[:3]), 'Hỏi người đó. Không phải họ làm thì khóa tài khoản và đặt lại mật khẩu.', 'nhan-su') if q else \
        ('tot', 'Người trong công ty mở phần chưa có quyền', f'{n} lượt trong 24 giờ, do màn hình hỏi phần người đó không được xem. Không phải tấn công' if n else 'Không có trong 24 giờ', '', '')
    m = cua_vao.muc()
    n, ip = so('nuoc_ghi') if m == cua_vao.GHI else so('nuoc')
    if m == cua_vao.TAT:
        yield 'canh', 'Chặn theo nước', dai_nuoc.LOI or 'Đang tắt', 'Mở Cài đặt hệ thống, mục Đăng nhập và bảo mật.', 'cai-dat-ht?muc=bm'
    else:
        yield 'tot', 'Chặn theo nước', (f'Đang chặn mọi địa chỉ ngoài Việt Nam, {n} lượt trong 24 giờ' if m == cua_vao.CHAN else f'Mới ghi lại, chưa chặn: {n} lượt từ {ip} địa chỉ ngoài Việt Nam trong 24 giờ'), '', ''
    m, (n, ip) = cua_vao.muc_dt(), so('nuoc_dt')
    if cai_dat_ht.lay()['cong_dt'] and m != cua_vao.TAT:
        yield 'tot', 'Khách đối tác ở ngoài Việt Nam', 'Đang chặn' if m == cua_vao.CHAN else f'Mới ghi lại, chưa chặn: {n} lượt từ {ip} địa chỉ trong 24 giờ', '', 'cai-dat-ht?muc=bm'
    m, dem_ = cua_vao.muc_may(), lambda *ks: sum(so(k)[0] for k in ks)
    if m == cua_vao.TAT:
        yield 'canh', 'Chặn máy quét, máy AI', 'Đang tắt', 'Mở Cài đặt hệ thống, mục Đăng nhập và bảo mật.', 'cai-dat-ht?muc=bm'
    else:
        yield 'tot', 'Chặn máy quét, máy AI', (f"Đang chặn, {dem_('may_quet', 'khoa')} lượt trong 24 giờ" if m == cua_vao.CHAN else f"Mới ghi lại, chưa chặn: {dem_('may_ghi')} lượt máy quét, {dem_('khoa_ghi')} lượt từ nơi dò phá trong 24 giờ"), '', ''


def hom_nay():
    return time.strftime('%Y-%m-%dT00')
