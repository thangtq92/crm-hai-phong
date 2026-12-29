"""Ghi một dòng mới của bảng cũ vào hạng mục, bài mạng xã hội, sản xuất nội dung, tài liệu kỹ thuật. dv_nhap.py gọi; cập nhật dòng đã có ở dv_nhap_sua.py.

Mỗi hàm nhận (x, bảng, v các mục đã đọc, ai người hai bên, ten bảng tên), trả số việc chưa giao được."""
import json
import re

from . import dich_vu as dv, dv_bai, dv_ben_khach as bk, dv_cung_lam, dv_mkt as M, dv_sx, dv_tl_kt, dv_vai
from .core import bay_gio, bo_dau_cau, chen, hom_nay
from .dv_nhap_cot import KENH, la_link, suy_buoc, y
from .dv_nhap_nguoi import sot

CAN_SUA = 'Bảng cũ ghi cần chỉnh sửa lại'


def ghi_chu(v, *them):
    return '\n'.join(t for t in (*them, v.get('ghi_chu'), v.get('du')) if t)[:4000]


def loi_sua(v):
    return (v.get('ghi_chu') or CAN_SUA)[:2000]


def duyet(db, ds, tranh):
    """Người đầu tiên trong ds có quyền duyệt và không nằm trong tranh (người làm)."""
    co = dv.nguoi_duyet(db)
    return next((i for i in ds if i in co and i not in tranh), None)


def tt_hm(v, khach):
    """(trạng thái, cần sửa) của hạng mục. khach: việc phía khách làm, nên 'chờ duyệt' là chờ phía mình."""
    s, d = y(v.get('tt', '')), y(v.get('tt_duyet', ''))
    if d == 'sua' or s == 'sua' and d != 'duyet':
        return dv.LAM, True
    if d == 'duyet' or s in ('xong', 'dang') and d == '':
        return dv.XONG, False
    return (dv.HP if khach else dv.KHACH) if d == 'cho' else dv.LAM, False


def hm(x, _bang, v, ai, ten):
    """Việc đã xong lấy ngày kết thúc làm ngày xong. Chưa có hạn thì chưa giao người được, tên người ghi ở lịch sử.
    Chỉ người phía khách phụ trách thì là việc phía khách làm: khách thấy ở cổng, nên ghi chú của bảng cũ nằm ở lịch sử nội bộ, không ở mô tả. Có cả hai bên thì người mình là chính, người phía khách ở danh sách cùng tham gia."""
    db, nay, u, k = x.db, hom_nay(), ai.u, ai.k
    lam = (u['lam'] or [None])[0]
    dt_lam = None if lam else next((i for i in k['lam'] if i in ten.lam), None)
    dt_duyet = None if dt_lam else next((i for i in k['duyet'] if i in ten.duyet), None)
    tt, can_sua = tt_hm(v, dt_lam)
    chua = bool(lam and not v['han'] and tt < dv.XONG)
    cung = u['lam'][1:dv_cung_lam.TOI_DA + 1] if v['han'] else []  # tên thứ hai trở đi ở cột phụ trách là người cùng làm; chưa có hạn thì chưa giao được, ghi tạm là hỗ trợ
    duyet_id = duyet(db, u['duyet'], [lam, *cung])
    ho_tro = [i for i in dict.fromkeys(([] if v['han'] else u['lam'][1:]) + u['ho_tro']) if i != lam and i not in cung]
    khach = [i for i in ai.moi_khach() if i not in (dt_lam, dt_duyet)]
    them = sot(ai, ten, {'lam': {lam, *cung, *ho_tro[:dv_vai.HO_TRO]}, 'duyet': {duyet_id}, 'gs': set(u['gs'][:1]), 'ho_tro': {lam, *cung, *ho_tro[:dv_vai.HO_TRO]}}, dict.fromkeys(k, {dt_lam, dt_duyet, *khach[:bk.TOI_DA]}))
    chu = ghi_chu(v, *them)
    i = dv.luu(db, x.user, dict(ten=v['ten'], nhom=v.get('nhom', '')[:40], mo_ta='' if dt_lam else chu, link=dv.doc_link(v.get('link')), tu=v['tu'], han=v['han'], lam_id=lam if v['han'] else None, cung=cung, duyet_id=duyet_id, khach_duyet=True,
                                **(dict(ben='khach', chia=True, dt_lam=dt_lam) if dt_lam else dict(dt_duyet=dt_duyet) if dt_duyet else {})))
    sua = {}
    if tt == dv.XONG:
        sua = dict(tt=tt, xong_luc=f"{min(v['han'], nay)}T17:00:00" if v['han'] else '', **({'lam_id': lam} if lam else {}))
    elif tt == dv.KHACH:
        sua = dict(tt=tt, duyet_luc=bay_gio())
    elif tt == dv.HP:
        sua = dict(tt=tt, gui_luc=bay_gio(), lan=1)
    elif can_sua:
        sua = dict(tra=loi_sua(v))
    if y(v.get('tt', '')) == 'hoan' and tt == dv.LAM:
        sua['hoan'] = 'Bảng cũ ghi hoãn hoặc dừng'
    if sua:
        dv._ghi(db, i, sua)
    cha = db.execute('SELECT id,cha_id FROM dv_hm WHERE bo=0 AND id<>? AND bo_dau(ten)=bo_dau(?) ORDER BY id LIMIT 1', (i, v.get('cha', '')[:160])).fetchone() if v.get('cha') else None
    if v.get('cha') and not cha:
        dv.ghi_buoc(db, i, x.user['id'], 'Việc cha trên bảng cũ', v['cha'][:300])
    dv_vai.ghi(db, x.user, i, dict(ho_tro=ho_tro[:dv_vai.HO_TRO], gs=(u['gs'] or [None])[0], **({'dt_cung': khach[:bk.TOI_DA]} if khach else {}), **({'cha_id': cha[0] if len(dv_vai.to_tien(db, cha[0])) < dv_vai.TANG else cha[1]} if cha else {})))
    if dt_lam and chu:
        dv.ghi_buoc(db, i, x.user['id'], 'Ghi chú trên bảng cũ, khách không thấy', chu)
    dv.ghi_buoc(db, i, x.user['id'], 'Nhập từ bảng cũ', ', '.join(t for t in (v.get('tt'), v.get('tt_duyet'), f'người phụ trách: {ten.nguoi([lam])}, chưa giao vì chưa có hạn' if chua else '') if t))
    return int(chua)


def tt_bai(v, ngay):
    tt, sua = suy_buoc(['lam', 'lam', 'lam', 'duyet', 'lam', 'xong'], v)
    return dv_bai.VIET if sua or tt == dv_bai.THIET else dv_bai.CHO if tt == dv_bai.LICH and not ngay else tt, sua


def vai_khach(vai, ai):
    """{vai: [mã]} phía khách của bài, mục sản xuất. Tên vai ở cột dt khác tên cột bảng cũ duy nhất ở viet."""
    return {v: ds[:bk.TOI_DA] for v in vai if (ds := ai.k['lam' if v == 'viet' else v])}


def bai(x, _bang, v, ai, ten):
    lam, (tt, sua) = (ai.u['lam'] or [None])[0], tt_bai(v, v['ngay'])
    k = bo_dau_cau(v.get('kenh', ''))
    kenh = next((ma for chu, ma in KENH if chu in k), 'khac')
    duyet_id, dt = duyet(x.db, ai.u['duyet'], [lam]), vai_khach(bk.VAI_BAI, ai)
    them = sot(ai, ten, {'lam': {lam}, 'duyet': {duyet_id}}, {'lam': dt.get('viet', ()), 'duyet': dt.get('duyet', ())})
    d = dict(ten=v['ten'], kenh=kenh, nd=v.get('nd', ''), thiet_ke=dv.doc_link(v.get('thiet_ke')), link=dv.doc_link(v.get('link')), ghi_chu=ghi_chu(v, *them, f"Kênh trên bảng cũ: {v['kenh']}" if v.get('kenh') else '')[:2000], viet_id=lam, duyet_id=duyet_id, dt=json.dumps(dt), ngay=v['ngay'], tt=tt,
             dang_ngay=min(v['ngay'] or hom_nay(), hom_nay()) if tt == dv_bai.DANG else '', tra=loi_sua(v) if sua else '', gui_luc=bay_gio() if tt == dv_bai.CHO else '')
    M.nk(x.db, 'bai', M.ghi(x.db, 'bai', None, d, x.user['id']), x.user['id'], 'Nhập từ bảng cũ', ', '.join(v[m] for m in ('tt', 'tt_duyet') if v.get(m)))
    return 0


def tt_kt(v):
    """Chỉ chữ ghi rõ công khai, nội bộ mới được nhận. Chữ khác, hay công khai mà chưa có link, thì để chờ xác nhận."""
    s = bo_dau_cau(v.get('tt', ''))
    return 'noi_bo' if re.search(r'noi bo|^khong\b|chua cong khai', s) else 'cong_khai' if s in ('co', 'cong khai', 'dung cong khai', 'duoc dung cong khai', 'duoc dung') and v.get('link') else 'cho'


def kt(x, _bang, v, ai, ten):
    tt = tt_kt(v)
    dv_tl_kt.luu(x, dict(ten=v['ten'], nhom=v.get('nhom', '')[:80], link=v.get('link'), phien_ban=v.get('phien_ban', '')[:40], ngay=v['ngay'], tt=tt, ghi_chu=ghi_chu(v, *sot(ai, ten, {}), f"Phạm vi dùng trên bảng cũ: {v['tt']}" if v.get('tt') and tt == 'cho' else '')))
    return 0


def tt_sx(bang, v):
    tt, sua = suy_buoc([b[1] for b in dv_sx.LOAI[bang]['buoc']], v)
    return max(tt, 2) if v.get('o_hien_truong_tt') == 'Đã thu thập' and not v.get('tt') else tt, sua  # chưa ai xác nhận được dùng công khai: để ở Chờ kiểm


def sx(x, bang, v, ai, ten):
    L, (tt, sua) = dv_sx.LOAI[bang], tt_sx(bang, v)
    kieu, lam = L['buoc'][tt][1], {k: (ai.u[k[:-3]] or [None])[0] for k in L['nguoi']}
    duyet_id, dt, luc = duyet(x.db, ai.u['duyet'], lam.values()), vai_khach(bk.vai_sx(L), ai), bay_gio()
    them = sot(ai, ten, {k[:-3]: {i} for k, i in lam.items()} | {'duyet': {duyet_id}}, dt)
    nd = dv_sx.doc_nd(bang, {k[2:]: t[:300] if not any(c[0] == k[2:] and c[2] == 'dai' for c in L['cot']) and not la_link(bang, k[2:]) else t for k, t in v.items() if k[:2] == 'o_'})
    i = chen(x.db, 'dv_sx', dict(loai=bang, ten=v['ten'], tt=tt, xong=int(kieu == 'xong'), nd=json.dumps(nd, ensure_ascii=False), ghi_chu=ghi_chu(v, *them), **lam, duyet_id=duyet_id, dt=json.dumps(dt), tu=v['tu'], han=v['han'], ngay=v['ngay'],
                                 xong_ngay=min(v['xong_ngay'] or v['ngay'] or v['han'] or hom_nay(), hom_nay()) if kieu == 'xong' else '', tra=loi_sua(v) if sua else '', gui_luc=luc if kieu == 'duyet' else '', boi=x.user['id'], created=luc, updated=luc))
    M.nk(x.db, 'sx', i, x.user['id'], 'Nhập từ bảng cũ', ', '.join(v[m] for m in ('tt', 'tt_kb', 'tt_sp', 'tt_duyet') if v.get(m)))
    return 0


def cua(bang):
    return {'hm': hm, 'bai': bai, 'kt': kt}.get(bang, sx)
