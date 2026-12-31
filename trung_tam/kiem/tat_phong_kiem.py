"""Trên di động không phóng to cả trang, bài hướng dẫn vẫn phóng được. Chạy: python3 -X utf8 -B trung_tam/kiem/tat_phong_kiem.py"""
import os
import re
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
dat = sai = 0


def kt(ten, dung, them=''):
    global dat, sai
    dat, sai = dat + bool(dung), sai + (not dung)
    print(f"  {'ĐẠT  ' if dung else 'SAI  '} {ten} {'' if dung else them}")


def doc(p):
    with open(os.path.join(GOC, p), encoding='utf-8') as f:
        return f.read()


def the(p):
    return re.findall(r'<meta name="viewport" content="([^"]*)"', doc(p))


KHOA = ('maximum-scale=1', 'user-scalable=no')
for ten, p in (('dự án', 'loi/web/index.html'), ('Trung tâm, đăng nhập, trang báo', 'trung_tam/tep.py'), ('cổng đối tác', 'trung_tam/cong_dt.py')):
    v = the(p)
    kt(f'{ten}: mọi thẻ viewport đều khóa phóng', v and all(k in t for t in v for k in KHOA), v)
v = the('huong-dan/dung.py')
kt('bài hướng dẫn vẫn phóng được', v and not any(k in t for t in v for k in KHOA), v)

for p in ('loi/web/css/chung.css', 'trung_tam/web/css/vao.css', 'trung_tam/web/css/doi-tac.css'):
    m = re.search(r'(?m)^html \{([^}]*touch-action[^}]*)\}', doc(p))
    kt(f'{p}: chỉ cho cuộn dọc, ngang', m and 'touch-action: pan-x pan-y' in m[1])
for p in ('loi/web/js/khung-app.js', 'trung_tam/web/js/vao.js', 'trung_tam/web/js/doi-tac.js'):
    kt(f'{p}: chặn cử chỉ phóng của Safari', re.search(r"\['gesturestart', 'gesturechange'\]\) document\.addEventListener\(k, e => e\.preventDefault\(\), \{ passive: false \}", doc(p)))

kt('ô nhập trên di động giữ 16px để iPhone không tự phóng', re.search(r'pointer: coarse\) \{ input[^}]*textarea \{ font-size: 16px !important', doc('loi/web/css/chung.css')))
js = doc('loi/web/js/khung-app.js')
kt('chạm ảnh lớn mới tải mã phóng, hai nơi đều khai gói tải sau', 'App.phongAnh(e)' in js and 'App.phongAnh = ' in doc('loi/web/js/phong-anh.js') and all("('phongAnh',)" in doc(p) for p in ('loi/crm/giao_dien.py', 'trung_tam/tep.py')))
kt('hai khung xem ảnh lớn đều phóng được trong khung', all(c in js and any(c[1:] in doc(p) for p in ('trung_tam/web/js/viec-chung.js', 'trung_tam/web/js/trao-doi-hop.js')) for c in ('.vc-xem', '.cnb-xem-anh')))
print(f'tat_phong_kiem.py: {dat}/{dat + sai} đạt')
sys.exit(bool(sai))
