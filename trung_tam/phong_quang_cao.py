"""Phần riêng của Phòng Quảng cáo (màn #phong-quang-cao): quảng cáo đang chạy ở từng dự án bán hàng, số ở từng bước, chỗ kẹt. Đội và luật ở doi_quang_cao.py.

Số lấy từ GET /noi-bo/quang-cao của từng dự án, cùng số với Tổng quan 360. Chỉ số đếm và tiền, không tên camp, không tên người. Phòng này chỉ đọc: không bật, tắt hay đổi tiền quảng cáo."""
from . import du_an, phan_luong

KY = 7  # ngày của một kỳ so
CHO = 6  # giây chờ một dự án trả lời


def so():
    """[{ma, ten, loi, tu, den, nay, truoc, nguon, viec, dich, dich_viec}] của mọi dự án bán hàng, chi nhiều đứng trước, chưa có số đứng cuối."""
    ds = [d for d in du_an.danh_sach() if d['loai'] != 'dich_vu' and d['trang_thai'] != 'thieu']
    kq = phan_luong.hoi([d['ma'] for d in ds if d['trang_thai'] == 'chay'], lambda m: du_an.goi(m, 'GET', '/noi-bo/quang-cao', cho=CHO), CHO, 'Phòng Quảng cáo')
    ra = []
    for d in ds:
        s = kq.get(d['ma'], 'Dự án đang tắt')
        o = {'ma': d['ma'], 'ten': d['ten'], 'loi': s if isinstance(s, str) else '', 'tu': '', 'den': '', 'cu': False, 'nay': None, 'du': 0, 'truoc': None, 'du_truoc': 0, 'nguon': '', 'viec': None} | ({} if isinstance(s, str) else s)
        o['cu'] = bool(o['cu'] or o['viec'] and o['viec']['cu'])
        ky = f"?ky=chon&tu={o['tu']}&den={o['den']}" if o['tu'] else ''  # mở đúng kỳ đang hiện trên thẻ
        ra.append(o | {'dich': f"/{d['ma']}/#" + ('phan-tich' if o['viec'] else 'mkt-quang-cao') + ky, 'dich_viec': f"/{d['ma']}/#dao-ads" if o['viec'] else '',
                       'dich_duyet': f"/{d['ma']}/#dao-ads" + (f"?ngay={o['viec']['cho_ngay']}" if o['viec'].get('cho_ngay') else '') if o['viec'] else ''})
    return sorted(ra, key=lambda o: -((o['nay'] or {}).get('chi') or 0))


def _viec(qc):
    return [o for o in qc if o['viec']]


def chinh(qc):
    """{số bước: (số, chữ)}. Không dự án nào có số từng camp thì để trống, không ghi 0. Số đã cũ thì không kể vào camp đang chạy, nên tắt."""
    v, moi = [o['viec'] for o in _viec(qc)], [o['viec'] for o in _viec(qc) if not o['cu']]
    ra = {2: (sum(o['cho_duyet'] for o in v), 'camp chờ duyệt kế hoạch')} if v else {}
    return ra | ({5: (sum(o['chay'] for o in moi), 'camp đang chạy'), 6: (sum(o['nhom']['cat'] for o in moi), 'camp nên tắt, giảm')} if moi else {})


def cong(qc, so_da, ma):
    """{số cổng: (đang chờ mấy việc hoặc None, đơn vị, đường tới)}"""
    v = _viec(qc)
    cho = [o for o in v if o['viec']['cho_duyet']] or v[:1]  # nhiều dự án cùng chờ thì cổng không mở riêng một nơi, từng dự án nằm ở chỗ kẹt
    mau = sum(v['cho'] for k, v in so_da['vai'].items() if k.startswith('qc-')) if so_da else None
    return {1: (sum(o['viec']['cho_duyet'] for o in v) if v else None, 'camp chờ duyệt kế hoạch', cho[0]['dich_duyet'] if len(cho) == 1 else ''), 2: (mau, 'bản chờ duyệt', f'/{ma}/#tro-ly-cm?tab=duyet' if ma else '')}


def nghen(qc):
    """[(có hay không, mức, câu, cách làm, đường tới, bước)], nặng trước. Số đã cũ thì chỉ nhắc lấy số mới, không khuyên tắt hay tăng."""
    ds = []
    for o in qc:
        v, a, t = o['viec'], o['nay'], o['ten']
        if v:
            ds.append((v['cho_duyet'], 'vang', f"{t}: {v['cho_duyet']} camp chờ duyệt kế hoạch", 'Mở kế hoạch, duyệt từng camp trong trần chi', o['dich_duyet'], 2))
        if o['cu']:
            ds.append((1, 'vang' if v else '', f'{t}: số quảng cáo đã cũ', 'Lấy số mới trước khi quyết tăng hay tắt' if v else 'Nhập tiền chi mới. Đã ngừng quảng cáo thì bỏ qua', o['dich'], 5))
        elif v:
            ds += [(v['nhom']['cat'], 'do', f"{t}: {v['nhom']['cat']} camp nên tắt hoặc giảm tiền", 'Mở ra, đọc lý do từng camp rồi làm', o['dich_viec'], 5),
                   (v['nhom']['tang'], 'vang', f"{t}: {v['nhom']['tang']} camp đáng tăng tiền", 'Tăng từng bước, xem lại trần chi', o['dich_viec'], 5)]
        if a and not o['cu'] and o['du'] >= KY and a.get('chi') and a.get('hoa_von') and a.get('roas') is not None and a['roas'] < a['hoa_von']:
            ds.append((1, 'do', f'{t}: quảng cáo 7 ngày dưới mức hòa vốn', 'Xem mã nào kéo xuống', o['dich'], 6))
    return ds
