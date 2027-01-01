"""Cấp bậc, hạng, huy hiệu của agent: chỉ tính từ việc thật trong Sổ, không cho điểm việc chưa xong hay việc không ghi ai làm. Chạy: python3 -X utf8 -B trung_tam/kiem/pl_hang_kiem.py"""
import json
import os
import re
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
from trung_tam import doi_lap_trinh as DOI, pl_hang as H, so_yeu_cau as S  # noqa: E402

KQ = []


def kt(ten, dat, xem=''):
    KQ.append(bool(dat))
    print(f"  {'Đạt ' if dat else 'SAI '}  {ten}" + ('' if dat else f'  {xem}'))


def viec(i, ngay, *ma, tt='xong', **k):
    return {'id': f'v-{i}', 'luc': f'2026-12-{ngay:02}T{i % 24:02}:00', 'xong_luc': '', 'kieu': 'yeu_cau', 'tt': tt, 'loai_vd': '', 'bai_hoc': 'Không có', 'agent': [{'ma': m, 'viec': 'Việc', 'ket_qua': 'Xong'} for m in ma], **k}


r = H.tinh([], '2026-12-25')
kt('chưa có việc nào: đủ 12 agent, không điểm, không hạng, không huy hiệu', set(r) == set(S.AGENT) == {v['ma'] for v in DOI.VAI} - {'truong'} and all(not x['diem'] and x['hang'] is None and x['cap']['so'] == 1 and not any(h['dat'] for h in x['huy']) for x in r.values()))
r = H.tinh([viec(1, 30, 'kiem-thu', bai_hoc='Có bài'), viec(2, 30, 'kiem-thu', 'bao-mat', tt='cho_len'), viec(3, 30, 'bao-mat', tt='dang'), viec(4, 30, 'bao-mat', kieu='tu_hoc'), viec(5, 30), viec(6, 30, 'thiet-ke', 'thiet-ke')], '2026-12-25')
kt('điểm: lên bản 10, chờ lên 5, bài học 3; việc dở, việc tự học, việc không ghi ai thì không có điểm', [r[m]['diem'] for m in ('kiem-thu', 'bao-mat', 'thiet-ke', 'kien-truc')] == [18, 5, 10, 0], {m: x['diem'] for m, x in r.items()})
kt('một việc ghi trùng agent chỉ tính một lần', r['thiet-ke']['viec'] == 1)
kt('hạng theo điểm, chưa có điểm thì chưa xếp', [r[m]['hang'] for m in ('kiem-thu', 'thiet-ke', 'bao-mat', 'kien-truc')] == [1, 2, 3, None])
kt('bằng điểm thì cùng hạng', [H.tinh([viec(1, 30, 'kiem-thu', 'bao-mat')], '2026-12-25')[m]['hang'] for m in ('kiem-thu', 'bao-mat')] == [1, 1])
kt('mốc cấp: đúng mốc thì lên, thiếu một điểm thì chưa', [(H.cap(d)['so'], H.cap(d - 1)['so']) for _, _, d in H.CAP[1:]] == [(2, 1), (3, 2), (4, 3), (5, 4)] and H.cap(10**6)['ke'] is None)
huy = lambda ds: {h['ma'] for h in H.tinh(ds, '2026-12-25')['bao-mat']['huy'] if h['dat']}  # noqa: E731
kt('huy hiệu Cháy máy: 3 việc cùng ngày, khác ngày thì không', 'chay_may' in huy([viec(i, 30, 'bao-mat') for i in range(3)]) and 'chay_may' not in huy([viec(i, 28 + i, 'bao-mat') for i in range(3)]))
kt('huy hiệu Đều tay: 5 ngày khác nhau trong 7 ngày, việc cũ không tính', 'deu_tay' in huy([viec(i, 26 + i, 'bao-mat') for i in range(5)]) and 'deu_tay' not in huy([viec(i, 20 + i, 'bao-mat') for i in range(5)]))
kt('huy hiệu Mượt: 10 việc gần nhất, vướng ở việc mới nhất thì mất', 'muot' in huy([viec(i, 10 + i, 'bao-mat') for i in range(10)]) and 'muot' not in huy([viec(i, 10 + i, 'bao-mat', loai_vd='loi' if i == 9 else '') for i in range(10)]))
b = viec(1, 30, 'kiem-thu') | {'tien_trinh': [{'ten': 'Gộp', 'luc': '2026-12-30T01:00', 'ai': 'pho-xay-dung', 'kq': 'Đã gộp'}, {'ten': 'Kiểm', 'luc': '2026-12-30T02:00', 'ai': ['kiem-thu', 'la']}, {'ten': 'Vào main', 'luc': '', 'ai': 'dua-len'}]}
r = H.tinh([b], '2026-12-25')
kt('ghi tên ở bước đã xong cũng là có việc; bước chưa làm, tên lạ thì không; ghi hai chỗ chỉ tính một lần', [r[m]['viec'] for m in ('pho-xay-dung', 'kiem-thu', 'dua-len')] == [1, 1, 0] and r['pho-xay-dung']['gan'][0]['ket_qua'] == 'Đã gộp' and r['kiem-thu']['gan'][0]['viec'] == 'Việc', r)
x = H.ho_so()
kt('số thật khớp đếm lại từ các tệp Sổ', all(x[m]['viec'] == sum(m in H.nguoi(d) for d in S.doc() if d['kieu'] != 'tu_hoc') for m in S.AGENT))
kt('trả ra JSON được, tối đa 5 việc gần đây', json.dumps(x) and all(len(v['gan']) <= H.GAN for v in x.values()))
doc = lambda *p: open(os.path.join(GOC, 'trung_tam', 'web', *p), encoding='utf-8').read()  # noqa: E731
js, css = doc('js', 'pl-doi.js'), doc('css', 'pl-doi.css')
kt('huy hiệu nào cũng có hình và màu trên màn', {h[0] for h in H.HUY} == set(re.findall(r"(\w+): \['", js.split('PLH_HUY')[1].split('\n')[0])) and all(f'.plh-huy.{m} ' in css or m == 'm-xanh' for m in re.findall(r"'(m-\w+)'", js)))
kt('máy tắt chuyển động thì cả đội đứng yên', 'prefers-reduced-motion: reduce' in css and 'animation: none !important' in css)
kt('chuyển động chỉ đổi vị trí, độ mờ', not re.search(r'@keyframes[^@]*?\b(width|height|top|left|margin|box-shadow|filter)\s*:', css))
print(f'pl_hang_kiem.py: {sum(KQ)}/{len(KQ)} đạt')
sys.exit(not all(KQ))
