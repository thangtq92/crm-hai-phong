"""Xếp mỗi khóa ở màn Kết nối và khóa vào đúng một nhóm: cần làm ngay, đang chạy, có thể bỏ, chưa nối. Kèm câu phải làm gì, vì sao bỏ được, hạn, bỏ thì mất gì.

Chỉ tính trên số đã lấy về, không đọc kho, không gọi mạng. Không biết hạn, không biết lần chạy thì để rỗng, màn nói thẳng là chưa biết."""
import datetime as dt

from .nen import bay_gio, lui_ngay

SAP_HET, IM = 14, 30  # ngày: còn từng này thì phải làm mới; không máy nào gọi chừng này thì có thể bỏ
LAM, CHAY, BO, TRONG = NHOM = ('lam', 'chay', 'bo', 'trong')
MAT = {  # bỏ khóa đang chạy thì mất gì
    'pancake': 'CRM thôi lấy đơn, khách, tồn kho mới. Số đã lấy về vẫn còn', 'facebook': 'CRM thôi lấy chi phí quảng cáo mới. Số đã lấy về vẫn còn', 'claude': 'AI thôi đọc tin nhắn khách và soạn đơn nháp',
    'chat': 'tin nhắn của Page này không về CRM nữa', 'chat-gui': 'nhân viên không trả lời khách của Page này từ CRM được nữa', 'sheet': 'CRM thôi tự lấy số từ bảng tính', 'drive': 'bản sao lưu không được gửi lên Google Drive nữa', 'thu': 'CRM không gửi được mã, lời nhắc qua email',
    'giao-doi': 'bấm Giao không mở được phiên cho đội, phải giao tay', 'ai-noi': 'nhân sự AI thôi trả lời trong nhóm chat', 'website': 'CRM không đăng được bài lên website', 'lich-tro-ly': 'việc của Trợ lý không tự gửi sang Claude, phải chép tay', 'phien-tro-ly': 'phiên Claude không lấy được việc của Trợ lý',
    'xem_tu_xa': 'phiên Claude không đọc được Sổ lỗi và số đo máy chủ', 'yc_tu_xa': 'đội không tự đọc được yêu cầu đã duyệt', 'phong_claude': 'Phòng Claude không còn nhận tiến độ đội tự báo'}
KHONG_MAT = 'không mất gì đang chạy'
CHUA_BAT = {'ai-noi': 'Có khóa nhưng chưa bật trò chuyện bằng AI', 'gpt': 'Có khóa nhưng dự án chưa bật: chưa chọn loại AI', 'gemini': 'Có khóa nhưng dự án chưa bật: chưa chọn loại AI', 'chat': 'Có khóa nhưng đã tắt cả lấy tin và trả lời khách'}
CHI_GUI = 'Đã tắt lấy tin, vẫn dùng để trả lời khách'
TU_THU = {'pancake', 'facebook', 'chat', 'sheet', 'drive'}  # có vòng nền tự gọi lại. AI, website, lịch, hộp thư chỉ gọi khi có người giao việc nên không được nói là đang tự thử lại


def con_ngay(het, nay=None):
    """Số ngày tròn còn lại của khóa CRM cấp, None khi chưa có khóa."""
    return (dt.datetime.fromisoformat(het) - dt.datetime.fromisoformat(nay or bay_gio())).days if het else None


def _ra(nhom, tt, nut='', can_lam='', ly_do='', han=None, mat='', chay='', chieu='ra'):
    return dict(nhom=nhom, tt=tt, nut=nut, can_lam=can_lam, ly_do=ly_do, han=han, mat=mat, chay=chay, chieu=chieu)


def _mat_chat(n):
    """Bỏ khóa một Page thì mất gì, theo phần nào đang bật: lấy tin, trả lời khách."""
    ds = ([] if n.get('chi_gui') else [MAT['chat']]) + ([MAT['chat-gui']] if n.get('gui') else [])
    return ', '.join(ds)


def _tu_choi(n):
    """Bên kia không nhận khóa (401, 403): gọi lại bao nhiêu lần cũng vậy, chỉ đổi khóa mới hết."""
    ct = n['ct'].lower()
    return 'không nhận khóa' in ct or n['muc'] == 'nguy' and 'khóa' in ct


def goi_ra(ma, n):
    """Khóa CRM dùng để gọi ra ngoài. n: một dòng trong ds của /tt/api/khoa-ket-noi. Bên kia không báo hạn nên han luôn rỗng."""
    dat, mat = bool(n.get('dat')), 'không dùng được AI này cho Trợ lý chuyên môn' if 'tro-ly-cm' in n['duong'] and ma in ('claude', 'gpt', 'gemini') else _mat_chat(n) if ma == 'chat' else MAT.get(ma, '')
    chay = '' if ma in ('giao-doi', 'ai-noi') else n['luc']  # hai nơi này chỉ ghi lúc nối, không phải lúc chạy
    if not n.get('co', n['noi']):
        return _ra(TRONG, 'Chưa nối', 'luu' if dat else 'mo', ly_do='Chưa nối, CRM chưa có khóa')
    if not n['noi'] or ma == 'ai-noi' and n['muc'] == 'tat':
        return _ra(BO, 'Có khóa, chưa bật', 'bo' if dat else 'mo', ly_do=CHUA_BAT.get(ma, 'Có khóa nhưng dự án chưa bật'), mat=KHONG_MAT, chay=chay)
    if n['muc'] not in ('nguy', 'canh'):
        return _ra(CHAY, 'Đang chạy' if chay else 'Đang bật', ly_do=CHI_GUI if n.get('chi_gui') else '', mat=mat, chay=chay)
    if ma == 'giao-doi':
        nut, cau = 'mo', 'Tạo Khóa đọc yêu cầu trước, rồi đội mới đọc được việc.'
    elif ma == 'ai-noi' and n['muc'] == 'canh':
        nut, cau = 'mo', 'Khóa vẫn tốt. Chờ sang tháng, hoặc bấm Mở chỗ cài để nâng mức tiền.'
    elif _tu_choi(n):
        nut, cau = ('luu', 'Lấy khóa mới ở bên kia rồi bấm Đổi khóa.') if dat else ('mo', 'Lấy khóa mới ở bên kia, rồi bấm Mở chỗ cài để dán vào.')
    elif n['muc'] == 'nguy':
        nut, cau = ('thu', 'Bấm Thử. Khóa còn tốt thì mở dự án bật lại, không thì đổi khóa.') if dat else ('mo', 'Bấm Mở chỗ cài để xem lý do và nối lại.')
    elif ma in TU_THU:
        nut, cau = ('thu', 'CRM đang tự thử lại. Quá một giờ chưa hết thì bấm Thử.') if dat else ('mo', 'CRM đang tự thử lại. Quá một giờ chưa hết thì bấm Mở chỗ cài.')
    else:
        nut, cau = ('thu', 'Bấm Thử. Khóa còn tốt thì dòng này về Đang chạy, không thì xem lại tài khoản ở bên kia.') if dat else ('mo', 'Bấm Mở chỗ cài để xem lý do rồi làm lại.')
    return _ra(LAM, n['chu'] or 'Cần xem', nut, cau, mat=mat, chay=chay)


def goi_vao(ma, k, nay=None, bo_luc='', sua='tao'):
    """Khóa CRM cấp cho máy khác gọi vào. k: {tao, het, dung, noi?, vuong?} (Khoa.tinh_trang, khoa_noi_dung.cua). bo_luc: lúc bỏ khóa gần nhất. sua: nút để tạo khóa mới.
    Không ai dùng xét trước hạn: làm mới một khóa không máy nào gọi là việc thừa.
    Máy chưa xác minh (vuong.la) thì ai cũng giả được: không bắt Chủ làm gì, không mời tạo khóa, màn chỉ cho thấy ở Nơi đang dùng khóa này."""
    nay = nay or bay_gio()
    moc, vuong = lui_ngay(IM, nay), k.get('vuong')
    la = bool(vuong and vuong.get('la'))
    if not k['het']:
        tu = max(moc, bo_luc)
        if vuong and not la and tu < vuong['luc']:
            return _ra(LAM, 'Chưa có khóa', sua, 'Có máy đang gọi vào mà CRM chưa có khóa. Tạo khóa rồi dán vào máy đó.', chieu='vao')
        la_goi = any(r['la'] and r['kq'] == 'giu_cho' and r['luc'] > tu for r in [*(k.get('noi') or []), *([vuong] if vuong else [])])
        return _ra(TRONG, 'Chưa có khóa', '' if la_goi else sua, ly_do='Chưa tạo khóa, không máy nào vào được bằng đường này', chieu='vao')
    con, ngay = con_ngay(k['het'], nay), '/'.join(reversed(k['het'][:10].split('-')))
    het = k['het'] <= nay
    chung = dict(han={'ngay': k['het'][:10], 'con': con}, chay=k['dung'], chieu='vao')
    vuong = None if la else vuong
    goi = max([k['dung'], *(r['luc'] for r in k.get('noi') or [] if not r['la']), vuong['luc'] if vuong else ''])
    if k['tao'] <= moc and goi <= moc:
        ly = f'{IM} ngày qua không máy nào gọi bằng khóa này' if goi else 'Từ lúc tạo chưa máy nào gọi bằng khóa này'
        return _ra(BO, 'Không ai dùng', 'bo' if sua == 'tao' else sua, ly_do=ly + (f', khóa đã hết hạn ngày {ngay}' if het else ''), mat=KHONG_MAT, **chung)
    chung['mat'] = MAT.get(ma, '')
    if het:
        return _ra(LAM, 'Đã hết hạn', sua, f'Hết hạn ngày {ngay}. Tạo khóa mới rồi dán vào chỗ đang dùng.', **chung)
    if vuong:
        return _ra(LAM, 'Có máy bị từ chối', 'sua', 'Một máy gọi vào mà CRM từ chối. Bấm Xem cách sửa rồi làm theo từng bước.', **chung)
    if con <= SAP_HET:
        return _ra(LAM, 'Sắp hết hạn', sua, f'Còn {con} ngày. Tạo khóa mới rồi dán vào chỗ đang dùng.', **chung)
    return _ra(CHAY, 'Đang chạy' if k['dung'] else 'Còn hạn, chưa ai gọi', **chung)


def them_dong(he, da, ten, them, duoc):
    """Ghép các khóa dự án báo thêm (loi/crm/khoa_rieng.py) vào he: {mã: {ma, ten, viec, ds}}. Có từng Page thì thay dòng chung của dự án đó. duoc: được xem khóa cấp cho máy khác."""
    for t in them:
        if t.get('cap') and not duoc:
            continue
        h = he.setdefault(t['ma'], dict(ma=t['ma'], ten=t['ten'], viec=t['viec'], ds=[]))
        h['ds'] = [d for d in h['ds'] if d['ma'] != da or t.get('page') and d.get('page')]
        h['ds'].append(dict(ma=da, ten=ten, viec=t['viec'], duong=f"/{da}/#{t['man']}", **{c: t[c] for c in ('noi', 'muc', 'chu', 'ct', 'luc', 'co', 'page', 'gui', 'chi_gui', 'cap') if c in t}))


def xep(he):
    """Thêm nhóm và các câu giải thích vào từng dòng của mọi kết nối, sửa tại chỗ."""
    for h in he:
        for n in h['ds']:
            n.update(goi_vao(h['ma'], n['cap'], sua='mo') if n.get('cap') else goi_ra(h['ma'], n))
    return he
