"""Kết quả lần thử tấn công gần nhất, để màn Sức khỏe nói số thật chứ không phải số viết tay.
Hai bộ thử tự gọi luu() khi chạy xong. Kết quả nằm trong .git/thu-tan-cong của kho chung, mọi phiên cùng thấy.
  python -X utf8 ban-cat/ra-soat/ket_qua.py xem                    lần gần nhất của từng bộ
  python -X utf8 ban-cat/ra-soat/ket_qua.py tep <đường dẫn json>   ghi trung_tam/thu-tan-cong.json
  python -X utf8 ban-cat/ra-soat/ket_qua.py goi <gói tgz>          thay tệp đó trong gói sắp đưa lên
Chưa có kết quả nào thì giữ nguyên tệp cũ và nói ra."""
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time

GIT = shutil.which('git') or r'C:\Program Files\Git\cmd\git.exe'
BO = ('bao_mat', 'tan_cong')
TRONG_GOI = 'trung_tam/thu-tan-cong.json'


def _git(o, *a):
    r = subprocess.run([GIT, '-C', o, *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.stdout.strip() if r.returncode == 0 else ''


def _kho():
    g = _git(os.path.dirname(os.path.abspath(__file__)), 'rev-parse', '--path-format=absolute', '--git-common-dir')
    return os.path.join(g, 'thu-tan-cong') if g else ''


def luu(bo, goc, kq):
    """kq: [(đạt, mã, tên, chi tiết)]. Không ghi chi tiết: có thể chứa đường dẫn, dữ liệu mẫu."""
    k = _kho()
    if not k:
        return
    os.makedirs(k, exist_ok=True)
    d = dict(luc=time.strftime('%Y-%m-%dT%H:%M:%S'), ban=_git(goc, 'rev-parse', 'HEAD')[:8] + ('+' if _git(goc, 'status', '--porcelain', '--', 'loi', 'trung_tam', 'du_an', 'chay.py') else ''),
             ds=[dict(ten=t[0][:1].upper() + t[0][1:], ok=t[1]) for t in ((k_[2], bool(k_[0])) for k_ in kq)])
    with open(os.path.join(k, bo + '.json.moi'), 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(f.name, os.path.join(k, bo + '.json'))


def gop():
    """Gộp hai bộ. None nếu thiếu một trong hai: nửa kết quả mà báo như đủ là sai."""
    ds = []
    for bo in BO:
        try:
            with open(os.path.join(_kho(), bo + '.json'), encoding='utf-8') as f:
                ds.append(json.load(f))
        except (OSError, ValueError):
            return None
    het = [i for d in ds for i in d['ds']]
    return dict(ngay=min(d['luc'] for d in ds)[:10], ban=sorted({d['ban'] for d in ds}), dat=sum(i['ok'] for i in het), hong=sum(not i['ok'] for i in het), ds=het)


def _chu(d):
    return json.dumps(d, ensure_ascii=False, indent=0) + '\n'


def vao_goi(goi):
    """Thay tệp kết quả trong gói đã kiểm đạt. Chỉ đổi đúng tệp số liệu này, mọi tệp khác chép nguyên."""
    d = gop()
    if d is None:
        return None
    b, moi, thay = _chu(d).encode(), goi + '.moi', 0
    with tarfile.open(goi, 'r:gz') as vao, tarfile.open(moi, 'w:gz') as ra:
        for m in vao:
            if m.name == TRONG_GOI:
                m.size, thay = len(b), thay + 1
                ra.addfile(m, io.BytesIO(b))
            else:
                ra.addfile(m, vao.extractfile(m) if m.isreg() else None)
    if thay != 1:
        os.remove(moi)
        raise SystemExit(f'Gói không có đúng một tệp {TRONG_GOI}, giữ nguyên gói cũ')
    os.replace(moi, goi)
    return d


def noi(d):
    return 'chưa có kết quả đủ hai bộ, màn Sức khỏe sẽ hiện số của lần trước' if d is None else \
        f"{d['dat']} cách bị chặn, {d['hong']} cách lọt, ngày {d['ngay']}, chạy trên bản {', '.join(d['ban'])}" + (' (dấu + là lúc đó còn tệp chưa commit)' if any('+' in b for b in d['ban']) else '')


if __name__ == '__main__':
    viec = sys.argv[1] if len(sys.argv) > 1 else 'xem'
    d = vao_goi(sys.argv[2]) if viec == 'goi' else gop()
    if viec == 'tep' and d:
        with open(sys.argv[2], 'w', encoding='utf-8', newline='\n') as f:
            f.write(_chu(d))
    print('Thử tấn công:', noi(d))
