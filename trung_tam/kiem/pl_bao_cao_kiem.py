"""Kiểm bước Báo cáo và Kinh nghiệm của Phòng phát triển hệ thống: ai xem được, số khớp Sổ yêu cầu, lọc đúng, việc không ghi ai làm thì không đoán, bài học đúng khuôn, tệp sắp sửa thì ra đúng bài.
Chạy: python3 -X utf8 -B trung_tam/kiem/pl_bao_cao_kiem.py"""
import json
import os
import re
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [GOC, os.path.dirname(os.path.abspath(__file__))]
from ns_chung import May  # noqa: E402

A, B = '/tt/api/phong-lap-trinh/bao-cao', '/tt/api/phong-lap-trinh/kinh-nghiem'

with May(1) as m:
    import sqlite3
    from trung_tam import kinh_nghiem as K, so_yeu_cau as S
    kt = m.kt
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    kt('Chủ hệ thống không được giao việc cho đội thì không xem được', [m.nguoi('chu').get(d)[0] for d in (A, B)] == [403, 403])
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    lay = lambda d='': q.get(A + d)[1]  # noqa: E731
    het, viec = lay('?ngay=0'), [d for d in S.doc() if d['kieu'] != 'tu_hoc']
    kt('đếm đủ mọi việc trong sổ, mỗi việc một tài khoản hoặc chưa rõ', sum(t['viec'] for t in het['tk']) == het['tong'] == len(viec), (het['tong'], len(viec)))
    kt('số của từng tài khoản đúng bằng số dòng khi bấm vào', all(lay(f"?ngay=0&tk={t['ma']}")['tong'] == t['viec'] for t in het['tk']))
    kt('mỗi việc chỉ ở một trạng thái', all(t['xong'] + t['cho_len'] + t['mo'] == t['viec'] for t in het['tk']), het['tk'])
    kt('lọc Đang mở, Có vướng khớp số trên thẻ', lay('?ngay=0&chi=mo')['tong'] == sum(t['mo'] for t in het['tk']) and lay('?ngay=0&chi=vuong')['tong'] == sum(t['vuong'] for t in het['tk']))
    kt('dòng không ghi ai làm thì để trống, không đoán', all(d['tk'] == '' for d in lay('?ngay=0&tk=chua')['ds']))
    kt('khoảng ngày càng dài càng nhiều việc', lay('?ngay=1')['tong'] <= lay('?ngay=7')['tong'] <= lay('?ngay=30')['tong'] <= het['tong'])
    p1, p2 = lay('?ngay=0&moi=5'), lay('?ngay=0&moi=5&trang=2')
    kt('phân trang không trùng dòng, có trần', len(p1['ds']) == 5 and not {d['id'] for d in p1['ds']} & {d['id'] for d in p2['ds']} and len(lay('?ngay=0&moi=999999')['ds']) <= 100)
    kt('tham số lạ thì về mặc định, không hỏng', [q.get(A + d)[0] for d in ('?ngay=x&tk=la&agent=la&chi=la&trang=-1&moi=%C2%B2', '?trang=99999999999', '?tim=' + 'a' * 500)] == [200] * 3)
    kt('không đưa ra trường lạ của sổ', set(het['ds'][0]) == {'id', 'luc', 'xong_luc', 'tt', 'nhom', 'hoi', 'ket_qua', 'van_de', 'giai_phap', 'loai_vd', 'phat_sinh', 'bai_hoc', 'ban', 'ma', 'tk', 'agent', 'co_vd', 'phut'}, sorted(het['ds'][0]))

    # Sổ kinh nghiệm
    r, loi, ma = q.get(B)[1], {}, []
    for t in sorted(os.listdir(K.NOI)):
        kt(f'{t}: tên tệp đúng kiểu', re.fullmatch(r'\d{4}-\d\d-(qt|lc|th)\.json', t))
        with open(os.path.join(K.NOI, t), encoding='utf-8') as f:
            for d in json.load(f):
                ma.append(d.get('id'))
                if ly_do := K.loi_bai(d):
                    loi[d.get('id')] = ly_do
                elif d['tk'] != t[8:10]:
                    loi[d['id']] = 'bài của tài khoản khác nằm nhầm tệp'
                elif so := [x for x in d['chan']['noi'].replace(',', ' ').split() if re.fullmatch(r'[\w./-]+\.(py|md|js)', x) and '/' in x and not os.path.exists(os.path.join(GOC, x))]:
                    loi[d['id']] = f'nơi chặn không có thật: {so}'
    kt('mọi bài học đúng khuôn, nơi chặn có thật', ma and not loi, loi)
    kt('không hai bài cùng mã', len(ma) == len(set(ma)))
    kt('màn đưa ra đủ bài, chưa chặn đứng trước', len(r['ds']) == len(ma) == sum(r['dem'].values()) and [d['chan']['loai'] for d in r['ds']] == sorted((d['chan']['loai'] for d in r['ds']), key=['chua', 'quy_tac', 'kiem'].index))
    kt('bấm ô nào thì ra đúng số bài của ô đó', all(len(q.get(f'{B}?chan={k}')[1]['ds']) == n for k, n in (*r['dem'].items(), ('lap', r['lap']))))
    kt('lọc theo mảng khớp số', all(len(q.get(f"{B}?mang={x['k']}")[1]['ds']) == x['so'] for x in r['mang']))
    kt('tìm không dấu, tìm chữ không có thì trống', q.get(B + '?tim=gitignore')[1]['ds'] and not q.get(B + '?tim=zzkhongco')[1]['ds'])
    kt('sắp sửa may_chu.py thì ra bài về gọi ngược lớp', 'kn-goi-nguoc-lop' in [d['id'] for d in K.khop(['trung_tam/may_chu.py'])])
    kt('lọc theo người cần đọc khớp số', all(len(q.get(f"{B}?cho={x['k']}")[1]['ds']) == x['so'] for x in r['cho']))
    noi = {s for d in K.doc() for s in d['so']}
    sot = [d['id'] for d in S.doc() if (b := (d.get('bai_hoc') or '').strip()) and not b.startswith('Không có') and d['id'] not in noi and not any(d2['id'] in b for d2 in K.doc())]
    kt('dòng Sổ có bài học phải nối vào kho (thêm mã dòng vào so của một bài, hoặc ghi mã kn- trong bai_hoc; không phải bài học thì ghi Không có)', not sot, sot)
    ma_so = {d['id'] for d in S.doc()}
    lac = {d['id']: ma for d in K.doc() if (ma := [s for s in d['so'] if s not in ma_so])}
    kt('bài học chỉ nối tới dòng Sổ có thật', not lac, lac)
    chu = json.dumps(r, ensure_ascii=False)
    kt('bài học không có số điện thoại, khóa', not re.search(r'(?<!\d)0[35789]\d{8}(?!\d)|\bhp[a-z]_[\w-]{12}|\bghp_|\bsk-', chu))

    # Tệp cần nhau ngay lúc nạp mà tải song song thì lúc được lúc không
    goc_js = os.path.join(GOC, 'trung_tam', 'web', 'js')
    kt('các tệp vẽ 5D không tải song song', not [t for t in os.listdir(goc_js) if t.endswith('.js') and re.search(r"'cau-truc-5d-ve'[^\]]*\]\.map", open(os.path.join(goc_js, t), encoding='utf-8').read())])

    # Dãy sáu bước
    the = open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'pl-the.js'), encoding='utf-8').read()
    man = open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'phong-lap-trinh.js'), encoding='utf-8').read()
    kt('dãy đủ sáu bước, thẻ nào của phòng cũng có màn', re.findall(r"^  \['([^']+)'", the, re.M) == ['Kế hoạch', 'Giao việc', 'Thực hiện', 'Lên bản', 'Báo cáo', 'Kinh nghiệm'] and all(f"'{t}'" in man for t in re.findall(r"\['phong-lap-trinh', '([a-z-]+)'", the) if t != 'doi'))
