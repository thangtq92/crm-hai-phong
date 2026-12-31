"""Kiểm BAN-TIEP.md theo đúng luật máy chủ tự lấy bản đang dùng. Thiếu một mục là máy chủ bỏ qua bản đó mà không báo ra ngoài.
Chạy: python -X utf8 -B trung_tam/kiem/ghi_chu_ban_kiem.py"""
import os
import re
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GOC, 'ban-cat', 'tu-len'))
TEP = os.path.join(GOC, 'BAN-TIEP.md')


def sai(x, phan):
    """Danh sách chỗ ghi chú chưa đúng luật, rỗng là được lên."""
    x = x.strip()
    m, ra = re.match(r'# (\d+\.\d+): ([^\n|]{5,300})\n(.+)', x, re.S), []
    if not m:
        return ['dòng đầu phải là "# 3.82: tóm tắt", tóm tắt từ 5 tới 300 chữ, không có dấu |']
    ra += [f'thiếu mục {p}' for p in phan if p not in m[3]]
    if re.search(r'(?m)^(# |## |---)', m[3]):
        ra.append('có thêm dòng tiêu đề # hoặc gạch ngang')
    if not re.search(r'(?m)^Cần hỏi: *\S', x):
        ra.append('thiếu dòng Cần hỏi')
    return ra


if not os.path.exists(TEP) or not os.path.isdir(sys.path[0]):
    print('ghi_chu_ban_kiem.py: gói phát hành không mang ghi chú, bỏ qua')
    sys.exit(0)
if os.name == 'nt':  # tl_chung dùng os.geteuid, chỉ có trên Linux
    with open(os.path.join(sys.path[0], 'tl_chung.py'), encoding='utf-8') as f:
        PHAN = re.findall(r"'(\*\*[^']+\*\*)'", re.search(r'BON_PHAN = \((.+)\)', f.read())[1])
else:
    from tl_chung import BON_PHAN as PHAN
with open(TEP, encoding='utf-8') as f:
    CHU = f.read()
loi = sai(CHU, PHAN)
KQ = [('ghi chú bản tới đủ mục, máy chủ nhận được' + (': ' + '; '.join(loi) if loi else ''), not loi),
      ('bỏ bớt một mục thì phép kiểm này phát hiện', all(sai(CHU.replace(p, ''), PHAN) for p in PHAN)),
      ('thiếu dòng Cần hỏi thì phép kiểm này phát hiện', bool(sai(CHU.replace('Cần hỏi:', ''), PHAN)))]
# Phần khai người nhận ở cuối dòng Cập nhật, Đã sửa lỗi: [màn: don; dự án: msmile; yêu cầu: YC-12]
sys.path[:0] = [GOC, os.path.join(GOC, 'huong-dan')]
import doc_ma  # noqa: E402

from trung_tam import ban_len  # noqa: E402

MAN = doc_ma.quyen_man(GOC)
DU_AN = [d for d in os.listdir(os.path.join(GOC, 'du_an')) if os.path.isdir(os.path.join(GOC, 'du_an', d))]
khai = lambda x: [f'{d[:60]}: {e}' for d in x.split('**Lỗi phát hiện')[0].splitlines() if d.startswith('- ') and (e := ban_len.loi_khai(d[2:], MAN, DU_AN))]  # noqa: E731
sk = khai(CHU)
KQ += [('dòng gửi cho người dùng khai đúng màn, dự án' + (': ' + '; '.join(sk) if sk else ''), not sk),
       ('khai màn không có thật, dự án không có thật thì phép kiểm này phát hiện', all(khai(f'- A [màn: {a}; dự án: {b}]') for a, b in (('khong-co-that', 'tat-ca'), ('don', 'khong-co-that'))))]
for ten, dat in KQ:
    print('  Đạt  ' if dat else '  SAI  ', ten)
print(f'ghi_chu_ban_kiem.py: {sum(d for _, d in KQ)}/{len(KQ)} đạt')
sys.exit(not all(d for _, d in KQ))
