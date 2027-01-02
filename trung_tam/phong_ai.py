"""Phòng AI trong Hình phòng máy (Sức khỏe hệ thống): một nút gom Sổ yêu cầu, Phòng Claude và Golive. Không có số riêng, lấy đúng số của ba màn đó nên ở đâu cũng khớp.
Chỉ người giao việc cho Claude (so_yeu_cau.duoc_xem) nhận được phần này, vì trong đó có câu yêu cầu."""
import logging
import sqlite3
import threading
import time

from . import goi_thue, lo_trinh, nen, phong_claude as P, pl_luong, so_yeu_cau as S, yc_quyet
from .nen import bay_gio

GIU = 10  # giây dùng lại số đã gom, hình hỏi 5 giây một lần
SO_VIEC, SO_TIN, DAI = 6, 12, 160
XEP = ('moi', 'vuong', 'dang', 'gui', 'cho_len', 'hang', 'cho_ban')  # thứ tự hiện trong thẻ: việc cần bấm duyệt trước, rồi việc đang chạy, việc chờ
MOI = 3  # số việc chờ duyệt tối đa trong thẻ, để còn chỗ cho việc đang chạy
DEN = {'loi': 'nguy', 'cho': 'canh', 'xong': 'xanh', 'ghep': 'xanh'}
_nho, _khoa = {'luc': 0.0, 'dau': None, 'kq': None}, threading.Lock()


def duoc(u):
    return not goi_thue.LA_KHACH and S.duoc_xem(u)


def viec(mo, gap):
    """Các việc chưa xong trong Sổ yêu cầu và Duyệt việc, việc gấp đứng đầu từng nhóm: [{ma, tt, ten_tt, chu, gap, id?, dau?}]. id: có khi duyệt được ngay. dau: có khi là câu đội đang hỏi, phải mở ra đọc rồi trả lời."""
    ds = sorted((d for d in mo if d['tt'] in XEP), key=lambda d: (XEP.index(d['tt']), d['ma'] not in gap))
    cho = [d for d in ds if d['tt'] == 'moi'][:MOI]
    ds = cho + [d for d in ds if d['tt'] != 'moi']
    ds = ds[:SO_VIEC]
    dau = yc_quyet.dau_cua([int(d['ma'][3:]) for d in ds if d['tt'] == 'moi'])
    return [{'ma': d['ma'], 'tt': d['tt'], 'ten_tt': d['ten_tt'], 'chu': d['chu'][:DAI], 'gap': d['ma'] in gap, **({} if d['tt'] != 'moi' or d.get('nv') else {'dau': v} if (v := dau.get(int(d['ma'][3:]))) else {'id': int(d['ma'][3:])})} for d in ds]  # yêu cầu của nhân viên phải mở Sổ yêu cầu đọc đủ mới duyệt


def den(d):
    """Mỗi luồng Claude một hàng đèn, đang chạy đứng trước: tot | nguy | canh | xanh. Claude im lâu thì tắt hết."""
    if d['cu']:
        return []
    song = {p['ma'] for p in d['phien'] if p['tt'] == 'chay'}
    ds = [DEN.get(r['buoc']) or ('tot' if r['phien'] in song else '') for r in d['luong']]
    return sorted((m for m in ds if m), key=('tot', 'nguy', 'canh', 'xanh').index)[:14]


def gom():
    d, mo = P.tong(), pl_luong.gan(lo_trinh._mo())
    c, dem = d['chang'], {t: sum(r['tt'] == t and r['ngan'] != 'bo' for r in mo) for t in XEP}  # bo: đã giao mà không dấu vết ai làm, không đếm là đang làm
    g = c['golive']
    ngoai = [r for r in d['vua'] if r['kieu'] != 'golive'][:SO_TIN]  # bản đã lên thì nhịp chung đã báo
    ten = {p['ma']: p['ten'] for p in d['phien']}
    return {'cu': d['cu'], 'bao_luc': d['bao_luc'], 'lam': d['tom']['dang_lam'], 'phien': d['tom']['phien'], 'hong': d['tom']['hong'], 'den': den(d),
            'moi': c['yeu_cau']['moi'], 'duyet': c['yeu_cau']['duyet'], 'gap': c['yeu_cau']['gap'], 'ban': dem['cho_ban'], 'dang': dem['dang'] + dem['gui'] + dem['vuong'], 'cho_len': dem['cho_len'],
            'kiem': {k: c['kiem'][k] for k in ('dang', 'dat', 'hong')} | {'co': next(s['so'] for s in d['bien']['api'] if s['k'] == 'dang') is not None}, 'golive': g, 'viec': viec(mo, P.viec_gap()),
            'tin': [{'luc': r['luc'], 'loai': 'ai', 'muc': 'nguy' if r['kieu'] == 'loi' else '', 'chu': r['chu'][:DAI], 'noi': 'Yêu cầu mới' if r['kieu'] == 'yeu_cau' else ten.get(r['phien'], 'Claude')} for r in ngoai]}


def tom_tat():
    """Số của Phòng AI, dùng lại trong GIU giây, có việc vừa duyệt hay vừa thêm thì gom lại ngay. Hỏng thì trả None: hình phòng máy không được tắt theo."""
    with _khoa:
        try:
            dau = tuple(nen.db().execute('SELECT COUNT(*),MAX(luc),MAX(doi),MAX(gui),SUM(uu) FROM yc_muc').fetchone())
            if _nho['kq'] is None or dau != _nho['dau'] or time.monotonic() - _nho['luc'] > GIU:
                _nho.update(kq=gom(), dau=dau, luc=time.monotonic())
        except (OSError, sqlite3.Error, KeyError, ValueError, TypeError) as e:
            logging.warning('Chưa gom được số của Phòng AI. %s: %s', type(e).__name__, e)
            _nho['kq'] = None
        return dict(_nho['kq']) if _nho['kq'] else None


def may_chu(so):
    """Phần Phòng Claude cần biết về máy chủ, rút từ nhịp của Sức khỏe hệ thống: {luc, phut, nguoi, canh_bao, muc, noi: [mức từng dự án]}."""
    muc = [n['muc'] for n in so['noi']] + [c['muc'] for c in so['cb']]
    return {'luc': bay_gio(), 'phut': so['phut'], 'nguoi': so['nguoi'], 'canh_bao': len(so['cb']), 'muc': next((m for m in ('nguy', 'canh') if m in muc), 'tot'), 'noi': [n['muc'] for n in so['noi']]}
