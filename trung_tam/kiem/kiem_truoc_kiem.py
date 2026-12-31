"""Lệnh kiểm trước khi đẩy (ban-cat/kiem_truoc.py) chọn đủ bài riêng của từng dự án khi sửa phần nối ra ngoài. Không chạy bài nào, chỉ xem danh sách.
Chạy: python3 -X utf8 -B trung_tam/kiem/kiem_truoc_kiem.py"""
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
hong = []


def kt(ten, dung, them=''):
    print(('ĐẠT  ' if dung else 'HỎNG ') + ten + ('' if dung else f'  {them}'))
    if not dung:
        hong.append(ten)


if os.name == 'nt':
    print('Không thử: kiem_truoc.py chỉ chạy trên Linux')
    sys.exit(0)
sys.path.insert(0, os.path.join(GOC, 'ban-cat'))
import kiem_truoc as T  # noqa: E402

BAI = 'du_an/msmile/kiem/kiem_pos.py'
for f in ('pk_xn', 'pk_day', 'pancake', 'nhip_api'):
    kt(f'sửa {f}.py thì chạy bài đọc đơn POS của dự án', BAI in T.chon_rieng([f'loi/crm/nguon/{f}.py']), T.chon_rieng([f'loi/crm/nguon/{f}.py']))
kt('xóa hẳn một tệp nguồn ngoài cũng chạy', BAI in T.chon_rieng(['loi/crm/nguon/tep_da_xoa.py']))
kt('sửa chính bài riêng thì chạy bài đó', T.chon_rieng([BAI]) == [BAI], T.chon_rieng([BAI]))
kt('đường riêng msmile không bị thêm hai lần', not [t for t in T.chon_rieng(['loi/crm/core.py', 'du_an/msmile/kiem/kiem_luoi.py']) if t.endswith('kiem_luoi.py')])
kt('tệp khung không phải bài kiểm thì không chọn', T.chon_rieng(['du_an/msmile/kiem/mau_cham_khach.py']) == [])
kt('sửa màn hay Trung tâm thì không kéo theo bài riêng', T.chon_rieng(['loi/web/js/don.js', 'trung_tam/may_chu.py', 'BAN-TIEP.md']) == [])
print(f'Hỏng {len(hong)}')
sys.exit(1 if hong else 0)
