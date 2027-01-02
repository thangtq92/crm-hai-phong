"""Dữ liệu mẫu phần Nguồn lực và Skill của dự án Dịch vụ: khung kỹ năng, đánh giá hai đội, đơn vị thuê ngoài có điểm sáu tháng, skill và các lần dùng. Tên có "(mẫu)", không ai có thật.
xoa() phải gọi TRƯỚC mau_dv_mkt.xoa(), vì hàm đó xóa dòng mẫu của dv_ag, dv_sk mà điểm và lần dùng đang trỏ tới."""
import datetime as dt

from . import dv_ag, dv_ht as ht, dv_luc as luc
from .core import bay_gio, chen, cong_ngay, hom_nay, one
from .dv_sk_mau import MAU

NGUOI = [('Người quyết định (mẫu)', 'Giám đốc', 'quyet'), ('Đầu mối (mẫu)', 'Trưởng phòng marketing', 'dau_moi'), ('Nhân viên nội dung (mẫu)', 'Nhân viên marketing', 'lam'), ('Nhân viên thiết kế (mẫu)', 'Nhân viên thiết kế', 'lam')]
# mỗi người: {thứ tự kỹ năng trong khung mẫu: (mức có, mức cần, hướng, vướng)}. Trống hướng là chưa chọn
DT = [{1: (2, 3, 'thue', ''), 2: (2, 2, '', ''), 3: (4, 3, '', '')}, {0: (1, 3, 'thue', ''), 2: (2, 3, 'dao_tao', ''), 3: (3, 3, '', ''), 9: (1, 3, '', ''), 10: (3, 3, '', ''), 12: (2, 2, '', '')},
      {3: (2, 3, 'tu_lam', ''), 4: (2, 3, 'dao_tao', ''), 13: (1, 2, 'dao_tao', '')}, {5: (3, 3, '', ''), 6: (1, 2, '', 'cong_cu')}]
NV = [{0: (3, 3, '', ''), 1: (3, 3, '', ''), 2: (3, 3, '', ''), 9: (2, 2, '', ''), 12: (3, 3, '', '')}, {4: (4, 3, '', ''), 8: (3, 2, '', ''), 13: (3, 2, '', '')}, {5: (2, 3, 'tu_lam', 'gio'), 6: (1, 2, 'thue', ''), 13: (2, 2, '', '')}]
BANG = {True: 'Ba bài gần nhất đều phải sửa từ hai lần trở lên, người khác hoàn thiện giúp', False: 'Tự làm trọn hai việc trong quý, không phải làm lại'}
# (tên, mảng, phạm vi, ai thuê, bắt đầu, hết hạn, đang giữ gì, đang thuê, điểm từng tháng từ cũ tới mới theo thứ tự TIEU_CHI)
AG = [('Đơn vị chạy quảng cáo', 'Quảng cáo', 'Đặt và tối ưu quảng cáo, gửi số liệu thứ Hai hằng tuần', 'khach', -300, 38, 'Tài khoản quảng cáo, quyền quản trị Page', 1, [(4, 4, 4, 3, 4, 3), (4, 4, 3, 3, 4, 3), (3, 3, 3, 3, 3, 2), (3, 3, 3, 3, 3, 2), (2, 3, 3, 2, 3, 2)]),
      ('Nhóm quay dựng', 'Video', 'Bốn video một tháng, giao tệp gốc sau khi duyệt', 'hp', -150, 210, '', 1, [(3, 3, 2, 3, 3, 4), (3, 4, 3, 3, 4, 4), (4, 4, 4, 3, 4, 4)]),
      ('Studio thiết kế', 'Thiết kế', '', 'khach', -90, None, '', 1, [(None, 4, 3, 3, 4, None)]), ('Cộng tác viên thiết kế', 'Thiết kế', 'Ấn phẩm sự kiện, tính theo việc', 'hp', -60, 120, '', 1, []),
      ('Đơn vị làm website cũ', 'Website, SEO', 'Dựng website, đã bàn giao', 'khach', -500, -40, 'Tên miền, máy chủ', 0, [])]
# khóa bộ mẫu -> (trạng thái, [(kết quả, lý do, phút tiết kiệm)])
SK = {'bai': (1, [(2, '', 40), (2, '', 35), (1, 'giong', 20), (2, '', 45), (2, '', 30), (1, 'su_that', 10), (2, '', 40)]), 'tuan': (1, [(2, '', 50), (2, '', 55), (1, 'dau_vao', 25), (2, '', 60)]),
      'doi_thu': (1, [(1, 'su_that', 0), (0, 'su_that', -30), (2, '', 60), (1, 'cach_lam', 15), (0, 'su_that', -20), (None, '', None)]), 'brief': (0, [(1, 'dau_vao', 10)])}


def tao(db, ql, nv):
    nay = hom_nay()
    luc_ = lambda n, g='09:15:00': min(f'{cong_ngay(nay, -n)}T{g}', bay_gio())  # noqa: E731
    if not luc.khung(db)['ds']:
        luc.ghi_khung(db, [dict(zip(('ten', 'mang', 'can'), k)) for k in luc.KHUNG_MAU], mau=1)
    ten = [k[0] for k in luc.KHUNG_MAU]
    dt_ = [r[0] for r in db.execute('SELECT id FROM dv_dt WHERE mau=1 AND bo=0 ORDER BY id LIMIT 4')]
    for t, chuc, vai in NGUOI[len(dt_):] if not dt_ else []:  # phần Phối hợp đã tạo người mẫu thì dùng lại
        dt_.append(chen(db, 'dv_dt', dict(ten=t, chuc=chuc, vai=vai, created=luc_(30), updated=luc_(30), mau=1)))
    for loai, ai, ds in (('dt', dt_, DT), ('u', nv, NV)):
        for i, nguoi in enumerate(ai[:len(ds)]):
            for k, (muc, can, huong, chan) in ds[i].items():
                lui = 200 if (loai, i, k) == ('dt', 0, 2) else 12 + i
                j = chen(db, 'dv_nl', dict(loai=loai, ai=nguoi, ky_nang=ten[k], muc=muc, can=can, bang=BANG[muc < can], huong=huong, chan=chan, xn='Đầu mối (mẫu)' if loai == 'dt' and i > 1 else '', boi=ql, ngay=cong_ngay(nay, -lui), updated=luc_(lui), mau=1))
                chen(db, 'dv_nk', dict(loai='nl', doi_id=j, user_id=ql, viec=f'{ten[k]}: chấm lần đầu, mức {muc}', nd=BANG[muc < can], luc=luc_(lui)))
    for n, (t, mang, pv, boi, tu, den, giu, tt, diem) in enumerate(AG):
        i = chen(db, 'dv_ag', dict(ten=f'{t} (mẫu)', mang=mang, pham_vi=pv, dau_moi='Người liên hệ (mẫu)', thue_boi=boi, tu=cong_ngay(nay, tu), den=cong_ngay(nay, den) if den else '', giu_gi=giu, lam_id=nv[n % len(nv)], tt=tt, boi=ql, created=luc_(40), updated=luc_(40), mau=1))
        chen(db, 'dv_nk', dict(loai='ag', doi_id=i, user_id=ql, viec='Thêm đơn vị', luc=luc_(40)))
        th = dt.date.fromisoformat(dv_ag.thang_truoc() + '-01')
        for d in reversed(diem):
            chen(db, 'dv_ag_diem', dict(zip(dv_ag.TIEU_CHI, d)) | dict(ag_id=i, ky=ht.ma_ky('thang', th.isoformat()), nx='Số liệu gửi chậm, phải nhắc hai lần, chưa đưa cách đo' if 2 in d else '', boi=ql, luc=luc_(20)))
            th = (th - dt.timedelta(1)).replace(day=1)
    hm = [r[0] for r in db.execute('SELECT id FROM dv_hm WHERE mau=1 AND bo=0 ORDER BY id LIMIT 12')] or [None]
    for ma, (tt, lan) in SK.items():
        i = chen(db, 'dv_sk', MAU[ma] | dict(ten=f"{MAU[ma]['ten']} (mẫu)", tt=tt, giu_id=nv[0] if ma != 'tuan' else None, boi=ql, created=luc_(60), updated=luc_(45), mau=1))
        chen(db, 'dv_nk', dict(loai='sk', doi_id=i, user_id=ql, viec='Thêm từ bộ mẫu', luc=luc_(60)))
        for n, (kq, ly, phut) in enumerate(lan):
            chen(db, 'dv_sk_dung', dict(sk_id=i, pb=1, hm_id=hm[n % len(hm)], user_id=nv[n % len(nv)], luc=luc_(max(1, 30 - n * 4), '14:20:00'), kq=kq, ly=ly, phut=phut, nx='Có câu không tìm thấy nguồn' if ly == 'su_that' else '', mau=1))


def xoa(db):
    """Dòng thật đang trỏ vào dòng mẫu thì gỡ liên kết, không xóa."""
    db.execute("DELETE FROM dv_nk WHERE loai='nl' AND doi_id IN(SELECT id FROM dv_nl WHERE mau=1 OR (loai='u' AND ai IN(SELECT id FROM users WHERE mau=1)) OR (loai='dt' AND ai IN(SELECT id FROM dv_dt WHERE mau=1)))")
    db.execute("DELETE FROM dv_nk WHERE loai='nl_u' AND doi_id IN(SELECT id FROM users WHERE mau=1) OR loai='nl_dt' AND doi_id IN(SELECT id FROM dv_dt WHERE mau=1)")
    db.execute("DELETE FROM dv_nl WHERE mau=1 OR (loai='u' AND ai IN(SELECT id FROM users WHERE mau=1)) OR (loai='dt' AND ai IN(SELECT id FROM dv_dt WHERE mau=1))")
    db.execute('DELETE FROM dv_ag_diem WHERE ag_id IN(SELECT id FROM dv_ag WHERE mau=1)')
    db.execute('DELETE FROM dv_sk_dung WHERE mau=1 OR sk_id IN(SELECT id FROM dv_sk WHERE mau=1)')
    db.execute('UPDATE dv_sk_dung SET hm_id=NULL WHERE hm_id IN(SELECT id FROM dv_hm WHERE mau=1)')
    db.execute('UPDATE dv_kenh SET ag_id=NULL WHERE ag_id IN(SELECT id FROM dv_ag WHERE mau=1)')
    for loai, bang in (('ag', 'dv_ag'), ('sk', 'dv_sk')):
        db.execute(f'DELETE FROM dv_nk WHERE loai=? AND doi_id IN(SELECT id FROM {bang} WHERE mau=1)', (loai,))
        db.execute(f'DELETE FROM {bang} WHERE mau=1')
    db.execute(f"DELETE FROM dv_dt WHERE mau=1 AND ten IN({','.join('?' * len(NGUOI))})", [n[0] for n in NGUOI])
    if luc.khung(db).get('mau') and not one(db.execute('SELECT 1 FROM dv_nl LIMIT 1')):  # đã chấm người thật theo khung này thì giữ khung
        db.execute('DELETE FROM settings WHERE key=?', (luc.KHOA,))
    for bang, cot in (('dv_nl', 'boi'), ('dv_ag', 'lam_id'), ('dv_ag', 'boi'), ('dv_ag_diem', 'boi'), ('dv_sk', 'giu_id'), ('dv_sk', 'boi'), ('dv_sk_dung', 'user_id')):
        db.execute(f'UPDATE {bang} SET {cot}=NULL WHERE {cot} IN(SELECT id FROM users WHERE mau=1)')
