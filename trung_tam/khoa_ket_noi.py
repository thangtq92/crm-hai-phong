"""Màn Kết nối và khóa: mọi khóa, token nối CRM với bên ngoài ở một chỗ, chỉ Chủ hệ thống.

Trung tâm không giữ khóa của dự án: đổi, thử, bỏ đều chuyển lệnh tới /noi-bo/khoa của đúng dự án đó (loi/crm/khoa_ket_noi.py), dự án thử với bên kia rồi mới lưu.
Màn này không bao giờ trả một khóa nào, chỉ 4 chữ cuối. Đổi, bỏ phải nhập lại mật khẩu, có nhật ký và báo mọi Chủ."""

from . import du_an, goi_thue, gui_thu, ket_noi_api, khoa_noi_dung, khoa_xep, len_ban, nv_ai_khoa, phan_luong, phong_claude, thong_bao, xem_tu_xa, yc_giao_doi, yc_tu_xa
from .nen import Loi, bay_gio, nhat_ky, route, rows
from .so_yeu_cau import duoc_xem

VIEC, CHO, CHO_THU = 'Kết nối và khóa', 4, 45  # giây chờ mỗi dự án khi xem; khi hỏi thử, dự án còn phải chờ bên kia trả lời
TEN = {'pancake': ('POS Cake', 'Lấy đơn, khách, sản phẩm, tồn kho'), 'facebook': ('Facebook Ads', 'Lấy chi phí, chiến dịch quảng cáo'), 'claude': ('Claude', 'Đọc tin nhắn khách, soạn đơn, trợ lý chuyên môn'),
       'gpt': ('ChatGPT', 'Trợ lý chuyên môn'), 'gemini': ('Gemini', 'Trợ lý chuyên môn')}
CAP = (('xem_tu_xa', xem_tu_xa.XEM, 'Đọc Sổ lỗi và số đo máy chủ, không sửa được gì', '#so-loi'), ('yc_tu_xa', yc_tu_xa.DOC, 'Đọc yêu cầu đã duyệt để đội làm', '#so-yeu-cau'),
       ('phong_claude', phong_claude.KHOA, 'Phiên Claude báo việc đang làm lên Phòng Claude', '#phong-claude'))


def _trung_tam(u):
    """Khóa giữ ngay ở Trung tâm, ngoài Google Drive đã có trong ket_noi_api. Phần giao việc cho đội chỉ người duyệt bản thấy, như ở Sổ yêu cầu."""
    t, g, a = gui_thu.tom_tat(), yc_giao_doi.tinh_trang(), nv_ai_khoa.tinh_trang() if duoc_xem(u) and not goi_thue.LA_KHACH else None
    noi = lambda co, muc, chu, ct, luc, duong: [dict(ma='trung-tam', ten='Trung tâm', noi=co, muc=muc if co else 'tat', chu=chu if co else 'Chưa nối', ct=ct if co else '', luc=luc if co else '', duong=duong)]  # noqa: E731
    return [dict(ma='thu', ten='Hộp thư gửi', viec='Gửi mã, lời nhắc qua email', ds=noi(t['co'], 'canh' if t['loi'] else 'tot', 'Lượt gần nhất hỏng' if t['loi'] else 'Dùng được', t['loi'], t['luc'], '#cham-cong')),
            *([dict(ma='giao-doi', ten='Lịch chạy của Claude', viec='Giao yêu cầu đã duyệt cho đội lập trình', ds=noi(g['noi'], 'tot' if g['doc'] else 'canh', 'Đã nối' if g['doc'] else 'Thiếu khóa đọc yêu cầu', '', g['luc'], '#so-yeu-cau'))] if duoc_xem(u) else []),
            *([dict(ma='ai-noi', ten='AI trò chuyện', viec='Nhân sự AI trả lời câu hỏi trong nhóm chat', ds=noi(a['co'], 'tat' if not a['chay'] else 'nguy' if a['hong'] else 'canh' if a['het'] else 'tot', 'Có khóa, chưa bật' if not a['chay'] else 'Bị từ chối' if a['hong'] else 'Hết mức tiền tháng này' if a['het'] else 'Dùng được', a['hong'], a['khoa_luc'], '#phong-lap-trinh?the=doi-bc'))] if a else [])]


def _doi_cuoi(db):
    """{(mã kết nối, mã dự án): {luc, ai}}: lần đổi gần nhất làm ở màn này."""
    ds = rows(db.execute("""SELECT n.chi_tiet, n.luc, d.ma, COALESCE(t.ten,'') ai FROM nhat_ky n JOIN du_an d ON d.id=n.du_an_id LEFT JOIN tai_khoan t ON t.id=n.tai_khoan_id
        WHERE n.viec=? AND n.chi_tiet LIKE 'Đổi khóa %' ORDER BY n.id""", (VIEC,)))
    ma = {f'Đổi khóa {t[0]}': m for m, t in TEN.items()}
    return {(ma[r['chi_tiet']], r['ma']): {'luc': r['luc'], 'ai': r['ai']} for r in ds if r['chi_tiet'] in ma}


def _bo_luc(db, ten):
    """Lúc bỏ khóa CRM cấp gần nhất: máy bị từ chối trước lúc đó thì không còn là việc phải làm."""
    return db.execute("SELECT MAX(luc) FROM nhat_ky WHERE viec=? AND chi_tiet='Bỏ khóa'", (ten,)).fetchone()[0] or ''


def cap(x):
    """Khóa CRM cấp cho máy khác gọi vào."""
    ra = []
    for ma, k, viec, duong in CAP:
        t = k.tinh_trang(x)
        if t['duoc']:
            con, noi = khoa_xep.con_ngay(t['het']), khoa_noi_dung.cua(k.o)
            d = dict(ma=ma, ten=k.ten, viec=viec, duong=duong, co=t['co'], tao=t['tao'], het=t['het'], dung=t['dung'], con=con, muc='tat' if not t['het'] else 'nguy' if not t['co'] else 'canh' if con <= khoa_xep.SAP_HET else 'tot', **noi)
            ra.append(d | khoa_xep.goi_vao(ma, d, bo_luc=_bo_luc(x.db, k.ten) if noi['vuong'] and not t['het'] else ''))
    return ra


@route('GET', '/tt/api/khoa-ket-noi', vai=('chu',))
def xem(x):
    """-> {luc, ds: [{ma, ten, viec, ds: [{ma, ten, noi, muc, chu, ct, luc, duong, dat, co, duoi, doi, page?, viec?}]}], cap: [{..., noi, vuong: xem khoa_noi_dung.cua}], tat: [tên dự án chưa trả lời]}. dat: thử, đổi, bỏ được ngay ở màn này.
    Mỗi dòng của ds và cap có thêm {nhom, tt, nut, can_lam, ly_do, han: {ngay, con} hoặc null, mat, chay, chieu}, xem khoa_xep."""
    chay = [m for m in list(du_an._khai) if du_an.dang_chay(m)]
    hoi = phan_luong.hoi(chay, lambda ma: du_an.goi(ma, 'GET', '/noi-bo/khoa', cho=CHO), CHO, 'Kết nối và khóa')
    kq = {m: d['ds'] for m, d in hoi.items() if isinstance(d, dict) and isinstance(d.get('ds'), list)}
    he = {h['ma']: dict(ma=h['ma'], ten=h['ten'], viec=h['viec'], ds=[{k: d[k] for k in ('ma', 'ten', 'noi', 'muc', 'chu', 'ct', 'luc', 'duong')} for d in h['ds']]) for h in ket_noi_api.xem()}
    doi, duoc = _doi_cuoi(x.db), not goi_thue.LA_KHACH and duoc_xem(x.user)
    for da, ds in kq.items():
        khoa_xep.them_dong(he, da, du_an._khai[da]['ten'], hoi[da].get('them') or [], duoc)
        for k in ds:
            if k['ma'] not in TEN:
                continue
            h = he.setdefault(k['ma'], dict(ma=k['ma'], ten=TEN[k['ma']][0], viec=TEN[k['ma']][1], ds=[]))
            d = next((d for d in h['ds'] if d['ma'] == da), None)
            if not d:
                d = dict(ma=da, ten=du_an._khai[da]['ten'], noi=k['co'], muc='tot' if k['co'] else 'tat', chu='Đã có khóa' if k['co'] else 'Chưa có khóa', ct='', luc='', duong='')
                h['ds'].append(d)
            d.update(dat=True, co=k['co'], duoi=k['duoi'], doi=doi.get((k['ma'], da)))
    for h in _trung_tam(x.user):
        he[h['ma']] = h
    thu_tu = [*TEN, 'chat', 'sheet', 'drive', 'thu', 'giao-doi', 'ai-noi']
    khoa_xep.xep(he.values())
    return {'luc': bay_gio(), 'ds': sorted(he.values(), key=lambda h: thu_tu.index(h['ma']) if h['ma'] in thu_tu else len(thu_tu)), 'cap': cap(x), 'tat': [du_an._khai[m]['ten'] for m in du_an._khai if m not in kq]}


@route('GET', '/tt/api/khoa-ket-noi/noi', vai=('chu',))
def noi_dung(x):
    """-> {luc, cap: như ở đường trên}. Nhẹ, không hỏi dự án nào: màn hỏi lại đường này để có trạng thái mới nhất."""
    if goi_thue.LA_KHACH or not duoc_xem(x.user):
        raise Loi('Phần này chỉ dành cho người duyệt bản', 403)
    return {'luc': bay_gio(), 'cap': cap(x)}


@route('POST', '/tt/api/khoa-ket-noi', vai=('chu',))
def dat(x):
    """{ma, du_an, viec: thu | luu | bo, khoa?, mat_khau?} -> {chu}. luu, bo cần mật khẩu của người bấm."""
    b = x.body
    ma, da, viec = b.get('ma'), b.get('du_an'), b.get('viec')
    if not isinstance(ma, str) or not isinstance(da, str) or ma not in TEN or da not in du_an._khai or viec not in ('thu', 'luu', 'bo'):
        raise Loi('Yêu cầu chưa đúng')
    ten = TEN[ma][0]
    if viec == 'thu':
        return {'chu': str(du_an.goi(da, 'POST', '/noi-bo/khoa', {'ma': ma, 'viec': 'thu'}, cho=CHO_THU).get('chu') or 'Khóa dùng được')[:300]}
    len_ban.can_mk(x)
    if viec == 'luu' and not (isinstance(b.get('khoa'), str) and 0 < len(b['khoa']) <= 2000):
        raise Loi('Dán khóa vào ô trước khi lưu')
    kq = du_an.goi(da, 'POST', '/noi-bo/khoa', {'ma': ma, 'viec': viec, **({'khoa': b['khoa']} if viec == 'luu' else {})}, cho=CHO_THU)
    cau = f"{'Đổi' if viec == 'luu' else 'Bỏ'} khóa {ten}"
    nhat_ky(x.user['id'], VIEC, cau, da)
    ket_noi_api._luu['luc'] = 0.0
    thong_bao.bao('he_thong', thong_bao.vai('chu'), 'Khóa kết nối vừa được đổi', f"{x.user['ten']}: {cau}, {du_an._khai[da]['ten']}. Không phải người của mình làm thì đổi lại khóa và mật khẩu ngay.", 'khoa-ket-noi', 'Mở Kết nối và khóa', 'Hệ thống')
    return {'chu': str(kq.get('chu') or 'Đã xong')[:300]}


def nhac_het_han():
    """Mỗi ngày một lượt, thong_bao gọi: khóa CRM cấp sắp hết hạn thì báo Chủ trước khoa_xep.SAP_HET ngày, báo thêm lần nữa khi còn 3 ngày."""
    if goi_thue.LA_KHACH:
        return
    for ma, k, _, _ in CAP:
        d = k.doc()
        con = khoa_xep.con_ngay(d.get('het'))
        if con is not None and 0 <= con <= khoa_xep.SAP_HET:
            thong_bao.bao('he_thong', thong_bao.vai('chu'), f'{k.ten} sắp hết hạn', f"Còn {con} ngày. Hết hạn thì phiên Claude đang dùng khóa này dừng lại. Tạo khóa mới rồi dán vào chỗ đang dùng.", 'khoa-ket-noi', 'Mở Kết nối và khóa', 'Hệ thống',
                          khoa=f"khoa-het:{ma}:{d['het'][:10]}:{'3' if con <= 3 else '14'}")
