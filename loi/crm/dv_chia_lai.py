"""Mục đang chia cho khách mà vừa bị sửa: ghi dấu, báo chuông người chia lại được, và soi số đã đổi lúc khách chưa xem được tiền.

Không có bảng riêng, đọc từ lịch sử dv_nk:
- Mục tự về nội bộ thì có dòng TU_VE. Dòng đó còn là lần chia, gỡ gần nhất và mục vẫn chưa chia thì còn chờ. Chia lại là hết chờ.
- Sửa giá trị, link, điều khoản thanh toán lúc chưa cho xem tiền thì giữ chia, ghi dòng SUA_SO. Khi bật cho xem tiền, doi_so() nêu những mục đó và bắt xác nhận."""
import json

from . import dv_mkt as M
from .bao_tin import mo
from .core import bay_gio, rows

TU_VE = 'Thôi cho khách xem, tự về nội bộ'  # có chỉ mục riêng dvnk_tu_ve ở dv_mkt.py, đổi chữ thì đổi cả chỗ đó
CHIA = ('Cho khách xem', 'Cho khách thấy')
GO = ('Thôi cho khách xem', 'Thôi cho khách thấy')
SUA_SO = 'Sửa số, link khách chưa thấy'
SUA_TRONG = 'Sửa phần nội bộ'
DA_XEM = 'Đã xem lại số khi bật cho khách xem tiền'
# loại -> (bảng nối vào lịch sử n, cột mã mở màn, tên gọi trong chuông, quyền phải có để mở màn, địa chỉ mở đúng mục)
MUC = {'hd': ('dv_hd m ON m.id=n.doi_id AND m.bo=0', 'm.id', 'Một hợp đồng', 'hop-dong', '#hop-dong?mo={}'), 'dk': ('dv_dk m ON m.id=n.doi_id AND m.bo=0 JOIN dv_hd h ON h.id=m.hd_id AND h.bo=0', 'm.id', 'Một điều khoản', 'hop-dong', '#hop-dong?dk={}'),
       'mc': ("dv_mc m ON m.id=n.doi_id AND m.nd<>''", 'm.phan', 'Một phần hồ sơ dự án', 'ho-so-da', '#ho-so-da?mo={}')}
TOI_DA = 50  # dòng chuông mỗi loại mục


def _dau(n):
    return ','.join('?' * n)


def tu_ve(x, loai, i):
    M.nk(x.db, loai, i, x.user['id'], TU_VE, 'Vừa sửa chỗ khách đang xem. Đọc lại rồi chia lại')


def tin(db, ng):
    """Mỗi mục một dòng chuông riêng, mã không đổi nên sửa thêm bao nhiêu lần cũng không reo lại. Ai đã sửa mục từ lúc nó về nội bộ thì không nhận. Không ghi tên mục, tên khách.
    Gói, kênh, mục tiêu chưa có chỗ hiện ở cổng và chưa chia lại được nên không báo."""
    ra, chia_duoc = [], {m[3]: set(ng.co('dt_moi', m[3])) for m in MUC.values()}
    for loai, (bang, ma, ten, quyen, duong) in MUC.items():
        cho = rows(db.execute(f"""SELECT m.id,{ma} ma,(SELECT json_group_array(DISTINCT s.user_id) FROM dv_nk s WHERE s.loai=n.loai AND s.doi_id=n.doi_id AND s.id>=n.id AND (s.viec=? OR s.viec LIKE 'Sửa%' OR s.viec LIKE 'Viết%')) sua
            FROM dv_nk n JOIN {bang} WHERE m.chia=0 AND n.loai=? AND n.viec='{TU_VE}'
            AND NOT EXISTS(SELECT 1 FROM dv_nk s WHERE s.loai=n.loai AND s.doi_id=n.doi_id AND s.id>n.id AND s.viec IN({_dau(5)})) ORDER BY n.id DESC LIMIT ?""", (TU_VE, loai, TU_VE, *CHIA, *GO, TOI_DA)))
        for r in cho:
            if ai := sorted(chia_duoc[quyen] - set(json.loads(r['sua']))):
                ra.append(mo(f"dv_chia:{loai}{r['id']}", 'dv_duyet', ai, [f"{loai}{r['id']}"], f'{ten} vừa sửa, chờ bạn chia lại cho khách', 'Khách tạm không thấy mục này. Đọc lại bản mới rồi bấm Cho khách xem.', duong.format(r['ma']), 'Đọc lại'))
    return ra


def doi_so(db):
    """Mục đang chia mà số khách sắp thấy đã đổi sau lần chia gần nhất → [{khoa, loai, ten}]. Dòng 'Sửa' thuộc bản cũ, không ghi rõ sửa gì, nên tính luôn là có đổi số."""
    sau = f"""EXISTS(SELECT 1 FROM dv_nk n WHERE n.loai='{{0}}' AND n.doi_id=m.id AND n.viec IN(?,'Sửa') AND n.id>COALESCE((SELECT MAX(c.id) FROM dv_nk c WHERE c.loai='{{0}}' AND c.doi_id=m.id AND c.viec IN({_dau(3)})),0))"""
    ts = (SUA_SO, *CHIA, DA_XEM)
    return [r | {'khoa': f"{r['loai']}{r['id']}"} for r in rows(db.execute(f"""SELECT 'hd' loai,m.id,m.ten FROM dv_hd m WHERE m.bo=0 AND m.chia=1 AND (m.tien IS NOT NULL OR m.link<>'') AND {sau.format('hd')}
        UNION ALL SELECT 'dk',m.id,m.ten FROM dv_dk m JOIN dv_hd h ON h.id=m.hd_id AND h.bo=0 WHERE m.bo=0 AND m.chia=1 AND m.nhom='thanh_toan' AND {sau.format('dk')}""", ts * 2))]


def da_xem_so(db, ds, uid):
    db.executemany('INSERT INTO dv_nk(loai,doi_id,user_id,viec,luc) VALUES(?,?,?,?,?)', [(r['loai'], r['id'], uid, DA_XEM, bay_gio()) for r in ds])
