"""Dự án Dịch vụ: giai đoạn, hạng mục bàn giao, luồng duyệt hai bên, kho tri thức. Mọi luật nghiệp vụ nằm ở đây; api_dich_vu.py, api_tri_thuc.py, dv_noi_bo.py chỉ gọi lại.

Hạng mục đi một chiều: 0 đang làm -> 1 chờ Hải Phong duyệt -> 2 chờ khách duyệt -> 3 xong. Hạng mục không cần khách duyệt thì từ 1 sang thẳng 3.
Trả sửa ở bước nào cũng về 0 và bắt buộc có lý do. Trạng thái chỉ đổi qua buoc(), không sửa thẳng cột tt.
Khách chưa đăng nhập: người của Hải Phong ghi lại kết quả khách duyệt, kèm tên người duyệt, ngày và bằng chứng."""
import math
import re

from . import core, du_an, dv_cung_lam as cl, dv_duyet_cap as cap, dv_hs, dv_ht, dv_ket_qua, dv_mkt, nhan, quyen  # noqa: F401 dv_ht, dv_hs khai thêm bảng
from .core import Loi, bay_gio, chen, chuoi, doc_int, doc_ngay, hom_nay, nhat_ky, one, rows, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_gd(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, tu TEXT NOT NULL DEFAULT '', den TEXT NOT NULL DEFAULT '', thu_tu INTEGER NOT NULL DEFAULT 0, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_hm(id INTEGER PRIMARY KEY, gd_id INTEGER, ten TEXT NOT NULL, nhom TEXT NOT NULL DEFAULT '', mo_ta TEXT NOT NULL DEFAULT '', xong_khi TEXT NOT NULL DEFAULT '',
  link TEXT NOT NULL DEFAULT '', lam_id INTEGER, lam_ngoai TEXT NOT NULL DEFAULT '', duyet_id INTEGER, boi INTEGER, tu TEXT NOT NULL DEFAULT '', han TEXT NOT NULL DEFAULT '',
  tt INTEGER NOT NULL DEFAULT 0, khach_duyet INTEGER NOT NULL DEFAULT 1, lan INTEGER NOT NULL DEFAULT 0, tra TEXT NOT NULL DEFAULT '', tra_kh INTEGER NOT NULL DEFAULT 0, gui_luc TEXT NOT NULL DEFAULT '',
  duyet_luc TEXT NOT NULL DEFAULT '', khach_ten TEXT NOT NULL DEFAULT '', khach_ngay TEXT NOT NULL DEFAULT '', xong_luc TEXT NOT NULL DEFAULT '',
  uu INTEGER NOT NULL DEFAULT 0, gio REAL NOT NULL DEFAULT 0, truoc_id INTEGER, goc_id INTEGER, vuong TEXT NOT NULL DEFAULT '', vuong_luc TEXT NOT NULL DEFAULT '', cd_id INTEGER, hop_id INTEGER,
  ben TEXT NOT NULL DEFAULT 'hp', chia INTEGER NOT NULL DEFAULT 0, dt_lam INTEGER, dt_duyet INTEGER, dk_id INTEGER, yc_id INTEGER, khach_han TEXT NOT NULL DEFAULT '', khach_lan INTEGER NOT NULL DEFAULT 0, tre_khach INTEGER NOT NULL DEFAULT 0,
  han_goc TEXT NOT NULL DEFAULT '', lui INTEGER NOT NULL DEFAULT 0, cha_id INTEGER, hoan TEXT NOT NULL DEFAULT '',
  duyet2_id INTEGER, duyet3_id INTEGER, cap INTEGER NOT NULL DEFAULT 0, cap_ai TEXT NOT NULL DEFAULT '', dong_ai TEXT NOT NULL DEFAULT '', mot_ky INTEGER NOT NULL DEFAULT 0, kho_khan TEXT NOT NULL DEFAULT '', giai_phap TEXT NOT NULL DEFAULT '', ap_id INTEGER, ap_dat INTEGER NOT NULL DEFAULT 0, ai TEXT NOT NULL DEFAULT '',
  created TEXT NOT NULL, updated TEXT NOT NULL, v INTEGER NOT NULL DEFAULT 0, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_buoc(id INTEGER PRIMARY KEY, hm_id INTEGER NOT NULL, user_id INTEGER, viec TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL, chung INTEGER NOT NULL DEFAULT 0, dt_id INTEGER, tra_id INTEGER);
CREATE TABLE IF NOT EXISTS dv_muc(id INTEGER PRIMARY KEY, hm_id INTEGER NOT NULL, ten TEXT NOT NULL, xong TEXT NOT NULL DEFAULT '', xong_boi INTEGER);
CREATE TABLE IF NOT EXISTS dv_tri(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, ten TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', nguon TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL DEFAULT '',
  boi INTEGER, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_bh(id INTEGER PRIMARY KEY, xay_ra TEXT NOT NULL, anh_huong TEXT NOT NULL, de_lot TEXT NOT NULL, doi_gi TEXT NOT NULL, tt INTEGER NOT NULL DEFAULT 0, viet_id INTEGER, tra TEXT NOT NULL DEFAULT '',
  duyet_id INTEGER, duyet_luc TEXT NOT NULL DEFAULT '', tri_id INTEGER, doi_id INTEGER, hoi_ngay TEXT NOT NULL DEFAULT '', lan_chua INTEGER NOT NULL DEFAULT 0, doi INTEGER NOT NULL DEFAULT 0, doi_nd TEXT NOT NULL DEFAULT '', doi_luc TEXT NOT NULL DEFAULT '',
  created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS dvbh_tt ON dv_bh(bo, tt, doi, hoi_ngay);
CREATE UNIQUE INDEX IF NOT EXISTS dvbh_tri ON dv_bh(tri_id) WHERE tri_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS dvh_tt ON dv_hm(bo, tt, han);
CREATE INDEX IF NOT EXISTS dvh_gd ON dv_hm(gd_id);
CREATE INDEX IF NOT EXISTS dvh_lam ON dv_hm(lam_id);
CREATE INDEX IF NOT EXISTS dvh_v ON dv_hm(v);
CREATE INDEX IF NOT EXISTS dvm_hm ON dv_muc(hm_id, id);
CREATE INDEX IF NOT EXISTS dvh_xong ON dv_hm(xong_luc) WHERE tt=3;
CREATE INDEX IF NOT EXISTS dvb_hm ON dv_buoc(hm_id, id);
CREATE INDEX IF NOT EXISTS dvt_loai ON dv_tri(bo, loai, id);
"""
LAM, HP, KHACH, XONG = range(4)
UU = ['Bình thường', 'Quan trọng', 'Gấp']
C = du_an.D['dich_vu']
TEN_KHACH = C.get('khach') or 'Khách'
TT = ['Đang làm', f'Chờ {nhan.TEN} duyệt', f'Chờ {TEN_KHACH} duyệt', 'Xong']
# việc: (từ trạng thái, câu ghi trong lịch sử)
BUOC = {'gui': (LAM, 'Gửi duyệt'), 'duyet': (HP, f'{nhan.TEN} duyệt'), 'tra': (HP, f'{nhan.TEN} trả sửa'),
        'khach_duyet': (KHACH, f'{TEN_KHACH} duyệt'), 'khach_tra': (KHACH, f'{TEN_KHACH} yêu cầu sửa'), 'mo_lai': (XONG, 'Mở lại')}


def tao_san(db):
    """Nạp giai đoạn, hạng mục, câu cấm khai trong du_an.json, một lần duy nhất khi dự án mới mở. Sau đó sửa trên màn."""
    if not db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_dich_vu_san','1')").rowcount:
        return
    gd = [chen(db, 'dv_gd', dict(ten=g['ten'], tu=g.get('tu', ''), den=g.get('den', ''), thu_tu=i)) for i, g in enumerate(C.get('giai_doan', []))]
    luc = bay_gio()
    for i, h in enumerate(C.get('hang_muc', []), 1):
        g = h.get('gd')
        chen(db, 'dv_hm', dict(ten=h['ten'], gd_id=gd[g] if isinstance(g, int) and 0 <= g < len(gd) else None, nhom=h.get('nhom', ''), han=h.get('han', ''),
                               khach_duyet=int(h.get('khach_duyet', True)), lam_ngoai=C.get('doi_lam', ''), created=luc, updated=luc, v=i))
    for c in C.get('cau_cam', []):
        chen(db, 'dv_tri', dict(loai='cam', ten=c, updated=luc))


# ---------- Ai được làm gì ----------
def pham_vi(x):
    """(điều kiện SQL, tham số) cho các hạng mục người này được thấy."""
    if x.co('xem_het'):
        return 'h.bo=0', []
    return 'h.bo=0 AND (h.lam_id=? OR ? IN(h.duyet_id,h.duyet2_id,h.duyet3_id) OR h.boi=? OR EXISTS(SELECT 1 FROM dv_ph p WHERE p.hm_id=h.id AND p.loai<>\'dt\' AND p.ai=?))', [x.user['id']] * 4  # người hỗ trợ, giám sát cũng thấy


def nguoi_duyet(db, khoa='hm_duyet'):
    """Người đang hoạt động có quyền duyệt. khoa: quyền khác, như hs_chot chốt hồ sơ, dt_moi chia cho khách."""
    return {r['id'] for r in db.execute('SELECT id,role FROM users WHERE active=1') if khoa in quyen.cua(db, r['role'])}


SAU_XONG = []  # hàm (db, hạng mục) chạy khi một hạng mục được duyệt xong ở Kế hoạch
SAU_TRA = []  # hàm (db, hạng mục, mã người, lý do) chạy khi hạng mục bị trả lại hoặc mở lại
TRUOC_GHI = []  # hàm (db, mã hạng mục, các cột sắp đổi) chạy trước mỗi lần sửa, được thêm cột vào


def phan_tram(a, b):
    """Phần trăm tròn số, nửa thì lên, giống Math.round trên màn. Mọi chỗ ghi phần trăm xong của dự án dùng chung."""
    return math.floor(a / b * 100 + .5) if b else 0


def chua_giao(h):
    """Chưa bắt đầu: còn ở bước làm mà chưa có người trong công ty hay đội ngoài nhận. Tính lúc đọc, không ghi vào tt."""
    return h['tt'] == LAM and not h['lam_id'] and not h['lam_ngoai']


def duoc_lam(h, user, duyet_khac):
    """Các việc người này bấm được ở hạng mục h lúc này. Nút trên màn và máy chủ cùng đọc từ đây.
    duyet_khac: tập người duyệt được. Người làm không tự duyệt phần mình, trừ khi dự án không còn ai khác duyệt được."""
    co, ds = (lambda k: quyen.co(user, k)), []
    if not co('ghi') or h['bo']:
        return ds
    lam = cl.nhom(h)  # người làm chính và người cùng làm có quyền như nhau
    minh = user['id'] in lam
    if chua_giao(h):  # chưa ai nhận thì chưa có gì để gửi duyệt, việc duy nhất là giao người
        if co('hm_giao'):
            ds.append('giao')
    elif h['tt'] == LAM and (minh or co('hm_giao')):
        ds += ['gui', 'vuong']
    if h['tt'] < XONG and (minh or co('hm_giao')):
        ds.append('muc')
    if h['tt'] == HP and co('hm_duyet') and (not minh or not duyet_khac - lam) and cap.duoc(h, user['id'], duyet_khac):
        ds += ['duyet', 'tra']
    if h['tt'] == KHACH and co('hm_khach'):
        ds += ['khach_duyet', 'khach_tra']
    if h['tt'] == XONG and co('hm_giao'):
        ds.append('mo_lai')
    if co('hm_giao'):
        ds += ['sua', 'bo'] + (['hoan'] if h['tt'] == LAM else [])
    if h.get('ai') and h['tt'] == LAM:  # đội AI đang làm: tự nộp khi xong, người chỉ đổi người, dừng hoặc chạy lại
        ds = [v for v in ds if v not in ('gui', 'vuong')]
    if h.get('ap_id') and not h.get('ap_dat'):  # bước đi theo đơn ở Xưởng ấn phẩm; đơn Đạt mà hạng mục còn chờ người duyệt, khách thì duyệt nốt ở đây
        return [v for v in ds if v == 'sua']
    return ds


def lay(db, id_, dk='h.bo=0', a=()):
    h = one(db.execute(f'SELECT h.*,{cl.COT} FROM dv_hm h WHERE h.id=? AND {dk}', (doc_int(id_, 'Mã hạng mục'), *a)))
    if not h:
        raise Loi('Không có hạng mục này, hoặc bạn không được xem', 404)
    return h


# ---------- Ghi ----------
def _ghi(db, id_, d):
    """Mọi lần đổi hạng mục đều qua đây: v tăng dần để Trung tâm biết hạng mục nào vừa đổi (dv_noi_bo.doi)."""
    for ham in TRUOC_GHI if id_ else ():
        ham(db, id_, d)
    if 'tra' in d:
        d.setdefault('tra_kh', 0)  # 1: lời khách, tự viết ở cổng đối tác (dv_cong_bam) hoặc người trong dự án ghi hộ (buoc, khach_tra)
    d |= dict(updated=bay_gio(), v=db.execute('SELECT COALESCE(MAX(v),0)+1 FROM dv_hm').fetchone()[0])
    if id_:
        ap = 'ten' in d and db.execute('SELECT h.ten,a.id,a.ten FROM dv_hm h JOIN dv_ap a ON a.id=h.ap_id WHERE h.id=?', (id_,)).fetchone()
        sua(db, 'dv_hm', id_, d)
        if ap and ap[0] != d['ten'] and (ten := d['ten'].removeprefix(ap[0].split(': ')[0] + ': ')[:150]) and not ap[2].startswith(ten):
            db.execute('UPDATE dv_ap SET ten=?,updated=? WHERE id=?', (ten, d['updated'], ap[1]))
        for k, o in (('lam_id', 'phu_id'), ('han', 'han')):  # hạng mục của một ấn phẩm: đơn đổi người, đổi hạn theo
            if k in d:
                db.execute(f'UPDATE dv_ap SET {o}=?,updated=? WHERE id=(SELECT ap_id FROM dv_hm WHERE id=?) AND {o} IS NOT ?', (d[k], d['updated'], id_, d[k]))
        return id_
    return chen(db, 'dv_hm', d | dict(created=d['updated']))


def ghi_buoc(db, hm, uid, viec, nd='', link='', chung=0, tra_id=None):
    """chung=1: khách cũng thấy dòng này ở cổng đối tác. Mặc định chỉ phía mình thấy."""
    chen(db, 'dv_buoc', dict(hm_id=hm, user_id=uid, viec=viec, nd=nd, link=link, luc=bay_gio(), chung=chung, tra_id=tra_id))


def doc_link(v, ten='Link'):
    v = chuoi(v, 501)
    if v and (len(v) > 500 or not re.fullmatch(r'https?://[^\s<>"]+', v)):
        raise Loi(f'{ten} phải bắt đầu bằng http:// hoặc https://, không có dấu cách')
    return v


def _nguoi(db, v, ten, cu=None):
    """cu: người đang ghi ở hạng mục. Không đổi người thì không kiểm lại, để sửa việc khác không bị chặn vì người cũ đã nghỉ."""
    i = doc_int(v, ten) or None
    if i and i != cu and not db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (i,)).fetchone():
        raise Loi(f'{ten} không còn làm trong dự án, chọn người khác')
    return i


def _them(db, cu, b):
    """Mức gấp, giờ dự tính, việc phải xong trước. Không gửi mục nào thì giữ nguyên mục đó."""
    d = {}
    if 'uu' in b:
        d['uu'] = doc_int(b['uu'] or 0, 'Mức ưu tiên', 0, 2)
    if 'gio' in b:
        try:
            d['gio'] = round(float(str(b['gio'] or 0).replace(',', '.')), 1)
        except ValueError:
            raise Loi('Số giờ dự tính chưa đúng') from None
        if not 0 <= d['gio'] <= 999:
            raise Loi('Số giờ dự tính từ 0 đến 999')
    if 'truoc_id' in b:
        i = d['truoc_id'] = doc_int(b['truoc_id'] or 0, 'Việc phải xong trước') or None
        qua = {cu['id']} if cu else set()
        while i and not (cu and d['truoc_id'] == cu['truoc_id']):  # đi ngược tới đầu chuỗi: gặp lại chính nó là vòng luẩn quẩn
            if i in qua:
                raise Loi('Hai hạng mục đang chờ lẫn nhau, chọn việc khác')
            qua.add(i)
            r = db.execute('SELECT truoc_id FROM dv_hm WHERE id=? AND bo=0', (i,)).fetchone()
            if not r and i == d['truoc_id']:
                raise Loi('Việc phải xong trước không còn trong kế hoạch')
            i = r and r[0]
    if 'cd_id' in b:
        d['cd_id'] = dv_mkt.doc_gan(db, 'cd', b['cd_id'], cu and cu['cd_id'])
    return d


def luu(db, user, b, hoi_ly=False):
    """Thêm hoặc sửa một hạng mục. Trạng thái không đổi ở đây. hoi_ly: lùi hạn thì bắt buộc có ly_do_han (sửa từng hạng mục)."""
    cu = lay(db, b['id']) if b.get('id') else None
    giu = cu or {}
    d = dict(ten=chuoi(b.get('ten'), 160), gd_id=doc_int(b.get('gd_id'), 'Giai đoạn') or None, nhom=chuoi(b.get('nhom'), 40), mo_ta=chuoi(b.get('mo_ta'), 4000), xong_khi=chuoi(b.get('xong_khi'), 1000),
             link=doc_link(b.get('link')), lam_id=_nguoi(db, b.get('lam_id'), 'Người làm', giu.get('lam_id')), lam_ngoai=chuoi(b.get('lam_ngoai'), 60), duyet_id=_nguoi(db, b.get('duyet_id'), 'Người duyệt', giu.get('duyet_id')),
             tu=doc_ngay(b.get('tu'), 'Ngày bắt đầu', False), han=doc_ngay(b.get('han'), 'Hạn', False), khach_duyet=int(b.get('khach_duyet') is not False)) | _them(db, cu, b)
    d |= dv_ht.doc_hm(db, user, cu, b, TEN_KHACH)
    d |= cap.doc(cu, d, b, nguoi_duyet(db))
    if not d['ten']:
        raise Loi('Nhập tên hạng mục')
    if d['gd_id'] and d['gd_id'] != giu.get('gd_id') and not db.execute('SELECT 1 FROM dv_gd WHERE id=? AND bo=0', (d['gd_id'],)).fetchone():
        raise Loi('Giai đoạn này không còn, chọn lại')
    if d['tu'] and d['han'] and d['tu'] > d['han']:
        raise Loi('Hạn phải sau ngày bắt đầu')
    if d['lam_id']:
        d['lam_ngoai'] = ''
        if not d['han'] and giu.get('han'):  # chưa biết hạn vẫn giao được, nhưng đã hẹn hạn rồi thì không xóa đi để khỏi trễ
            raise Loi('Việc đã giao thì không bỏ hạn được. Đổi sang hạn mới')
    if d['duyet_id'] and d['duyet_id'] == d['lam_id']:
        raise Loi('Người duyệt phải khác người làm')
    if d['duyet_id'] and d['duyet_id'] != giu.get('duyet_id') and d['duyet_id'] not in nguoi_duyet(db):
        raise Loi('Người được chọn chưa có quyền duyệt. Đổi vai trò cho họ trước')
    cung = cl.doc(db, cu, d, b)
    if cu and cu['tt'] == HP and user['id'] in cl.nhom(cu) and user['id'] not in {d['lam_id'], *cung}:  # rút tên mình rồi tự bấm Duyệt là lách luật ở duoc_lam
        raise Loi('Bạn vừa làm hạng mục đang chờ duyệt này nên không tự rút tên mình ra được. Nhờ người duyệt trả lại rồi hãy đổi người làm')
    dong = cap.doc_dong(cu, giu | d, b, cung, nguoi_duyet(db))
    if 'mot_ky' in b:
        d['mot_ky'] = int(b['mot_ky'] is True)
    if cu:
        if cu['tt'] == KHACH and not d['khach_duyet']:
            raise Loi('Đang chờ khách duyệt nên không bỏ bước khách duyệt được')
        if b.get('updated') and b['updated'] != cu['updated'] or b.get('v') is not None and doc_int(b['v'], 'Số lần đổi') != cu['v']:  # v: hai lần lưu trong cùng một giây vẫn phân biệt được
            raise Loi('Hạng mục vừa được người khác sửa. Mở lại để xem bản mới', 409)
        doi = {k: v for k, v in d.items() if v != cu[k]}
        if doi_cung := cung != cl.cung(cu):
            cl.luu(db, cu['id'], cung)
        if doi_dong := dong != cap.dong(cu):
            cap.luu_dong(db, cu['id'], dong)
        if not doi and not doi_cung and not doi_dong:
            return cu['id']
        ly = chuoi(b.get('ly_do_han'), 300)
        if 'han' in doi:
            doi |= (goc := dv_ht.doi_han(cu, d['han']))
            if goc.get('lui') and hoi_ly and len(ly) < 5:
                raise Loi('Ghi lý do lùi hạn, ít nhất 5 chữ cái. Hạn gốc vẫn được giữ')
        _ghi(db, cu['id'], doi)
        ten = [t for k, t in (('ten', 'tên'), ('dt_lam', 'người làm phía khách'), ('gd_id', 'giai đoạn'), ('nhom', 'loại'), ('mo_ta', 'mô tả'), ('xong_khi', 'điều kiện xong'), ('link', 'link'), ('duyet_id', 'người duyệt'), ('duyet2_id', 'người duyệt cấp 2'), ('duyet3_id', 'người duyệt cấp 3'), ('khach_duyet', 'bước khách duyệt'), ('ben', 'bên làm'), ('chia', 'phần chia cho khách'), ('dt_duyet', 'người duyệt phía khách'), ('dk_id', 'điều khoản'), ('khach_han', 'hạn khách trả lời'), ('uu', 'mức ưu tiên'), ('gio', 'giờ dự tính'), ('truoc_id', 'việc phải xong trước'), ('cd_id', 'chiến dịch')) if k in doi]
        if 'han' in doi:
            ten.append((f"hạn thành {core.ngay_vn(d['han'])}" if d['han'] else 'bỏ hạn') + (f". Lý do lùi: {ly or 'chưa ghi'}" if doi.get('lui') else ''))
        if 'lam_id' in doi or 'lam_ngoai' in doi:
            ten.append('người làm')
        if doi_cung:
            ten.append('người cùng làm')
        if doi_dong or 'mot_ky' in doi:
            ten.append('người duyệt thêm')
        ghi_buoc(db, cu['id'], user['id'], 'Sửa', ', '.join(ten))
        return cu['id']
    id_ = _ghi(db, None, d | dict(boi=user['id']))
    cl.luu(db, id_, cung)
    cap.luu_dong(db, id_, dong)
    ghi_buoc(db, id_, user['id'], 'Tạo hạng mục')
    nhat_ky(db, user['id'], 'Thêm hạng mục', d['ten'])
    return id_


def buoc(db, user, id_, viec, b):
    """Chuyển trạng thái. Nơi duy nhất đổi tt, dùng cho cả nút trong dự án và nút ở phiếu giao việc của Trung tâm."""
    if not isinstance(viec, str) or viec not in BUOC:
        raise Loi('Thao tác không hợp lệ')
    dk, a = ('h.bo=0', ()) if quyen.co(user, 'xem_het') else (f"h.bo=0 AND ({cl.LAM} OR ? IN(h.duyet_id,h.duyet2_id,h.duyet3_id) OR h.boi=? OR EXISTS(SELECT 1 FROM dv_ph p WHERE p.hm_id=h.id AND p.loai IN('d1','d2','d3') AND p.ai=?))", [user['id']] * 5)
    h, (tu, ten) = lay(db, id_, dk, a), BUOC[viec]
    duyet = nguoi_duyet(db)
    if h['ap_id'] and not h['ap_dat']:
        raise Loi('Hạng mục này đi theo đơn ở Xưởng ấn phẩm. Mở đơn để xem sản phẩm, duyệt hoặc trả lại', 409)
    if h['tt'] != tu:
        raise Loi(f'Hạng mục đang ở bước "{TT[h["tt"]]}", tải lại để xem bản mới', 409)
    if viec == 'gui' and chua_giao(h):
        raise Loi('Hạng mục chưa có người làm. Giao người trước rồi mới gửi duyệt')
    if viec not in duoc_lam(h, user, duyet):
        raise Loi('Người làm không tự duyệt phần của mình. Nhờ người duyệt khác' if viec in ('duyet', 'tra') and user['id'] in cl.nhom(h) else 'Bạn không có quyền làm bước này', 403)
    nd, link, luc = chuoi(b.get('nd'), 2000), doc_link(b.get('link')), bay_gio()
    if viec in ('tra', 'khach_tra', 'mo_lai') and len(nd) < 5:
        raise Loi('Ghi rõ lý do để người làm biết phải sửa gì')
    d, kq = {}, dv_ket_qua.doc(b.get('ket_qua')) if viec == 'gui' else []
    if viec == 'gui':
        d = dict(tt=HP, **cap.VE_DAU, lan=h['lan'] + 1, gui_luc=luc, tra='', vuong='', vuong_luc='', hoan='', **({'link': link} if link else {}))
        if not (link or h['link'] or nd or kq):
            raise Loi('Gắn link kết quả hoặc ghi vài chữ để người duyệt biết xem ở đâu')
        truoc = one(db.execute('SELECT ten FROM dv_hm WHERE id=? AND bo=0 AND tt<3', (h['truoc_id'],)))
        if truoc:  # việc trước chưa xong thì phải xác nhận một lần, và lịch sử ghi lại
            if b.get('van_gui') is not True:
                raise Loi(f'Phải xong "{truoc["ten"]}" trước. Nếu vẫn gửi, mở hạng mục trong dự án và xác nhận', 409)
            nd = f'Gửi khi việc trước chưa xong: {truoc["ten"]}. {nd}'.strip()
    elif viec == 'duyet':
        con, d, ten = cap.qua(h, user['id'], luc, ten, duyet)
        if not con:
            d |= dict(tt=KHACH if h['khach_duyet'] else XONG, duyet_luc=luc, **(dv_ht.sang_khach(h, b) if h['khach_duyet'] else {'xong_luc': luc}))
        if user['id'] in cl.nhom(h):
            ten = 'Tự duyệt, dự án chưa có người duyệt khác'
    elif viec == 'khach_duyet':
        ai, ngay = chuoi(b.get('khach_ten'), 80), doc_ngay(b.get('khach_ngay'), 'Ngày khách duyệt')
        if not ai:
            raise Loi(f'Nhập tên người duyệt phía {TEN_KHACH}')
        if ngay > hom_nay():
            raise Loi('Ngày khách duyệt không được ở tương lai')
        if not (link or nd):
            raise Loi('Cần bằng chứng: dán link email, tin nhắn, hoặc ghi khách xác nhận ở đâu')
        d, ten = dict(tt=XONG, khach_ten=ai, khach_ngay=ngay, xong_luc=luc), f'{ten}: {ai}, {core.ngay_vn(ngay)}'
    else:
        d = dict(tt=LAM, tra=nd, xong_luc='', khach_ten='', khach_ngay='', **cap.VE_DAU)
    if viec in ('khach_duyet', 'khach_tra'):
        d |= dv_ht.khach_tra_loi(h, viec == 'khach_tra')
    if viec == 'khach_tra':
        d['tra_kh'] = 1  # người trong dự án ghi hộ, lời vẫn là của khách
    _ghi(db, h['id'], d)
    if viec == 'gui':
        dv_ket_qua.luu(db, h['id'], d['lan'], user['id'], kq, link)
    elif d['tt'] == XONG:
        dv_ket_qua.duyet(db, h['id'])
        for lam in SAU_XONG:
            lam(db, h)
    ghi_buoc(db, h['id'], user['id'], ten, nd, link, int(bool(h['chia']) and (d['tt'] == KHACH or viec == 'khach_duyet' or viec == 'tra' and h['ben'] == 'khach')))
    nhat_ky(db, user['id'], ten, h['ten'])
    for tra in SAU_TRA if viec in ('tra', 'khach_tra', 'mo_lai') else ():
        tra(db, h, user['id'], nd)
    return lay(db, h['id'])


def nghi(db, cu, moi=None, boi=None):
    """Người nghỉ: việc chưa xong chuyển cho người nhận; không có người nhận thì về chưa giao, để không nằm ở tài khoản đã khóa."""
    ten = lambda i: (one(db.execute('SELECT name FROM users WHERE id=?', (i,))) or {}).get('name', '')  # noqa: E731
    duyet = nguoi_duyet(db)
    dv_mkt.nghi(db, cu, moi)
    for h in rows(db.execute(f'SELECT h.id,h.lam_id,h.duyet_id,h.duyet2_id,h.duyet3_id,h.tt,{cl.COT} FROM dv_hm h WHERE h.bo=0 AND h.tt<3 AND ({cl.LAM} OR ? IN(h.duyet_id,h.duyet2_id,h.duyet3_id))', (cu,) * 3)):
        d, nhan, cung = {}, moi, set(cl.cung(h))
        if h['lam_id'] == cu:
            d['lam_id'] = nhan = moi or cl.len_thay(db, h, cu)
        lam = d.get('lam_id', h['lam_id'])
        if h['duyet_id'] == cu:
            d['duyet_id'] = moi if moi in duyet and moi not in (lam, h['duyet2_id'], h['duyet3_id'], *cung) else None
        elif h['duyet_id'] and h['duyet_id'] == lam:
            d['duyet_id'] = None
        d |= cap.nghi(h | d, cu, moi, duyet - cung, lam)
        cl.nghi(db, cu, moi, [h | d])
        _ghi(db, h['id'], d)
        ghi_buoc(db, h['id'], boi, 'Đổi người', f'{ten(cu)} nghỉ' + (f', chuyển cho {ten(nhan)}' if nhan else ', chưa có người nhận'))
    for i, d in cap.nghi_dong(db, cu, moi, duyet):
        _ghi(db, i, d)
        ghi_buoc(db, i, boi, 'Đổi người duyệt', f'{ten(cu)} nghỉ')


def dem(x):
    """Số trên menu: việc đang chờ chính người này bấm."""
    dk, a = pham_vi(x)
    r = one(x.db.execute(f"""SELECT COALESCE(SUM(tt=2),0) khach,
        COALESCE(SUM(tt=0 AND {cl.LAM}),0) lam, COALESCE(SUM(tt=0 AND {cl.LAM} AND han<>'' AND han<?),0) tre FROM dv_hm h WHERE {dk}""", (x.user['id'],) * 4 + (hom_nay(), *a)))
    r['hp'] = 0
    if x.co('hm_duyet'):
        duyet = nguoi_duyet(x.db)
        r['hp'] = sum(cap.cho_minh(h, x.user['id'], duyet) for h in rows(x.db.execute(f'SELECT h.id,h.lam_id,h.duyet_id,h.duyet2_id,h.duyet3_id,h.cap,h.cap_ai,h.tt,{cl.COT} FROM dv_hm h WHERE {dk} AND h.tt=1', a)))
    bai = 0
    if x.co('lich-noi-dung') and x.co('hm_duyet'):
        bai = x.db.execute('SELECT COUNT(*) FROM dv_bai WHERE bo=0 AND tt=3 AND COALESCE(viet_id,0)<>? AND (duyet_id IS NULL OR duyet_id=?) AND NOT EXISTS(SELECT 1 FROM json_each(soan) WHERE value=?)', (x.user['id'],) * 3).fetchone()[0]
    return {'bai_cho': bai, 'cho_duyet': (r['hp'] if x.co('hm_duyet') else 0) + (r['khach'] if x.co('hm_khach') else 0), 'ke_hoach': r['lam'], 'ke_hoach_tre': r['tre']}


def bo(db, user, id_):
    h = lay(db, id_)
    if h['ap_id'] and not h['ap_dat'] and h['tt'] != XONG:
        raise Loi('Việc này đi theo đơn ở Xưởng ấn phẩm. Mở đơn rồi bấm Bỏ đơn', 409)
    _ghi(db, h['id'], dict(bo=1))
    db.execute('UPDATE dv_hm SET truoc_id=NULL WHERE truoc_id=?', (h['id'],))  # việc đang chờ nó thì thôi chờ
    db.execute('UPDATE dv_hm SET cha_id=? WHERE cha_id=?', (h['cha_id'], h['id']))  # việc con lên thay chỗ nó: về việc cha phía trên, không có thì đứng riêng
    ghi_buoc(db, h['id'], user['id'], 'Bỏ hạng mục')
    nhat_ky(db, user['id'], 'Bỏ hạng mục', h['ten'])


# ---------- Đọc ----------
def tong(db, dk='h.bo=0', a=()):
    """Tiến độ: các con số chung và từng giai đoạn. Trễ = quá hạn mà chưa xong."""
    nay = hom_nay()
    so = one(db.execute(f"""SELECT COUNT(*) tong, COALESCE(SUM(tt=3),0) xong, COALESCE(SUM(tt=0),0) lam, COALESCE(SUM(tt=1),0) cho_hp, COALESCE(SUM(tt=2),0) cho_khach,
        COALESCE(SUM(tt<2 AND ben='hp' AND han<>'' AND han<?),0) tre, COALESCE(SUM(tt<3 AND lam_id IS NULL AND lam_ngoai=''),0) chua_giao, COALESCE(SUM(tt=0 AND lam_id IS NULL AND lam_ngoai=''),0) chua, COALESCE(SUM(tt<3 AND han=''),0) chua_han,
        COALESCE(SUM(tt=0 AND vuong<>''),0) vuong, COALESCE(SUM(han_goc<>''),0) da_lui, COALESCE(SUM(han<>'' AND han<?),0) den_han, COALESCE(SUM(han<>'' AND han<? AND tt=3),0) den_han_xong FROM dv_hm h WHERE {dk}""", (nay, nay, nay, *a)))
    gd = rows(db.execute(f"""SELECT g.id,g.ten,g.tu,g.den,COUNT(h.id) tong,COALESCE(SUM(h.tt=3),0) xong,COALESCE(SUM(h.tt<2 AND h.ben='hp' AND h.han<>'' AND h.han<?),0) tre
        FROM dv_gd g LEFT JOIN dv_hm h ON h.gd_id=g.id AND {dk} WHERE g.bo=0 GROUP BY g.id ORDER BY g.thu_tu,g.id""", (nay, *a)))
    return so | {'gd': gd}
