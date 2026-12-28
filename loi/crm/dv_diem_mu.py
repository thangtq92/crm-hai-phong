"""Điểm mù của dự án Dịch vụ: gom chỗ dễ bỏ sót của hợp đồng, phối hợp, chỉ số, hồ sơ, nguồn lực, skill về một chỗ cho màn Tổng quan, thêm vài luật phải nhìn hai phần mới thấy. Chỉ đọc. API ở api_dv_diem_mu.py.

Phần nào người xem không có quyền thì không soi, không đếm, không nhắc tới. Thiếu số thì mức xam "chưa đo được", không coi là ổn.
Luật riêng từng phần nằm ở hàm diem_mu của phần đó. Ngưỡng dưới đây tự đặt, chưa được chủ dự án chốt."""
import re

from . import dv_hd, dv_hd_ky as K, dv_ho_so, dv_ht as H, dv_kpi, dv_ky, dv_luc, dv_phoi, dv_quan_ly, dv_skill
from .core import bo_dau, cong_ngay, hom_nay, one, rows

HIEN = 5           # số dòng hiện ngay, còn lại sau nút Xem thêm
TUAN_TRONG = 2     # chỉ số trống chừng này tuần liền thì là đỏ
LUI = 92           # chỉ so số đã giao với hạng mục xong ở các kỳ kết thúc trong chừng này ngày
THIEU_GIO = .5     # từ nửa số việc đang mở chưa ghi giờ dự tính thì coi là chưa đo được ai quá tải
CHO_DEM = ('#ke-hoach?tt=chua',)  # Tổng quan đã có ở Cần làm ngay, không nói hai lần
QUYEN_MAN = {'doi-ngu': 'xem_het'}  # màn không có quyền cùng tên
XEP = {'do': 0, 'cam': 1, 'xam': 2}
KHACH_TN = re.compile(r'khach tiem nang|lead|khach moi|cuoc goi')

# phần: (quyền xem, tên, hàm soi, vì sao đáng lo, nên làm gì). Thứ tự này là thứ tự ưu tiên khi cùng mức: tiền và cam kết trước
PHAN = {
    'hd': ('hop-dong', 'Hợp đồng', lambda x: dv_hd.diem_mu(x.db, x.co('hd_tien')), 'Thiếu căn cứ thì khó nghiệm thu và khó thu tiền', 'Mở hợp đồng, bổ sung chỗ thiếu'),
    'phoi': ('phoi-hop', 'Phối hợp', lambda x: dv_phoi.diem_mu(x.db), 'Việc đứng lại mà không bên nào biết mình phải làm', 'Chốt rõ ai phía nào trả lời, ngày nào'),
    'ky': ('kpi', 'Chỉ số', lambda x: dv_ky.diem_mu(x.db), 'Số sai hoặc thiếu thì báo cáo đẹp cũng không dùng để quyết được', 'Bổ sung ở màn Chỉ số'),
    'luc': ('nguon-luc', 'Nguồn lực', lambda x: dv_luc.diem_mu(x.db), 'Một người nghỉ hoặc một bên dừng là việc đứng', 'Kèm thêm người hoặc chọn đơn vị thay'),
    'hs': ('ho-so-da', 'Hồ sơ dự án', lambda x: dv_ho_so.diem_mu(x.db), 'Mỗi người hiểu dự án một kiểu, AI viết theo điều chưa chốt', 'Bổ sung rồi chốt với khách'),
    'sk': ('skill', 'Skill', lambda x: dv_skill.diem_mu(x.db), 'Dùng AI mà không biết có ích hay không', 'Sửa skill hoặc ghi kết quả từng lần dùng'),
}
# Câu của luật nào khớp thì dùng lời riêng, không thì dùng lời chung của phần. Mẫu đầu tiên khớp thắng
LOI = [(re.compile(m), v, n) for m, v, n in (
    ('hết hạn .*ngày mà vẫn|qua hạn báo trước|để báo gia hạn', 'Hết hạn mà vẫn làm thì không có căn cứ thu tiền', 'Báo khách, chốt gia hạn hoặc dừng'),
    ('đợt quá hạn|sắp tới đợt thanh toán', 'Tiền về chậm, kỳ chưa nghiệm thu là lý do khách giữ lại', 'Chốt nghiệm thu các kỳ còn thiếu trước'),
    ('tổng các đợt|chưa chia đợt', 'Dễ quên thu hoặc thu sai đợt', 'Sửa lại các đợt cho khớp hợp đồng'),
    ('giao thiếu', 'Thiếu cam kết thì khách có quyền chưa nghiệm thu', 'Bù phần thiếu hoặc chốt lại khối lượng'),
    ('chưa ghi đã giao', 'Không ghi thì không chứng minh được đã làm', 'Ghi số đã giao kèm bằng chứng'),
    ('chờ nghiệm thu', 'Để lâu khách quên, nghiệm thu khó dần', 'Nhắc khách xác nhận từng kỳ'),
    ('chưa có hạng mục nào làm', 'Đã hứa trong hợp đồng mà chưa ai bắt tay', 'Tạo hạng mục và gắn vào điều khoản'),
    ('chưa gắn điều khoản, có thể', 'Có thể đang làm không công', 'Gắn điều khoản, việc nằm ngoài thì bàn phụ lục'),
    ('làm vượt|làm thêm không tính phí', 'Làm thêm thành quen, giờ công không ai trả', 'Bàn phụ lục hoặc bớt việc khác'),
    ('khách đã quá hạn trả lời', 'Hạn của mình lùi theo nhưng không ai ghi nhận', 'Nhắc khách, lùi hạn có ghi lại'),
    ('của khách quá hạn trả lời|qua ngày hẹn|chưa báo lại khách', 'Khách thấy bị bỏ quên, đây là lý do rời đi thường gặp', 'Trả lời khách trong hôm nay'),
    ('một người phía khách duyệt|dồn vào một người', 'Một người bận là cả dự án dừng', 'Thêm người duyệt thay'),
    ('là tỷ lệ hoặc mức trung bình', 'Khách sẽ thấy một con số sai', 'Đổi cách gộp sang trung bình'),
    ('đang chia cho khách mà thiếu', 'Khách đang nhìn vào số chưa đủ', 'Nhập đủ tuần thiếu hoặc tạm thôi chia'),
    ('chưa đặt mục tiêu tháng', 'Không có mốc thì không biết đạt hay chậm', 'Đặt mục tiêu cho từng chỉ số'),
    ('giữ tài khoản|không đứng tên', 'Dừng hợp tác là khách mất quyền vào tài khoản', 'Chuyển tài khoản về tên khách'),
    ('mục tiêu .*(chậm|hết kỳ)', 'Càng để lâu càng khó gỡ', 'Xem lại cách làm, ghi rõ đạt hay không'),
    ('Không ai hai bên đạt', 'Việc cần kỹ năng này sẽ phải làm lại hoặc bỏ trống', 'Đào tạo, tuyển hoặc thuê đúng kỹ năng này'),
    ('Chưa đánh giá ai|đã quá .* ngày, cần xem lại|chưa ghi bằng chứng', 'Giao việc theo cảm giác, không theo sức thật', 'Đánh giá lại kèm bằng chứng'),
    ('bên khách cùng xác nhận', 'Bên mình tự chấm người của khách thì dễ mất lòng', 'Mời đầu mối phía khách cùng xem'),
    ('hai đơn vị cùng làm', 'Trả tiền hai lần, lỗi thì không ai nhận', 'Chia rõ phần của từng đơn vị'),
    ('đơn vị chưa chấm|chưa có ngày hết hạn|vẫn ghi đang thuê', 'Hết hạn hoặc làm kém mà không ai hay', 'Chấm điểm tháng, ghi ngày hết hạn'),
    ('Gói .*đang bán mà', 'Bán điều chưa đủ căn cứ, giao ra khách dễ thất vọng', 'Bổ sung rồi mới bán tiếp'),
    ('^\\d+ kênh|chưa kênh nào', 'Tốn công, tốn tiền mà không biết kênh nào đáng giữ', 'Ghi người giữ, cách đo, ngày xét'),
    ('^\\d+ mục tiêu|^Chưa có mục tiêu|có \\d+ mục tiêu', 'Việc hằng tuần không rõ đang phục vụ đích nào', 'Bổ sung số, người giữ, mục tiêu lớn hơn'),
    ('câu cấm|phải có tài liệu', 'Có thể bị phạt quảng cáo, mất uy tín của khách', 'Sửa câu chữ hoặc bổ sung tài liệu'),
)]


def _ke(ds):
    return ', '.join(ds[:3]) + (f' và {len(ds) - 3} mục khác' if len(ds) > 3 else '')


def _muc(phan, muc, chu, duong, vi_sao='', nen=''):
    _, ten, _, v, n = PHAN[phan]
    if not vi_sao:
        v, n = next(((a, b) for m, a, b in LOI if m.search(chu)), (v, n))
    return dict(phan=phan, ten=ten, muc=muc, chu=chu, vi_sao=vi_sao or v, nen=nen or n, duong=duong)


# ---------- Luật phải nhìn hai phần ----------
def _so_giao(db, nay):
    """Số ghi đã giao so với hạng mục xong gắn vào điều khoản. Đơn vị có thể khác nhau (một hạng mục là bốn bài) nên chỉ báo hai trường hợp chắc chắn lệch: ghi đã giao mà không hạng mục nào xong, và số giao ít hơn số hạng mục xong."""
    ds, theo, _ = K.tat(db)
    ds = [d for d in ds if d['nhom'] == 'pham_vi' and d['ben'] != 'khach']
    ghi, xong = {}, {}
    for i, ky, so in db.execute('SELECT dk_id,ky,giao FROM dv_dk_ky WHERE giao IS NOT NULL AND luc>=?', (cong_ngay(nay, -LUI * 2),)):
        ghi.setdefault(i, []).append((ky, so))
    for i, ngay in db.execute("SELECT dk_id,CASE WHEN tt=3 THEN substr(xong_luc,1,10) ELSE '' END FROM dv_hm WHERE bo=0 AND dk_id IS NOT NULL"):
        xong.setdefault(i, []).append(ngay)
    khong, it, co_gan, co_ghi = [], [], False, False
    for d in ds:
        ban = [b['id'] for b in K.chuoi_ban(d, theo)]
        ngay, so = [n for i in ban for n in xong.get(i, ())], [s for i in ban for s in ghi.get(i, ())]
        co_gan, co_ghi = co_gan or bool(ngay), co_ghi or bool(so)
        if not ngay:
            continue
        for ky, giao in so:
            a, b = ('', '9999') if ky == 'mot' else H.khoang(ky)
            n = sum(a <= v <= b for v in ngay if v)
            if b >= cong_ngay(nay, -LUI) and (giao > 0 and not n or giao < n):
                (it if n else khong).append(f"{d['ten']} ({H.ten_ky(ky).lower()})")
    if khong:
        yield _muc('hd', 'do', f'{len(khong)} kỳ ghi đã giao mà không hạng mục nào xong trong kỳ: {_ke(khong)}', '#hop-dong?tab=ky', 'Khách hỏi bằng chứng thì không có gì để mở ra', 'Đóng hạng mục đã xong, hoặc sửa số đã giao')
    if it:
        yield _muc('hd', 'cam', f'{len(it)} kỳ ghi đã giao ít hơn số hạng mục đã xong: {_ke(it)}', '#hop-dong?tab=ky', 'Đã làm mà không ghi thì không được tính', 'Ghi đủ số đã giao của kỳ')
    if co_ghi and not co_gan:
        yield _muc('hd', 'xam', 'Chưa đo được số đã giao có khớp việc thật không: chưa hạng mục nào gắn điều khoản', '#ke-hoach?tt=mo', 'Số ghi tay không có gì đối chiếu', 'Gắn điều khoản cho hạng mục')


def _nguoi_gioi(db):
    """Kỹ năng mà mọi người đạt mức cần đều đang quá tải. Không nêu tên người, giống dv_luc."""
    qua, dat = {n['id'] for n in dv_quan_ly.doi_ngu(db, 30)['ds'] if n['muc'] == 'qua'}, {}
    for r in dv_luc.diem(db):
        if r['muc'] >= r['can']:
            dat.setdefault(r['ky_nang'], []).append(r['loai'] == 'u' and r['ai'] in qua)
    if ten := sorted(k for k, v in dat.items() if all(v)):
        yield _muc('luc', 'do', f'{len(ten)} kỹ năng chỉ có người đang quá tải làm được: {_ke(ten)}', '#doi-ngu', 'Người giỏi nhất thành chỗ nghẽn, việc trễ dây chuyền', 'Chuyển bớt việc thường cho người khác')


def _chi_so(db, nay):
    """Chỉ số không ai nhập nhiều tuần liền, tính cả các tuần cuối tháng trước."""
    th = nay[:7]
    cu, n = dv_kpi.lui_thang(th, 1), dv_kpi.tuan_xong(th, nay)
    tuan = ([(cu, t) for t in range(1, dv_kpi.so_tuan(cu) + 1)] + [(th, t) for t in range(1, n + 1)])[-TUAN_TRONG:]
    co = {m: {bo_dau(k['ten']): k for k in dv_kpi.thang(db, m, nay)} for m in {th, *(m for m, _ in tuan)}}
    if trong := [k['ten'] for ma, k in co[th].items() if all(ma in co[m] and t in co[m][ma]['thieu'] for m, t in tuan)]:
        yield _muc('ky', 'do', f'{len(trong)} chỉ số {TUAN_TRONG} tuần liền không ai nhập: {_ke(trong)}', '#kpi', 'Đang chạy mà không nhìn đường, khi biết thì đã hết tháng', 'Nhập bù, và giao rõ một người nhập')
    if co[th] and not any(KHACH_TN.search(ma) for ma in co[th]):
        yield _muc('ky', 'xam', 'Chưa đo được khách tiềm năng: tháng này không có chỉ số nào về khách mới, cuộc gọi', '#kpi', 'Bài nhiều, lượt xem cao vẫn có thể không ra khách', 'Thêm một chỉ số khách tiềm năng')


def _gio(db):
    r = one(db.execute("SELECT COUNT(*) so,COALESCE(SUM(gio=0),0) trong FROM dv_hm WHERE bo=0 AND tt=0 AND ben='hp' AND lam_id IS NOT NULL"))
    if r['so'] and r['trong'] >= r['so'] * THIEU_GIO:
        yield _muc('luc', 'xam', f"Chưa đo được ai quá tải: {r['trong']}/{r['so']} việc đã giao chưa ghi giờ dự tính", '#ke-hoach?tt=dang', 'Giao thêm việc mà không biết còn sức hay không', 'Ghi giờ dự tính cho việc đang làm')


# ---------- Gom ----------
def gom(db, x):
    """{ds: [{phan, ten, muc: do|cam|xam, chu, vi_sao, nen, duong}] xếp sẵn, hien, so: {do, cam, xam}}. Không xem cả dự án thì trả None: mọi luật ở đây nói về cả dự án."""
    if not x.co('xem_het'):
        return None
    nay, co = hom_nay(), {k: x.co(v[0]) for k, v in PHAN.items()}
    if not any(co.values()):
        return None
    ds = [_muc(k, m['muc'], m['chu'], m['duong']) for k, v in PHAN.items() if co[k] for m in v[2](x)]
    if co['hd']:
        ds += _so_giao(db, nay)
    if co['luc']:
        ds += [*_nguoi_gioi(db), *_gio(db)]
    if co['ky']:
        ds += _chi_so(db, nay)
    # Bấm tới màn người này không vào được thì coi như chưa có quyền phần đó
    ds = [m for m in ds if m['duong'] not in CHO_DEM and x.co(QUYEN_MAN.get(man := re.split(r'[?&]', m['duong'][1:])[0], man))]
    # Cùng mức thì mỗi phần một dòng trước, để năm dòng đầu không bị một phần chiếm hết
    thu, dem = list(PHAN), {}
    for m in ds:
        k = m['muc'], m['phan']
        m['_'] = XEP[m['muc']], dem.get(k, 0), thu.index(m['phan'])
        dem[k] = dem.get(k, 0) + 1
    ds.sort(key=lambda m: m.pop('_'))
    return {'ds': ds, 'hien': HIEN, 'so': {k: sum(m['muc'] == k for m in ds) for k in XEP}}
