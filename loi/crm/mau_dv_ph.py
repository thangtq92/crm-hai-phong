"""Dữ liệu mẫu phần Phối hợp hai bên: người phía khách, yêu cầu ở mọi trạng thái, việc đang chờ khách, ma trận việc. Gọi sau khi đã có hạng mục mẫu. Dòng mẫu mang mau=1, tên có "(mẫu)", không có thật."""
import json

from . import dv_ben_khach, dv_ht as H, dv_ma_tran as T
from .core import bay_gio, chen, cong_ngay, hom_nay

# (tên, chức danh, vai, phụ trách)
DT = [('Lan Anh', 'Giám đốc', 'quyet', 'Chốt hướng, ngân sách'), ('Quốc Bảo', 'Trưởng phòng marketing', 'dau_moi', 'Nhận và gửi mọi yêu cầu'), ('Thu Hà', 'Trưởng phòng kỹ thuật', 'duyet', 'Duyệt nội dung chuyên môn'), ('Minh Khôi', 'Nhân viên truyền thông', 'lam', 'Chụp ảnh, gửi tư liệu')]
# (tên, nội dung, loại việc, mức gấp, người gửi thứ mấy, trạng thái, gửi cách đây mấy ngày, khách mong sau mấy ngày, mình hẹn sau mấy ngày, phạm vi, trả lời, khách tự gửi)
YC = [('Sửa bảng giá trên website', 'Bảng giá đổi từ đầu tháng tới, nhờ thay ba dòng.', 'Website', 2, 1, 0, 3, 2, None, '', '', 1),
      ('Thêm bài giới thiệu đội kỹ thuật', 'Khách của chúng tôi hay hỏi ai trực tiếp làm.', 'Bài viết, nội dung kênh', 0, 1, 0, 0, 12, None, '', '', 1),
      ('Làm tờ rơi cho hội chợ', 'Cần tờ rơi hai mặt.', 'Thiết kế, ảnh, video', 1, 3, 1, 6, 15, None, '', 'Tờ rơi khổ nào, in bao nhiêu bản, hội chợ ngày nào?', 1),
      ('Đổi ảnh trang chủ', 'Ảnh hiện tại đã cũ.', 'Website', 1, 1, 2, 9, 4, 6, 'trong', 'Nhận, sẽ thay cùng đợt cập nhật trang chủ.', 1),
      ('Viết thêm thư mời khách cũ', 'Một thư ngắn mời quay lại.', 'Bài viết, nội dung kênh', 0, 1, 2, 12, None, -1, 'ngoai', 'Nhận làm thêm lần này.', 0),
      ('Quay phim nhà máy bằng máy bay', 'Muốn có cảnh nhìn từ trên cao.', 'Thiết kế, ảnh, video', 0, 0, 3, 20, None, None, '', 'Chưa nằm trong hợp đồng. Khi hai bên ký phụ lục thì mở lại yêu cầu này.', 0),
      ('Sửa số điện thoại chân trang', 'Đổi sang số tổng đài.', 'Website', 1, 1, 4, 18, -15, -16, 'trong', 'Đã sửa xong trên mọi trang.', 1)]
# hạng mục phía khách: (tên, vai trong DT làm hoặc duyệt, trạng thái, hạn sau mấy ngày, số ngày khách đã trễ các lần trước)
KH = [('Gửi ảnh nhà xưởng bản gốc', 3, 0, -2, 0), ('Gửi danh sách khách cũ', 3, 0, 5, 0), ('Duyệt bài giới thiệu dịch vụ', 2, 2, -4, 1), ('Duyệt bố cục trang liên hệ', 1, 2, 2, 3)]


def tao(db, ql, nv):
    nay = hom_nay()
    nhay = lambda n: '' if n is None else cong_ngay(nay, n)  # noqa: E731
    chung = lambda n, boi=ql: dict(boi=boi, created=f'{nhay(-n)}T09:00:00', updated=f'{nhay(-n)}T09:00:00', mau=1)  # noqa: E731
    dt = [chen(db, 'dv_dt', dict(ten=f'{t} (mẫu)', chuc=c, vai=v, phan=p, **chung(30))) for t, c, v, p in DT]
    gd = (db.execute('SELECT id FROM dv_gd WHERE mau=1 AND bo=0 ORDER BY thu_tu DESC LIMIT 1').fetchone() or [None])[0]
    v = db.execute('SELECT COALESCE(MAX(v),0) FROM dv_hm').fetchone()[0]

    def hm(ten, n, **k):
        nonlocal v
        v += 1
        i = chen(db, 'dv_hm', dict(ten=f'{ten} (mẫu)', gd_id=gd, v=v, chia=1, **chung(n)) | k)
        chen(db, 'dv_buoc', dict(hm_id=i, user_id=ql, viec='Tạo hạng mục', luc=f'{nhay(-n)}T09:00:00'))
        return i
    for ten, ai, tt, han, tre in KH:
        k = dict(tt=2, ben='hp', lam_id=nv[0], khach_duyet=1, dt_duyet=dt[ai], han=nhay(han), khach_han=nhay(han), gui_luc=f'{nhay(-8)}T10:00:00', duyet_luc=f'{nhay(-7)}T15:00:00') if tt else dict(tt=0, ben='khach', lam_ngoai=f'{DT[ai][0]} (mẫu)', khach_duyet=0, dt_lam=dt[ai], han=nhay(han))
        hm(ten, 10, nhom='Tư liệu, hình ảnh' if not tt else 'Nội dung', tre_khach=tre, khach_lan=1 if tre else 0, **k)
    for n, (ten, nd, nhom, uu, ai, tt, cach, mong, hen, pv, tra, tu_gui) in enumerate(YC):
        k = chung(cach, None if tu_gui else ql)
        y = chen(db, 'dv_yc', dict(ten=f'{ten} (mẫu)', nd=nd, nhom=nhom, uu=uu, dt_id=dt[ai], xl_id=nv[n % 3] if tt else None, tt=tt, mong=nhay(mong), hen=nhay(hen), pham_vi=pv, tra_loi=tra, tra_han=H.lam_viec(nhay(-cach), 1), tra_luc=f'{nhay(1 - cach)}T14:00:00' if tt else '', **k))
        chen(db, 'dv_nk', dict(loai='yc', doi_id=y, user_id=k['boi'], viec='Nhận yêu cầu từ cổng đối tác' if tu_gui else 'Ghi yêu cầu của khách', nd=f'{DT[ai][0]} (mẫu)' if tu_gui else '', luc=k['created']))
        if tt in (2, 4):
            i = hm(ten, max(1, cach - 1), nhom=nhom, uu=uu, lam_id=nv[n % 3], duyet_id=None, han=nhay(hen), khach_duyet=0, yc_id=y, tt=3 if tt == 4 else 0, **({'xong_luc': f'{nhay(hen)}T16:00:00', 'duyet_luc': f'{nhay(hen)}T16:00:00'} if tt == 4 else {}))
            db.execute('UPDATE dv_yc SET hm_id=? WHERE id=?', (i, y))
        if tt:
            chen(db, 'dv_nk', dict(loai='yc', doi_id=y, user_id=ql, viec=['', 'Hỏi khách thêm', 'Nhận, hẹn khách', 'Từ chối', 'Đã xong, báo lại khách'][tt], nd=tra, luc=f'{nhay(1 - cach)}T14:00:00'))
    if not T.xem(db)['hang']:  # chỉ khi dự án chưa có ma trận thật. Dấu mau để lúc xóa mẫu biết đây không phải bảng của họ
        co = {c['k'] for c in T.cot(db)}
        db.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', (T.KHOA, json.dumps({'hang': [{'ten': t, 'o': {k: x for k, x in o.items() if k in co}} for t, o in T.MAU], 'updated': bay_gio(), 'boi': ql, 'mau': 1}, ensure_ascii=False)))


def xoa(db):
    """Gọi trước khi xóa hạng mục mẫu và người mẫu. Hạng mục mẫu của phần này do mau_dich_vu.xoa dọn cùng các hạng mục khác. Dòng thật đang trỏ vào dòng mẫu thì gỡ liên kết, không xóa."""
    dt, yc, hm = ('IN(SELECT id FROM dv_dt WHERE mau=1)', 'IN(SELECT id FROM dv_yc WHERE mau=1)', 'IN(SELECT id FROM dv_hm WHERE mau=1)')
    for bang, cot in (('dv_hm', 'dt_lam'), ('dv_hm', 'dt_duyet'), ('dv_yc', 'dt_id'), ('dv_dk', 'dt_id'), ('dv_dk_ky', 'dt_id')):
        db.execute(f'UPDATE {bang} SET {cot}=NULL WHERE {cot} {dt}')
    for (i,) in db.execute(f'SELECT id FROM dv_dt WHERE id {dt}').fetchall():
        dv_ben_khach.go(db, i, True)
    db.execute(f"DELETE FROM dv_ph WHERE loai='dt' AND ai {dt} OR hm_id {hm}")
    db.execute(f'UPDATE dv_hm SET yc_id=NULL WHERE yc_id {yc}')
    db.execute(f'UPDATE dv_yc SET hm_id=NULL WHERE hm_id {hm}')
    db.execute(f"DELETE FROM dv_nk WHERE loai='yc' AND doi_id {yc} OR loai='dt' AND doi_id {dt}")
    for bang in ('dv_yc', 'dv_dt'):
        db.execute(f'DELETE FROM {bang} WHERE mau=1')
    nv = '(SELECT id FROM users WHERE mau=1)'
    db.execute(f'UPDATE dv_yc SET xl_id=NULL WHERE xl_id IN {nv}')
    # yêu cầu thật do người mẫu ghi thì chuyển sang quản lý. Không để trống: trống nghĩa là khách tự gửi
    for bang in ('dv_yc', 'dv_dt'):
        db.execute(f"UPDATE {bang} SET boi=(SELECT MIN(id) FROM users WHERE mau=0 AND role='quanly') WHERE boi IN {nv}")
    r = db.execute('SELECT value FROM settings WHERE key=?', (T.KHOA,)).fetchone()
    if r and json.loads(r[0]).get('mau'):
        db.execute('DELETE FROM settings WHERE key=?', (T.KHOA,))
