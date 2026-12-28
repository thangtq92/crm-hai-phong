"""Tự đối chiếu mỗi đêm: một phần của vòng kéo POS Cake (pancake.PHAN), chạy ở lượt quét đêm hoặc khi bấm Đối chiếu lại 7 ngày.

So từng đơn của hôm qua và 7 ngày gần nhất, ghi sổ theo dõi và dải khớp lệch từng ngày (dc_theo.py). Chỉ đọc POS Cake."""
from .. import core
from ..core import cong_ngay, hom_nay
from . import dc_kho, dc_theo, pancake as pc

MA, TEN, NHIP, CHI_QUET = 'doi_chieu', 'Đối chiếu từng đơn', 86400, True
LE = 20      # đơn lệch cũ hơn 7 ngày: mỗi đêm đọc lại chừng này đơn, để đơn đã sửa được đóng


def lay(goi, ch, tu, quet):
    dau, cuoi = max(cong_ngay(hom_nay(), -pc.QUET), ch.get('tu_ngay', '')), cong_ngay(hom_nay(), -1)
    with dc_kho.LUOT:
        kq = dc_kho.lam(ch, dau, cuoi, goi=goi) if dau <= cuoi else None
        with core.doc() as db:
            cu = dc_theo.mo_cu(db, ch['shop'], dau, LE)
        return kq, [(r['khoa'], dc_kho.lam_mot(ch, r['khoa'], r['ma_pos'], goi)[0]) for r in cu], dau, cuoi


def ghi(db, ch, d):
    kq, le, dau, cuoi = d
    if kq:
        dc_theo.ghi(db, ch['shop'], [*kq['dong'], *kq['ds_rieng']], dau, cuoi)
        dc_theo.ghi_ngay(db, ch['shop'], kq, dau, cuoi)
    dc_theo.ghi(db, ch['shop'], [r for _, r in le if r])
    for khoa, r in le:
        if not r or r['khoa'] != khoa:
            dc_theo.dong_le(db, ch['shop'], khoa)
    dc_theo.don_dep(db)
