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
kt('chưa có việc nào: đủ 14 agent, không điểm, không hạng, không huy hiệu', set(r) == set(S.AGENT) == {v['ma'] for v in DOI.VAI} - {'truong'} and all(not x['diem'] and x['hang'] is None and x['cap']['so'] == 1 and not any(h['dat'] for h in x['huy']) for x in r.values()))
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
# ---------- Chất lượng: đạt ngay lần đầu, phải làm lại ----------
def tra(i, *buoc, **k):
    return viec(i, 20, *k.pop('ma', ('lap-trinh-may', 'kiem-thu')), **k) | {'tien_trinh': [{'ten': 'B', 'luc': '' if b[2:] == ('cho',) else '2026-12-20T01:00', 'ai': b[0]} | ({'hong': b[1]} if b[0] in H.KIEM else {}) for b in buoc]}


MAY, MAN, THU, AT = 'lap-trinh-may', 'lap-trinh-man', 'kiem-thu', 'bao-mat'
chat = lambda ds, m=MAY: (lambda c: (c['lan'], c['dat1'], c['lai'], c['pt']))(H.tinh(ds, '2026-12-25')[m]['chat'])  # noqa: E731
sach = [tra(i, (MAY, 0), (THU, 0)) for i in range(9)]
kt('chất lượng: dưới 10 việc thì chưa nói tỷ lệ, đủ 10 thì nói', chat(sach) == (9, 9, 0, None) and chat([*sach, tra(9, (MAY, 0), (THU, 0))]) == (10, 10, 0, 100))
hong = tra(9, (MAY, 0), (THU, 1), (MAY, 0), (THU, 0))
kt('chất lượng: bị trả lại thì tỷ lệ của người làm giảm, người kiểm không bị tính', chat([*sach, hong]) == (10, 9, 1, 90) and chat([*sach, hong], THU) == (0, 0, 0, None))
kt('chất lượng: trả hai lần một việc là một việc không đạt, hai lần làm lại', chat([*sach, tra(9, (MAY, 0), (THU, 1), (MAY, 0), (THU, 1))]) == (10, 9, 2, 90))
kt('chất lượng: lỗi tính cho bước làm gần nhất, bỏ qua bước kiểm đứng giữa', H.tra_lai(tra(1, (MAY, 0), (MAN, 0), (AT, 0), (THU, 1), ma=(MAY, MAN, AT, THU))) == {MAY: 0, MAN: 1})
kt('chất lượng: bước không ghi ai thì chỉ tính khi có đúng một người làm, không đoán', H.tra_lai(tra(1, (THU, 1))) == {MAY: 1} and H.tra_lai(tra(1, (THU, 1), ma=(MAY, MAN, THU))) == {})
kt('chất lượng: việc đang làm mà đã bị trả thì tính ngay, chưa bị trả thì chưa tính; bước chưa làm không tính', chat([tra(1, (MAY, 0), (THU, 1), tt='dang')]) == (1, 0, 1, None) and chat([tra(1, (MAY, 0), (THU, 0), tt='dang')]) == (0, 0, 0, None) and H.tra_lai(tra(1, (MAY, 0), (THU, 1, 'cho'))) == {})
kt('chất lượng không đổi điểm, cấp, hạng', all(H.tinh([hong], '2026-12-25')[MAY][k] == H.tinh([viec(9, 20, MAY, THU)], '2026-12-25')[MAY][k] for k in ('diem', 'cap', 'hang')))
kt('chất lượng: việc không ai ghi kết quả kiểm thì không coi là đạt', chat([viec(i, 10, MAY, THU) for i in range(20)]) == (0, 0, 0, None) and 'Chưa có số' in H.tinh([viec(1, 10, MAY)], '2026-12-25')[MAY]['chat']['chu'])
kt('chất lượng: bị trả mà không rõ ai làm thì cả dòng không tính cho ai', chat([tra(i, (THU, 1), (MAY, 0), (THU, 0), ma=(MAY, MAN, THU)) for i in range(10)]) == (0, 0, 0, None))
tu_ghi = viec(1, 20, MAY) | {'tien_trinh': [{'ten': 'B', 'luc': '2026-12-20T01:00', 'ai': MAY, 'hong': 0}]}
kt('chất lượng: người làm tự ghi đạt cho mình thì không tính', H.tra_lai(tu_ghi) == {})
kt('chất lượng: làm sau lần kiểm cuối thì chưa ai kiểm, không tính đạt', H.tra_lai(tra(1, (MAY, 0), (THU, 0), (MAN, 0))) == {MAY: 0})
kt('chất lượng: bước ghép đứng giữa không nhận lỗi thay người viết', H.tra_lai(tra(1, (MAY, 0), ('pho-xay-dung', 0), (THU, 1), ma=(MAY, 'pho-xay-dung', THU))) == {MAY: 1})
kt('vai kiểm, ghép, đưa lên không hiện phần trăm', all('Không đo' in v['chat']['chu'] and v['chat']['pt'] is None for m, v in H.tinh(sach, '2026-12-25').items() if m in H.KHONG_LAM))
kt('chưa có việc thì nói rõ', H.chat_luong(0, 0, 0)['chu'] == H.chat_luong(0, 0, 0)['chu'] and 'Chưa có số' in H.chat_luong(0, 0, 0)['chu'] and H.chat_luong(None, None, None)['chu'] == 'Chưa có số' and 'Chưa đủ số' in H.chat_luong(3, 1, 2)['chu'])
from trung_tam import doi_marketing, doi_media, doi_quang_cao, phong_marketing as PM  # noqa: E402
bon = [v['ma'] for v in DOI.VAI] + [v['ma'] for D in (doi_marketing, doi_media, doi_quang_cao) for v in PM._vai(D, []) if v['chat']['chu']]
kt('đủ 58 agent của bốn phòng; ba phòng ngoài Công nghệ ai cũng có ô chất lượng', len(bon) == len(set(bon)) == 58, len(bon))
so_kiem = open(os.path.join(GOC, 'trung_tam', 'kiem', 'so_hai_vai_kiem.py'), encoding='utf-8').read()
kt('danh sách người kiểm khớp bài kiểm Sổ', repr(H.KIEM) in so_kiem)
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
