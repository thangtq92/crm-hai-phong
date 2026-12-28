"""Đối chiếu POS, phần lời: một đơn lệch ở đâu, vì sao, nên làm gì. Chỉ tính từ những gì đã đọc được, không đọc CSDL.

vi_sao dựa trên bằng chứng (bản hai bên đang giữ, lỗi đồng bộ, việc đang chờ, luật giữ số) thì chac=True. Suy từ thói quen thì chac=False, màn hình ghi rõ là phỏng đoán.
Bên nào đúng: theo luật ở dc_so.py. Không có luật thì nói thẳng là cần người xem. nut trong từng bước là việc màn hình đang có sẵn."""
import datetime as dt

from .. import core
from ..core import cong_ngay, hom_nay
from . import pancake as pc, pk_day
from .dc_so import TEN_MUC

TIEN = ('tien_hang', 'giam', 'ship', 'tong', 'tra_truoc', 'thu_ho')
O = {'ship': 'ship', 'tong': 'tong', 'tien_hang': 'tien_hang', 'giam': 'giam', 'tra_truoc': 'tra_truoc', 'thu_ho': 'thu_ho', 'tt': 'tt', 'vd': 'ma_vd', 'sl_mon': 'so_mon'}

RIENG = {'xoa': 'Đơn đã xóa ở POS Cake trước khi CRM lấy về', 'huy_khong_so': 'Đơn đã hủy ở POS Cake và không có số điện thoại, CRM không tạo khách', 'bo_qua': 'Có người đã bấm Bỏ qua đơn này ở màn Kết nối',
         'truoc_noi': 'Đơn lên trước ngày CRM bắt đầu lấy từ POS Cake', 'thuan': 'Đơn chỉ lên ở CRM, không gửi sang POS Cake', 'khac_ngay': 'CRM ghi ngày khác POS Cake, đơn nằm ngoài khoảng ngày đang xem'}


def gio(s):
    """Giờ dễ đọc từ giờ CRM (có chữ T). '' nếu không có."""
    try:
        return dt.datetime.fromisoformat(s[:19]).strftime('%H:%M %d/%m') if s else ''
    except ValueError:
        return ''


def gio_pos(s):
    """Lúc cập nhật ở POS Cake (giờ quốc tế) thành giờ Việt Nam."""
    try:
        return pc.gio_vn(s) if s else ''
    except (ValueError, TypeError):
        return ''


def _chu(k, v):
    return 'không rõ' if v is None else core.tien(v) if k in TIEN else f'{v} món' if k == 'sl_mon' else v or 'để trống'


def _mon(d, ten_nv=None):
    a, b, ten = d['pos'], d['crm'], ' '.join(x for x in (d['ten'], f"({(d['pos'] or d['crm'])['loai']})" if (d['pos'] or d['crm'])['loai'] else '') if x)
    if not b or not a:
        return f"{ten}: {'POS Cake' if a else 'CRM'} có {(a or b)['sl']}, {'CRM' if a else 'POS Cake'} không có"
    if 'phan_loai' in d['khac']:
        return f"{d['ten']}: POS Cake là {a['loai'] or 'không ghi loại'}, CRM là {b['loai'] or 'không ghi loại'}"
    if 'sl' in d['khac']:
        return f"{ten}: POS Cake {a['sl']} món, CRM {b['sl']} món"
    if 'gia' in d['khac']:
        return f"{ten}: đơn giá POS Cake {core.tien(a['gia'])}{' (tặng)' if a['tang'] else ''}, CRM {core.tien(b['gia'])}{' (tặng)' if b['tang'] else ''}"
    return f"{ten}: khách trả lại {a['tra']} món theo POS Cake, CRM ghi {b['tra']}"


def o_dau(r):
    """Một câu nói thẳng lệch ở đâu."""
    if r['rieng']:
        return RIENG[r['rieng']]
    if 'thieu_crm' in r['loai']:
        return f"POS Cake có đơn này ({core.tien(r['pos']['tong'])}), CRM chưa có"
    if 'thieu_pos' in r['loai']:
        return f"CRM có đơn này ({core.tien(r['crm']['tong'])}), POS Cake không còn"
    if not r['pos'] and r['crm']:
        return 'Chỉ có trong CRM' if not r['ly_do'] else 'Đơn CRM chưa thấy ở POS Cake'
    ds, mon = [], [d for d in r['mon'] or [] if d['khac']]
    for k in r['muc'] or r['luat']:
        if k in O and r['crm'] and not (k == 'sl_mon' and mon):
            a, b = r['pos'][O[k]], r['crm'][O[k]]
            them = f", CRM {'nhiều' if b > a else 'ít'} hơn {core.tien(abs(b - a))}" if k in TIEN and a is not None and b is not None else ''
            ds.append(f'{TEN_MUC[k]}: POS Cake {_chu(k, a)}, CRM {_chu(k, b)}{them}')
        elif k in ('nv', 'qc', 'ngay_tao'):
            ds.append({'nv': 'Người phụ trách hai bên khác nhau', 'qc': 'Mã quảng cáo hai bên khác nhau', 'ngay_tao': 'Ngày ghi đơn hai bên khác nhau'}[k])
    ds += [_mon(d) for d in mon] if {'mon'} & set(r['khac']) or not ds else []
    if not ds:
        return 'CRM chưa đọc được đơn này' if 'chua_doc' in r['loai'] else 'Hai bên giống nhau'
    return '. '.join(ds[:3]) + (f'. Và {len(ds) - 3} chỗ khác' if len(ds) > 3 else '')


def vi_sao(r, keo_loi='', sua=''):
    """(câu, có bằng chứng không). sua: câu tả lần sửa đơn ở CRM sau lần lấy về gần nhất, nếu tìm thấy trong lịch sử."""
    loai, goc = set(r['loai']), r['goc'] or {}
    n, o = goc.get('n') or {}, goc.get('o') or {}
    if r['rieng']:
        return RIENG[r['rieng']], True
    if 'chua_sang' in loai or loai == {'chua_doc'} or 'cho' in loai:
        return r['ly_do'] or 'CRM chưa đọc được đơn này', True
    if 'giu' in loai:
        return 'Đơn có trong CRM từ trước khi nối POS Cake. Dự án này chọn giữ số tiền và món của CRM', True
    if 'thieu_crm' in loai:
        if r['ly_do']:
            return r['ly_do'], True
        return (f'Lượt lấy đơn gần nhất bị lỗi: {keo_loi}', True) if keo_loi else ('CRM chưa từng ghi đơn này. Thường do lượt lấy đơn bị gián đoạn đúng lúc đơn vừa lên', False)
    if 'thieu_pos' in loai:
        return 'CRM đã nối đơn này với POS Cake, nay đọc lại thì không thấy nữa. Thường do đơn bị xóa hẳn ở POS Cake', False
    if not r['muc']:
        ly = [t for k, t in (('ngay_tao', 'CRM ghi ngày lên đơn, POS Cake ghi ngày nhận đơn'), ('tien_hang', 'Tổng tiền đã khớp, CRM giữ cách chia tiền hàng và giảm giá lúc lên đơn')) if k in r['luat'] or k == 'tien_hang' and 'giam' in r['luat']]
        return '. '.join(ly) or 'Hai bên giống nhau', True
    if n.get('tt_goc') == 7 and 'tt' in loai:
        return 'Đơn đã bị xóa ở POS Cake mà CRM vẫn còn chạy', True
    if (o.get('giu_tong') if o.get('giu_tong') is not None else -1) >= 0 and (r['pos']['tong'], r['pos']['ship']) != (o['giu_tong'], o['giu_ship']) and 'tien' in loai:
        return 'POS Cake tự đổi tiền sau một lệnh CRM gửi sang. CRM đang giữ số trước khi bị đổi', True
    if n.get('cap_nhat') and o.get('cap_nhat') and n['cap_nhat'] > o['cap_nhat']:
        return f"POS Cake đổi đơn này lúc {gio(gio_pos(n['cap_nhat']))}, CRM đang giữ bản lúc {gio(gio_pos(o['cap_nhat']))} nên chưa có thay đổi đó" + (f'. Lượt lấy đơn gần nhất bị lỗi: {keo_loi}' if keo_loi else ''), True
    if sua:
        return f'POS Cake không đổi gì từ lần CRM lấy về lúc {gio(o.get("noi_luc"))}. {sua}', True
    if loai == {'phu'}:
        return 'Nối nhân viên hoặc quảng cáo có thể đã đổi sau khi đơn vào CRM', False
    luc = gio(o.get('noi_luc'))
    return f"POS Cake không đổi gì từ lần CRM lấy về{f' lúc {luc}' if luc else ''}. Có thể số trong CRM bị sửa sau đó, hoặc lần lấy về đó ghi chưa đủ", False


def nen_lam(r):
    """Từng bước [{chu, nut}]. nut: lay, gui_lai, so, mo_crm, chep, ghep, nv, can, lay7, dong_bo; '' là chỉ đọc."""
    loai, goc, day = set(r['loai']), r['goc'] or {}, pk_day.cho_phep()
    o, ds = goc.get('o') or {}, []

    def b(chu, nut=''):
        ds.append(dict(chu=chu, nut=nut))
    if 'cho' in loai:
        b('Chưa cần làm gì. Chờ vài phút rồi bấm Kiểm lại đơn này')
    elif 'giu' in loai or not loai:
        b('Không phải làm gì')
    elif 'thieu_crm' in loai:
        if r['ngay'] >= cong_ngay(hom_nay(), -pc.QUET):
            b(f'Bấm Lấy đơn thiếu về. CRM đọc lại đơn {pc.QUET} ngày gần nhất', 'lay7')
        else:
            b('Đơn đã cũ. Mở đơn ở POS Cake, thêm một chữ vào ghi chú rồi lưu. CRM sẽ lấy đơn về trong ít phút', 'chep')
        b('Chờ vài phút rồi bấm Kiểm lại đơn này')
    elif 'thieu_pos' in loai:
        b('Tìm mã đơn này ở POS Cake, xem cả đơn đã xóa', 'chep')
        b('Không có luật nào chọn thay bạn: khách bỏ thì hủy đơn ở CRM, khách vẫn mua thì lên lại đơn', 'mo_crm')
    elif 'chua_sang' in loai:
        if o.get('viec_tt') == 'loi':
            b('Sửa chỗ POS Cake báo ở trên', 'mo_crm')
            b('Bấm Gửi lại sang POS Cake', 'gui_lai')
        else:
            b('CRM đang gửi, chờ vài phút rồi bấm Kiểm lại đơn này')
            b('Vẫn chưa sang thì gửi lại', 'gui_lai')
    elif loai == {'chua_doc'}:
        b(*(('Mở màn Kết nối, mục Cần xử lý, làm theo lời nhắc của đơn này', 'can') if o.get('noi_loi') or not r['id'] else ('Bấm Kiểm lại đơn này. Vẫn vậy thì báo người phụ trách phần mềm', '')))
    else:
        tu_doi = r['goc'] and (o.get('giu_tong') if o.get('giu_tong') is not None else -1) >= 0 and 'tien' in loai
        b('Đơn có tiền do CRM giữ. Bấm So hai bên, chọn Giữ bản CRM nếu số ở CRM đúng' if tu_doi else 'Đơn nối với POS Cake thì POS Cake là bản chuẩn', 'so' if tu_doi and day else '')
        if day:
            b('POS Cake đúng: bấm Lấy lại từ POS', 'lay')
            if not tu_doi:
                b('CRM mới đúng: bấm So hai bên, chọn Giữ bản CRM để ghi sang POS Cake', 'so')
        else:
            b('POS Cake đúng: mở đơn ở POS Cake, thêm một chữ vào ghi chú rồi lưu. CRM sẽ chép lại trong ít phút', 'chep')
            b('CRM mới đúng: sửa đơn ở POS Cake cho giống', 'mo_crm')
        if 'nv' in r['muc']:
            b('Người bán ở POS Cake nối nhầm nhân viên thì sửa ở màn Kết nối, mục Nhân viên', 'nv')
    if any(not d['ma'] and 'chưa ghép' in d['ghi'] for d in r['mon'] or []):
        b('Đơn có món chưa ghép mã. Ghép xong CRM mới so được từng món', 'ghep')
    return ds


def _o(k, a, b, r):
    tt = 'lech' if k in r['muc'] else 'luat' if k in r['luat'] else 'khong' if k in r['khong'] or a is None or b is None else 'khop'
    return dict(k=k, ten=TEN_MUC[k], pos=a, crm=b, tien=k in TIEN, tt='cho' if tt == 'lech' and 'cho' in r['loai'] else tt)


def cac_o(r, ten_nv):
    """Hai cột đặt cạnh nhau cho phần tiền, giao hàng, người phụ trách. ten_nv: {id: tên nhân viên CRM}."""
    p, c, goc = r['pos'] or {}, r['crm'] or {}, r['goc'] or {}
    n, o = goc.get('n') or {}, goc.get('o') or {}
    ds = [_o(k, p.get(O[k]), c.get(O[k]), r) for k in ('tien_hang', 'giam', 'ship', 'tong', 'tra_truoc', 'thu_ho', 'tt', 'vd', 'sl_mon')]
    if p and c:
        ds.append(_o('nv', n.get('nv_ten') or 'Không ghi', ten_nv.get(o.get('user_id')) or 'Chưa có', r))
        ds.append(_o('qc', n.get('qc') or 'Không có', o.get('qc') or 'Không có', r))
        ds.append(_o('ngay_tao', r['ngay'], o.get('ngay_tao'), r))
    return ds


def bang_chung(r, keo_luc, keo_loi, sua=''):
    """[{ten, chu}]: những gì CRM dựa vào để nói vì sao."""
    goc = r['goc'] or {}
    n, o = goc.get('n') or {}, goc.get('o') or {}
    viec = {'cho': 'đang chờ gửi', 'dang': 'đang gửi', 'loi': 'bị lỗi, chưa sang', 'xong': 'đã sang'}.get(o.get('viec_tt'))
    ds = (('POS Cake đổi đơn lần cuối', gio(gio_pos(n.get('cap_nhat')))), ('CRM đang giữ bản POS lúc', gio(gio_pos(o.get('cap_nhat')))), ('CRM ghi về lúc', gio(o.get('noi_luc'))),
          ('Lệnh gửi sang POS Cake', viec), ('Lượt lấy đơn gần nhất', keo_loi and f'bị lỗi: {keo_loi}' or keo_luc and f'tốt, lúc {gio(keo_luc)}'), ('Lịch sử đơn ở CRM', sua), ('Đơn có từ trước khi nối', 'đúng' if o and o['nguon'] != pc.NGUON and not o.get('sinh') else ''))
    return [dict(ten=t, chu=c) for t, c in ds if c]


def loi_giai(r, keo_loi='', sua=''):
    cau, chac = vi_sao(r, keo_loi, sua)
    return dict(o_dau=o_dau(r), vi_sao=cau, chac=chac, buoc=nen_lam(r))
