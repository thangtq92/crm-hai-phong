"""Cổng đối tác, phần BẤM: người phía khách duyệt, yêu cầu sửa, gửi phần mình làm, trao đổi, gửi và bổ sung yêu cầu. Ai thấy gì, bấm được gì xem dv_cong.py.

Không có gì tự duyệt: khách im lặng thì hạng mục vẫn ở "chờ khách duyệt". Duyệt phải kèm dấu bản đang xem (ban), và lịch sử giữ link của đúng bản đó."""
import json

from . import dich_vu as dv, dv_chia_lai, dv_cong as C, dv_ht as ht, dv_yc
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, hom_nay, nhat_ky, one

NHAN_GIO = 30  # số lời nhắn một người gửi được trong một giờ


def _ghi_nk(db, t, viec, ten):
    nhat_ky(db, None, viec, f"{ten}, {t['ten']} phía khách")


def _bao(db, bang, id_, cot, tieu, ten, duong):
    """Báo cho ai: người giữ việc này; không còn ai thì người quản lý dự án. Trung tâm gửi chuông, phần này không bao giờ trả về trình duyệt của khách."""
    ids = {i for i in db.execute(f"SELECT {','.join(cot)} FROM {bang} WHERE id=?", (id_,)).fetchone() if i}
    con = {r[0] for r in db.execute("SELECT id FROM users WHERE active=1")}
    ql = {r[0] for r in db.execute("SELECT id FROM users WHERE active=1 AND role='quanly'")}
    return {'ai': sorted(ids & con or ql), 'tieu': tieu, 'nd': ten, 'duong': duong}


def buoc(db, t, b):
    """{id, viec: khach_duyet | khach_tra | gui, ban, nd, link}. Duyệt ở đây là bằng chứng: có tên, giờ, đúng bản nào, không cần dán link."""
    h, viec, nd, link = C.lay(db, t, b.get('id')), b.get('viec'), chuoi(b.get('nd'), 2000), dv.doc_link(b.get('link'))
    if viec not in ('khach_duyet', 'khach_tra', 'gui') or viec not in C.nut(t, h):
        raise Loi('Hạng mục đã sang bước khác, hoặc bước này không thuộc phần của bạn. Tải lại để xem', 409)
    if b.get('ban') != C.ban(h):
        raise Loi('Nội dung vừa được cập nhật. Xem lại bản mới rồi hãy bấm', 409)
    du = one(db.execute('SELECT khach_han,tre_khach,khach_lan,lan FROM dv_hm WHERE id=?', (h['id'],)))
    if viec == 'khach_tra' and len(nd) < 5:
        raise Loi('Ghi rõ cần sửa gì để bên làm hiểu đúng')
    if viec == 'gui':
        if not (link or nd):
            raise Loi('Gắn link hoặc ghi vài chữ để bên nhận biết xem ở đâu')
        d, ten = dict(tt=dv.HP, **dv.cap.VE_DAU, lan=du['lan'] + 1, gui_luc=bay_gio(), tra='', vuong='', vuong_luc='', **({'link': link} if link else {})), 'Gửi phần khách làm'
    elif viec == 'khach_duyet':
        d, ten = dict(tt=dv.XONG, khach_ten=t['ten'], khach_ngay=hom_nay(), xong_luc=bay_gio()) | ht.khach_tra_loi(du, False), f'{dv.TEN_KHACH} duyệt trên cổng đối tác'
        link = h['link']
    else:
        d, ten = dict(tt=dv.LAM, tra=nd, tra_kh=1, khach_ten='', khach_ngay='') | ht.khach_tra_loi(du, True), f'{dv.TEN_KHACH} yêu cầu sửa'
    dv._ghi(db, h['id'], d)
    if d['tt'] == dv.XONG:
        dv.dv_ket_qua.duyet(db, h['id'])
    ht.chung(db, h['id'], ten, nd, link, dt_id=t['id'])
    for ham in dv.SAU_XONG if viec == 'khach_duyet' else ():
        ham(db, dv.lay(db, h['id']))
    for ham in dv.SAU_TRA if viec == 'khach_tra' else ():
        ham(db, dv.lay(db, h['id']), None, nd)
    _ghi_nk(db, t, ten, h['ten'])
    # Gửi phần khách làm, và người làm bị trả lại, đã có chuông riêng: dv_noi_bo.tin, trung_tam/viec_dv.py
    tieu, cot = {'khach_duyet': ('Khách vừa duyệt một hạng mục', ('lam_id', 'duyet_id', 'boi')), 'khach_tra': ('Khách yêu cầu sửa một hạng mục', ('duyet_id', 'boi'))}.get(viec, ('', ()))
    return {}, _bao(db, 'dv_hm', h['id'], cot, tieu, h['ten'], f"#ke-hoach?hm={h['id']}") if tieu else None


def loi_nhan(db, t, b):
    h, nd, link = C.lay(db, t, b.get('id')), chuoi(b.get('nd'), 2000), dv.doc_link(b.get('link'))
    if t['vai'] == 'xem':
        raise Loi('Vai của bạn chỉ xem', 403)
    if not nd:
        raise Loi('Chưa nhập nội dung')
    if db.execute("SELECT COUNT(*) FROM dv_buoc WHERE hm_id IN(SELECT id FROM dv_hm WHERE chia=1) AND dt_id=? AND viec='Trao đổi' AND luc>=?", (t['id'], bay_gio()[:14] + '00:00')).fetchone()[0] >= NHAN_GIO:
        raise Loi('Bạn vừa gửi nhiều lời nhắn. Đợi thêm ít phút rồi gửi tiếp', 429)
    ht.chung(db, h['id'], 'Trao đổi', nd, link, dt_id=t['id'])  # không đụng updated của hạng mục: nhân viên đang sửa dở không bị báo là có người sửa trước
    return {}, _bao(db, 'dv_hm', h['id'], ('lam_id', 'duyet_id', 'boi'), 'Khách nhắn ở một hạng mục', h['ten'], f"#ke-hoach?hm={h['id']}")


def gui_yc(db, t, b):
    if not t['lam']:
        raise Loi('Vai của bạn chưa gửi yêu cầu được. Nhờ đầu mối gửi giúp', 403)
    kq = {'id': dv_yc.tu_khach(db, t['id'], b)}
    _ghi_nk(db, t, 'Gửi yêu cầu', chuoi(b.get('ten'), 160))
    return kq, None  # yêu cầu mới đã có chuông ở dv_yc.can_nhac


def bo_sung(db, t, b):
    """{id, nd, link}: trả lời câu hỏi thêm của yêu cầu đang chờ bổ sung."""
    dv_yc.khach_bo_sung(db, t['id'], b.get('id'), b)
    y = one(db.execute('SELECT id,ten FROM dv_yc WHERE id=?', (b.get('id'),)))
    _ghi_nk(db, t, 'Bổ sung yêu cầu', y['ten'])
    return {}, _bao(db, 'dv_yc', y['id'], ('xl_id', 'boi'), 'Khách vừa bổ sung một yêu cầu', y['ten'], '#phoi-hop?tab=yc&tt=tra')


BAM = {'buoc': buoc, 'loi': loi_nhan, 'gui_yc': gui_yc, 'bo_sung': bo_sung}


def goi(db, b, q):
    """POST /noi-bo/dv/cong {dt, moc, viec, b} -> {kq: cho khách, bao: cho Trung tâm gửi chuông}. b.ma_gui: gửi lại cùng mã thì trả kết quả cũ, không ghi hai lần."""
    t, viec, than = C.nguoi(db, b.get('dt'), b.get('moc')), b.get('viec'), b.get('b') or {}
    if not isinstance(viec, str) or viec not in BAM or not isinstance(than, dict):
        raise Loi('Không có chức năng này', 404)
    ma = chuoi(than.get('ma_gui'), 60)
    khoa = f"dt{t['id']}:{viec}:{ma}"
    if ma and (r := db.execute('SELECT kq FROM dv_gui WHERE ma=?', (khoa,)).fetchone()):
        return {'kq': json.loads(r[0]), 'bao': None}
    kq, bao = BAM[viec](db, t, than)
    if ma:
        db.execute('DELETE FROM dv_gui WHERE luc<?', (cong_ngay(hom_nay(), -7),))
        chen(db, 'dv_gui', dict(ma=khoa, kq=json.dumps(kq), luc=bay_gio()))
    return {'kq': kq, 'bao': bao}


def dat_tien(db, b, q):
    """POST /noi-bo/dv/cong-tien {nguoi, chu, bat, xac_nhan: {khoa: dau_ban}}: cho người quyết định, đầu mối phía khách thấy số tiền hợp đồng hay không.
    Mục đang chia mà số đã đổi từ lần chia gần nhất (dv_chia_lai.doi_so) thì phải xác nhận từng mục kèm dấu bản đã xem. Thiếu một mục, hoặc mục đổi tiếp sau lúc mở hộp, là không bật."""
    u = one(db.execute('SELECT id,role FROM users WHERE id=? AND active=1', (b.get('nguoi') or 0,)))
    if b.get('chu') is not True and not (u and u['role'] == 'quanly'):
        raise Loi('Chỉ Chủ hệ thống hoặc Quản lý dự án đổi được mục này', 403)
    bat = '1' if b.get('bat') is True else '0'
    if bat == '1' and not C.thay_tien(db) and (doi := dv_chia_lai.doi_so(db)):
        da = b.get('xac_nhan')
        da = da if isinstance(da, dict) else {}
        if sot := [r for r in doi if type(da.get(r['khoa'])) is not int or da[r['khoa']] != r['dau_ban']]:
            raise Loi(f'{len(sot)} mục đang chia đã sửa số, link mà bạn chưa xem bản mới nhất: {", ".join(r["ten"] for r in sot[:3])}. Đọc lại danh sách rồi xác nhận', 409)
        dv_chia_lai.da_xem_so(db, doi, u and u['id'])
    db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (C.KHOA_TIEN, bat))
    nhat_ky(db, u and u['id'], 'Cho khách xem số tiền hợp đồng' if bat == '1' else 'Thôi cho khách xem số tiền hợp đồng', 'Cổng đối tác')
    return {'tien': bat == '1'}
