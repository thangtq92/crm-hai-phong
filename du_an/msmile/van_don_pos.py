"""Đơn POS Cake có mã vận đơn thì ghi vào bảng Vận đơn, để màn Hoàn hàng, tỷ lệ hoàn và hòa vốn có số mỗi ngày mà không phải nạp tệp.

Dòng đã nạp từ tệp của hãng hay Google Sheet: chỉ đưa trạng thái tiến lên, không đổi tiền, ngày, và không đụng kết quả gọi cứu."""
from crm import muc_don, san_so
from crm.core import bo_dau

from . import hang

# Hãng thu thiếu tiền tức là khách trả lại một phần: cùng cách hiểu với màn Hoàn hàng, kể cả tệp nạp tay. Đơn đổi hàng (tinh_hoan=0) không tính
muc_don.MOT_PHAN.append("o.ma_vd<>'' AND EXISTS(SELECT 1 FROM van_don v WHERE v.ma_vd=o.ma_vd AND v.tinh_hoan=1 AND v.thuc_thu<v.cod AND bo_dau(v.tt_goc)='giao thanh cong')")
san_so.THEO['van_don'] = ('ma_vd tinh_hoan thuc_thu cod tt_goc', "SELECT customer_id FROM orders WHERE ma_vd={r}.ma_vd AND ma_vd<>''")

# mã trạng thái POS Cake -> trạng thái như tệp của hãng. Mã khác: chưa gửi
TT = {2: 'Đang vận chuyển', 3: 'Giao thành công', 16: 'Giao thành công', 15: 'Giao thành công', 4: 'Đang chuyển hoàn', 5: 'Ký nhận chuyển hoàn', 6: 'Hủy', 7: 'Hủy'}


def _camp(db, qc):
    """(chiến dịch, tài khoản) của mẫu quảng cáo qc."""
    r = qc and db.execute('SELECT c.ten, c.tk FROM pos_camp c, json_each(c.qc) j WHERE j.value=? LIMIT 1', (qc,)).fetchone()
    return (r[0], hang.chuan_tk(r[1])) if r else ('', '')


def ghi(db, o, n):
    if n.get('vd_cu') and n['vd_cu'] != n['ma_vd']:  # gửi lại bằng mã khác: mã cũ coi như hủy, không còn nằm trong số đang đi
        db.execute("UPDATE van_don SET tt_goc='Hủy', tt='Khác (Hủy/Vấn đề)', tinh_hoan=0, thuc_thu=0 WHERE ma_vd=? AND tu_hang=0 AND tt_goc NOT IN('Giao thành công','Ký nhận chuyển hoàn','Hủy')", (n['vd_cu'],))
    if not n['ma_vd']:
        return
    from .api_nap_ads import BAC, TT_TINH_HOAN, _phan_loai  # nạp muộn: tệp này cần các API lõi đã sẵn sàng
    tt = 'Kiện vấn đề' if n['tt_goc'] == 2 and n['them']['loi_giao'] else TT.get(n['tt_goc'], 'Đợi lấy hàng')
    cu, doi = db.execute('SELECT tt_goc,cod,tu_hang FROM van_don WHERE ma_vd=?', (n['ma_vd'],)).fetchone(), o['loai'] == 'Đổi'
    cod = cu['cod'] if cu else n.get('cod') or (n['tong'] if n['pay'] == 'COD' else 0)
    tra = sum(d['gia'] * d['tra'] for d in n['dong']) if n['tt_goc'] == 15 else 0
    d = dict(tt_goc=tt, tt=_phan_loai(tt, doi), thuc_thu=max(cod - tra, 0) if tt == 'Giao thành công' else 0, mot_phan='Đã giao 1 phần' if tra else '', tinh_hoan=int(tt in TT_TINH_HOAN and not doi))
    if cu:
        bac, moi = BAC.get(bo_dau(cu['tt_goc']), 0), BAC.get(bo_dau(tt), 0)
        quay = cu['tt_goc'] == 'Giao thành công' and moi == BAC['dang chuyen hoan'] and not cu['tu_hang']  # đã giao rồi khách trả lại
        if bo_dau(cu['tt_goc']) == bo_dau(tt) or moi < bac and not quay or moi == bac and cu['tu_hang']:
            return
    else:
        camp, tk = _camp(db, n['them']['quang_cao'])
        ma = db.execute('SELECT ma FROM don_dong WHERE order_id=? ORDER BY id LIMIT 1', (o['id'],)).fetchone()
        d |= dict(ma_vd=n['ma_vd'], ngay=(n['them']['gui_luc'] or n['tao'])[:10], noi_dung=', '.join(f"{x['ten']} x{x['so_luong']}" for x in n['dong'])[:500], ma=ma[0] if ma else '', tinh=n['tinh'],
                  cod=cod, cuoc=n['them']['phi_vc'], page=o['page'] or 'Chưa rõ', tk=tk, camp=camp, sdt=n['nhan_sdt'] or n['sdt'], ten_nhan=n['nhan_ten'], dia_chi=n['dia_chi'], customer_id=o['customer_id'])
        db.execute(f"INSERT INTO van_don({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values()))
        return
    db.execute(f"UPDATE van_don SET {','.join(k + '=?' for k in d)} WHERE ma_vd=?", [*d.values(), n['ma_vd']])
