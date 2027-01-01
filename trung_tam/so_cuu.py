"""Sơ cứu khách thuê: từ số máy chủ đã ghi, nói khách đang bị gì, vì sao, nên làm gì, đọc phần nào của bài hướng dẫn. Luật viết sẵn ở đây, không gọi AI.
Chỉ đọc tình trạng, mã lỗi, số đếm, các mốc giờ. Không mở kho của khách, không ghi gì, không gửi gì sang máy chủ: người trực đọc rồi tự bấm ở màn Khách thuê."""
import datetime as dt
import re

from . import khach_ds, khach_thue as K
from .nen import Loi, one, route, so_nguyen

BAI = 'so-cuu-khach-thue'
RAM_MAX = 400 * 1024 * 1024  # MemoryMax của dịch vụ khách ở ban-cat/khach/cai.sh, bài kiểm giữ hai nơi khớp nhau
RAM_DAY, RAM_IT, DIA_IT = .85, 150, 5_000_000_000  # phần đã dùng của khách; MB còn trống cả máy; byte còn trống
THU_CU = getattr(khach_ds, 'THU_CU', 30)  # ngày; bản mã có phần thử khôi phục thì theo mức ở đó
DO_CU = 15  # phút; máy chủ đo 5 phút một lần, lỡ ba lần là có chuyện
# Câu máy chủ ghi -> mã lỗi. Trên xuống, khớp trước thì lấy. Câu gốc không đưa ra màn này vì có thể kèm đường dẫn, tên tệp
MA_LOI = (
    ('DAY-RAM', r'bộ nhớ', 'Máy chủ không đủ bộ nhớ'),
    ('DAY-DIA', r'no space left|hết chỗ', 'Ổ đĩa hết chỗ'),
    ('DU-LIEU', r'bị hỏng', 'Tệp dữ liệu của khách không đọc trọn được'),
    ('SAO-LUU', r'sao lưu|ghi dở', 'Sao lưu chưa được'),
    ('KHONG-MO', r'không mở được|chưa mở lại được', 'Phần mềm của khách không mở lên được'),
    ('TEN-MIEN', r'caddy', 'Khai báo tên miền chưa nạp được'),
    ('KHUNG-MAU', r'khung mẫu', 'Chưa chép được khung mẫu sang khách'),
    ('CHUA-TAO', r'chưa khởi tạo', 'Khách chưa khởi tạo trên máy chủ'),
)
KHAC = ('KHAC', 'Lỗi chưa có trong danh sách')
# khóa: (tên sự cố, phần của bài hướng dẫn)
SU_CO = {'tra_loi': ('Phần mềm không trả lời', 'phan-mem-khong-tra-loi'), 'khoi': ('Khởi tạo hoặc cập nhật chưa xong', 'khoi-tao-hoac-cap-nhat-hong'), 'day': ('Gần đầy bộ nhớ hoặc ổ đĩa', 'day-o-dia-hoac-bo-nho'),
         'sao': ('Bản sao lưu đã cũ', 'sao-luu-da-cu'), 'thu': ('Thử khôi phục bản sao', 'ban-sao-khong-khoi-phuc-duoc'), 'han': ('Hạn dùng', 'het-han-dung'), 'do': ('Số đo đã cũ', 'so-do-da-cu'), 'kich': ('Chưa kích hoạt', 'chua-kich-hoat')}


def ma_loi(chu):
    """Câu lỗi máy chủ ghi -> (mã, nghĩa), None nếu không có lỗi."""
    if not chu:
        return None
    return next(((m, n) for m, mau, n in MA_LOI if re.search(mau, str(chu), re.I)), KHAC)


def _so(v):
    """Số đếm dùng được, None nếu thiếu hoặc hỏng."""
    return v if type(v) in (int, float) and 0 <= v < 1e15 else None


def _luc(v):
    try:
        return dt.datetime.fromisoformat(v).replace(tzinfo=None)
    except (TypeError, ValueError):
        return None


def _byte(n):
    return f'{n / 1e9:.1f} GB'.replace('.', ',') if n >= 1e9 else f'{max(1, round(n / 1e6))} MB'


def so_do(o, may, nay, tao=None):
    """Các số đã làm sạch. Thiếu thì None, không đoán."""
    luc, may_luc = _luc(o.get('luc')), _luc(may.get('luc'))
    # Máy chủ đo lại cả khách đang tắt nên lần đo chỉ là lần sống khi khách đang chạy
    return {'loi': ma_loi(o.get('loi')), 'do': luc, 'song': luc if o['tt'] == 'chay' else None, 'sao': _luc(o.get('sao_luc')), 'ram': _so(o.get('ram')) or None, 'byte': _so(o.get('byte')),
            'dia': _so(may.get('dia_trong')), 'ram_may': _so(may.get('ram_trong')), 'con': o['con'], 'tt': o['tt'], 'tao': _luc(tao), 'lau': o['lau'], 'kich': o.get('kich_hoat'),
            'thu': _luc(o.get('thu_luc')), 'dat': o.get('thu_dat') if type(o.get('thu_dat')) is bool else None, 'lech': _so(o.get('thu_lech')), 'bang': _so(o.get('thu_bang')), 'thu_duoc': may.get('thu') is True,
            'cu': [t for t, v in (('khách này', luc), ('cả máy chủ', may_luc)) if v and nay - v > dt.timedelta(minutes=DO_CU)]}


def _tra_loi(s, nay):
    ma = s['loi'] and s['loi'][0]
    if s['tt'] == 'khoa':
        return 'biet', 'Khách đang bị khóa nên cả công ty không vào được. Đây không phải sự cố.', ['Muốn khách dùng lại thì bấm Mở lại']
    if s['tt'] == 'dung' or (ma == 'KHONG-MO' and s['tt'] != 'hong'):
        tat = s['tt'] == 'dung'
        return 'gap', ('Dịch vụ của khách đang tắt dù không ai khóa.' if tat else 'Lần mở lại gần nhất máy chủ không thấy phần mềm trả lời.') + ' Hay gặp: hết bộ nhớ, hoặc hỏng sau khi lên bản mới.', [
            'Bấm Kiểm tên miền để biết khách có mở được trang không', 'Xem Bộ nhớ và Ổ đĩa ở mục Số đang có, gần đầy thì xử lý trước', 'Báo người giữ máy chủ xem nhật ký dịch vụ của khách rồi mở lại', 'Báo khách đang xử lý, dữ liệu vẫn giữ nguyên']


def _khoi(s, nay):
    ma = s['loi'] and s['loi'][0]
    if s['tt'] == 'hong' or s['lau'] or ma in ('TEN-MIEN', 'KHUNG-MAU', 'CHUA-TAO', 'KHAC'):
        vi = s['loi'][1] + '.' if s['loi'] else 'Yêu cầu gửi đã quá 5 phút mà máy chủ chưa báo xong.' if s['lau'] else 'Máy chủ báo khởi tạo hỏng nhưng không ghi lý do.'
        lam = ['Bấm Kiểm tên miền, sửa bước chưa đạt']
        if s['tt'] == 'hong' or (s['lau'] and s['tt'] == 'cho'):
            lam.append('Bấm Khởi tạo lại, rồi gửi link kích hoạt mới cho khách')
        else:
            lam.append('Gửi lại việc vừa làm một lần')
        return 'gap', vi, [*lam, 'Vẫn hỏng thì báo người giữ máy chủ xem nhật ký khach-crm']


def _day(s, nay):
    vi, lam, ma = [], [], s['loi'] and s['loi'][0]
    if s['ram'] and s['ram'] >= RAM_MAX * RAM_DAY:
        vi.append(f'Phần mềm của khách dùng {_byte(s["ram"])} trên mức tối đa {_byte(RAM_MAX)} bộ nhớ, gồm cả phần đệm.')
        lam.append('Xem lại sau 5 phút. Vẫn cao thì báo người giữ máy chủ mở lại dịch vụ ngoài giờ bán hàng')
    if ma == 'DAY-RAM' or (s['ram_may'] is not None and s['ram_may'] < RAM_IT):
        vi.append('Máy chủ đã báo thiếu bộ nhớ.' if ma == 'DAY-RAM' else f'Máy chủ chỉ còn trống {int(s["ram_may"])} MB bộ nhớ, mọi khách đều bị ảnh hưởng.')
        lam.append('Báo người giữ máy chủ giảm tải hoặc nâng bộ nhớ')
    if ma == 'DAY-DIA' or (s['dia'] is not None and s['dia'] < DIA_IT):
        vi.append('Máy chủ đã báo hết chỗ.' if s['dia'] is None or s['dia'] >= DIA_IT else f'Ổ đĩa chung chỉ còn {_byte(s["dia"])}, mọi khách đều bị ảnh hưởng.')
        lam.append('Báo người giữ máy chủ dọn hoặc thêm ổ đĩa ngay, đầy hẳn thì không ghi và không sao lưu được')
    if vi:
        return 'gap', ' '.join(vi), [*lam, 'Chưa thêm khách mới cho tới khi còn đủ chỗ']


def _sao(s, nay):
    if s['tt'] not in ('chay', 'dung', 'khoa'):
        return None
    ma = s['loi'] and s['loi'][0]
    if ma == 'DU-LIEU':
        return 'gap', 'Lúc sao lưu, máy chủ thấy một tệp dữ liệu của khách không đọc trọn được.', ['Báo người giữ máy chủ ngay, giữ nguyên các bản sao cũ', 'Nhắc khách tạm ngừng nhập liệu', 'Không khóa, không bấm sao lưu lại nhiều lần']
    hong = ma == 'SAO-LUU'
    if not hong and s['sao'] and s['sao'].date() >= nay.date() - dt.timedelta(days=khach_ds.SAO_CU):
        return None
    vi = f'Bản sao gần nhất từ {s["sao"]:%H:%M %d/%m/%Y}, đã {int((nay - s["sao"]).total_seconds() // 3600)} giờ.' if s['sao'] else 'Chưa thấy bản sao nào được ghi lại.'
    return 'som', vi + (' Máy chủ báo lần sao lưu chưa được.' if hong else ' Việc sao lưu mỗi đêm có thể không chạy.'), [
        'Bấm Sao lưu ngay, chờ một lát rồi xem ngày sao lưu đã đổi chưa', 'Chưa đổi thì xem ổ đĩa còn chỗ không', 'Vẫn không được thì báo người giữ máy chủ, chưa làm gì lớn với dữ liệu của khách']


def _thu(s, nay):
    """Kết quả mở thử bản sao, do máy chủ ghi: thu_luc, thu_dat, thu_bang, thu_lech. Chưa có phần đó thì không nhắc, bảng số ghi chưa biết."""
    if s['dat'] is False:
        moi = s['thu'] and s['sao'] and s['sao'] > s['thu']
        return 'gap', 'Lần thử gần nhất, bản sao không khôi phục được' + (f', lệch {int(s["lech"])} bảng' if s['lech'] else '') + '.' + (' Từ đó đã có bản sao mới hơn nhưng chưa thử lại.' if moi else ' Lúc này chưa có bản sao nào chắc chắn dùng được.'), [
            'Bấm Thử khôi phục để biết bản mới có dùng được không' if moi else 'Bấm Sao lưu ngay, xong thì bấm Thử khôi phục', 'Vẫn hỏng thì báo người giữ máy chủ, giữ nguyên các bản sao cũ']
    cu = s['thu'] or (s['tao'] if s['thu_duoc'] and s['sao'] else None)
    if cu and nay - cu > dt.timedelta(days=THU_CU):
        return 'som', f'Lần thử gần nhất đã {(nay - cu).days} ngày.' if s['thu'] else 'Khách này chưa thử khôi phục lần nào, nên chưa biết bản sao có dùng được không.', ['Bấm Thử khôi phục. Khách vẫn làm việc bình thường']


def _han(s, nay):
    if s['con'] > khach_ds.NHAC:
        return None
    qua = s['con'] < 0
    return 'gap' if qua else 'som', (f'Gói đã quá hạn {-s["con"]} ngày. Khách vẫn xem và tải dữ liệu, không ghi thêm được.' if qua else f'Gói còn {s["con"]} ngày. Hết hạn thì khách chỉ xem được.'), [
        'Hỏi khách có dùng tiếp không', 'Khách đồng ý thì bấm Sửa gói, đổi ngày hết hạn', 'Nhắc khách tải lại trang sau vài giây, dữ liệu còn nguyên']


def _do(s, nay):
    if s['cu']:
        return 'som', f'Máy chủ không đo lại {" và ".join(s["cu"])} quá {DO_CU} phút, nên các số đang có có thể không còn đúng.', ['Bấm Kiểm tên miền để biết khách còn mở được không', 'Báo người giữ máy chủ xem việc đo 5 phút một lần có chạy không']


def _kich(s, nay):
    if s['tt'] == 'chay' and s['kich'] is False:
        return 'biet', 'Chủ công ty chưa mở link kích hoạt, hoặc link đã quá 7 ngày.', ['Hỏi khách đã nhận link chưa', 'Cần link mới thì bấm Cấp lại link kích hoạt']


LUAT = (('tra_loi', _tra_loi), ('khoi', _khoi), ('day', _day), ('sao', _sao), ('thu', _thu), ('han', _han), ('do', _do), ('kich', _kich))
# Nút đặt ngay trong từng sự cố, tên đúng như menu của khách. Màn chỉ hiện nút nào menu của khách đó đang có
NUT = {'tra_loi': ('Kiểm tên miền', 'Mở lại'), 'khoi': ('Kiểm tên miền', 'Khởi tạo lại'), 'day': (), 'sao': ('Sao lưu ngay',), 'thu': ('Sao lưu ngay', 'Thử khôi phục'), 'han': ('Sửa gói',), 'do': ('Kiểm tên miền',), 'kich': ('Cấp lại link kích hoạt',)}
MUC = ('gap', 'som', 'biet')


def xem(k, o, may, nay=None):
    """k: dòng khách, o: kết quả khach_ds.tinh, may: số của máy chủ. Hàm thuần.
    -> {khach, so: [{ten, chu (None = chưa biết)}], van_de: [{k, muc: gap | som | biet, ten, vi, lam: [], nut: [], bai}]}, việc gấp trước."""
    nay = nay or dt.datetime.now()
    s = so_do(o, may, nay, k.get('tao'))
    gio = lambda v: v and f'{v:%H:%M %d/%m/%Y}'  # noqa: E731
    so = (('Mã lỗi', f'{s["loi"][0]}: {s["loi"][1]}' if s['loi'] else 'Không có' if o.get('loi') == '' else None), ('Lần sống gần nhất', gio(s['song'])), ('Máy chủ đo lần cuối', gio(s['do'])), ('Sao lưu gần nhất', gio(s['sao'])), ('Thử khôi phục', f'{gio(s["thu"])}: {"đạt" if s["dat"] else "hỏng"}' + (f', so {int(s["bang"])} bảng' if s['bang'] else '') if s['thu'] and s['dat'] is not None else None),
          ('Hạn gói', f'{dt.date.fromisoformat(k["het_han"]):%d/%m/%Y}, ' + (f'quá {-s["con"]} ngày' if s['con'] < 0 else f'còn {s["con"]} ngày')), ('Tài khoản đang mở', f'{int(n)}/{k["so_nguoi"]}' if (n := _so(o.get('nguoi'))) is not None else None),
          ('Dung lượng', _byte(s['byte']) if s['byte'] is not None else None), ('Dữ liệu tăng nhanh không', None),  # máy chủ chỉ ghi số hiện tại, chưa giữ số cũ để so
          ('Bộ nhớ đang dùng', f'{_byte(s["ram"])} trên {_byte(RAM_MAX)}' if s['ram'] else None), ('Bộ nhớ máy chủ còn', f'{int(s["ram_may"])} MB' if s['ram_may'] is not None else None), ('Ổ đĩa máy chủ còn', _byte(s['dia']) if s['dia'] is not None else None), ('Bản phần mềm', str(o['phien_ban'])[:20] if o.get('phien_ban') else None))
    bo = {'Sao lưu ngay'} if s['loi'] and s['loi'][0] == 'DU-LIEU' else set()  # dữ liệu hỏng thì đừng chép thêm bản mới đè lên vòng giữ bản cũ
    if s['tt'] not in ('hong', 'cho'):
        bo.add('Khởi tạo lại')
    vd = [{'k': ma, 'muc': r[0], 'ten': SU_CO[ma][0], 'vi': r[1], 'lam': r[2], 'nut': [t for t in NUT[ma] if t not in bo], 'bai': f'{BAI}#{SU_CO[ma][1]}'} for ma, f in LUAT if (r := f(s, nay))]
    return {'khach': {c: k[c] for c in ('id', 'ten', 'mien')}, 'so': [{'ten': t, 'chu': c} for t, c in so], 'van_de': sorted(vd, key=lambda v: MUC.index(v['muc']))}


def cua(x):
    k = one(x.db.execute('SELECT * FROM khach_thue WHERE id=?', (so_nguyen(x.q.get('id'), 'Khách'),)))
    if not k:
        raise Loi('Không có khách này', 404)
    return xem(k, K._tinh(k), K.may())


@route('GET', '/tt/api/khach-thue/so-cuu', vai=('chu',))
def so_cuu(x):
    """?id= -> như xem(). Xin thêm bất cứ thứ gì khác đều bị từ chối."""
    if set(x.q) - {'id'}:
        raise Loi('Sơ cứu chỉ xem được tình trạng và số đếm, không xem được dữ liệu của khách', 403)
    return cua(x)
