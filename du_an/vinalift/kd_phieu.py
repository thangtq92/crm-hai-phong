"""Phiếu thông số kỹ thuật của một cơ hội: đủ thông số bắt buộc rồi mới làm giải pháp, báo giá, để khỏi hỏi khách nhiều lần và khỏi báo sai phạm vi.
Tải trọng, khẩu độ, số lượng, nơi lắp đặt lấy từ chính cơ hội, không nhập hai lần. Mỗi mục có ba tình trạng: chưa hỏi, khách chưa chốt, đã có."""
import json

import da.kd_chung as K
from crm import dv_mkt as M
from crm.core import Loi, bay_gio, one

# (khóa, tên, tên tiếng Anh để gửi khách, gợi ý, bắt buộc)
TU_CH = [('tai', 'Tải trọng', 'Safe working load (t)'), ('khau_do', 'Khẩu độ', 'Span (m)'), ('so_luong', 'Số lượng', 'Quantity'), ('noi', 'Nơi lắp đặt', 'Installation site')]
CHUNG = [('cao_nang', 'Chiều cao nâng', 'Lifting height', 'mét', 1), ('che_do', 'Cấp làm việc', 'Duty class', 'FEM, ISO hoặc CMAA theo hồ sơ của khách, không tự quy đổi', 1), ('gio_chay', 'Thời gian chạy mỗi ngày', 'Operating hours per day', 'giờ/ngày, mấy ca', 1),
         ('moi_truong', 'Môi trường làm việc', 'Operating environment', 'Trong nhà hay ngoài trời, nhiệt độ, bụi, ăn mòn', 1), ('nguon_dien', 'Nguồn điện', 'Power supply', 'Điện áp, số pha, tần số', 1), ('tieu_chuan', 'Tiêu chuẩn áp dụng', 'Applicable standards', 'FEM, CMAA, EN, AWS, TCVN', 1),
         ('nghiem_thu', 'Thử tải, nghiệm thu', 'Testing and acceptance', 'FAT, SAT, bên thứ ba, hồ sơ phải nộp', 1), ('pham_vi', 'Phạm vi cung cấp và phần loại trừ', 'Scope of supply and exclusions', 'Ai lo ray, dầm đỡ, vận chuyển, lắp đặt', 1), ('ngay_can', 'Ngày cần hàng tại công trường', 'Required on site date', '', 1),
         ('mat_bang', 'Bản vẽ mặt bằng, giới hạn lắp', 'Layout drawing and clearances', 'Đã nhận bản vẽ nào, ngày nào', 0), ('dieu_khien', 'Kiểu điều khiển', 'Control mode', 'Tay bấm, từ xa, cabin, bán tự động', 0)]
LOAI = {
    'chung': ('Cầu trục, cổng trục', []),
    'rac': ('Cầu trục gầu ngoạm rác', [('ho_rac', 'Kích thước hố rác', 'Waste pit dimensions (L x W x H)', 'Dài x rộng x sâu, mét', 1), ('dung_trong', 'Dung trọng rác', 'Waste bulk density', 'tấn/m³', 1), ('cong_suat', 'Công suất nhà máy', 'Plant capacity', 'tấn/ngày. Không thay được năng suất cẩu', 1),
                                       ('so_lo', 'Số dây chuyền đốt', 'Number of incineration lines', '', 1), ('nang_suat', 'Năng suất cấp rác', 'Required feeding rate', 'tấn/giờ', 1), ('du_phong', 'Số cẩu chạy, số cẩu dự phòng', 'Duty and standby cranes', '', 1),
                                       ('ket_noi', 'Kết nối hệ điều khiển nhà máy', 'Interface with plant DCS or PLC', 'Tín hiệu nào, ranh giới ở đâu', 1), ('gau', 'Dung tích gầu', 'Grab volume', 'm³', 0), ('chu_ky', 'Thời gian một chu kỳ', 'Cycle time', 'giây', 0)]),
    'thep': ('Cầu trục rót thép, nạp liệu', [('thung', 'Khối lượng thùng và thép lỏng', 'Ladle and hot metal weight', 'tấn, lúc đầy', 1), ('nhiet', 'Nhiệt độ vùng làm việc', 'Ambient and radiant heat', '', 1), ('mat_dien', 'Yêu cầu khi mất điện', 'Requirement on power failure', 'Giữ tải, hạ tải, trong bao lâu', 1),
                                              ('so_me', 'Số mẻ mỗi ngày', 'Heats per day', '', 1), ('moc', 'Kiểu móc, dầm nâng', 'Hook or lifting beam type', '', 0)]),
    'cang': ('Cẩu cảng, bốc dỡ hàng rời', [('hang_hoa', 'Loại hàng', 'Cargo type', 'Container, than, quặng, hàng kiện', 1), ('nang_suat', 'Năng suất bốc dỡ', 'Handling rate', 'tấn/giờ hoặc container/giờ', 1), ('tam_voi', 'Tầm với', 'Outreach', 'mét', 1), ('co_tau', 'Cỡ tàu lớn nhất', 'Maximum vessel size', 'DWT, bề rộng', 1),
                                          ('gio', 'Gió khi làm việc, khi neo', 'Wind speed, in and out of service', 'm/s', 1), ('ray', 'Khẩu độ ray, tải trọng cho phép của cầu cảng', 'Rail gauge and allowable wheel load', '', 1), ('son', 'Yêu cầu sơn chống ăn mòn', 'Corrosion protection', '', 0)]),
}
DAI = 500


def cho_man():
    """Danh mục cho màn: mỗi loại thiết bị một danh sách mục, phần riêng đứng trước."""
    return {'tu_ch': [dict(ma=k, ten=t, en=e) for k, t, e in TU_CH], 'loai': {m: dict(ten=t, muc=[dict(ma=k, ten=n, en=e, goi=g, bat=b) for k, n, e, g, b in [*rieng, *CHUNG]]) for m, (t, rieng) in LOAI.items()}}


def tinh(h, p):
    """h: cơ hội, p: dòng vl_pts hoặc None → {loai, nd, thieu [mục bắt buộc chưa hỏi], cho [khách chưa chốt], bat, du}. Loại thiết bị không còn trong danh mục thì coi như chưa lập."""
    if not p or p['loai'] not in LOAI:
        return None
    nd, thieu, cho, bat = json.loads(p['nd']), [], [], 0
    for k, t, _ in TU_CH:
        bat += 1
        if not h[k]:
            thieu.append(t)
    for k, t, _, _, b in [*LOAI[p['loai']][1], *CHUNG]:
        o = nd.get(k) or {}
        bat += b
        if o.get('cho'):
            cho.append(t)
        elif b and not o.get('v'):
            thieu.append(t)
    cho_bat = sum(1 for k, _, _, _, b in [*LOAI[p['loai']][1], *CHUNG] if b and (nd.get(k) or {}).get('cho'))
    return dict(loai=p['loai'], nd=nd, thieu=thieu, cho=cho, bat=bat, du=bat - len(thieu) - cho_bat, updated=p['updated'])


def theo_lo(db, ds):
    """{mã cơ hội: tinh()} cho cả danh sách bằng một câu hỏi."""
    p = {r[0]: dict(loai=r[1], nd=r[2], updated=r[3]) for r in db.execute('SELECT ch_id,loai,nd,updated FROM vl_pts WHERE ch_id IN(SELECT value FROM json_each(?))', (json.dumps([h['id'] for h in ds]),))}
    return {h['id']: tinh(h, p.get(h['id'])) for h in ds}


def canh(h, p):
    """Cảnh báo cho cơ hội đang mở, từ bước Giải pháp kỹ thuật trở đi."""
    if not 1 <= h['buoc'] < K.THANG:
        return []
    if not p:
        return [dict(m='cam', t='Chưa có phiếu thông số kỹ thuật')] if h['buoc'] == 1 else []
    ra = [dict(m='do' if h['buoc'] >= K.BAO_GIA else 'cam', t=f"Thiếu {len(p['thieu'])} thông số bắt buộc: {', '.join(t.lower() for t in p['thieu'][:3])}{' và mục khác' if len(p['thieu']) > 3 else ''}")] if p['thieu'] else []
    return ra + ([dict(m='cam', t=f"{len(p['cho'])} thông số khách chưa chốt")] if p['cho'] and h['buoc'] >= K.BAO_GIA else [])


def luu(x, b):
    """{ch_id, loai, nd {mục: {v, cho}}, updated}. Đổi loại thiết bị thì mục chung giữ nguyên, mục riêng của loại cũ bỏ đi."""
    h, db = K.lay_sua(x, b.get('ch_id')), x.db
    cu = one(db.execute('SELECT * FROM vl_pts WHERE ch_id=?', (h['id'],)))
    if cu and not b.get('updated'):
        raise Loi('Phiếu này vừa có người lập. Tải lại để xem', 409)
    M.khop_ban(cu, b, 'Phiếu thông số này')
    loai, v = M.doc_chon(b.get('loai'), LOAI, 'Loại thiết bị'), b.get('nd')
    muc = {k: t for k, t, *_ in [*LOAI[loai][1], *CHUNG]}
    if not isinstance(v, dict) or set(v) - set(muc) or any(not isinstance(o, dict) for o in v.values()):
        raise Loi('Phiếu thông số không hợp lệ')
    nd = {}
    for k in muc:
        o = v.get(k) or {}
        chu, cho = K.doc_dong(o.get('v'), DAI), str(o.get('cho') or '') in ('1', 'True', 'true')
        if chu or cho:
            nd[k] = dict(v=chu, cho=int(cho))
    luc = bay_gio()
    db.execute('INSERT INTO vl_pts(ch_id,loai,nd,boi,updated) VALUES(?,?,?,?,?) ON CONFLICT(ch_id) DO UPDATE SET loai=excluded.loai,nd=excluded.nd,boi=excluded.boi,updated=excluded.updated', (h['id'], loai, json.dumps(nd, ensure_ascii=False), x.user['id'], luc))
    p = tinh(h, dict(loai=loai, nd=json.dumps(nd), updated=luc))
    K.ghi_nk(x, 'vl_ch', h['id'], 'Sửa phiếu thông số' if cu else 'Lập phiếu thông số', f"Đủ {p['du']}/{p['bat']} mục bắt buộc")
    return dict(du=p['du'], bat=p['bat'])
