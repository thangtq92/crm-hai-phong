"""Phép tính màu của Bộ nhận diện: từ vài màu gốc và kiểu dáng ra đủ mọi biến màu mà giao diện dùng. Chỉ tính, không đụng dữ liệu. Đọc, ghi ở nhan_dien.py.

Chuẩn theo WCAG 2.2: chữ đạt tương phản 4.5, viền ô nhập, vạch nhấn, cột biểu đồ đạt 3. Màu gốc chưa đạt thì chỉnh đậm nhạt, giữ sắc, và nói rõ đã chỉnh gì.
Màu nghĩa (--tot, --do, --vang, --xanh) không bao giờ đổi: đỏ luôn là trễ, xanh lá luôn là đạt.
Chữ đưa ra trang chỉ gồm mã màu do máy tính lại và đoạn viết sẵn trong tệp này, không có chữ nào của người dùng."""
import colorsys
import math
import re

HEX = re.compile(r'#[0-9a-f]{6}')
DO = '#b3261e'  # --do ở chung.css
CHU, KHOI = 4.5, 3.0
SEGOE = '"Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,Roboto,sans-serif'
# Chỉ phông có sẵn trong máy và có đủ dấu tiếng Việt. (tên, phông chữ thường, phông tiêu đề)
PHONG = {'mac-dinh': ('Quen thuộc', SEGOE, ''), 'trung-tinh': ('Trung tính, gọn', '"Helvetica Neue",Arial,"Liberation Sans",sans-serif', ''),
         'ky-thuat': ('Kỹ thuật, nét rõ', 'Tahoma,"Noto Sans",Verdana,"DejaVu Sans",sans-serif', ''), 'co-chan': ('Tiêu đề có chân', SEGOE, 'Cambria,"Noto Serif",ui-serif,"Times New Roman",serif')}
BO = {'vuong': ('Vuông', '3px', '4px'), 'vua': ('Bo vừa', '8px', '12px'), 'tron': ('Bo tròn', '12px', '18px')}
BEN = {'toi': 'Tối theo màu chính', 'den': 'Đen trung tính', 'sang': 'Sáng'}
NEN = {'theo': ('Ngả theo màu chính', ''), 'trung-tinh': ('Xám trung tính', '#73737a'), 'am': ('Ấm', '#85704f')}
BE_MAT = {'bong': 'Khối có bóng', 'vien': 'Khối viền mảnh, không bóng'}
KIEU = {'bo': BO, 'ben': BEN, 'phong': PHONG, 'nen': NEN, 'be_mat': BE_MAT}
_LOAT = ('#1f8f7a', '#7d5fc4', '#cf5f3c', '#2f62b5', '#c08a1e', '#b8478a', '#5b7a2f')  # để bù cho đủ năm màu biểu đồ


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def ra_hex(r, g, b):
    return '#%02x%02x%02x' % tuple(min(255, max(0, round(v))) for v in (r, g, b))


def _tuyen(h):
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (c / 255 for c in _rgb(h))]


def sang(h):
    r, g, b = _tuyen(h)
    return .2126 * r + .7152 * g + .0722 * b


def tuong_phan(a, b):
    x, y = sorted((sang(a), sang(b)))
    return (y + .05) / (x + .05)


def pha(a, b, t):
    """Trộn: t=0 là a, t=1 là b."""
    return ra_hex(*(x + (y - x) * t for x, y in zip(_rgb(a), _rgb(b))))


def _lab(h):
    """Không gian OKLab: khoảng cách gần đúng với mắt người."""
    r, g, b = _tuyen(h)
    m = [(.4122214708 * r + .5363325363 * g + .0514459929 * b) ** (1 / 3), (.2119034982 * r + .6806995451 * g + .1073969566 * b) ** (1 / 3), (.0883024619 * r + .2817188376 * g + .6299787005 * b) ** (1 / 3)]
    return (.2104542553 * m[0] + .793617785 * m[1] - .0040720468 * m[2], 1.9779984951 * m[0] - 2.428592205 * m[1] + .4505937099 * m[2], .0259040371 * m[0] + .7827717662 * m[1] - .808675766 * m[2])


def cach(a, b):
    return sum((x - y) ** 2 for x, y in zip(_lab(a), _lab(b))) ** .5


def _lech_sac(a, b):
    """Lệch nhau bao nhiêu độ trên vòng màu."""
    x, y = (math.degrees(math.atan2(v[2], v[1])) for v in (_lab(a), _lab(b)))
    return abs((x - y + 180) % 360 - 180)


def _do_dam(h, muc):
    """Giữ sắc, đổi độ sáng (0 tới 1)."""
    t, _, s = colorsys.rgb_to_hls(*(c / 255 for c in _rgb(h)))
    return ra_hex(*(c * 255 for c in colorsys.hls_to_rgb(t, muc, s)))


def chinh_dat(h, nens, can, sang_len=False):
    """Đậm dần (hoặc sáng dần) tới khi đạt mức tương phản với mọi nền. Đạt sẵn thì giữ nguyên."""
    dat = lambda m: all(tuong_phan(m, n) >= can for n in nens)
    if dat(h):
        return h
    goc = colorsys.rgb_to_hls(*(c / 255 for c in _rgb(h)))[1]
    for i in range(1, 101):
        m = _do_dam(h, goc + (1 - goc) * i / 100 if sang_len else goc * (1 - i / 100))
        if dat(m):
            return m
    return '#ffffff' if sang_len else '#000000'


def _nhan(h, toi):
    """Màu nhấn đứng được cả trên nền trắng lẫn trên thanh bên tối (toi rỗng khi thanh bên sáng)."""
    m = chinh_dat(h, ['#ffffff'], KHOI)
    return m if not toi or tuong_phan(m, toi) >= KHOI else chinh_dat(m, [toi], KHOI, True)


def _loat(*goc):
    """Năm màu biểu đồ: màu của bộ đứng trước, thiếu thì chọn thêm màu xa nhất với các màu đã có."""
    ra = []
    for m in goc:
        m = chinh_dat(m, ['#ffffff'], KHOI)
        if sang(m) > .02 and all(cach(m, x) > .11 for x in ra):
            ra.append(m)
    con = [m for m in _LOAT if m not in ra]
    while len(ra) < 5:
        con.sort(key=lambda m: -min((cach(m, x) for x in ra), default=1))
        ra.append(con.pop(0))
    return ra[:5]


def tinh(c):
    """c = {chinh, nhan, phu, bo, ben, phong, nen, be_mat} đã kiểm. Trả ({tên biến: giá trị}, [câu nói đã chỉnh gì], [cảnh báo])."""
    goc, den, trang = c['chinh'], '#0b0d12', '#ffffff'
    xam = NEN[c['nen']][1] or pha('#6b7280', goc, .16)
    nen, vien = pha(xam, trang, .9 if c['nen'] == 'am' else .94), pha(xam, trang, .8)
    chinh = chinh_dat(goc, [trang, nen, pha(goc, trang, .92)], CHU)
    nhat, dam = pha(chinh, trang, .92), chinh_dat(pha(chinh, den, .35), [trang], 9)
    chinh = chinh_dat(chinh, [nhat, nen], CHU)
    if c['ben'] == 'sang':
        ben1 = ben2 = pha(xam, trang, .97)
        ben_chu, ben_mo = pha(xam, den, .75), chinh_dat(xam, [ben1, pha(chinh, trang, .92)], CHU)
    else:
        ben1, ben2 = ('#1d1d20', '#111113') if c['ben'] == 'den' else (chinh_dat(pha(goc, den, .45), [trang], 10), chinh_dat(pha(goc, den, .62), [trang], 13))
        ben_chu, ben_mo = pha(xam, trang, .86), chinh_dat(pha(xam, trang, .45), [ben1], CHU, True)
    nhan = _nhan(c['nhan'], ben1 if c['ben'] != 'sang' else '')
    nhan_nhat, nhan_nen = pha(nhan, trang, .9), pha(chinh, trang, .87)
    m = _loat(goc, c['nhan'], c['phu'])
    bong = {'bong': (f'0 1px 2px {dam}0f,0 6px 18px {dam}12', f'0 18px 44px {dam}38'), 'vien': ('0 0 0 #0000', f'0 10px 28px {dam}2e')}[c['be_mat']]
    bien = {'--dau-bang': chinh, '--chinh': chinh, '--chinh-dam': dam, '--chinh-nhat': nhat, '--chinh-vien': pha(chinh, trang, .66), '--vang-hp': nhan, '--dong': chinh_dat(nhan, [trang, nhan_nhat], CHU), '--dong-nhat': nhan_nhat,
            '--chu': pha(xam, den, .8), '--chu-mo': chinh_dat(xam, [trang, nen, nhat], CHU + .3), '--nen': nen, '--mat': trang, '--vien': vien, '--vien-dam': chinh_dat(pha(xam, trang, .35), [trang], KHOI),
            **{f'--m{i}': v for i, v in enumerate(m, 1)}, '--m0': chinh_dat(pha(xam, trang, .35), [trang], KHOI), '--bo': BO[c['bo']][1], '--bo-to': BO[c['bo']][2], '--bong': bong[0], '--bong-noi': bong[1],
            '--ben-1': ben1, '--ben-2': ben2, '--ben-chu': ben_chu, '--ben-mo': ben_mo, '--chinh-chu': trang, '--nhan-chu': chinh_dat(chinh, [nhan_nen], CHU), '--nhan-nen': nhan_nen,
            '--chinh-2': chinh_dat(pha(chinh, trang, .14), [trang, nhat], CHU), '--phong': PHONG[c['phong']][1],
            '--chinh-goc': goc, '--chinh-goc-chu': max((trang, den), key=lambda x: tuong_phan(x, goc))}
    noi, canh = [], []
    if cach(chinh, goc) > .015:
        noi.append(f'Màu chính {goc} quá nhạt để làm chữ. Chữ và đường dẫn dùng bản đậm hơn {chinh}, nút chính vẫn giữ đúng màu gốc.')
    if cach(nhan, c['nhan']) > .015:
        noi.append(f"Màu nhấn {c['nhan']} khó thấy khi làm vạch, biểu tượng nên chỉnh thành {nhan}.")
    if cach(goc, DO) < .16 and _lech_sac(goc, DO) < 14:
        canh.append('Màu chính gần với màu đỏ báo trễ, báo lỗi. Người dùng dễ nhầm nút thường với cảnh báo. Nên lấy màu khác làm màu chính, để màu này làm màu nhấn.')
    if cach(goc, c['nhan']) < .06:
        canh.append('Màu chính và màu nhấn gần giống nhau nên chỗ cần chú ý sẽ không nổi lên.')
    return bien, noi, canh


# Thanh bên sáng: các chỗ vốn viết chữ trắng, nền trắng mờ cho thanh tối
_BEN_SANG = """.ben{border-right:1px solid var(--vien);scrollbar-color:var(--vien-dam) transparent}
.ben :is(.o-du-an,.toi b,a.muc),.ben a.muc:hover,.ben h3 button:hover,.ben .ben-gap:hover,.ben #gon:hover{color:var(--ben-chu)}
.ben :is(h3,.ben-gap,#gon,.toi small){color:var(--ben-mo)}
.ben :is(a.muc,button.o-du-an,.toi button,.ben-gap,#gon):hover{background:var(--chinh-nhat)}
.ben a.muc[aria-current]{background:var(--chinh-nhat);color:var(--chinh)}.ben a.muc[aria-current] .icon{color:var(--chinh)}
.ben em:not(.do),.ben h3 small{background:var(--nhan-nen);color:var(--nhan-chu)}
.ben .da-hieu img:not(.logo-nd){padding:4px;border-radius:var(--bo);background:var(--chinh)}
.ben .chuong:not(.co-tin,.co-gap){color:var(--ben-mo)}.ben .chuong:not(.co-tin,.co-gap):hover{color:var(--ben-chu);background:var(--chinh-nhat)}
.ben .cn.o-ben:not(.lam,.cho,.xong),.ben .cn.o-ben:not(.lam,.cho,.xong) :is(small,span){color:var(--ben-mo)}
"""
_CHUNG = """body,button,input,select,textarea,.nut,.tab button,.phan-trang nav button,.dd,.duoi>*{font-family:var(--phong)}
.ben{background:linear-gradient(180deg,var(--ben-1),var(--ben-2) 45%);color:var(--ben-chu)}
.cong{background:radial-gradient(ellipse 80% 70% at 50% 35%,var(--chinh),var(--chinh-dam) 65%)}
.nut.chinh,.nut.chinh.dang-gui::after{color:var(--chinh-goc-chu)}.nut.chinh{background:var(--chinh-goc);border-color:var(--chinh-goc)}.nut.chinh:hover{background:var(--chinh-dam);border-color:var(--chinh-dam);color:#fff}
.logo-nd{box-sizing:border-box;padding:3px;border-radius:var(--bo);background:#fff;object-fit:contain}.da-hieu .logo-nd{width:auto;min-width:34px;max-width:78px;height:36px}.gon .da-hieu .logo-nd{max-width:46px}.hieu-dd.ngang .logo-nd{width:auto;min-width:30px;max-width:80px;height:32px}.cong-logo.logo-nd{max-width:min(300px,80vw);height:84px;padding:12px}
"""


def css(c, bien=None):
    """Chữ css đầy đủ của một bộ. Chỉ gồm giá trị do tinh() ra và đoạn viết sẵn ở trên."""
    bien = bien or tinh(c)[0]
    tieu = PHONG[c['phong']][2]
    return f":root{{{';'.join(f'{k}:{v}' for k, v in bien.items())}}}\n{_CHUNG}{_BEN_SANG if c['ben'] == 'sang' else ''}{f'h1,h2{{font-family:{tieu}}}' if tieu else ''}"
