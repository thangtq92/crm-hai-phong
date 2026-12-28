"""Bộ kế hoạch marketing có sẵn để áp dụng vào dự án Dịch vụ: chiến dịch, hạng mục, bài, chỉ số. Mục tiêu và ngân sách để trống cho người lập kế hoạch tự đặt, bộ mẫu không điền số thay.
Ngày trong bộ mẫu tính từ ngày bắt đầu người dùng chọn. Thứ gì đã có cùng tên thì bỏ qua, nên áp lại không sinh trùng."""
from . import dich_vu, dv_cd, dv_kpi, dv_mkt as M
from .core import Loi, bo_dau, cong_ngay, doc_ngay, nhat_ky

PHAN = {'cd': 'Chiến dịch', 'hm': 'Hạng mục', 'bai': 'Bài nội dung', 'kpi': 'Chỉ số tháng'}
# chiến dịch: (tên, mục tiêu, kênh, ngày bắt đầu, ngày kết thúc, chỉ số [(tên, đơn vị)])
# hạng mục: (tên, chiến dịch thứ mấy, hạn, làm sau hạng mục thứ mấy hoặc None, điều kiện xong)
# bài: (tên, kênh, chiến dịch thứ mấy, ngày đăng)
BO = {
    'thuong-hieu': dict(ten='Ra mắt thương hiệu, bán cho doanh nghiệp', mo_ta='90 ngày: dựng nền, ra mắt, rồi tạo khách tiềm năng', ngay=90, icon='loa',
        cd=[('Dựng nền thương hiệu', 'Có đủ thông điệp, website và bộ tài liệu trước ngày ra mắt', ['web', 'in'], 0, 29, [('Trang chính đã xong', 'trang'), ('Tài liệu bán hàng đã xong', 'tài liệu')]),
            ('Ra mắt', 'Khách mục tiêu biết tới thương hiệu và vào website', ['web', 'in', 'fb', 'mail', 'sk'], 30, 59, [('Lượt tiếp cận', 'lượt'), ('Lượt truy cập website', 'lượt')]),
            ('Tạo khách tiềm năng', 'Doanh nghiệp để lại thông tin và đặt lịch trao đổi', ['web', 'in', 'mail'], 60, 89, [('Khách tiềm năng', 'khách'), ('Cuộc hẹn', 'cuộc')])],
        hm=[('Chốt chân dung khách mục tiêu', 0, 5, None, 'Có một trang mô tả, người lập kế hoạch đồng ý'), ('Chốt thông điệp chính', 0, 10, 0, 'Một câu chính và ba ý chứng minh có nguồn'), ('Trang chủ và trang dịch vụ', 0, 24, 1, 'Mở được trên điện thoại, biểu mẫu gửi được'), ('Hồ sơ năng lực', 0, 27, 1, 'Bản PDF đã duyệt'),
            ('Gắn đo lường website', 0, 28, 2, 'Thấy được lượt xem và lượt gửi biểu mẫu'), ('Danh sách khách mời ngày ra mắt', 1, 35, None, 'Có tên, đơn vị, người mời'), ('Kịch bản sự kiện ra mắt', 1, 40, 5, 'Đã duyệt kịch bản và phân công'), ('Trang nhận tài liệu', 2, 64, None, 'Khách gửi thông tin thì nhận được tài liệu'), ('Bộ email nuôi khách', 2, 68, 7, 'Đủ 4 email, gửi thử được')],
        bai=[('Vì sao chúng tôi làm điều này', 'in', 0, 14), ('Ba vấn đề khách hàng hay gặp', 'web', 0, 21), ('Thông báo ngày ra mắt', 'fb', 1, 30), ('Thông báo ngày ra mắt', 'in', 1, 30), ('Thư mời sự kiện ra mắt', 'mail', 1, 33), ('Sự kiện ra mắt', 'sk', 1, 45), ('Nhìn lại ngày ra mắt', 'in', 1, 48),
             ('Câu chuyện khách hàng đầu tiên', 'web', 2, 62), ('Hướng dẫn chọn nhà cung cấp', 'web', 2, 68), ('Mời tải tài liệu hướng dẫn', 'in', 2, 70), ('Email gửi tài liệu hướng dẫn', 'mail', 2, 71)]),
    'khach-tiem-nang': dict(ten='Thu khách tiềm năng trong tháng', mo_ta='30 ngày: một tài liệu hay, một trang nhận, kéo khách về và chăm', ngay=30, icon='khach',
        cd=[('Thu khách tiềm năng tháng này', 'Khách để lại thông tin để nhận tài liệu, đội bán hàng gọi lại', ['web', 'fb', 'in', 'zalo', 'mail'], 0, 29, [('Khách tiềm năng', 'khách'), ('Khách tiềm năng đủ điều kiện', 'khách'), ('Cuộc hẹn', 'cuộc')])],
        hm=[('Chọn chủ đề tài liệu tặng khách', 0, 2, None, 'Đội bán hàng đồng ý chủ đề'), ('Viết và thiết kế tài liệu', 0, 7, 0, 'Bản PDF đã duyệt'), ('Trang nhận tài liệu', 0, 9, 1, 'Gửi thử biểu mẫu được, có trang cảm ơn'), ('Quy ước khách đủ điều kiện', 0, 5, None, 'Đội bán hàng và marketing cùng đồng ý'), ('Mẫu quảng cáo', 0, 10, 1, 'Ít nhất 3 mẫu đã duyệt'), ('Tổng kết chiến dịch', 0, 30, None, 'Có số thật so với mục tiêu, ba việc rút ra')],
        bai=[('Bài giới thiệu tài liệu', 'web', 0, 10), ('Mời nhận tài liệu miễn phí', 'fb', 0, 11), ('Mời nhận tài liệu miễn phí', 'in', 0, 11), ('Tin nhắn mời nhận tài liệu', 'zalo', 0, 12), ('Một ý hay trong tài liệu', 'fb', 0, 16), ('Email chăm khách lần 1', 'mail', 0, 14), ('Email chăm khách lần 2', 'mail', 0, 18), ('Khách hàng hỏi, chúng tôi trả lời', 'fb', 0, 22), ('Nhắc lần cuối nhận tài liệu', 'in', 0, 26)]),
    'noi-dung': dict(ten='Nội dung đều trong tháng', mo_ta='4 tuần, mỗi tuần một chủ đề, đủ website và mạng xã hội', ngay=28, icon='lich',
        cd=[('Nội dung tháng này', 'Đăng đều, đúng hẹn, mỗi tuần một chủ đề', ['web', 'fb', 'in', 'yt', 'tt'], 0, 27, [('Bài đã đăng', 'bài'), ('Lượt tương tác', 'lượt')])],
        hm=[('Chốt 4 chủ đề của tháng', 0, 1, None, 'Mỗi tuần một chủ đề, có người phụ trách'), ('Khung hình ảnh dùng chung', 0, 3, 0, 'Có mẫu cho từng kênh'), ('Quay video của tháng', 0, 10, 0, 'Đủ cảnh cho 4 video ngắn'), ('Xem lại số của tháng', 0, 28, None, 'Bài nào tốt, bài nào kém, tháng sau đổi gì')],
        bai=[(f'{t}, tuần {w + 1}', k, 0, w * 7 + n) for w in range(4) for t, k, n in (('Bài chuyên môn', 'web', 1), ('Mẹo ngắn', 'fb', 2), ('Góc nhìn chuyên gia', 'in', 3), ('Video ngắn', 'tt', 4))]),
}


def ds():
    return [dict(ma=ma, ten=b['ten'], mo_ta=b['mo_ta'], ngay=b['ngay'], icon=b['icon'], cd=[dict(ten=c[0], kenh=c[2], tu=c[3], den=c[4]) for c in b['cd']], hm=[h[0] for h in b['hm']], bai=[dict(ten=t, kenh=k, ngay=n) for t, k, _, n in b['bai']], kpi=[k[0] for k in dv_kpi.MAU]) for ma, b in BO.items()]


def ap(x, b):
    """{ma, tu, phan: ['cd','hm','bai','kpi']} -> số từng thứ đã thêm."""
    db, user = x.db, x.user
    bo = BO.get(b.get('ma')) if isinstance(b.get('ma'), str) else None
    if not bo:
        raise Loi('Chọn một bộ mẫu')
    tu, phan = doc_ngay(b.get('tu'), 'Ngày bắt đầu'), b.get('phan')
    if not isinstance(phan, list) or not phan or any(not isinstance(p, str) or p not in PHAN for p in phan):
        raise Loi('Chọn ít nhất một phần để thêm')
    so, ngay = dict.fromkeys(PHAN, 0), lambda n: cong_ngay(tu, n)
    # chiến dịch đã có cùng tên thì gắn vào đó, kể cả khi lần này chỉ thêm bài
    co = {bo_dau(r[1]): r[0] for r in db.execute('SELECT id,ten FROM dv_cd WHERE bo=0 AND tt<3')}
    cd = []
    for ten, muc_tieu, kenh, a, z, kpi in bo['cd']:
        i = co.get(bo_dau(ten))
        if not i and 'cd' in phan:
            i = dv_cd.luu(db, user, dict(ten=ten, muc_tieu=muc_tieu, kenh=kenh, tu=ngay(a), den=ngay(z), kpi=[dict(ten=t, don_vi=d) for t, d in kpi]))
            so['cd'] += 1
        cd.append(i)
    if 'hm' in phan:
        ma = {bo_dau(r[1]): r[0] for r in db.execute('SELECT id,ten FROM dv_hm WHERE bo=0')}
        for ten, c, han, sau, xong in bo['hm']:
            if bo_dau(ten) not in ma:
                ma[bo_dau(ten)] = dich_vu.luu(db, user, dict(ten=ten, cd_id=cd[c], han=ngay(han), xong_khi=xong, truoc_id=ma[bo_dau(bo['hm'][sau][0])] if sau is not None else None, khach_duyet=False))
                so['hm'] += 1
    if 'bai' in phan:
        da = {(bo_dau(r[0]), r[1], r[2]) for r in db.execute('SELECT ten,kenh,cd_id FROM dv_bai WHERE bo=0')}
        for ten, kenh, c, n in bo['bai']:
            if (bo_dau(ten), kenh, cd[c]) not in da:
                M.nk(db, 'bai', M.ghi(db, 'bai', None, dict(ten=ten, kenh=kenh, cd_id=cd[c], ngay=ngay(n)), user['id']), user['id'], 'Tạo từ kế hoạch mẫu', bo['ten'])
                so['bai'] += 1
    if 'kpi' in phan:
        so['kpi'] = dv_kpi.them_loat(db, user, tu[:7], [(*k, None, None) for k in dv_kpi.MAU])
    if not any(so.values()):
        raise Loi('Dự án đã có đủ các mục trong phần bạn chọn')
    nhat_ky(db, user['id'], 'Áp dụng kế hoạch mẫu', bo['ten'])
    return so
