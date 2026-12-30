"""Xếp loại bảng dữ liệu cho cách xem Cơ sở dữ liệu của Cấu trúc mã. Bảng không có tên ở đây là dữ liệu chính, tức là mất thì không dựng lại được."""
VAI = {'chinh': 'Dữ liệu chính', 'ngoai': 'Bản chép từ ngoài', 'dem': 'Nhớ đệm', 'nhat_ky': 'Nhật ký, lịch sử', 'cho': 'Hàng chờ'}
# Nhớ đệm: chỉ ghi vào đây bảng mà mã tự dựng lại được từ bảng khác (san_so.py, core._dat_dau_bang) hoặc tải lại được. Đừng đoán.
_DA = {
    'dem': 'don_so don_nhom khach_so khach_mon don_tim so_cho so_dau mon_so nhip_bang',
    'ngoai': 'don_pos pos_sp pos_bt pos_kho pos_ton pos_uu_dai pos_nguon pos_the pos_ban_ngay pos_tk_qc pos_camp pos_anh pos_sdt pos_hang pos_phieu_tra pos_hoan_san '
             'chat_page chat_hoi chat_tin chat_nguoi fb_camp fb_nhom fb_qc fb_qc_ngay fb_page ads_ngay',
    'nhat_ky': 'nhat_ky activities nguon_chay kiem_lan kiem_kq sessions chat_ai_ngay chat_bao pos_ton_ngay pos_ton_luot pos_lech pos_lech_ngay pos_lech_viec md_nk dv_nk nap_ads fb_lenh camp_lenh',
    'cho': 'nguon_cho pos_day pos_di md_lenh'}
_TT = {
    'dem': 'tc_link so_nay',
    'nhat_ky': 'nhat_ky so_ngay an_ninh tu_choi luu_luong canh_bao sap duong kiem may mo dung su_co su_co_ngay su_co_nguoi xem_nhieu phien bao_sang bao_sang_bam bo_nao_lan yc_ls phep_sua chot_cu luong_chot_cu dd_nhip',
    'ngoai': 'tin_tuc bo_nao'}
BANG = {(kho, b): v for kho, o in (('da', _DA), ('tt', _TT)) for v, ds in o.items() for b in ds.split()}


def vai(kho, b):
    return BANG.get((kho, b), 'chinh')
