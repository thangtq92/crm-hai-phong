"""Thông báo tới từng tài khoản. Nơi khác chỉ cần gọi bao(loai, [id tài khoản], tiêu đề, ...); gọi SAU khi ra khỏi ghi() của mình.

Tin không ghi tên, số điện thoại khách, không ghi số tiền lương. Hỏng phần này thì việc chính vẫn chạy: bao() và xong() nuốt lỗi, chỉ ghi sổ lỗi.
Thêm loại mới: thêm một dòng vào LOAI, thêm luật "ai nhận được" vào nhan_duoc(), rồi gọi bao(). Cách nhận, luật chung, chuông tự có."""
import datetime as dt
import json
import logging
import os
import re
import sqlite3
import threading
import time

from . import cai_dat_ht, nen
from .nen import Loi, bay_gio, chen, chuoi, ghi, lui_ngay, nhat_ky, one, route, rows, so_nguyen

NHIP = float(os.environ.get('HP_TB_NHIP') or 60)
MUC = ('gap', 'lam', 'biet')
# khóa: (nhóm, tên, giải thích, icon, màu, mức, ai nhận, bắt buộc: 0 tùy, 1 bắt buộc nhưng Chủ đổi được, 2 luôn bắt buộc)
LOAI = {
    # Tin của dự án: dự án tính, tin_du_an.py đưa vào chuông
    'khach_moi': ('Khách và đơn', 'Khách mới được chia cho bạn', 'Gộp nếu nhận nhiều khách cùng lúc', 'khach', 'xanh', 'lam', 'Sale được chia khách', 0),
    'toi_gio': ('Khách và đơn', 'Tới giờ gọi, việc quá hạn', 'Nhắc trước 10 phút theo giờ hẹn, và một tin đầu ngày', 'goi', 'vang', 'lam', 'Người giữ việc', 0),
    'don_vuong': ('Khách và đơn', 'Đơn giao lỗi, đang chuyển hoàn', 'Gọi cứu đơn càng sớm càng tốt', 'lui', 'do', 'gap', 'Sale của khách, quản lý dự án', 0),
    'khong_sang': ('Khách và đơn', 'Đơn chưa sang được POS Cake', 'POS Cake hoặc hãng vận chuyển báo lỗi', 'canh', 'do', 'gap', 'Người lên đơn', 0),
    'chua_nhan': ('Khách và đơn', 'Khách chưa có ai nhận', 'Khách mới chờ quá 30 phút', 'khach', 'vang', 'lam', 'Người có quyền chia khách', 0),
    'phieu_cham': ('Khách và đơn', 'Có phiếu chấm cuộc gọi mới', '', 'diem', 'xanh', 'biet', 'Sale được chấm', 0),
    'camp': ('Quảng cáo', 'Camp nên tắt, camp đừng tắt vội', 'Tính lại mỗi khi có số mới', 'canh', 'do', 'gap', 'Người có quyền Tăng, tắt, lên camp', 0),
    'khoa_fb': ('Quảng cáo', 'Khóa Facebook hỏng, chạm giới hạn', 'Số quảng cáo ngừng cập nhật', 'khoa', 'do', 'gap', 'Người chạy quảng cáo, Chủ hệ thống', 0),
    'nhan_ban': ('Quảng cáo', 'Nhân bản, lên camp xong hoặc hỏng', '', 'loa', 'xanh', 'biet', 'Người bấm lệnh', 0),
    'viec_moi': ('Việc được giao', 'Có việc mới giao cho bạn', 'Cả khi việc đổi hạn', 'viec', 'xanh', 'lam', 'Người được giao', 0),
    'viec_han': ('Việc được giao', 'Việc sắp tới hạn, trễ hạn', 'Một tin mỗi sáng ngày làm việc', 'dong_ho', 'vang', 'lam', 'Người được giao', 0),
    'viec_kq': ('Việc được giao', 'Việc được duyệt, bị trả lại, bị hủy', '', 'xong', 'tot', 'lam', 'Người được giao', 0),
    'viec_duyet': ('Việc được giao', 'Có việc chờ bạn duyệt', '', 'viec', 'vang', 'lam', 'Người giao việc, quản lý trực tiếp', 0),
    'nhac_ca': ('Nhân sự', 'Nhắc bắt đầu, kết thúc làm việc', 'Chỉ nhắc ngày bạn phải đi làm', 'dong_ho', 'vang', 'lam', 'Người phải chấm công', 0),
    'don_kq': ('Nhân sự', 'Đơn từ của bạn được duyệt hoặc từ chối', '', 'xong', 'tot', 'biet', 'Người gửi đơn', 0),
    'don_cho': ('Nhân sự', 'Có đơn từ chờ bạn duyệt', '', 'lich', 'vang', 'lam', 'Quản lý trực tiếp, Quản trị nhân sự', 0),
    'phieu_luong': ('Nhân sự', 'Có phiếu lương mới', 'Không ghi số tiền trong thông báo', 'tien', 'tot', 'biet', 'Người có tên trong bảng lương', 0),
    'luong_cho': ('Nhân sự', 'Bảng lương chờ duyệt hoặc bị trả lại', '', 'tien', 'vang', 'lam', 'Giám đốc, Kế toán, Chủ hệ thống', 0),
    'hop_dong': ('Nhân sự', 'Hợp đồng, thử việc sắp hết hạn', 'Chỉ báo khi có người mới tới hạn', 'canh', 'vang', 'lam', 'Quản trị nhân sự, Chủ hệ thống', 0),
    'tom_tat': ('Tổng kết', 'Tóm tắt buổi sáng', 'Doanh số, đơn và việc còn lại của ngày làm trước', 'bieudo', 'xanh', 'biet', 'Quản lý dự án, Ban lãnh đạo, Chủ hệ thống', 0),
    'pos_dung': ('Hệ thống', 'Đồng bộ POS Cake bị dừng', 'Quá 30 phút không lấy được đơn', 'lap', 'do', 'gap', 'Người giữ kết nối, Chủ hệ thống', 0),
    'cong_ty': ('Hệ thống', 'Thông báo của công ty', 'Do quản trị gửi', 'loa', 'tia', 'lam', 'Người được chọn khi gửi', 2),
    'may_la': ('Hệ thống', 'Tài khoản đăng nhập ở máy lạ', '', 'khoa', 'do', 'gap', 'Chính người đó', 2),
    'he_thong': ('Hệ thống', 'Web dừng, sao lưu hỏng, máy chủ quá tải, lỗi mới', '', 'may', 'do', 'gap', 'Chủ hệ thống', 2),
}
SCHEMA = """
-- khoa: chống báo hai lần cùng một việc. gop: tin chưa đọc cùng gop trong ít phút thì cộng dồn vào so. xac_nhan=1: phải bấm Đã đọc
CREATE TABLE IF NOT EXISTS tb_tin(
  id INTEGER PRIMARY KEY, tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), loai TEXT NOT NULL, muc TEXT NOT NULL, tieu TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '',
  duong TEXT NOT NULL DEFAULT '', nut TEXT NOT NULL DEFAULT '', noi TEXT NOT NULL DEFAULT '', gop TEXT NOT NULL DEFAULT '', khoa TEXT, so INTEGER NOT NULL DEFAULT 1,
  luc TEXT NOT NULL, doc TEXT NOT NULL DEFAULT '', xac_nhan INTEGER NOT NULL DEFAULT 0, ban_tin_id INTEGER);
CREATE INDEX IF NOT EXISTS tb_nguoi ON tb_tin(tai_khoan_id, luc);
CREATE INDEX IF NOT EXISTS tb_chua ON tb_tin(tai_khoan_id) WHERE doc='';
CREATE UNIQUE INDEX IF NOT EXISTS tb_khoa ON tb_tin(tai_khoan_id, khoa) WHERE khoa IS NOT NULL;
CREATE INDEX IF NOT EXISTS tb_ban ON tb_tin(ban_tin_id) WHERE ban_tin_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS tb_tat(tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), loai TEXT NOT NULL, PRIMARY KEY(tai_khoan_id, loai)) WITHOUT ROWID;
-- gui_luc rỗng: đang hẹn giờ. pham_vi, chon: để tính lại người nhận đúng lúc gửi
CREATE TABLE IF NOT EXISTS tb_ban_tin(
  id INTEGER PRIMARY KEY, nguoi_gui INTEGER NOT NULL, pham_vi TEXT NOT NULL, chon TEXT NOT NULL, cho TEXT NOT NULL, tieu TEXT NOT NULL, nd TEXT NOT NULL, link TEXT NOT NULL,
  xac_nhan INTEGER NOT NULL, tao TEXT NOT NULL, hen TEXT NOT NULL, gui_luc TEXT NOT NULL DEFAULT '', nhac_luc TEXT NOT NULL DEFAULT '', bo INTEGER NOT NULL DEFAULT 0);
"""


def khoi_tao():
    from . import tin_du_an
    nen.db().executescript(SCHEMA)
    tin_du_an.khoi_tao()


# ---------- Luật ----------
def luat():
    """{loại: {muc, bat, bat_buoc}} sau khi ghép phần Chủ hệ thống đã đổi."""
    doi = cai_dat_ht.lay()['luat']
    kq = {}
    for k, v in LOAI.items():
        r = {'muc': v[5], 'bat': True, 'bat_buoc': v[7] > 0} | doi.get(k, {})
        kq[k] = r | ({'bat': True, 'bat_buoc': True} if v[7] == 2 else {})
    return kq


def nhan_duoc(u):
    """Các loại có thể tới tài khoản này, để màn Cách nhận không bày loại chẳng bao giờ có."""
    from . import ns_nen as N
    from . import tin_du_an
    n, vai, da = N.cua(u), u['vai_he_thong'], tin_du_an.nhan_duoc(u['id'])
    if vai == 'chu' and nen.db().execute('SELECT 1 FROM tb_du_an').fetchone():
        da |= {'pos_dung'} | ({'khoa_fb'} if nen.db().execute("SELECT 1 FROM tb_du_an WHERE nhan LIKE '%khoa_fb%'").fetchone() else set())
    if vai in ('chu', 'lanh_dao') and nen.db().execute('SELECT 1 FROM du_an WHERE bat=1').fetchone():
        da.add('tom_tat')
    kq = [k for k in LOAI if k in da] + ['viec_moi', 'viec_han', 'viec_kq']
    if vai in ('chu', 'lanh_dao') or n and N.cap_duoi(n['id']):
        kq.append('viec_duyet')
    if n and n['cham']:
        kq.append('nhac_ca')
    if n:
        kq.append('don_kq')
    if N.la_hr(u) or n and N.cap_duoi(n['id']):
        kq.append('don_cho')
    if n:
        kq.append('phieu_luong')
    if vai in ('chu', 'lanh_dao', 'ke_toan'):
        kq.append('luong_cho')
    if N.la_hr(u):
        kq.append('hop_dong')
    return kq + ['cong_ty', 'may_la'] + (['he_thong'] if vai == 'chu' else [])


# ---------- Phát tin ----------
def bao(loai, ai, tieu, nd='', duong='', nut='', noi='', gop='', nhieu='', khoa=None, xac_nhan=False, ban_tin=None, cong=1, giu_nd=False):
    """Báo cho các tài khoản `ai`. gop + nhieu ('{n} đơn từ chờ duyệt'): cộng dồn với tin chưa đọc cùng gop, mỗi lần thêm `cong`; giu_nd: gộp rồi vẫn giữ nội dung. khoa: mỗi người chỉ nhận một lần.
    duong: 'don-tu?tab=duyet' (màn Trung tâm), '/msmile/#don' hoặc https://. Trả số người nhận. Không bao giờ ném lỗi."""
    try:
        return _bao(loai, ai, tieu, nd, duong, nut, noi, gop, nhieu, khoa, xac_nhan, ban_tin, cong, giu_nd)
    except Exception:  # noqa: BLE001 - thông báo hỏng không được làm hỏng việc chính
        logging.exception('Không gửi được thông báo %s', loai)
        return 0


def _bao(loai, ai, tieu, nd, duong, nut, noi, gop, nhieu, khoa, xac_nhan, ban_tin, cong, giu_nd):
    r, ai = luat()[loai], sorted({int(i) for i in ai if i})
    if not r['bat'] or not ai:
        return 0
    so = 0
    with ghi() as d:
        o = ','.join('?' * len(ai))
        con = [i[0] for i in d.execute(f'SELECT id FROM tai_khoan WHERE hoat_dong=1 AND id IN({o})', ai)]
        tat = set() if r['bat_buoc'] else {i[0] for i in d.execute(f'SELECT tai_khoan_id FROM tb_tat WHERE loai=? AND tai_khoan_id IN({o})', (loai, *ai))}
        tu = (dt.datetime.now() - dt.timedelta(minutes=cai_dat_ht.lay()['gop'])).isoformat(timespec='seconds')
        for i in con:
            if i in tat:
                continue
            cu = gop and d.execute("SELECT id,so FROM tb_tin WHERE tai_khoan_id=? AND doc='' AND gop=? AND luc>=? ORDER BY id DESC LIMIT 1", (i, gop, tu)).fetchone()
            if cu:
                d.execute('UPDATE tb_tin SET so=so+?,tieu=?,nd=?,luc=? WHERE id=?', (cong, (nhieu or tieu).replace('{n}', str(cu['so'] + cong)), '' if nhieu and not giu_nd else nd, bay_gio(), cu['id']))
                so += 1
                continue
            so += d.execute("""INSERT OR IGNORE INTO tb_tin(tai_khoan_id,loai,muc,tieu,nd,duong,nut,noi,gop,khoa,luc,xac_nhan,ban_tin_id,so) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (i, loai, r['muc'], tieu[:200], nd[:2000], duong[:500], nut[:40], noi[:60], gop, khoa, bay_gio(), int(xac_nhan), ban_tin, cong)).rowcount
    return so


def xong(ai, loai='', khoa=''):
    """Việc đã làm rồi thì tin nhắc việc đó tự thành đã đọc."""
    try:
        for i in ai:
            nen.db().execute(f"UPDATE tb_tin SET doc=? WHERE tai_khoan_id=? AND doc='' AND {'khoa' if khoa else 'loai'}=?", (bay_gio(), i, khoa or loai))
    except Exception:  # noqa: BLE001
        logging.exception('Không đánh dấu được thông báo đã xong')


def vai(*v):
    """Id các tài khoản đang hoạt động giữ một trong các vai hệ thống này."""
    return [r[0] for r in nen.db().execute(f"SELECT id FROM tai_khoan WHERE hoat_dong=1 AND vai_he_thong IN({','.join('?' * len(v))})", v)]


# ---------- Chuông, Thông báo của tôi ----------
COT = 'id,loai,muc,tieu,nd,duong,nut,noi,luc,doc,xac_nhan'


@route('GET', '/tt/api/tb/dem')
def dem(x):
    """Chuông hỏi mỗi phút nên giữ thật nhẹ. moi: tin mới nhất chưa đọc, để trình duyệt biết có tin vừa tới."""
    r = x.db.execute("SELECT COUNT(*),COALESCE(SUM(muc='gap'),0) FROM tb_tin WHERE tai_khoan_id=? AND doc=''", (x.user['id'],)).fetchone()
    moi = one(x.db.execute(f"SELECT {COT} FROM tb_tin WHERE tai_khoan_id=? AND doc='' ORDER BY luc DESC,id DESC LIMIT 1", (x.user['id'],))) if r[0] else None
    return {'chua': r[0], 'gap': r[1], 'moi': moi}


def trang(q):
    moi, t = str(q.get('moi') or 10), str(q.get('trang') or 1)
    return int(moi) if moi in ('10', '20', '50', '100') else 10, int(t) if t.isascii() and t.isdigit() and 0 < len(t) < 7 and int(t) else 1


@route('GET', '/tt/api/tb')
def ds_tin(x):
    """Chưa đọc lên trước, trong đó việc gấp lên đầu; còn lại theo giờ."""
    dk, (moi, t) = 'tai_khoan_id=?' + (" AND doc=''" if x.q.get('loc') == 'chua' else ''), trang(x.q)
    tong = x.db.execute(f'SELECT COUNT(*) FROM tb_tin WHERE {dk}', (x.user['id'],)).fetchone()[0]
    ds = rows(x.db.execute(f"""SELECT {COT} FROM tb_tin WHERE {dk} ORDER BY doc<>'',CASE WHEN doc<>'' THEN 0 WHEN muc='gap' THEN 0 WHEN muc='lam' THEN 1 ELSE 2 END,luc DESC,id DESC LIMIT ? OFFSET ?""",
                           (x.user['id'], moi, (t - 1) * moi)))
    for i in ds:
        i['icon'], i['mau'] = (LOAI.get(i['loai']) or LOAI['cong_ty'])[3:5]
    return {'ds': ds, 'tong': tong, **dem(x)}


@route('POST', '/tt/api/tb/doc')
def doc(x):
    """{het: true}: đọc hết, trừ tin cần xác nhận. {id}: một tin; tin cần xác nhận thì phải kèm xac_nhan: true."""
    b, uid = x.body, x.user['id']
    if b.get('het') is True:
        x.db.execute("UPDATE tb_tin SET doc=? WHERE tai_khoan_id=? AND doc='' AND xac_nhan=0", (bay_gio(), uid))
    else:
        x.db.execute("UPDATE tb_tin SET doc=? WHERE id=? AND tai_khoan_id=? AND doc=''" + ('' if b.get('xac_nhan') is True else ' AND xac_nhan=0'), (bay_gio(), so_nguyen(b.get('id'), 'Thông báo'), uid))
    return dem(x)


@route('GET', '/tt/api/tb/cach')
def cach(x):
    l, tat = luat(), {r[0] for r in x.db.execute('SELECT loai FROM tb_tat WHERE tai_khoan_id=?', (x.user['id'],))}
    return {'ds': [_mo_ta(k) | {'muc': l[k]['muc'], 'bat_buoc': l[k]['bat_buoc'], 'bat': l[k]['bat_buoc'] or k not in tat} for k in nhan_duoc(x.user) if l[k]['bat']]}


def _mo_ta(k):
    v = LOAI[k]
    return {'loai': k, 'nhom': v[0], 'ten': v[1], 'mo': v[2], 'icon': v[3], 'mau': v[4], 'ai': v[6]}


@route('POST', '/tt/api/tb/cach')
def dat_cach(x):
    k, bat = x.body.get('loai'), x.body.get('bat')
    if not isinstance(k, str) or k not in LOAI or not isinstance(bat, bool):
        raise Loi('Loại thông báo chưa đúng')
    if luat()[k]['bat_buoc'] and not bat:
        raise Loi('Loại này bắt buộc nhận, không tắt được')
    x.db.execute('DELETE FROM tb_tat WHERE tai_khoan_id=? AND loai=?' if bat else 'INSERT OR IGNORE INTO tb_tat VALUES(?,?)', (x.user['id'], k))


# ---------- Luật chung cho cả công ty (Cài đặt hệ thống) ----------
@route('GET', '/tt/api/tb/luat', vai=('chu',))
def xem_luat(x):
    c = cai_dat_ht.lay()
    return {'ds': [_mo_ta(k) | r | {'khoa': LOAI[k][7] == 2} for k, r in luat().items()], 'gop': c['gop'], 'giu': c['giu']}


@route('POST', '/tt/api/tb/luat', vai=('chu',))
def dat_luat(x):
    k, b = x.body.get('loai'), x.body
    if not isinstance(k, str) or k not in LOAI:
        raise Loi('Loại thông báo chưa đúng')
    o = {i: b[i] for i in ('muc', 'bat', 'bat_buoc') if i in b}
    if not o or o.get('muc', 'gap') not in MUC or any(not isinstance(o.get(i, True), bool) for i in ('bat', 'bat_buoc')):
        raise Loi('Luật thông báo chưa đúng')
    if LOAI[k][7] == 2 and ('bat' in o or 'bat_buoc' in o):
        raise Loi('Loại này luôn bật và bắt buộc')
    cai_dat_ht.dat('luat', {**(cu := cai_dat_ht.lay()['luat']), k: {**cu.get(k, {}), **o}})
    ten = {'gap': 'Gấp', 'lam': 'Cần làm', 'biet': 'Để biết'}
    nhat_ky(x.user['id'], cai_dat_ht.VIEC, f"Thông báo “{LOAI[k][1]}”: " + ', '.join(
        f"mức {ten[v]}" if i == 'muc' else ('bật' if v else 'tắt') if i == 'bat' else 'bắt buộc' if v else 'không bắt buộc' for i, v in o.items()))


# ---------- Gửi thông báo ----------
GUI = ('nhan_su', 'lanh_dao')  # Chủ hệ thống luôn được
PHAM_VI = {'cong-ty': 'Cả công ty', 'du-an': 'Dự án', 'phong': 'Phòng', 'nguoi': ''}


def _noi_nhan():
    """Những nhóm chọn được: dự án, phòng, người; kèm id tài khoản của từng nhóm."""
    from . import ns_nen as N
    d = nen.db()
    tk = rows(d.execute('SELECT id,ten,anh,gioi,vai_he_thong FROM tai_khoan WHERE hoat_dong=1 ORDER BY ten'))
    co = {t['id'] for t in tk}
    da = {}
    for ma, i in d.execute('SELECT d.ma,v.tai_khoan_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.mo=1 AND v.nguoi_id IS NOT NULL AND d.bat=1'):
        da.setdefault(ma, []).append(i)
    ph = {}
    # UNION bỏ dòng trùng: người vừa thuộc phòng chính vừa kiêm nhiệm cùng phòng chỉ có một tên
    for p, i in N.db().execute("""SELECT phong_id,tai_khoan_id FROM nhan_vien WHERE nghi_viec=0 AND tai_khoan_id IS NOT NULL AND phong_id IS NOT NULL
        UNION SELECT k.phong_id,n.tai_khoan_id FROM kiem_nhiem k JOIN nhan_vien n ON n.id=k.nv_id WHERE n.nghi_viec=0 AND n.tai_khoan_id IS NOT NULL AND k.tu<=? AND (k.den='' OR k.den>=?)""", (N.nay(), N.nay())):
        ph.setdefault(p, []).append(i)
    return {'du-an': [{'id': m['ma'], 'ten': m['ten'], 'ai': [i for i in da.get(m['ma'], []) if i in co]} for m in rows(d.execute('SELECT ma,ten FROM du_an WHERE bat=1 ORDER BY thu_tu,id'))],
            'phong': [{'id': p['id'], 'ten': p['ten'], 'ai': [i for i in ph.get(p['id'], []) if i in co]} for p in rows(N.db().execute('SELECT id,ten FROM phong WHERE an=0 ORDER BY thu_tu,ten'))],
            'nguoi': [{'id': t['id'], 'ten': t['ten'], 'ai': [t['id']], 'anh': t['anh'], 'gioi': t['gioi']} for t in tk], 'cong-ty': [t['id'] for t in tk]}


def _nguoi_nhan(pham_vi, chon, gui):
    """(id người nhận, câu tả nơi nhận). Người gửi không tự nhận."""
    n = _noi_nhan()
    if pham_vi == 'cong-ty':
        return [i for i in n['cong-ty'] if i != gui], PHAM_VI[pham_vi]
    co = [m for m in n[pham_vi] if m['id'] in chon]
    ten = ', '.join(m['ten'] for m in co[:3]) + (f' và {len(co) - 3} nơi khác' if len(co) > 3 and pham_vi != 'nguoi' else f' và {len(co) - 3} người khác' if len(co) > 3 else '')
    return sorted({i for m in co for i in m['ai'] if i != gui}), f'{PHAM_VI[pham_vi]} {ten}'.strip()


def _phat(b):
    """Gửi một bản tin đã lưu. Đánh dấu trước khi phát để hai vòng cùng chạy không gửi đôi."""
    if not nen.db().execute("UPDATE tb_ban_tin SET gui_luc=? WHERE id=? AND gui_luc='' AND bo=0", (bay_gio(), b['id'])).rowcount:
        return 0
    ai, _ = _nguoi_nhan(b['pham_vi'], json.loads(b['chon']), b['nguoi_gui'])
    return bao('cong_ty', ai, b['tieu'], b['nd'], b['link'], 'Mở link' if b['link'] else '', 'Công ty', xac_nhan=b['xac_nhan'], ban_tin=b['id'])


def _link(v):
    v = chuoi(v, 500)
    if v and not re.fullmatch(r'(https?://[^\s<>"]+|/(?!/)[^\s<>"\\]*)', v):
        raise Loi('Link phải bắt đầu bằng https://')
    return v


@route('GET', '/tt/api/gui-tb', vai=GUI)
def xem_gui(x):
    moi, t = trang(x.q)
    dk, ts = ('', ()) if x.la('chu') else ('AND b.nguoi_gui=?', (x.user['id'],))
    tong = x.db.execute(f'SELECT COUNT(*) FROM tb_ban_tin b WHERE bo=0 {dk}', ts).fetchone()[0]
    ds = rows(x.db.execute(f"""SELECT b.id,b.tieu,b.cho,b.hen,b.gui_luc,b.nhac_luc,b.xac_nhan,t.ten nguoi_gui,(SELECT COUNT(*) FROM tb_tin i WHERE i.ban_tin_id=b.id) tong,
        (SELECT COUNT(*) FROM tb_tin i WHERE i.ban_tin_id=b.id AND i.doc<>'') da_doc FROM tb_ban_tin b LEFT JOIN tai_khoan t ON t.id=b.nguoi_gui WHERE b.bo=0 {dk}
        ORDER BY b.gui_luc<>'',CASE WHEN b.gui_luc='' THEN b.hen END,b.id DESC LIMIT ? OFFSET ?""", (*ts, moi, (t - 1) * moi)))
    n = _noi_nhan()
    return {'ds': ds, 'tong': tong, 'toi': x.user['id'], 'chon': {k: n[k] for k in ('du-an', 'phong', 'nguoi')}, 'cong_ty': len([i for i in n['cong-ty'] if i != x.user['id']]), 'gio': bay_gio()[:16]}


@route('POST', '/tt/api/gui-tb', vai=GUI)
def gui(x):
    """{pham_vi, chon: [...], tieu, nd, link, xac_nhan, hen: '' hoặc 'YYYY-MM-DDTHH:MM', thu: true = chỉ gửi cho mình}"""
    b = x.body
    pv, chon, tieu, nd, link, xn, hen = b.get('pham_vi'), b.get('chon') or [], chuoi(b.get('tieu'), 120), chuoi(b.get('nd'), 1000), _link(b.get('link')), b.get('xac_nhan') is True, str(b.get('hen') or '')
    if len(tieu) < 3:
        raise Loi('Nhập tiêu đề thông báo')
    if b.get('thu') is True:
        bao('cong_ty', [x.user['id']], tieu, nd, link, 'Mở link' if link else '', 'Gửi thử', xac_nhan=xn)
        return {'nguoi': 1}
    if pv not in PHAM_VI or not isinstance(chon, list) or len(chon) > 500 or any(not isinstance(i, (str, int)) for i in chon):
        raise Loi('Chọn nơi nhận')
    ai, cho = _nguoi_nhan(pv, chon, x.user['id'])
    if not ai:
        raise Loi('Chưa có ai ở nơi nhận này' if chon or pv == 'cong-ty' else 'Chọn ít nhất một nơi nhận')
    if hen:
        try:
            m = dt.datetime.strptime(hen, '%Y-%m-%dT%H:%M')
        except ValueError:
            raise Loi('Giờ hẹn chưa đúng') from None
        if not dt.datetime.now() < m < dt.datetime.now() + dt.timedelta(days=365):
            raise Loi('Giờ hẹn phải sau lúc này và trong một năm tới')
    o = dict(nguoi_gui=x.user['id'], pham_vi=pv, chon=json.dumps(chon, ensure_ascii=False), cho=cho, tieu=tieu, nd=nd, link=link, xac_nhan=int(xn), tao=bay_gio(), hen=hen)
    # Bấm đúp: cùng người, cùng nội dung trong một phút thì coi là một
    with ghi() as d:
        if d.execute('SELECT 1 FROM tb_ban_tin WHERE nguoi_gui=? AND tieu=? AND nd=? AND chon=? AND pham_vi=? AND bo=0 AND tao>?',
                     (o['nguoi_gui'], tieu, nd, o['chon'], pv, (dt.datetime.now() - dt.timedelta(seconds=60)).isoformat(timespec='seconds'))).fetchone():
            raise Loi('Bạn vừa gửi đúng thông báo này', 409)
        o['id'] = chen(d, 'tb_ban_tin', o)
    if not hen:
        _phat(o)
    nhat_ky(x.user['id'], 'Hẹn gửi thông báo' if hen else 'Gửi thông báo', f"{tieu}. {cho}, {len(ai)} người" + (f", lúc {hen[11:]} {hen[8:10]}/{hen[5:7]}" if hen else ''))
    return {'nguoi': len(ai)}


def _ban_tin(x):
    b = one(x.db.execute('SELECT * FROM tb_ban_tin WHERE id=? AND bo=0', (so_nguyen(x.body.get('id') or x.q.get('id'), 'Thông báo'),)))
    if not b or not x.la('chu') and b['nguoi_gui'] != x.user['id']:
        raise Loi('Không tìm thấy thông báo này', 404)
    return b


@route('GET', '/tt/api/gui-tb/ai', vai=GUI)
def ai_doc(x):
    b = _ban_tin(x)
    return {'tieu': b['tieu'], 'nd': b['nd'], 'link': b['link'], 'ds': rows(x.db.execute(
        "SELECT t.ten,t.anh,t.gioi,i.doc FROM tb_tin i JOIN tai_khoan t ON t.id=i.tai_khoan_id WHERE i.ban_tin_id=? ORDER BY i.doc<>'',t.ten", (b['id'],)))}


@route('POST', '/tt/api/gui-tb/nhac', vai=GUI)
def nhac(x):
    """Đưa tin lên đầu chuông của người chưa đọc."""
    b = _ban_tin(x)
    if b['nhac_luc'] > (dt.datetime.now() - dt.timedelta(minutes=10)).isoformat(timespec='seconds'):
        raise Loi('Vừa nhắc rồi, chờ 10 phút nữa hãy nhắc lại')
    with ghi() as d:
        n = d.execute("UPDATE tb_tin SET luc=?,noi='Công ty, nhắc lại' WHERE ban_tin_id=? AND doc=''", (bay_gio(), b['id'])).rowcount
        if n:
            d.execute('UPDATE tb_ban_tin SET nhac_luc=? WHERE id=?', (bay_gio(), b['id']))
    if not n:
        raise Loi('Mọi người đã đọc rồi')
    return {'nguoi': n}


@route('POST', '/tt/api/gui-tb/huy', vai=GUI)
def huy(x):
    b = _ban_tin(x)
    if not x.db.execute("UPDATE tb_ban_tin SET bo=1 WHERE id=? AND gui_luc=''", (b['id'],)).rowcount:
        raise Loi('Thông báo này đã gửi rồi', 409)
    nhat_ky(x.user['id'], 'Hủy thông báo hẹn giờ', b['tieu'])


# ---------- Vòng nền ----------
def _hen_gio():
    for b in rows(nen.db().execute("SELECT * FROM tb_ban_tin WHERE gui_luc='' AND bo=0 AND hen<=?", (bay_gio()[:16],))):
        _phat(b)


def _nhac_ca():
    """Tới giờ làm mà chưa bấm Bắt đầu; quá giờ tan 15 phút mà chưa bấm Kết thúc. Mỗi việc mỗi ngày một lần."""
    if not luat()['nhac_ca']['bat']:
        return
    from . import ns_cham_cong as C
    from . import ns_nen as N
    luc = N.gio()
    for n in rows(N.db().execute('SELECT * FROM nhan_vien WHERE nghi_viec=0 AND cham=1 AND tai_khoan_id IS NOT NULL')):
        viec = C.can_nhac(n, luc)
        if viec == 'vao':
            bao('nhac_ca', [n['tai_khoan_id']], 'Bạn chưa bấm Bắt đầu làm việc', 'Bấm trên máy tính. Nếu nghỉ hoặc đi muộn, gửi đơn để không bị tính vắng.', 'cham-cong', 'Mở chấm công', 'Nhân sự', khoa=f'ca-vao:{luc.date()}')
        elif viec:
            bao('nhac_ca', [n['tai_khoan_id']], 'Bạn chưa bấm Kết thúc làm việc', 'Quên bấm thì ngày công bị thiếu giờ ra.', 'cham-cong', 'Mở chấm công', 'Nhân sự', khoa=f'ca-ra:{viec}')


def _nhac_hop_dong():
    from . import ns_ho_so as H
    from . import ns_nen as N
    hr = vai('chu', 'nhan_su')
    a, b = H._nhac_hd(rows(N.db().execute('SELECT * FROM nhan_vien WHERE nghi_viec=0')), N.nay(), H._hd_cuoi())
    for ds, loai, ten in ((a, 'hd', 'hợp đồng'), (b, 'tv', 'người thử việc')):
        moi = [i for i in ds if i['con'] >= 0]
        if moi:
            # Khóa theo người và ngày hết hạn: có thêm người tới hạn mới báo lại
            bao('hop_dong', hr, f'{len(moi)} {ten} sắp hết hạn', f"Gần nhất ngày {moi[0]['het'][8:]}/{moi[0]['het'][5:7]}.", 'nhan-vien', 'Xem hồ sơ', 'Nhân sự',
                khoa=f'{loai}:' + ','.join(sorted(f"{i['nv']}-{i['het'][2:]}" for i in moi))[:400])


def _soi_he_thong():
    """Lỗi phần mềm mới, mỗi ngày một tin. Chuyện máy chủ, sao lưu do giam_sat.py báo."""
    from . import so_loi
    nay, chu = nen.hom_nay(), vai('chu')
    c = so_loi.mo()
    try:
        n = c.execute("SELECT COUNT(*) FROM su_co WHERE tt IN('moi','tai_phat') AND muc='loi' AND (dau_tien>=? OR tt='tai_phat' AND cuoi>=?)", (nay, nay)).fetchone()[0]
    finally:
        c.close()
    if n:
        bao('he_thong', chu, f'Hôm nay có {n} lỗi phần mềm mới', 'Mở Sổ lỗi để xem lỗi ở màn nào, bao nhiêu người gặp.', 'so-loi', 'Mở Sổ lỗi', 'Hệ thống', khoa=f'loi:{nay}')


def _don():
    with ghi() as d:
        d.execute('DELETE FROM tb_tin WHERE luc<?', (lui_ngay(cai_dat_ht.lay()['giu']),))
        d.execute('DELETE FROM tb_ban_tin WHERE tao<? AND id NOT IN(SELECT ban_tin_id FROM tb_tin WHERE ban_tin_id IS NOT NULL) AND (gui_luc<>\'\' OR bo=1)', (lui_ngay(365),))


def _vong():
    from . import mt_so, tin_du_an, viec_nhac
    lan, ngay = 0, ''
    while True:
        time.sleep(NHIP)
        for viec in (_hen_gio, _nhac_ca, tin_du_an.soi, tin_du_an.sang, viec_nhac.nhac_han):
            _thu(viec)
        if lan % 10 == 4:
            _thu(_soi_he_thong)
            threading.Thread(target=mt_so.nen_chay, daemon=True, name='muc-tieu').start()  # hỏi dự án có thể lâu, không giữ vòng chuông
        if ngay != nen.hom_nay() and (dt.datetime.now().hour >= 8 or NHIP < 10):
            ngay = nen.hom_nay()
            _thu(_nhac_hop_dong)
            _thu(_don)
        lan += 1


def _thu(fn):
    try:
        return fn()
    except (Loi, sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        logging.exception('Vòng thông báo bị lỗi')
        return None


def chay():
    threading.Thread(target=_vong, daemon=True, name='thong-bao').start()
