"""Câu của ngày ở Trang của tôi. Câu có sẵn là câu tự viết của Hải Phong Global và tục ngữ dân gian, không gán cho người nổi tiếng.
Chủ hệ thống sửa danh sách trong Cài đặt hệ thống. Mỗi chủ đề đi với một ảnh trong trung_tam/web/img/cn-<chủ đề>.jpg."""
import json

from . import cai_dat_ht, goi_thue, nen
from .nen import Loi, chuoi, ghi, nhat_ky, route

KHOA, TOI_DA, DAI = 'cham_ngon', 200, 180
CHU_DE = {'khoi-dau': 'Khởi đầu', 'khach': 'Khách hàng', 'dong-doi': 'Đồng đội', 'kien-tri': 'Kiên trì', 'he-thong': 'Làm có hệ thống', 'cuoc-song': 'Cuộc sống'}
SAN = [
    ('khoi-dau', 'Hiểu từng khách, chăm lại đúng lúc.' if goi_thue.MA else 'Kiến tạo hệ thống, đồng hành tăng trưởng.'),
    ('khoi-dau', 'Mỗi sáng ở cảng đều bắt đầu bằng một con tàu nhổ neo. Hôm nay tới lượt bạn.'),
    ('khoi-dau', 'Việc khó nhất trong ngày, làm đầu tiên. Phần còn lại sẽ nhẹ.'),
    ('khoi-dau', 'Đi một ngày đàng, học một sàng khôn.'),
    ('khoi-dau', 'Không cần gió thật to, chỉ cần giương buồm đúng lúc.'),
    ('khach', 'Khách nhớ người đã lắng nghe họ, trước khi nhớ sản phẩm.'),
    ('khach', 'Lời nói chẳng mất tiền mua, lựa lời mà nói cho vừa lòng nhau.'),
    ('khach', 'Bán được một đơn là giỏi. Để khách quay lại mới là nghề.'),
    ('khach', 'Trả lời sớm một phút, khách yên tâm cả ngày.'),
    ('khach', 'Hứa ít hơn một chút, làm nhiều hơn một chút.'),
    ('khach', 'Buôn có bạn, bán có phường.'),
    ('dong-doi', 'Một cây làm chẳng nên non, ba cây chụm lại nên hòn núi cao.'),
    ('dong-doi', 'Tàu lớn ra khơi được là nhờ cả bến cùng làm.'),
    ('dong-doi', 'Hỏi sớm một câu, cả đội đỡ sửa một buổi.'),
    ('dong-doi', 'Khen nhau trước mặt mọi người, góp ý cho nhau khi chỉ có hai người.'),
    ('dong-doi', 'Muốn đi nhanh thì rủ nhau chia việc, muốn đi xa thì đừng bỏ ai lại.'),
    ('kien-tri', 'Chớ thấy sóng cả mà ngã tay chèo.'),
    ('kien-tri', 'Có công mài sắt, có ngày nên kim.'),
    ('kien-tri', 'Kiến tha lâu cũng đầy tổ.'),
    ('kien-tri', 'Hải đăng không chạy theo tàu, chỉ sáng đều mỗi đêm.'),
    ('kien-tri', 'Cuộc gọi thứ mười thường dễ hơn cuộc gọi đầu tiên.'),
    ('kien-tri', 'Hôm nay chưa đạt không phải là không đạt. Ghi lại lý do rồi làm tiếp.'),
    ('he-thong', 'Việc gì làm lần thứ ba thì nên có quy trình.'),
    ('he-thong', 'Ghi chép rõ ràng hôm nay là món quà cho chính mình ngày mai.'),
    ('he-thong', 'Số liệu đúng giúp ta bớt cãi nhau và quyết nhanh hơn.'),
    ('he-thong', 'Muốn biết phải hỏi, muốn giỏi phải học.'),
    ('he-thong', 'Làm đúng ngay từ đầu là cách nhanh nhất.'),
    ('cuoc-song', 'Làm hết mình trong giờ, về nhà trọn vẹn với gia đình.'),
    ('cuoc-song', 'Uống nước nhớ nguồn.'),
    ('cuoc-song', 'Một nụ cười đầu ngày đổi được cả buổi làm.'),
    ('cuoc-song', 'Nghỉ đúng lúc cũng là một phần của làm việc giỏi.'),
    ('cuoc-song', 'Biết ơn điều đang có, cố gắng cho điều đang tới.'),
]


def lay():
    """[{cd, ten, cau}] đang dùng."""
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (KHOA,)).fetchone()
    return [{'cd': c, 'ten': CHU_DE[c], 'cau': s} for c, s in (json.loads(r[0]) if r else SAN) if c in CHU_DE]


@route('GET', '/tt/api/cham-ngon', vai=('chu',))
def xem(x):
    return {'ds': lay(), 'chu_de': CHU_DE, 'dai': DAI, 'toi_da': TOI_DA, 'mau_hien': bool(cai_dat_ht.lay()['mau_hien'])}


@route('POST', '/tt/api/cham-ngon', vai=('chu',))
def luu(x):
    """{ds: [{cd, cau}]} thay cả danh sách; {san: true} trở về các câu có sẵn."""
    if x.body.get('san') is True:
        with ghi() as d:
            d.execute('DELETE FROM rieng WHERE khoa=?', (KHOA,))
        nhat_ky(x.user['id'], cai_dat_ht.VIEC, 'Câu của ngày: dùng lại các câu có sẵn')
        return {'ds': lay()}
    ds = x.body.get('ds')
    if not isinstance(ds, list) or not 1 <= len(ds) <= TOI_DA:
        raise Loi(f'Cần từ 1 đến {TOI_DA} câu')
    moi = []
    for r in ds:
        cau = ' '.join(chuoi(r.get('cau'), DAI + 1).split()) if isinstance(r, dict) else ''
        if not isinstance(r, dict) or r.get('cd') not in CHU_DE or not 5 <= len(cau) <= DAI:
            raise Loi(f'Mỗi câu cần một chủ đề và dài từ 5 đến {DAI} ký tự')
        if [r['cd'], cau] not in moi:
            moi.append([r['cd'], cau])
    with ghi() as d:
        d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA, json.dumps(moi, ensure_ascii=False)))
    nhat_ky(x.user['id'], cai_dat_ht.VIEC, f'Câu của ngày: {len(moi)} câu')
    return {'ds': lay()}
