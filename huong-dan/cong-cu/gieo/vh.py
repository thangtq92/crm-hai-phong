"""Dữ liệu cho ảnh bài Vận hành, toàn bộ là dữ liệu mẫu, không số nào là số thật của đội.
gieo(du_lieu): một tài khoản được giao việc cho đội (so_yeu_cau.NGUOI_XEM) chép từ tài khoản quản trị mẫu, việc giao từ CRM và lượt kiểm mẫu.
Sổ yêu cầu, Sổ kinh nghiệm nằm trong kho mã chứ không trong CSDL, nên phải chụp từ một bản chép kho: chép kho trừ hai thư mục sổ ra thư mục tạm, chạy `python -X utf8 -B huong-dan/cong-cu/gieo/vh.py <bản chép>` rồi mở máy từ bản chép đó. Thư mục đã có sổ thì từ chối, để không đè sổ thật."""
import datetime as dt
import json
import os
import sqlite3
import sys

NHOM = ('tinh_nang', 'tinh_nang', 'sua_loi', 'tinh_nang', 'cong_cu', 'sua_loi')
VAI = (('lap-trinh-man', 'kiem-thu'), ('lap-trinh-may', 'bao-mat'), ('lap-trinh-may',), (), ('lap-trinh-man', 'lap-trinh-may', 'kiem-thu'))


def _luc(ngay, gio=8):
    return f'{dt.date.today() - dt.timedelta(days=ngay)}T{gio:02d}:00'


def _viec(i):
    ngay, hoi = (i * 7) % 12, i % 8 == 5
    tt = 'cho_ban' if i % 17 == 3 else 'dang' if i % 13 == 4 else 'cho_len' if i % 11 == 6 else 'xong'
    d = {'id': f'mau-{i:03d}', 'luc': _luc(ngay, 8 + i % 9), 'phien': 'Phiên mẫu', 'kieu': 'hoi' if hoi else 'yeu_cau', 'nguon': 'claude', 'nguon_ten': 'Dữ liệu mẫu', 'nhom': 'tu_van' if hoi else NHOM[i % 6], 'tt': tt,
         'hoi': f'Câu hỏi mẫu số {i}' if hoi else f'Việc mẫu số {i}', 'ket_qua': 'Kết quả mẫu', 'van_de': 'Không có', 'giai_phap': 'Không có', 'xong_luc': _luc(ngay, 18) if tt == 'xong' else '', 'tien_trinh': [{'ten': 'Làm', 'luc': _luc(ngay, 9) if tt == 'xong' else ''}],
         'tk': ('lc', 'th', 'lc', 'qt')[i % 4], 'phat_sinh': 'Không có', 'bai_hoc': 'Bài học mẫu' if i % 3 == 0 else 'Không có', 'loai_vd': ('cho', 'loi', 'gioi_han', 'loi')[i % 4] if i % 5 == 1 else '', 'agent': [{'ma': m, 'viec': 'Phần việc mẫu', 'ket_qua': 'Xong'} for m in VAI[i % 5]],
         'phieu': {'muc_tieu': 'Mục tiêu mẫu đủ dài để qua khuôn', 'pham_vi': 'Phạm vi mẫu', 'phai': ['Điều mẫu'], 'khong': ['Điều mẫu'], 'xong': ['Điều mẫu'], 'vi_du': 'Ví dụ mẫu đủ dài để qua khuôn'}}
    if i % 4 and not hoi:
        d['ban'] = f'0.{i}'
    if i % 3 == 1:
        d['do'] = {'moi': 1000 * i, 'lai': 0, 'ra': 100 * i, 'luot': 10, 'agent': 1}
    if i in (7, 14):
        d['duyet'] = [f'YC-{i // 7}']
    return d


def _bai(i):
    chan = ('kiem', 'kiem', 'quy_tac', 'chua')[i % 4]
    return {'id': f'kn-mau-{i:02d}', 'tk': 'lc', 'mang': ('ma', 'kiem', 'git', 'ma', 'hieu')[i % 5], 'loi': f'Lỗi mẫu số {i} đã gặp', 'goc': 'Nguyên nhân mẫu', 'lam': 'Cách làm mẫu cho lần sau', 'chan': {'loai': chan, 'noi': '' if chan == 'chua' else 'Nơi chặn mẫu'}, 'lan': [_luc(i % 9)[:10]], 'tu': ['mau']}


def so_mau(kho):
    """Ghi Sổ yêu cầu, Sổ kinh nghiệm mẫu vào bản chép kho."""
    for ten, ds in (('nhat_ky_yeu_cau', [_viec(i) for i in range(1, 65)]), ('kinh_nghiem', [_bai(i) for i in range(1, 19)])):
        noi = os.path.join(kho, 'trung_tam', ten)
        os.makedirs(noi, exist_ok=True)
        if [t for t in os.listdir(noi) if t.endswith('.json') and t != 'mau.json']:
            raise SystemExit(f'{noi} đã có sổ, không ghi đè')
        with open(os.path.join(noi, 'mau.json'), 'w', encoding='utf-8') as f:
            json.dump(ds, f, ensure_ascii=False)


def gieo(du_lieu):
    c = sqlite3.connect(os.path.join(du_lieu, 'trung-tam', 'crm.db'))
    cot = [r[1] for r in c.execute('PRAGMA table_info(tai_khoan)') if r[1] not in ('id', 'ten_dang_nhap')]
    if not c.execute("SELECT 1 FROM tai_khoan WHERE ten_dang_nhap='quyetthang'").fetchone():
        c.execute(f"INSERT INTO tai_khoan(ten_dang_nhap,{','.join(cot)}) SELECT 'quyetthang',{','.join(cot)} FROM tai_khoan WHERE ten_dang_nhap='quantri'")
    if not c.execute("SELECT 1 FROM yc_muc WHERE khoa LIKE 'mau:vh%'").fetchone():
        for i, nhan in enumerate(('bo', 'bo', _luc(0) + ':00', _luc(1) + ':00', '', '', 'mo', 'bo', _luc(2) + ':00')):
            c.execute('INSERT INTO yc_muc(khoa,nguon,hoi,tt,luc,gui,phien,nhan) VALUES(?,?,?,?,?,?,?,?)', (f'mau:vh{i}', 'doc', f'Việc giao mẫu số {i + 1}', 'gui', _luc(i), _luc(i) + ':00', '' if nhan == 'bo' else f'https://claude.ai/code/session_mau{i}', nhan))
    chay = {str(i): {'nhanh': 'main' if i % 3 else 'viec/lc-mau', 'sha': f'{i:08d}', 'kq': 'hong' if i % 5 == 2 else 'dat', 'chu': f'Lượt kiểm mẫu {i}', 'tu': _luc(i % 6, 7 + i % 12) + ':00', 'xong': ''} for i in range(1, 31)}
    c.execute('INSERT OR IGNORE INTO rieng VALUES(?,?)', ('pl_github', json.dumps({'ref': {}, 'thay': {}, 'du': [], 'chay': chay, 'so': {}, 'luc': _luc(0), 'kiem_luc': _luc(0) + ':00', 'loi': ''}, ensure_ascii=False)))
    c.commit()
    c.close()


if __name__ == '__main__':
    so_mau(sys.argv[1])
