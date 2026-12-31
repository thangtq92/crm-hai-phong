"""Đọc chữ trong mã rồi nén thành chỉ mục cho pl_chia.xep. Chạy ở tiến trình con của pl_nhom.py: lúc dựng tốn chừng 100 MB, xong thì trả hết cho máy.
Ra stdout: một dòng JSON {tep, dai, cum, muc}, rồi bốn mảng số liền nhau: băm của cụm (đã xếp), vị trí bắt đầu của từng cụm, số thứ tự tệp, số lần gặp."""
import array
import glob
import hashlib
import json
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP = ('loi/web/js/*.js', 'loi/*.py', 'loi/crm/**/*.py', 'trung_tam/*.py', 'trung_tam/web/js/*.js', 'du_an/*/*.py')
BO = {'man_hinh.py', 'tinh_nang.py', 'da-nhanh.js', 'pl_chia.py', 'viec_mau.py'}  # bảng liệt kê mọi chức năng: câu nào cũng khớp mà không phải chỗ sửa


def doc_ma(goc=GOC):
    """{đường dẫn trong kho: nội dung} của các tệp mã."""
    ra = {}
    for t in sorted({t for m in TEP for t in glob.glob(os.path.join(goc, m), recursive=True) if os.path.basename(t) not in BO}):
        with open(t, encoding='utf-8', errors='replace') as f:
            ra[os.path.relpath(t, goc).replace(os.sep, '/')] = f.read()
    return ra


def bam(cum):
    return int.from_bytes(hashlib.blake2b(cum.encode(), digest_size=8).digest(), 'little')


def nen_lai(cm):
    """Chỉ mục của pl_chia.lap_chi_muc -> bytes."""
    tep = list(cm['dai'])
    so = {t: i for i, t in enumerate(tep)}
    ma, dau, o, lan = array.array('Q'), array.array('I', [0]), array.array('H'), array.array('H')
    for b, noi in sorted((bam(c), noi) for c, noi in cm['o'].items()):
        ma.append(b)
        for t, n in noi.items():
            o.append(so[t])
            lan.append(min(n, 65535))
        dau.append(len(o))
    dong = json.dumps({'tep': tep, 'dai': list(cm['dai'].values()), 'cum': len(ma), 'muc': len(o)}, ensure_ascii=False, separators=(',', ':'))
    return dong.encode() + b'\n' + b''.join(m.tobytes() for m in (ma, dau, o, lan))


if __name__ == '__main__':
    import uu_tien
    uu_tien.nhuong()
    import pl_chia
    sys.stdout.buffer.write(nen_lai(pl_chia.lap_chi_muc(doc_ma())))
