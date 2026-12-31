"""Phần riêng của Phòng Quảng cáo (màn #phong-quang-cao): quảng cáo đang chạy ở từng dự án bán hàng, số ở từng bước, chỗ kẹt. Đội và luật ở doi_quang_cao.py.

Số lấy từ GET /noi-bo/quang-cao của từng dự án, cùng số với Tổng quan 360. Chỉ số đếm và tiền, không tên camp, không tên người. Phòng này chỉ đọc: không bật, tắt hay đổi tiền quảng cáo."""
from . import du_an, phan_luong

CHO = 6  # giây chờ một dự án trả lời


def so():
    """[{ma, ten, loi, tu, den, nay, truoc, nguon, viec, dich, dich_viec}] của mọi dự án bán hàng, chi nhiều đứng trước, chưa có số đứng cuối."""
    ds = [d for d in du_an.danh_sach() if d['loai'] != 'dich_vu' and d['trang_thai'] != 'thieu']
    kq = phan_luong.hoi([d['ma'] for d in ds if d['trang_thai'] == 'chay'], lambda m: du_an.goi(m, 'GET', '/noi-bo/quang-cao', cho=CHO), CHO, 'Phòng Quảng cáo')
    ra = []
    for d in ds:
        s = kq.get(d['ma'], 'Dự án đang tắt')
        o = {'ma': d['ma'], 'ten': d['ten'], 'loi': s if isinstance(s, str) else '', 'tu': '', 'den': '', 'nay': None, 'truoc': None, 'nguon': '', 'viec': None} | ({} if isinstance(s, str) else s)
        ra.append(o | {'dich': f"/{d['ma']}/#" + ('phan-tich' if o['viec'] else 'mkt-quang-cao'), 'dich_viec': f"/{d['ma']}/#dao-ads" if o['viec'] else ''})
    return sorted(ra, key=lambda o: -((o['nay'] or {}).get('chi') or 0))


def _viec(qc):
    return [o for o in qc if o['viec']]


def chinh(qc):
    """{số bước: (số, chữ)}. Không dự án nào có số từng camp thì để trống, không ghi 0."""
    v = [o['viec'] for o in _viec(qc)]
    return {2: (sum(o['cho_duyet'] for o in v), 'camp chờ duyệt kế hoạch'), 5: (sum(o['chay'] for o in v), 'camp đang chạy'), 6: (sum(o['nhom']['cat'] for o in v), 'camp nên tắt, giảm')} if v else {}


def cong(qc, so_da, ma):
    """{số cổng: (đang chờ mấy việc hoặc None, đơn vị, đường tới)}"""
    v = _viec(qc)
    ke = max(v, key=lambda o: o['viec']['cho_duyet'], default=None)
    mau = sum(v['cho'] for k, v in so_da['vai'].items() if k.startswith('qc-')) if so_da else None
    return {1: (sum(o['viec']['cho_duyet'] for o in v) if v else None, 'camp chờ duyệt kế hoạch', ke['dich_viec'] if ke else ''), 2: (mau, 'bản chờ duyệt', f'/{ma}/#tro-ly-cm?tab=duyet' if ma else '')}


def nghen(qc):
    """[(có hay không, mức, câu, cách làm, đường tới)], nặng trước. Số đã cũ thì chỉ nhắc lấy số mới, không khuyên tắt hay tăng."""
    ds = []
    for o in qc:
        v, a, t = o['viec'], o['nay'], o['ten']
        if v and v['cu']:
            ds.append((1, 'vang', f'{t}: số quảng cáo đã cũ', 'Lấy số mới trước khi quyết tăng hay tắt', o['dich']))
        elif v:
            ds += [(v['nhom']['cat'], 'do', f"{t}: {v['nhom']['cat']} camp nên tắt hoặc giảm tiền", 'Mở ra, đọc lý do từng camp rồi làm', o['dich_viec']),
                   (v['nhom']['tang'], 'vang', f"{t}: {v['nhom']['tang']} camp đáng tăng tiền", 'Tăng từng bước, xem lại trần chi', o['dich_viec'])]
        if a and a.get('chi') and a.get('hoa_von') and a.get('roas') is not None and a['roas'] < a['hoa_von']:
            ds.append((1, 'do', f'{t}: quảng cáo 7 ngày dưới mức hòa vốn', 'Xem mã nào kéo xuống', o['dich']))
    return ds
