"""Dữ liệu mẫu cho Trợ lý chuyên môn: hai skill, ba tệp bối cảnh (một tệp nội bộ), ba lượt ở ba trạng thái; bốn thợ và bốn đơn của Xưởng ấn phẩm. Tên, số liệu đều bịa, không gọi AI."""
from . import dv_ap, dv_tc as T, dv_tc_chay as R  # noqa: F401 - dv_ap khai bảng mà xoa() phải dọn
from .core import bay_gio, chen, cong_ngay, hom_nay

CTX = [('mau-gioi-thieu', 'Giới thiệu công ty (mẫu)', 0, '# Công ty mẫu A\nLàm thiết bị nâng hạ từ năm 2010. Đã bàn giao 12 cầu trục cho nhà máy mẫu.\n\n- Tải trọng lớn nhất đã làm: 50 tấn\n- Bảo hành: 24 tháng'),
       ('mau-giong', 'Giọng thương hiệu (mẫu)', 0, 'Viết ngắn, nêu việc đã làm trước, nêu lợi ích sau. Không khen chung chung. Xưng "chúng tôi".'),
       ('mau-noi-bo', 'Ghi chú nội bộ (mẫu)', 1, 'Tệp nội bộ mẫu: khách chưa cho nêu tên, chỉ người quản lý đọc. AI không nhận được tệp này.')]
SKILL = [('mau-viet-bai', 'Viết bài mạng xã hội (mẫu)', 'lam', 'Người viết nội dung', ['Viết bài giới thiệu dự án vừa bàn giao', 'Viết bài mời khách thăm nhà máy'], [dict(k='chu_de', ten='Chủ đề', goi_y='Bài nói về việc gì', bat_buoc=True), dict(k='nguoi_doc', ten='Người đọc', goi_y='Ví dụ: giám đốc kỹ thuật nhà máy', bat_buoc=False)],
          '1. Mở bằng việc cụ thể.\n2. Nêu số liệu có trong bối cảnh.\n3. Kết bằng một câu mời.', 'Một bài 120 tới 180 chữ.', ['mau-gioi-thieu', 'mau-giong', 'mau-noi-bo']),
         ('mau-soi-bai', 'Soi bài trước khi đăng (mẫu)', 'kiem', 'Người biên tập', ['Soi bài này giúp tôi'], [dict(k='bai', ten='Bài cần soi', goi_y='Dán cả bài', bat_buoc=True)], 'Đọc từng câu, chỉ ra chỗ sai và viết lại.', 'Bản đã sửa.', ['mau-giong'])]
NHAP = '## Cầu trục 50 tấn đã chạy\n\nChúng tôi vừa bàn giao cầu trục 50 tấn cho nhà máy mẫu. Đây là chiếc thứ 12 đội đã làm, và là sản phẩm tốt nhất thị trường.\n\nMời anh chị tới xem máy chạy.'
CHOT = '## Cầu trục 50 tấn đã chạy\n\nChúng tôi vừa bàn giao cầu trục 50 tấn cho nhà máy mẫu. Đây là chiếc thứ 12 đội đã làm, bảo hành 24 tháng.\n\nThời gian lắp đặt: [CẦN XÁC NHẬN].\n\nMời anh chị tới xem máy chạy.'
SO = dict(dat=True, diem=92, nhan_xet='Số 50 tấn và 12 chiếc khớp với bối cảnh.', loi=[dict(muc='nhe', cho='nhà máy mẫu', ly_do='Chưa nói bàn giao ngày nào', sua='Thêm ngày bàn giao nếu có')])
GIONG = dict(dat=False, diem=74, nhan_xet='Còn một câu tự khen không có căn cứ.', loi=[dict(muc='nang', cho='là sản phẩm tốt nhất thị trường', ly_do='Tự khen, không có tài liệu chứng minh', sua='Nêu thời gian bảo hành')])
LUOT = [('Viết bài giới thiệu cầu trục vừa bàn giao', 'cho_duyet', 0, 0), ('Viết bài mời khách thăm nhà máy', 'dat', 6, 1), ('Viết bài tuyển thợ hàn', 'cho_ai', 0, 2)]  # yêu cầu, trạng thái, cách đây mấy ngày, nhân viên thứ mấy

# Xưởng ấn phẩm: loại -> (tên thợ, ô riêng, việc mẫu)
THO = {'anh': ('Thợ ảnh', 'Cỡ cần dùng', 'Ba ảnh bài đăng nói một ý, xem xong thì nhắn tin'), 'landing': ('Thợ landing page', 'Bán gì, cho ai', 'Trang một món hàng, để lại số điện thoại'),
       'bao_cao': ('Thợ báo cáo', 'Số liệu', 'Báo cáo tháng cho giám đốc, xem xong biết giữ kênh nào'), 'slide': ('Thợ slide', 'Trình cho ai', 'Giới thiệu công ty cho buổi gặp đầu')}
DON = [('anh', 'Bộ ảnh giới thiệu cầu trục', 'Giám đốc nhà máy xem, bấm nhắn tin hỏi', '4:5 và 9:16', 'dat', 5, 0, 1), ('landing', 'Trang mời thăm nhà máy', 'Khách mới xem, để lại số điện thoại', 'Buổi thăm nhà máy, cho trưởng phòng kỹ thuật', 'cho_duyet', 1, 1, 0),
       ('bao_cao', 'Báo cáo kênh tháng trước', 'Giám đốc xem, chọn kênh giữ lại', 'Kênh,Khách hỏi\nFacebook,12\nWebsite,8', 'cho_ai', 0, 2, 0), ('slide', 'Slide giới thiệu công ty', 'Khách mới nghe, hẹn buổi tiếp theo', 'Giám đốc công ty xây dựng', 'dat', 9, 1, 0)]  # loại, tên, đề, ô riêng, trạng thái, mấy ngày trước, nhân viên, làm khuôn


def tao(db, ql, nv, duyet):
    if db.execute('SELECT 1 FROM dv_tc_skill WHERE mau=1').fetchone():
        return
    luc = bay_gio()
    chung = dict(boi=ql, created=luc, updated=luc, mau=1)
    for ma, ten, mat, nd in CTX:
        chen(db, 'dv_tc_ctx', dict(ma=ma, ten=ten, noi_dung=nd, mat=mat, **chung))
    sk = [chen(db, 'dv_tc_skill', dict(ma=ma, ten=ten, tang=tang, vai_tro=vai, viec_mau=T.gon(viec), dau_vao=T.gon(vao), huong_dan=hd, dau_ra=ra, ctx=T.gon(ctx), **chung)) for ma, ten, tang, vai, viec, vao, hd, ra, ctx in SKILL]
    for de, tt, cach, n in LUOT:
        _luot(db, sk[0], de, tt, cach, nv[n], duyet, {'chu_de': de}, CHOT)
    for loai, ten, de, rieng, tt, cach, n, khuon in DON:
        tho, o, viec = THO[loai]
        ma = dv_ap.LOAI[loai][1]
        s = db.execute('SELECT id FROM dv_tc_skill WHERE ma=?', (ma,)).fetchone()  # dự án đã có thợ thật thì dùng thợ đó, không đè
        s = s[0] if s else chen(db, 'dv_tc_skill', dict(ma=ma, ten=f'{tho} (mẫu)', tang='lam', vai_tro=tho, viec_mau=T.gon([viec]), dau_vao=T.gon([dict(k='rieng', ten=o, goi_y='', bat_buoc=True)]), huong_dan='Làm ra sản phẩm theo đề bài.', dau_ra='## Sản phẩm', ctx='[]', **chung))
        i, khi = _luot(db, s, f'{ten} (mẫu)\n\n{de}', tt, cach, nv[n], duyet, {'rieng': rieng}, f'## Sản phẩm\n- [Bản xem mẫu](https://example.com/{loai})\n\n## Cách dùng\nĐây là bài mẫu, link chỉ để minh họa.')
        chen(db, 'dv_ap', dict(loai=loai, ten=f'{ten} (mẫu)', de=de, luot_id=i, phu_id=nv[n], boi=nv[n], han=cong_ngay(hom_nay(), 3), la_khuon=khuon, giu='Nền sáng, chữ to, một nút' if khuon else '', created=khi, updated=khi, mau=1))


def _luot(db, skill, de, tt, cach, nguoi, duyet, vao, chot):
    """Một lượt mẫu ở trạng thái tt, tạo cách đây `cach` ngày. -> (mã lượt, lúc tạo)"""
    khi = f'{cong_ngay(hom_nay(), -cach)}T08:30:00' if cach else bay_gio()
    l = dict(skill_id=skill, skill_ban=1, de=de if '(mẫu)' in de else f'{de} (mẫu)', dau_vao=T.gon(vao), so_luong=3, cong_lam='chep', cong_kiem='chep', tt=tt, nguoi=nguoi, duyet_id=duyet if tt == 'dat' else None, created=khi, updated=khi, xong='' if tt == 'cho_ai' else khi, mau=1)
    l['id'] = chen(db, 'dv_tc_luot', l)
    R.them_vong(db, l, 1)
    if tt == 'cho_ai':
        return l['id'], khi
    kiem = {'soi_so': SO, 'soi_loi': GIONG if tt == 'cho_duyet' else SO}
    for k in ('lam', 'soi_so', 'soi_loi', 'chot', 'may'):
        db.execute("UPDATE dv_tc_buoc SET tt='xong',bat_dau=?,xong=?,md=?,sua_gi=?,kiem=? WHERE luot_id=? AND k=?", (khi, khi, {'lam': NHAP if chot is CHOT else chot, 'chot': chot}.get(k, kiem[k]['nhan_xet'] if k in kiem else ''), '- Bỏ câu tự khen\n- Thêm thời gian bảo hành' if k == 'chot' else '', T.gon(kiem[k]) if k in kiem else '', l['id'], k))
    db.execute('UPDATE dv_tc_vong SET may=? WHERE luot_id=?', (T.gon(dict(tu_cam=[], so_la=[], can_xn=1)), l['id']))
    db.execute('UPDATE dv_tc_luot SET diem=?,loi_nang=?,lech=? WHERE id=?', (*(R.tom(R.cac_buoc(db, l, 1))[c] for c in ('diem', 'loi_nang', 'lech')), l['id']))
    return l['id'], khi


def xoa(db):
    """Gọi trước khi xóa người mẫu. Người thật chạy thử trên skill mẫu thì lượt đó cũng đi theo skill."""
    cua = '(SELECT id FROM dv_tc_luot WHERE mau=1 OR skill_id IN(SELECT id FROM dv_tc_skill WHERE mau=1))'
    for bang in ('dv_tc_buoc', 'dv_tc_vong'):
        db.execute(f'DELETE FROM {bang} WHERE luot_id IN {cua}')
    db.execute(f'UPDATE dv_hm SET bo=1 WHERE ap_id IN(SELECT id FROM dv_ap WHERE luot_id IN {cua})')
    db.execute(f'DELETE FROM dv_ap WHERE luot_id IN {cua}')
    db.execute(f'DELETE FROM dv_tc_luot WHERE id IN {cua}')
    for loai, bang in (('skill', 'dv_tc_skill'), ('ctx', 'dv_tc_ctx')):
        db.execute(f'DELETE FROM dv_tc_ban WHERE loai=? AND doi_id IN(SELECT id FROM {bang} WHERE mau=1)', (loai,))
        db.execute(f'DELETE FROM {bang} WHERE mau=1')
    nv = '(SELECT id FROM users WHERE mau=1)'
    for bang, cot in (('dv_tc_luot', 'nguoi'), ('dv_tc_luot', 'duyet_id'), ('dv_tc_skill', 'boi'), ('dv_tc_ctx', 'boi'), ('dv_tc_ban', 'boi'), ('dv_ap', 'boi'), ('dv_ap', 'phu_id')):
        db.execute(f'UPDATE {bang} SET {cot}=NULL WHERE {cot} IN {nv}')
