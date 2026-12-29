"""Dữ liệu mẫu cho kế hoạch dài kỳ của dự án Dịch vụ: hợp đồng trọn năm, việc rải đều bốn quý, việc lồng năm tầng, duyệt hai và ba cấp, nhiều người làm, nhờ gỡ vướng, trao đổi có trả lời, kết quả nộp, danh mục hai cấp, báo cáo công việc.
Gọi SAU mọi phần mẫu khác vì các phần đó chọn hạng mục theo thứ tự tạo. Dòng mẫu mang mau=1, tên có "(mẫu)", không có ai thật."""
from . import dich_vu as dv, dv_bc_nguoi, dv_danh_muc, dv_duyet_cap, dv_ht as H, dv_ket_qua, dv_vai  # noqa: F401 - khai các bảng, cột dùng ở đây
from .core import bay_gio, chen, cong_ngay, hom_nay, one

LINK = 'https://example.com/ket-qua-mau'
DUYET = [('Trưởng nhóm mẫu', 'truong_nhom'), ('Giám đốc duyệt mẫu', 'cmo')]
DM = [('Nội dung (mẫu)', ('Bài viết (mẫu)', 'Kịch bản (mẫu)')), ('Thiết kế (mẫu)', ('Ấn phẩm (mẫu)', 'Hình ảnh (mẫu)')), ('Vận hành (mẫu)', ('Báo cáo (mẫu)', 'Đào tạo (mẫu)'))]
# quý thứ mấy của hợp đồng → việc (tên, danh mục, phần nào của quý tới hạn, khách duyệt)
QUY = [[('Kế hoạch truyền thông quý đầu', 'Báo cáo (mẫu)', .2, 1), ('Bộ quy chuẩn hình ảnh', 'Hình ảnh (mẫu)', .4, 1), ('Sáu bài giới thiệu dịch vụ', 'Bài viết (mẫu)', .7, 1), ('Tổng kết quý đầu', 'Báo cáo (mẫu)', .95, 0)],
       [('Kế hoạch truyền thông quý hai', 'Báo cáo (mẫu)', .1, 1), ('Tờ gấp giới thiệu dịch vụ', 'Ấn phẩm (mẫu)', .3, 1), ('Kịch bản ba video ngắn', 'Kịch bản (mẫu)', .6, 0), ('Tổng kết quý hai', 'Báo cáo (mẫu)', .95, 0)],
       [('Kế hoạch truyền thông quý ba', 'Báo cáo (mẫu)', .1, 1), ('Bộ ảnh đội ngũ và nơi làm việc', 'Hình ảnh (mẫu)', .4, 1), ('Tám bài trả lời câu hỏi khách', 'Bài viết (mẫu)', .7, 1), ('Tổng kết quý ba', 'Báo cáo (mẫu)', .95, 0)],
       [('Kế hoạch truyền thông quý bốn', 'Báo cáo (mẫu)', .1, 1), ('Buổi hướng dẫn đội bán hàng', 'Đào tạo (mẫu)', .4, 0), ('Tài liệu bàn giao cuối hợp đồng', 'Ấn phẩm (mẫu)', .8, 1), ('Tổng kết cả hợp đồng', 'Báo cáo (mẫu)', .95, 1)]]
# việc lồng nhau: (tầng, tên, danh mục, hạn cách hôm nay, trạng thái, người làm)
CAY = [(0, 'Ra mắt gói dịch vụ mới', 'Vận hành (mẫu)', 45, 0, 0), (1, 'Bộ tài liệu bán hàng', 'Ấn phẩm (mẫu)', 24, 0, 1), (2, 'Hồ sơ giới thiệu 12 trang', 'Ấn phẩm (mẫu)', 14, 0, 1), (3, 'Phần thông số kỹ thuật', 'Bài viết (mẫu)', 6, 0, 2),
       (4, 'Vẽ lại sơ đồ khối', 'Hình ảnh (mẫu)', 2, 0, 2), (4, 'Rà số liệu với phòng kỹ thuật', 'Bài viết (mẫu)', -2, 3, 0), (3, 'Phần câu chuyện khách hàng', 'Bài viết (mẫu)', 8, 1, 0), (2, 'Bảng so sánh ba gói', 'Ấn phẩm (mẫu)', -1, 0, 1),
       (1, 'Trang giới thiệu gói mới', 'Bài viết (mẫu)', 20, 0, 2), (2, 'Viết chữ cho trang', 'Bài viết (mẫu)', 4, 0, 0), (2, 'Chụp ảnh minh họa', 'Hình ảnh (mẫu)', 9, 0, 1), (1, 'Tập huấn đội bán hàng', 'Đào tạo (mẫu)', 38, 0, None)]
# duyệt nhiều cấp: (tên, danh mục, hạn, người làm, các cấp duyệt [0 người duyệt mẫu, 1 trưởng nhóm, 2 giám đốc], số cấp đã duyệt, người duyệt thêm {cấp: thứ tự})
CAP = [('Đề án thương hiệu ba năm', 'Báo cáo (mẫu)', 3, 0, (1, 0, 2), 1, {}), ('Ngân sách truyền thông năm tới', 'Báo cáo (mẫu)', 5, 1, (1, 2), 0, {1: 0}), ('Mẫu hợp tác với đơn vị ngoài', 'Vận hành (mẫu)', 1, 2, (0, 1, 2), 2, {}), ('Quy định dùng hình ảnh', 'Hình ảnh (mẫu)', -3, 0, (1, 0), 2, {2: 2})]
GHI = {'ngay': 'Xong phần chữ, sáng mai ghép hình.', 'tuan': 'Tuần này xong hai bài, chậm một bài vì chờ ảnh. Tuần sau làm bù.', 'thang': 'Đủ số bài đã hẹn. Cần thêm người chụp ảnh cho tháng sau.', 'quy': 'Hoàn thành kế hoạch quý, hai việc dời sang quý sau.', 'nam': 'Năm nay làm được nhiều nhất ở mảng nội dung. Năm tới muốn học thêm về video.'}


def _giua(tu, den, phan):
    from datetime import date
    return cong_ngay(tu, int((date.fromisoformat(den) - date.fromisoformat(tu)).days * phan))


class _Tao:
    """Chèn hạng mục kèm lịch sử, giữ số thứ tự thay đổi v tăng dần."""
    def __init__(self, db, ql, nv, duyet):
        self.db, self.ql, self.nv, self.duyet, self.nay, self.luc = db, ql, nv, duyet, hom_nay(), bay_gio()
        self.gd = [r[0] for r in db.execute('SELECT id FROM dv_gd WHERE bo=0 ORDER BY thu_tu,id')] or [None]

    def gio(self, ngay, g=9):
        return min(f'{ngay}T{g:02d}:20:00', self.luc)

    def buoc(self, i, uid, viec, luc, nd='', link='', tra_id=None):
        return chen(self.db, 'dv_buoc', dict(hm_id=i, user_id=uid, viec=viec, nd=nd, link=link, luc=luc, tra_id=tra_id))

    def hm(self, ten, nhom, han, tt, lam, **k):
        """tt: 0 đang làm, 1 chờ duyệt, 2 chờ khách, 3 xong."""
        tao = min(cong_ngay(han, -21), cong_ngay(self.nay, -4))
        gui = self.gio(min(cong_ngay(han, -2), cong_ngay(self.nay, -1)), 15)
        xong = self.gio(min(han, self.nay), 10)
        d = dict(ten=f'{ten} (mẫu)', nhom=nhom, han=han, tu=cong_ngay(han, -12), tt=tt, lam_id=lam, duyet_id=self.duyet if lam else None, boi=self.ql, khach_duyet=0, gio=6, gd_id=self.gd[min(1, len(self.gd) - 1)], xong_khi='Người duyệt đồng ý, link mở được',
                 created=self.gio(tao, 8), updated=xong if tt == 3 else gui if tt else self.gio(tao, 8), mau=1, v=self.db.execute('SELECT COALESCE(MAX(v),0)+1 FROM dv_hm').fetchone()[0])
        d |= dict(lan=1, gui_luc=gui, link=LINK) if tt else {}
        d |= dict(duyet_luc=xong, **({'xong_luc': xong} if tt == 3 else {})) if tt > 1 else {}
        i = chen(self.db, 'dv_hm', d | k)
        self.buoc(i, self.ql, 'Tạo hạng mục', d['created'])
        if tt:
            self.buoc(i, lam, dv.BUOC['gui'][1], gui, 'Đã làm xong, mời xem ở link', LINK)
            self.ket_qua(i, lam, gui, xong if tt == 3 else '')
        if tt == 3:
            self.buoc(i, self.duyet, dv.BUOC['duyet'][1], xong, 'Đạt yêu cầu')
        return i

    def ket_qua(self, i, uid, luc, duyet=''):
        for loai, nd, ten in (('link', LINK, 'Bản hoàn chỉnh'), ('chu', 'Đã sửa theo góp ý lần trước, phần số liệu có ghi nguồn.', 'Ghi chú kèm theo')):
            chen(self.db, 'dv_kq', dict(hm_id=i, lan=1, loai=loai, nd=nd, ten=ten, boi=uid, luc=luc, duyet=duyet))

    def nguoi(self, i, loai, *ds):
        self.db.executemany('INSERT OR IGNORE INTO dv_ph(hm_id,loai,ai) VALUES(?,?,?)', [(i, loai, u) for u in ds])


def _hop_dong(t):
    """Hợp đồng đúng một năm, bắt đầu bốn tháng trước, để mọi quý đều có việc: quý đã xong, quý đang chạy, quý sắp tới."""
    tu = t.nay[:8] + '01'
    for _ in range(4):
        tu = cong_ngay(tu, -1)[:8] + '01'
    den = cong_ngay(f'{int(tu[:4]) + 1}{tu[4:]}', -1)
    chung = dict(boi=t.ql, created=t.luc, updated=t.luc, mau=1)
    i = chen(t.db, 'dv_hd', dict(ten='Hợp đồng đồng hành trọn năm (mẫu)', loai='hd', so='HD-02', ky=tu, tu=tu, den=den, bao_truoc=30, tt=1, link=LINK, lam_id=t.ql, chia=1, **chung))
    chen(t.db, 'dv_nk', dict(loai='hd', doi_id=i, user_id=t.ql, viec='Tạo hợp đồng mẫu', luc=t.luc))
    dk = []
    for n, (ten, sl, don_vi, giao) in enumerate((('Kế hoạch, tổng kết theo quý', 2, 'bản', (2, 1)), ('Bộ nội dung mỗi quý', 1, 'bộ', (1, None))), 1):
        dk.append(chen(t.db, 'dv_dk', dict(hd_id=i, so=f'1.{n}', ten=ten, nd='Khối lượng chốt theo quý, nghiệm thu bằng tổng kết quý.', nhom='pham_vi', ben='hp', chu_ky='quy', sl=sl, don_vi=don_vi, thu_tu=n, lam_id=t.nv[n - 1], chia=1, **chung)))
        for q, so in zip((H.ma_ky('quy', tu), H.ma_ky('quy', t.nay)), giao):
            if so is not None:
                t.db.execute("INSERT OR REPLACE INTO dv_dk_ky(dk_id,ky,giao,nhan,boi,luc) VALUES(?,?,?,?,?,?)", (dk[-1], q, so, so if q != H.ma_ky('quy', t.nay) else None, t.ql, t.luc))
    ngay = tu
    for q, ds in enumerate(QUY):  # quý của hợp đồng: ba tháng một, tính từ ngày bắt đầu
        cuoi = ngay
        for _ in range(3):
            cuoi = cong_ngay(cuoi[:8] + '28', 4)[:8] + '01'
        for n, (ten, nhom, phan, khach) in enumerate(ds):
            han = _giua(ngay, cong_ngay(cuoi, -1), phan)
            tt = 3 if han < cong_ngay(t.nay, -3) else 1 if han <= cong_ngay(t.nay, 3) else 0
            k = dict(khach_ten='Người liên hệ (mẫu)', khach_ngay=han) if tt == 3 and khach else {}
            t.hm(ten, nhom, han, tt, t.nv[(q + n) % len(t.nv)], khach_duyet=khach, dk_id=dk[n % 3 % 2], uu=int(n == 3), gd_id=t.gd[min(q, len(t.gd) - 1)], **k)
        ngay = cuoi


def _cay(t):
    """Năm tầng việc, tầng nào cũng có việc xong, việc trễ, việc chờ duyệt để tiến độ dồn lên cha."""
    noi, ma = [], {}
    for tang, ten, nhom, han, tt, ai in CAY:
        i = t.hm(ten, nhom, cong_ngay(t.nay, han), tt, None if ai is None else t.nv[ai], cha_id=noi[tang - 1] if tang else None)
        noi[tang:], ma[ten] = [i], i
    a, b, c = t.nv
    goc, ho_so, kt, bang, anh = (ma[k] for k in ('Ra mắt gói dịch vụ mới', 'Hồ sơ giới thiệu 12 trang', 'Phần thông số kỹ thuật', 'Bảng so sánh ba gói', 'Chụp ảnh minh họa'))
    t.nguoi(goc, 'cl', b, c)
    t.nguoi(ho_so, 'cl', a)
    t.nguoi(ho_so, 'u', c)
    t.nguoi(ho_so, 'gs', t.duyet)
    t.nguoi(kt, 'u', a)
    t.nguoi(bang, 'gs', t.ql)
    luc = t.gio(cong_ngay(t.nay, -1), 14)
    t.db.execute('UPDATE dv_hm SET vuong=?,vuong_luc=?,kho_khan=?,giai_phap=? WHERE id=?', ('Thiếu bảng thông số bản mới nhất', luc, 'Hai tài liệu ghi hai con số khác nhau, chưa biết số nào đúng.', 'Xin phòng kỹ thuật xác nhận một bản duy nhất, tạm để trống ô chưa chắc.', kt))
    t.nguoi(kt, 'v', b, t.duyet)
    goc_td = t.buoc(kt, c, 'Báo vướng', luc, 'Thiếu bảng thông số bản mới nhất')
    t.buoc(kt, b, 'Trao đổi', t.gio(t.nay, 8), 'Mình đang giữ bản tháng trước, gửi bạn xem tạm.', LINK, goc_td)
    t.buoc(kt, c, 'Trao đổi', t.luc, 'Cảm ơn, mình đối chiếu rồi báo lại trong chiều nay.', tra_id=goc_td)
    t.db.execute('UPDATE dv_hm SET hoan=? WHERE id=?', ('Chờ trời nắng để chụp ngoài trời', anh))
    t.db.execute('UPDATE dv_hm SET kho_khan=?,giai_phap=? WHERE id=?', ('Ba gói có vài mục gần giống nhau, khách khó phân biệt.', 'Chỉ giữ năm dòng khác nhau rõ nhất.', bang))


def _nhieu_cap(t, ds_duyet):
    for ten, nhom, han, ai, cac, qua, them in CAP:
        xong, nay = qua >= len(cac), cong_ngay(t.nay, han)
        cap = {c: ds_duyet[u] for c, u in zip(dv_duyet_cap.COT, cac)}
        luc = [t.gio(cong_ngay(t.nay, -1), 16 + n) for n in range(qua)]
        i = t.hm(ten, nhom, nay, 1, t.nv[ai], **cap, cap=0 if xong else qua, cap_ai=','.join(f'{ds_duyet[cac[n]]}:{luc[n]}' for n in range(qua)))
        for n in range(qua):
            t.buoc(i, ds_duyet[cac[n]], f"{dv.BUOC['duyet'][1]} cấp {n + 1}/{len(cac)}", luc[n], 'Đạt yêu cầu')
        for c, u in them.items():
            t.nguoi(i, f'd{c}', ds_duyet[u])
        if xong:
            t.db.execute('UPDATE dv_hm SET tt=3,duyet_luc=?,xong_luc=? WHERE id=?', (luc[-1], luc[-1], i))
            t.db.execute('UPDATE dv_kq SET duyet=? WHERE hm_id=?', (luc[-1], i))


def _bao_cao(t):
    for u in t.nv:
        for ky, nd in GHI.items():
            tu = dv_bc_nguoi.khoang(ky, t.nay)[1]
            t.db.execute('INSERT OR IGNORE INTO dv_bc_ghi(user_id,ky,ngay,nd,updated) VALUES(?,?,?,?,?)', (u, ky, tu, nd, t.luc))


def tao(db, ql, nv, duyet):
    if one(db.execute("SELECT 1 FROM users WHERE mau=1 AND name=?", (DUYET[0][0],))):
        return
    ds_duyet = [duyet, *(chen(db, 'users', dict(name=ten, role=vai, active=1, mau=1)) for ten, vai in DUYET)]
    so = db.execute('SELECT COALESCE(MAX(thu_tu),0) FROM dv_dm').fetchone()[0]
    for n, (ten, con) in enumerate(DM, 1):
        cha = chen(db, 'dv_dm', dict(ten=ten, thu_tu=so + n * 10))
        for k, c in enumerate(con, 1):
            chen(db, 'dv_dm', dict(ten=c, cha_id=cha, thu_tu=so + n * 10 + k))
    t = _Tao(db, ql, list(nv)[:3], duyet)
    _hop_dong(t)
    _cay(t)
    _nhieu_cap(t, ds_duyet)
    _bao_cao(t)


def cho_minh(db, uid, duyet):
    """Chỉ gọi trong kho mẫu tách riêng (kho_mau.py): giao vài việc cho chính người đang xem để các mục "của tôi", "chờ tôi duyệt" cũng có thứ để bấm. duyet: người này có quyền duyệt.
    Trong dự án thật thì không được gọi, vì việc giao cho người thật sẽ thành phiếu giao việc."""
    lay = lambda dk, n: [r[0] for r in db.execute(f'SELECT id FROM dv_hm h WHERE {dk} ORDER BY han,id LIMIT ?', (uid, n))]  # noqa: E731
    ngoai = 'NOT EXISTS(SELECT 1 FROM dv_ph p WHERE p.hm_id=h.id AND p.ai=?)'
    for i in lay(f"tt=0 AND ben='hp' AND lam_id IS NOT NULL AND {ngoai}", 5):
        db.execute('UPDATE dv_hm SET lam_id=? WHERE id=?', (uid, i))
    if duyet:
        for i in lay(f'tt=1 AND duyet2_id IS NULL AND {ngoai}', 3):
            db.execute('UPDATE dv_hm SET duyet_id=? WHERE id=?', (uid, i))
    db.execute('UPDATE dv_sx SET lam_id=? WHERE id IN(SELECT id FROM dv_sx WHERE xong=0 ORDER BY id LIMIT 3)', (uid,))
    db.execute('UPDATE dv_bai SET viet_id=? WHERE id IN(SELECT id FROM dv_bai WHERE tt IN(1,2) ORDER BY id LIMIT 2)', (uid,))


def xoa(db):
    """Gọi TRƯỚC khi xóa hạng mục mẫu và người mẫu. Việc thật đang nằm trong việc mẫu, dùng danh mục mẫu thì gỡ ra, không xóa."""
    hm = '(SELECT id FROM dv_hm WHERE mau=1)'
    db.execute(f'UPDATE dv_hm SET cha_id=NULL WHERE mau=0 AND cha_id IN {hm}')
    db.execute(f'DELETE FROM dv_ph WHERE hm_id IN {hm}')
    dm = [t for ten, con in DM for t in (ten, *con)]
    o = ','.join('?' * len(dm))
    for bang in ('dv_hm', 'dv_yc'):
        db.execute(f"UPDATE {bang} SET nhom='' WHERE mau=0 AND nhom IN({o})", dm)
    db.execute(f'UPDATE dv_dm SET cha_id=NULL WHERE ten NOT IN({o}) AND cha_id IN(SELECT id FROM dv_dm WHERE ten IN({o}))', (*dm, *dm))
    db.execute(f'DELETE FROM dv_dm WHERE ten IN({o})', dm)
