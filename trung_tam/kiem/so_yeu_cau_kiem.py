"""Kiểm Sổ yêu cầu: ai được xem, dòng nào cũng đủ cột, lọc, thống kê, phân trang, không lộ dữ liệu khách hay khóa.
Chạy: python -X utf8 -B trung_tam/kiem/so_yeu_cau_kiem.py"""
import glob
import datetime as dt
import json
import os
import re
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import so_yeu_cau as S  # noqa: E402

D = '/tt/api/so-yeu-cau'
MAU = dict(id='mau-1', luc='2026-12-28T10:00', phien='Mẫu', kieu='yeu_cau', nguon='claude', nguon_ten='Phiên mẫu', xong_luc='2026-12-28T10:05', tien_trinh=[{'ten': 'Làm', 'luc': '2026-12-28T10:05'}], nhom='sua_loi', tt='xong', hoi='a', ket_qua='b', van_de='Không có', giai_phap='c')

with May(8741) as m:
    kt = m.kt
    # ---------- Dữ liệu trong kho ----------
    hong, tho, ma = [], '', []
    for p in glob.glob(os.path.join(S.NOI, '*.json')):
        with open(p, encoding='utf-8') as f:
            chu = f.read()
        tho += chu
        for i, d in enumerate(json.loads(chu)):
            ma.append(d.get('id'))
            if sai := S.loi_dong(d):
                hong.append((os.path.basename(p), i, d.get('id'), sai))
    kt('dòng nào cũng đủ Kết quả, Vấn đề, Giải pháp và đúng kiểu', ma and not hong, hong[:5])
    # Phiếu giao bảo đọc tài liệu nào thì tài liệu đó phải lên được GitHub. Hỏi git, không hỏi ổ đĩa: tệp bị .gitignore chặn vẫn nằm trên máy người giao
    r = subprocess.run(['git', '-c', 'core.quotePath=false', 'ls-files', '-co', '--exclude-standard'], cwd=GOC, capture_output=True, text=True, encoding='utf-8')
    kho = set(r.stdout.splitlines())
    thieu = lambda v: [t for t in re.findall(r'(?<![\w/.])(?:[\w-]+/)*[\w-]+\.md\b', v['ket_qua']) if t not in kho and not any(k.endswith('/' + t) for k in kho)] if v['ket_qua'].startswith('GIAO VIỆC') else []  # noqa: E731
    if r.returncode == 0:
        vo = [(d['id'], t) for d in S.doc() if d['tt'] == 'dang' for t in thieu(d)]
        kt('phiếu giao việc nêu tài liệu nào thì tài liệu đó có trong kho', not vo, vo[:5])
        kt('phiếu trỏ tới tài liệu không có thì bị bắt', thieu({'ket_qua': 'GIAO VIỆC lc: đọc ban-giao/KHONG-CO.md'}) == ['ban-giao/KHONG-CO.md'] and not thieu({'ket_qua': 'GIAO VIỆC lc: đọc CLAUDE.md'}))
    kt('không trùng mã dòng', len(ma) == len(set(ma)), [i for i in ma if ma.count(i) > 1])
    lo = re.findall(r'(?<![\d.])0\d{9}(?!\d)|[\w.+-]+@[\w-]+\.\w+|cshk_\w+|sk-[\w-]{8,}|EAA\w{10,}|gh[po]_\w+|-----BEGIN', tho)
    kt('không có số điện thoại, email, khóa', not lo, lo[:3])
    # Giờ trong Sổ phải chép từ đồng hồ. Ghi ước chừng thì số thời gian làm việc thành số giả (chủ dự án dặn 02/01/2027). Nới 5 phút cho máy lệch giờ
    nay = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7, minutes=5)).strftime('%Y-%m-%dT%H:%M')
    sau = [d['id'] for d in S.doc() if max(d['luc'], d['xong_luc'], *(b.get('luc') or '' for b in d['tien_trinh'])) > nay]
    kt('không dòng nào ghi giờ ở tương lai', not sau, sau)
    kt('đọc được hết, mới nhất trước', len(S.doc()) == len(ma) and [d['luc'] for d in S.doc()] == sorted((d['luc'] for d in S.doc()), reverse=True))

    # ---------- Dòng sai thì bị bắt ----------
    kt('dòng đủ thì qua', S.loi_dong(MAU) == '', S.loi_dong(MAU))
    for k in ('ket_qua', 'van_de', 'giai_phap'):
        kt(f'thiếu {k} thì bị bắt', S.loi_dong({**MAU, k: ' '}) and S.loi_dong({a: b for a, b in MAU.items() if a != k}))
    kt('sai loại, sai giờ, link lạ, tự học không nguồn đều bị bắt', all(S.loi_dong({**MAU, **t}) for t in (
        {'tt': 'la'}, {'luc': '28/12/2026'}, {'loai_vd': 'x'}, {'tham_chieu': [{'ten': 'x', 'link': 'javascript:alert(1)'}]}, {'kieu': 'tu_hoc'}, {'hoi': 'a' * 5000}, {'ban': 3}, {'nguon': 'la'}, {'nguon_ten': ''}, {'nguon_link': 'http://x'}, {'xong_luc': ''}, {'xong_luc': '2026-12-28T09:00'}, {'tien_trinh': []}, {'tien_trinh': [{'ten': 'Làm', 'luc': ''}]}, {'tt': 'dang'})) and S.loi_dong([]))

    so = {'moi': 1, 'lai': 2, 'ra': 3, 'luot': 4, 'agent': 0}
    kt('số đo phiên đủ năm số nguyên thì qua, thiếu, âm, số lẻ hay chữ thì bị bắt', S.loi_dong({**MAU, 'do': so}) == '' and all('do phải' in S.loi_dong({**MAU, 'do': v}) for v in ({}, 'x', None, {**so, 'moi': -1}, {**so, 'lai': 1.5}, {**so, 'ra': '3'}, {**so, 'la': 1}, {**so, 'luot': True})))

    # ---------- Quyền ----------
    chu = m.nguoi('chu')
    kt('chưa đăng nhập, nhân viên, giám đốc đều bị chặn', [m.nguoi(t).get(D)[0] for t in ('a', 'gd', 'hr')] == [403] * 3 and S.duoc_xem(None) is False)
    kt('Chủ hệ thống khác cũng không xem được, không thấy menu', chu.get(D)[0] == 403 and 'so-yeu-cau' not in chu.get('/tt/api/toi')[1]['user']['quyen'], chu.get(D))
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang@mau.vn' WHERE ten_dang_nhap='a'")
    c.commit()
    c.close()
    q = m.nguoi('quyetthang')
    kt('tài khoản quyetthang xem được, có menu', q.get(D)[0] == 200 and 'so-yeu-cau' in q.get('/tt/api/toi')[1]['user']['quyen'])
    a = m.nguoi('quyetthang@mau.vn')
    kt('trùng tên mà không phải Chủ hệ thống thì vẫn bị chặn', a.get(D)[0] == 403 and 'so-yeu-cau' not in a.get('/tt/api/toi')[1]['user']['quyen'])

    # ---------- Lọc, phân trang, thống kê ----------
    het, t = q.get(D + '?moi=100')[1], 2
    while (r := q.get(f'{D}?moi=100&trang={t}')[1])['ds']:      # một trang tối đa 100 dòng, sổ dài hơn thì phải lật hết
        het['ds'] += r['ds']
        t += 1
    kt('đủ dòng, đủ cột, không lộ cột phụ để tìm', het['tong'] == len(ma) and all({'ket_qua', 'van_de', 'giai_phap'} <= set(d) and '_tim' not in d for d in het['ds']), het['tong'])
    ids, t = [], 1
    while (r := q.get(f'{D}?moi=40&trang={t}')[1])['ds']:
        ids += [d['id'] for d in r['ds']]
        t += 1
    kt('lật hết các trang: không sót, không trùng', ids == [d['id'] for d in het['ds']], ids)
    tk = het['tk']
    kt('tổng các ô bằng tổng dòng', tk['tong'] == sum(r['so'] for r in tk['tt']) == sum(r['so'] for r in tk['kieu']) == sum(r['so'] for r in tk['nhom']) == sum(r['so'] for r in tk['nguon']) and tk['co_vd'] == sum(r['so'] for r in tk['loai_vd']), tk)
    lech = [(k, r) for k in ('tt', 'kieu', 'nguon', 'nhom', 'loai_vd') for r in tk[k] if q.get(f"{D}?{k}={r['khoa']}")[1]['tong'] != r['so']]
    kt('bấm ô nào thì bảng ra đúng số trên ô đó', not lech, lech)
    kt('lọc Có vấn đề khớp với số trên báo cáo', q.get(D + '?loai_vd=co')[1]['tong'] == tk['co_vd'])
    kt('tìm không dấu', q.get(D + '?tim=nhom+loi+nho')[1]['tong'] >= 1 and q.get(D + '?tim=khongcochunay')[1]['tong'] == 0)
    kt('lọc theo ngày', q.get(D + '?tu=2020-01-01&den=2020-01-02')[1]['tong'] == 0 and q.get(D + '?tu=2020-01-01')[1]['tong'] == len(ma))
    kt('máy chủ không nhận tham số sai', [q.get(D + s)[0] for s in ('?trang=0', '?moi=1000', '?tu=hom-nay', '?trang=x')] == [400] * 4)

    # ---------- Tự chuyển thành Xong khi đã lên máy chủ ----------
    cho = sum(d['tt'] == 'cho_len' for d in S.doc())
    kt('máy chưa có mã bản thì dòng chờ lên vẫn là chờ', sum(d['tt'] == 'cho_len' for d in het['ds']) == cho)

    class X:
        user, q = {'vai_he_thong': 'chu', 'ten_dang_nhap': 'quyetthang'}, {'moi': '100'}
    S.so_loi.BAN = '12345678'
    from trung_tam import nen  # dòng sổ kèm ảnh nên đọc cả dữ liệu tạm
    nen.DB_PATH = os.path.join(m.tam, 'trung-tam', 'crm.db')
    kt('đã lên máy chủ thì dòng chờ lên thành Xong', not any(d['tt'] == 'cho_len' for d in S.xem(X)['ds']) and all(b.get('luc') or b.get('xong') for d in S.xem(X)['ds'] if d['tt'] == 'xong' for b in d['tien_trinh']))
    buoc = lambda *t: S.da_len({**MAU, 'tt': 'cho_len', 'xong_luc': '', 'tien_trinh': [{'ten': 'Viết', 'luc': MAU['luc']}, *({'ten': k, 'luc': ''} for k in t)]})  # noqa: E731
    kt('lên rồi mà còn bước thử thật, kiểm độc lập, cấu hình máy thì không báo Xong', all(buoc(k, 'Lên Golive')['tt'] == 'dang' and not buoc(k, 'Lên Golive')['tien_trinh'][1].get('xong') for k in ('Thử một đơn thật', 'Kiểm độc lập', 'Cấu hình máy chủ, tự kiểm bảo mật')))
    kt('chỉ còn bước lên bản thì Xong', all(buoc(k)['tt'] == 'xong' for k in ('Lên Golive', 'Đưa lên', 'Vào main', 'Lên trang chính', 'Chủ dự án bấm Duyệt', 'Gộp')))
    import importlib.util as iu
    sp = iu.spec_from_file_location('chot_so', os.path.join(GOC, 'ban-cat', 'chot_so.py')); C = iu.module_from_spec(sp); sp.loader.exec_module(C)
    d = {**MAU, 'tt': 'cho_len', 'xong_luc': '', 'tien_trinh': [{'ten': 'Viết', 'luc': MAU['luc']}, {'ten': 'Lên Golive', 'luc': ''}]}
    kt('chốt sổ: dòng chốt hợp lệ, ghi rõ giờ là giờ vào bản chính; còn việc khác thì không chốt', not S.loi_dong(C.chot(d, '2027-01-01T10:00')) and 'giờ mã vào bản chính' in C.chot(d, '2027-01-01T10:00')['tien_trinh'][1]['ten']
       and C.chot({**d, 'tien_trinh': [*d['tien_trinh'], {'ten': 'Thử một đơn thật', 'luc': ''}]}, '2027-01-01T10:00') is None)
    kt('mức giữa thời gian làm tính đúng', S.thong_ke([{**MAU, 'loai_vd': ''}, {**MAU, 'loai_vd': '', 'xong_luc': '2026-12-28T12:00'}, {**MAU, 'loai_vd': '', 'xong_luc': '2026-12-28T10:20'}], '2026-12-28')['phut'] == 20)
