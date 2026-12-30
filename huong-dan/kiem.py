"""Bài kiểm của bộ dựng tài liệu: python -X utf8 -B huong-dan/kiem.py. Chép ra thư mục tạm rồi phá thử, không đụng bài thật."""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import bang_quyen
import viet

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
        # Bản thử dựng lại vài chục lần: thay ruột ảnh bằng vài chữ, không chép 10 MB ảnh mỗi lần. Khổ ảnh, các điểm đánh số vẫn đọc từ tệp .json thật
        for x in os.listdir(os.path.join(hd, 'anh')):
            if x.endswith('.jpg'):
                with open(os.path.join(hd, 'anh', x), 'wb') as f:
                    f.write(x.encode())
        # Một bài riêng dự án, một bài đang soạn, chỉ có trong bản thử, để chắc là không lọt ra ngoài
        os.makedirs(os.path.join(hd, 'bai', 'rieng'))
        for d, x, them in (('rieng', 'bai-rieng', ''), ('chung', 'bai-nhap', 'tt: nhap\n')):
            with open(os.path.join(hd, 'bai', d, x + '.md'), 'w', encoding='utf-8') as f:
                f.write(f'---\nten: Bài thử\nhoi: Hỏi thử?\ntom: Tóm tắt.\nai: sale\ntep: loi/web/js/don.js\n{them}---\nChữ kín trong bài thử.\n')
        with open(os.path.join(hd, 'muc-luc.json'), encoding='utf-8') as f:
            c = json.load(f)
        c['nhom'].append(dict(ten='Riêng từng dự án', hinh='hop', chuong=[dict(ten='Bài kín', tom='Chỉ nội bộ.', bai=['bai-rieng', 'bai-nhap'])]))
        with open(os.path.join(hd, 'muc-luc.json'), 'w', encoding='utf-8') as f:
            json.dump(c, f, ensure_ascii=False, indent=2)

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
        ck, nb, tc = (os.path.join(hd, 'ra', x) for x in ('cong-khai', 'noi-bo', 'trong-crm'))
        ds = [x for x in os.listdir(ck) if x.endswith('.html')]
        for x in ds:
            with open(os.path.join(ck, x), encoding='utf-8') as f:
                s = f.read()
            dat(f'{x}: chưa công khai thì chặn máy tìm kiếm', 'noindex' in s)
            dat(f'{x}: không gọi ra ngoài', not re.search(r'(?:src|href)="(?:https?:)?//', s))
            dat(f'{x}: không script, style nội tuyến', not re.search(r'<style|\son\w+=|style="(?!left:[\d.]+%;top:[\d.]+%")|<script>', s))
            dat(f'{x}: đúng một h1', s.count('<h1') == 1)
            dat(f'{x}: mỗi số trên ảnh có đúng một mục bên cạnh', all(re.findall(r'<i style=[^>]*>(\d+)</i>', h) == [str(i + 1) for i in range(h[h.index('<ol class="cham">'):].count('<li>'))] for h in re.findall(r'<figure class="hinh.*?</figure>', s, re.S)))
            dat(f'{x}: không sót ký hiệu', not re.search(r'\[\[|\{\{|:::|\*\*', s))
            for k2 in re.findall(r'(?:href|src)="([^"#]+)"', s):
                dat(f'{x}: có {k2}', os.path.isfile(os.path.join(ck, k2)))
        dat('bài riêng dự án, bài đang soạn không ra bản công khai', all(os.path.isfile(os.path.join(nb, x)) and not os.path.exists(os.path.join(ck, x)) and not os.path.exists(os.path.join(tc, x)) for x in ('bai-rieng.html', 'bai-nhap.html')))
        with open(os.path.join(ck, 'tim.json'), encoding='utf-8') as f:
            tim = f.read()
        dat('ô tìm không lộ bài nội bộ', len(json.loads(tim)) == len(ds) - 1 and 'Chữ kín' not in tim)
        with open(os.path.join(tc, 'man.json'), encoding='utf-8') as f:
            noi = json.load(f)
        dat('mọi màn có nút Hướng dẫn mở được bài', 'Màn chưa nối' not in chay('soat')[1] and all(os.path.isfile(os.path.join(tc, x[0] + '.html')) for x in noi.values()), chay('soat')[1][:300])
        dat('chỉ bản trong CRM có lối về CRM', open(os.path.join(tc, 'index.html'), encoding='utf-8').read().count('ve-crm') == 1 and 've-crm' not in open(os.path.join(ck, 'index.html'), encoding='utf-8').read())
        # Bảng quyền trong bài tính từ phần mềm: mọi dự án thật phải có bảng của loại mình, và bảng khớp từng quyền
        loai = {}
        for x in sorted(os.listdir(os.path.join(GOC, 'du_an'))):
            if x != '_mau' and os.path.isfile(os.path.join(GOC, 'du_an', x, 'du_an.json')):
                loai[x] = [k for k, v in bang_quyen.LOAI.items() if bang_quyen.doc_chung(GOC, x) == bang_quyen.doc(GOC, v)]
        dat('dự án nào cũng khớp đúng một bảng quyền trong tài liệu', loai and all(len(v) == 1 for v in loai.values()), str(loai))
        with open(os.path.join(ck, 'quyen-tung-loai-du-an.html'), encoding='utf-8') as f:
            s = f.read()
        dat('bài phân quyền có đủ mọi quyền của cả ba loại', all(f'>{html.escape(t, quote=False)}</td>' in s for v in bang_quyen.LOAI.values() for _, q in bang_quyen.doc(GOC, v)['nhom'] for _, t, _ in q))
        dat('quyền nhạy cảm ghi đúng người giữ', re.search(r'>Xuất danh sách khách</td><td[^>]*>Chỉ Quản lý</td>', s) is not None)
        dat('không bài nào nhắc tên dự án thật', not any(re.search('An Cung|Msmile|Thezela', open(os.path.join(ck, x), encoding='utf-8').read(), re.I) for x in ds))

        with open(os.path.join(ck, 'chia-khach-cu.html'), encoding='utf-8') as f:
            s = f.read()
        cay = s[s.index('<nav class="ben"'):s.index('<main')]
        dat('cây mục lục có đủ mọi bài, mỗi bài một lần', all(cay.count(f'href="{x}"') == 1 for x in ds if x != 'index.html'))
        so = [tuple(map(int, x.split('.'))) for x in re.findall(r'<a href="[\w-]+\.html"[^>]*><i>([\d.]+)</i>', cay)]
        dat('số bài tăng dần, không trùng', len(so) == len(ds) - 1 and so == sorted(set(so)), str(so))
        dat('chỉ chương đang đọc mở sẵn', len(re.findall(r'class="nhanh"[^>]* open', cay)) == 1 and cay.count('aria-current') == 1)
        with open(os.path.join(nb, 'chia-khach-cu.html'), encoding='utf-8') as f:
            dat('hai bản cùng một số bài', re.search(r'so-bai">([\d.]+)', s)[1] == re.search(r'so-bai">([\d.]+)', f.read())[1])
        # Số mục trong bài: 1.2.1, 1.2.2... liền nhau, khớp giữa thân bài, cây mục lục và hàng nút trên điện thoại, ở cả ba bản
        cap = r'<a href="#([^"]+)"><i>([\d.]+)</i> <span>(.*?)</span></a>'
        chung = {}
        for ban in (ck, tc, nb):
            for x in sorted(y for y in os.listdir(ban) if y.endswith('.html') and y != 'index.html'):
                with open(os.path.join(ban, x), encoding='utf-8') as f:
                    s = f.read()
                ten, so_bai = f'{os.path.basename(ban)}/{x}: ', re.search(r'so-bai">([\d.]+)<', s)[1]
                than = s[s.index('<article>'):s.index('</article>')]
                muc = re.findall(r'<h2 id="([^"]+)"><i class="so-muc">([\d.]+)</i> <span>(.*?)</span></h2>', than)
                dat(ten + 'mục nào cũng có số, liền nhau từ 1', len(muc) == than.count('<h2') and [m[1] for m in muc] == [f'{so_bai}.{i}' for i in range(1, len(muc) + 1)], str(muc))
                dat(ten + 'neo không trùng', len({m[0] for m in muc}) == len(muc))
                ben = re.findall(cap, s[s.index('<nav class="ben"'):s.index('<main')])
                dat(ten + 'mục lục khớp thân bài', ben == (muc if len(muc) > 1 else []), str(ben))
                nut = re.findall(cap, s[s.index('<main'):s.index('<article>')])
                dat(ten + 'hàng nút trong bài khớp thân bài', nut == (muc if len(muc) > 2 else []), str(nut))
                dat(ten + 'số giống bản khác', chung.setdefault(x, muc) == muc)
                f = os.path.join(hd, 'bai', 'rieng' if x == 'bai-rieng.html' else 'chung', x[:-5] + '.md')
                with open(f, encoding='utf-8') as g:
                    tieu = re.findall(r'^## (.+)$', g.read(), re.M)
                dat(ten + 'neo vẫn tính từ tên mục, số không gõ trong bài', [m[0] for m in muc] == [viet.khoa(y) for y in tieu] and not any(re.match(r'\d+\.\d+', y) for y in tieu))
        dat('có đủ bài để kiểm số mục', sum(map(len, chung.values())) > 200)
        # Đổi thứ tự hai bài thì số mục tự đổi theo
        f = os.path.join(hd, 'muc-luc.json')
        with open(f, encoding='utf-8') as g:
            goc = g.read()
        c = json.loads(goc)
        dau = c['nhom'][0]['chuong'][0]['bai']
        dau[0], dau[1] = dau[1], dau[0]
        with open(f, 'w', encoding='utf-8') as g:
            json.dump(c, g, ensure_ascii=False)
        chay()
        for i, x in enumerate(dau[:2], 1):
            with open(os.path.join(ck, x + '.html'), encoding='utf-8') as g:
                so = re.findall(r'so-muc">([\d.]+)<', g.read())
            dat(f'đổi thứ tự bài thì số mục đổi theo: {x}', so and so == [f'1.{i}.{j}' for j in range(1, len(so) + 1)], str(so))
        with open(f, 'w', encoding='utf-8') as g:
            g.write(goc)
        chay()
        dat('nhóm không có bài công khai thì không hiện', 'Riêng từng dự án' not in cay)

        bai = 'huong-dan/bai/chung/chia-khach-cu.md'
        thu('loi/crm/khach_cu.py', 'MOI_NGAY = 20', 'MOI_NGAY_GOI = 20', 'MOI_NGAY', 'mã đổi tên số thì báo')
        thu('loi/web/js/chia-khach.js', 'Các đợt đã chia', 'Đợt cũ', 'Các đợt đã chia', 'màn đổi tên nút thì báo')
        thu('trung_tam/web/js/ns-luong.js', 'const QUYEN = [', 'const BANG_QUYEN = [', 'quyen:he-thong:viec', 'bảng quyền hệ thống đổi chỗ thì báo')
        thu('huong-dan/bai/chung/quyen-tung-loai-du-an.md', '{{quyen:ban-hang:vai}}', '{{quyen:loai-la:vai}}', 'loai-la', 'gọi bảng quyền của loại không có')
        thu(bai, 'man: chia-khach', 'man: man-la', 'man-la', 'khai màn không có')
        thu('huong-dan/muc-luc.json', '"don.len": "len-don-dung"', '"don.len": "bai-nhap"', 'bai-nhap', 'nút trên màn trỏ vào bài đang soạn')
        thu('huong-dan/bai/chung/len-don-dung.md', 'tim | ', 'diem-la | ', 'diem-la', 'ảnh không có điểm đã gọi')
        thu('huong-dan/bai/chung/len-don-dung.md', ':::hinh don-len-khach', ':::hinh anh-la', 'anh-la', 'gọi ảnh chưa chụp')
        thu('huong-dan/muc-luc.json', '"cham-cong",', '"cham-cong",\n"ai-xem-duoc-gi",', 'nằm ở hai chỗ', 'xếp một bài vào hai chương')
        thu(bai, 'tiep: ', 'tiep: bai-la, ', 'bai-la', 'đọc tiếp trỏ sai')
        for chu, ten in (('Máy chủ 10.20.30.40', 'địa chỉ máy'), ('Gọi 0912345678', 'số thật'), ('Vào crm.haiphongglobal.com', 'tên miền'), ('Báo cáo Hồi quy', 'tên cũ'), ('mật khẩu: abc', 'mật khẩu')):
            thu(bai, '## Bước 1: Chọn nhóm khách', chu + '\n\n## Bước 1: Chọn nhóm khách', 'chia-khach-cu.html: có', 'chặn ' + ten)
        with open(os.path.join(t, bai), encoding='utf-8') as f:
            goc = f.read()
        with open(os.path.join(t, bai), 'w', encoding='utf-8') as f:
            f.write(goc + '\n<script>alert(1)</script>\n')
        chay()
        with open(os.path.join(ck, 'chia-khach-cu.html'), encoding='utf-8') as f:
            dat('chữ trong bài được bọc an toàn', '<script>alert' not in f.read())
        with open(os.path.join(t, bai), 'w', encoding='utf-8') as f:
            f.write(goc)

        f = os.path.join(hd, 'anh', 'don-len-khach.json')
        with open(f, encoding='utf-8') as g:
            goc = g.read()
        with open(f, 'w', encoding='utf-8') as g:
            json.dump({**json.loads(goc), 'khung': {'tim': [2.5, 17.5, 40, 6]}}, g)
        chay()
        with open(os.path.join(ck, 'len-don-dung.html'), encoding='utf-8') as g:
            dat('ảnh có khổ điểm thì khung sáng nhận đúng khổ', g.read().count('data-khung="2.5 17.5 40 6"') == 1)
        with open(f, 'w', encoding='utf-8') as g:
            g.write(goc)

        chay()
        node = shutil.which('node')
        r = subprocess.run([node, os.path.join(hd, 'cong-cu', 'thu-khung-sang.cjs'), ck], capture_output=True, text=True, encoding='utf-8', timeout=600) if node else None
        if r is None or r.returncode == 3:
            print('  Khung sáng trên trình duyệt: CHƯA thử, máy này không có Node hoặc Playwright')
        else:
            dat('khung sáng chạy đúng trên trình duyệt', r.returncode == 0, r.stdout + r.stderr[-800:])

        k, ra = chay('xong', 'tat-ca')
        dat('ghi nhận đã soát', k == 0 and 'không bài nào' in chay('soat')[1], ra)
        with open(os.path.join(t, 'loi/crm/khach_cu.py'), 'a', encoding='utf-8') as f:
            f.write('\n# đổi thử\n')
        dung = sorted(x[:-3] for x in os.listdir(os.path.join(hd, 'bai', 'chung')) if re.search(r'^tep:.*loi/crm/khach_cu\.py', open(os.path.join(hd, 'bai', 'chung', x), encoding='utf-8').read(), re.M))
        ra = chay('soat')[1]
        dat('đổi mã thì nhắc đúng mọi bài dùng tệp đó, không nhắc bài khác', 'chia-khach-cu' in dung and sorted(re.findall(r'^  ([\w-]+): loi/crm/khach_cu\.py$', ra, re.M)) == dung and f'{len(dung)} bài' in ra, ra)
        chay('xong', 'len-don-dung')
        dat('soát bài khác không tắt lời nhắc này', 'chia-khach-cu' in chay('soat')[1])
        chay('xong', *dung)
        dat('soát xong thì hết nhắc', 'không bài nào' in chay('soat')[1])
        with open(os.path.join(t, 'LICH-SU-GOLIVE.md'), 'w', encoding='utf-8') as g:
            g.write('# Lịch sử\n\n## 9.10, nay\n\n**Cập nhật**\n- Màn thử mới\n\n**Đã sửa lỗi**\n- Lỗi thử\n\n## 9.9, trước\n\n**Cập nhật**\n- Việc cũ\n')
        k, _ = chay('den', '9.9')
        ra = chay('soat')[1]
        dat('bản Golive chưa đối chiếu thì in mục Cập nhật, bản đã đối chiếu thì thôi', k == 0 and '9.10: Màn thử mới' in ra and 'Việc cũ' not in ra and 'Lỗi thử' not in ra, ra)
        chay('xong', 'len-don-dung')
        dat('ghi nhận bài không làm mất mốc bản', 'Việc cũ' not in chay('soat')[1])
        dat('mốc bản lạ bị từ chối', chay('den', '99.9')[0] != 0)
        chay('den', '9.10')
        dat('đối chiếu xong thì hết nhắc bản', 'Lịch sử Golive' not in chay('soat')[1])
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
