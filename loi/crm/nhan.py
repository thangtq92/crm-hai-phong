"""Tên và logo của công ty đang dùng bản cài này. Mặc định là công ty sở hữu phần mềm; bản của khách thuê đặt HP_TEN_CTY thì mọi chữ, logo đổi theo.
Trung tâm nạp riêng tệp này (tep.py), dự án con nhận biến môi trường từ Trung tâm, nên cả hai nơi luôn cùng một tên."""
import html
import os
import re

GOC_DAI, GOC_NGAN = 'Hải Phong Global', 'Hải Phong'
RIENG = (os.environ.get('HP_TEN_CTY') or '').strip()
TEN = RIENG or GOC_NGAN
HOP_LE = re.compile(r"[^\W_](?:[\w .,&()\-]{0,38}[\w.)])?")  # tên chen thẳng vào mã giao diện nên không nhận dấu nháy, ngoặc nhọn, gạch ngược
if RIENG and not HOP_LE.fullmatch(RIENG):
    raise SystemExit('Tên công ty của bản cài này có ký tự không dùng được')
_ANH = {'logo-trang': (512, 137), 'logo': (512, 137), 'bieu-tuong-trang': (192, 192), 'icon-180': (180, 180), 'icon-192': (192, 192), 'icon-512': (512, 512)}


def doi(chu):
    """Thay tên công ty gốc trong chữ của giao diện. Không có tên riêng thì trả nguyên."""
    return chu.replace(GOC_DAI, RIENG).replace(GOC_NGAN, RIENG).replace('Chủ hệ thống', 'Chủ công ty') if RIENG else chu


def chu_dau():
    tu = [t for t in re.split(r'[\s.,&()\-]+', TEN) if t]
    return ((tu[0][0] + tu[-1][0]) if len(tu) > 1 else TEN[:2]).upper()


def anh(ten):
    """Logo vẽ từ tên công ty (SVG), None nếu bản này dùng logo gốc hoặc không phải tệp logo. ten: 'logo-trang.png'."""
    t = ten.rsplit('/', 1)[-1].rsplit('.', 1)[0]
    if not RIENG or t not in _ANH:
        return None
    w, h = _ANH[t]
    if w == h:
        nen = '' if t.startswith('bieu') else f'<rect width="{w}" height="{h}" fill="#102b4f"/>'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{nen}<rect x="{w * .14:.0f}" y="{h * .14:.0f}" width="{w * .72:.0f}" height="{h * .72:.0f}" rx="{w * .16:.0f}" fill="#c9a961"/>'
                f'<text x="50%" y="50%" dy=".36em" text-anchor="middle" font-family="Be Vietnam Pro,Segoe UI,Arial,sans-serif" font-weight="700" font-size="{w * .34:.0f}" fill="#102b4f">{html.escape(chu_dau())}</text></svg>').encode()
    co, mau = min(64, 660 / len(RIENG)), '#ffffff' if t == 'logo-trang' else '#1b3a6b'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><rect x="206" y="112" width="100" height="5" rx="2.5" fill="#c9a961"/>'
            f'<text x="256" y="62" dy=".36em" text-anchor="middle" font-family="Be Vietnam Pro,Segoe UI,Arial,sans-serif" font-weight="700" font-size="{co:.0f}" fill="{mau}">{html.escape(RIENG)}</text></svg>').encode()


SVG = 'image/svg+xml'
