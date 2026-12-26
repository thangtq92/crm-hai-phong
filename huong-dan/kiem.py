"""Bài kiểm của bộ dựng tài liệu: python -X utf8 -B huong-dan/kiem.py. Chép ra thư mục tạm rồi phá thử, không đụng bài thật."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

DAY = os.path.dirname(os.path.abspath(__file__))
GOC = os.path.dirname(DAY)
dem = [0, 0]


def dat(ten, dung, them=''):
    dem[not dung] += 1
    if not dung:
        print('HỎNG', ten, them)


def main():
    t = tempfile.mkdtemp(prefix='hd-')
    try:
        for d in ('loi', 'trung_tam', 'du_an', 'huong-dan'):
            shutil.copytree(os.path.join(GOC, d), os.path.join(t, d), ignore=shutil.ignore_patterns('__pycache__', 'lich-su', 'du-lieu*', 'ra', '*.db*'))
        hd = os.path.join(t, 'huong-dan')

        def chay(*a):
            r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(hd, 'dung.py'), *a], capture_output=True, text=True, encoding='utf-8')
            return r.returncode, r.stdout + r.stderr

        def thu(tep, cu, moi, mong, ten):
            """Sửa một chỗ, mong lệnh dựng dừng và nói đúng chuyện, rồi trả lại như cũ."""
            f = os.path.join(t, tep)
            with open(f, encoding='utf-8', newline='') as g:
                goc = g.read()
            assert cu in goc, (ten, cu)
            with open(f, 'w', encoding='utf-8', newline='') as g:
                g.write(goc.replace(cu, moi))
            k, ra = chay()
            dat(ten, k != 0 and mong in ra, ra[-400:])
            with open(f, 'w', encoding='utf-8', newline='') as g:
                g.write(goc)
        k, ra = chay()
        dat('dựng được', k == 0, ra)
        ck, nb = os.path.join(hd, 'ra', 'cong-khai'), os.path.join(hd, 'ra', 'noi-bo')
        ds = [x for x in os.listdir(ck) if x.endswith('.html')]
        for x in ds:
            with open(os.path.join(ck, x), encoding='utf-8') as f:
                s = f.read()
            dat(f'{x}: chưa công khai thì chặn máy tìm kiếm', 'noindex' in s)
            dat(f'{x}: không gọi ra ngoài', not re.search(r'(?:src|href)="(?:https?:)?//', s))
            dat(f'{x}: không script, style nội tuyến', not re.search(r'<style|\son\w+=|style="|<script>', s))
            dat(f'{x}: đúng một h1', s.count('<h1') == 1)
            dat(f'{x}: không sót ký hiệu', not re.search(r'\[\[|\{\{|:::|\*\*', s))
            for k2 in re.findall(r'(?:href|src)="([^"#]+)"', s):
                dat(f'{x}: có {k2}', os.path.isfile(os.path.join(ck, k2)))
        dat('bài riêng dự án, bài đang soạn không ra bản công khai', os.path.isfile(os.path.join(nb, 'msmile-hoan-hang.html')) and not os.path.exists(os.path.join(ck, 'msmile-hoan-hang.html')) and not os.path.exists(os.path.join(ck, 'khach-khieu-nai.html')))
        with open(os.path.join(ck, 'tim.json'), encoding='utf-8') as f:
            tim = f.read()
        dat('ô tìm không lộ bài nội bộ', len(json.loads(tim)) == len(ds) - 1 and 'Msmile' not in tim)

        with open(os.path.join(ck, 'chia-khach-cu.html'), encoding='utf-8') as f:
            s = f.read()
        cay = s[s.index('<nav class="ben"'):s.index('<main')]
        dat('cây mục lục có đủ mọi bài, mỗi bài một lần', all(cay.count(f'href="{x}"') == 1 for x in ds if x != 'index.html'))
        so = [tuple(map(int, x.split('.'))) for x in re.findall(r'<a href="[\w-]+\.html"[^>]*><i>([\d.]+)</i>', cay)]
        dat('số bài tăng dần, không trùng', len(so) == len(ds) - 1 and so == sorted(set(so)), str(so))
        dat('chỉ chương đang đọc mở sẵn', len(re.findall(r'class="nhanh"[^>]* open', cay)) == 1 and cay.count('aria-current') == 1)
        with open(os.path.join(nb, 'chia-khach-cu.html'), encoding='utf-8') as f:
            dat('hai bản cùng một số bài', re.search(r'so-bai">([\d.]+)', s)[1] == re.search(r'so-bai">([\d.]+)', f.read())[1])
        dat('nhóm không có bài công khai thì không hiện', 'Riêng từng dự án' not in cay)

        bai = 'huong-dan/bai/chung/chia-khach-cu.md'
        thu('loi/crm/khach_cu.py', 'MOI_NGAY = 20', 'MOI_NGAY_GOI = 20', 'MOI_NGAY', 'mã đổi tên số thì báo')
        thu('loi/web/js/chia-khach.js', 'Các đợt đã chia', 'Đợt cũ', 'Các đợt đã chia', 'màn đổi tên nút thì báo')
        thu(bai, 'man: chia-khach', 'man: man-la', 'man-la', 'khai màn không có')
        thu('huong-dan/muc-luc.json', '"ai-xem-duoc-gi"\n          ]', '"ai-xem-duoc-gi",\n"cham-cong"\n          ]', 'nằm ở hai chỗ', 'xếp một bài vào hai chương')
        thu(bai, 'tiep: ', 'tiep: bai-la, ', 'bai-la', 'đọc tiếp trỏ sai')
        for chu, ten in (('Máy chủ 10.20.30.40', 'địa chỉ máy'), ('Gọi 0912345678', 'số thật'), ('Vào crm.haiphongglobal.com', 'tên miền'), ('Báo cáo Hồi quy', 'tên cũ'), ('mật khẩu: abc', 'mật khẩu')):
            thu(bai, '## Các bước', chu + '\n\n## Các bước', 'chia-khach-cu.html: có', 'chặn ' + ten)
        with open(os.path.join(t, bai), encoding='utf-8') as f:
            goc = f.read()
        with open(os.path.join(t, bai), 'w', encoding='utf-8') as f:
            f.write(goc + '\n<script>alert(1)</script>\n')
        chay()
        with open(os.path.join(ck, 'chia-khach-cu.html'), encoding='utf-8') as f:
            dat('chữ trong bài được bọc an toàn', '<script>alert' not in f.read())
        with open(os.path.join(t, bai), 'w', encoding='utf-8') as f:
            f.write(goc)

        k, ra = chay('xong', 'tat-ca')
        dat('ghi nhận đã soát', k == 0 and 'không bài nào' in chay('soat')[1], ra)
        with open(os.path.join(t, 'loi/crm/khach_cu.py'), 'a', encoding='utf-8') as f:
            f.write('\n# đổi thử\n')
        ra = chay('soat')[1]
        dat('đổi mã thì nhắc đúng bài dùng tệp đó', '1 bài' in ra and 'chia-khach-cu: loi/crm/khach_cu.py' in ra, ra)
        chay('xong', 'len-don-dung')
        dat('soát bài khác không tắt lời nhắc này', 'chia-khach-cu' in chay('soat')[1])
        chay('xong', 'chia-khach-cu')
        dat('soát xong thì hết nhắc', 'không bài nào' in chay('soat')[1])
        f = os.path.join(hd, 'muc-luc.json')
        with open(f, encoding='utf-8') as g:
            c = json.load(g)
        with open(f, 'w', encoding='utf-8') as g:
            json.dump({**c, 'dia_chi': 'https://vi-du.test'}, g, ensure_ascii=False)
        k, ra = chay()
        with open(os.path.join(ck, 'index.html'), encoding='utf-8') as g:
            s = g.read()
        dat('có địa chỉ thì mở cho máy tìm kiếm, sinh sơ đồ trang', k == 0 and 'noindex' not in s and 'canonical' in s and os.path.isfile(os.path.join(ck, 'sitemap.xml')), ra)
    finally:
        shutil.rmtree(t, ignore_errors=True)
    print(f'huong-dan/kiem.py: {dem[0]}/{sum(dem)} đạt')
    return dem[1]


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
