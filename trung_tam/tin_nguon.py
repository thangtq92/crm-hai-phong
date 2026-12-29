"""Tin tức, phần nguồn: danh sách báo có sẵn. Báo do Chủ hệ thống thêm nằm ở tin_bao.py. Cách tải an toàn ở tai_ngoai.py."""
from .tai_ngoai import HAN, Hong, MatNoi, dia_chi, hop_le, lay  # noqa: F401 - tin_tuc, tin_bao và bài kiểm gọi qua đây

CHU_DE = {'thoi-su': 'Thời sự trong nước', 'kinh-te': 'Kinh tế', 'giao-duc': 'Giáo dục', 'suc-khoe': 'Sức khỏe', 'cong-nghe': 'Khoa học, công nghệ', 'van-hoa': 'Văn hóa', 'the-thao': 'Thể thao', 'du-lich': 'Du lịch'}
GOI_Y = ('thoi-su', 'kinh-te', 'cong-nghe', 'van-hoa')  # người chưa chọn gì thì xem các chủ đề này


def _kenh(dang, **k):
    return {cd.replace('_', '-'): [dang.format(t) for t in ten.split()] for cd, ten in k.items()}


# mã: ten, may (máy chủ RSS), anh (đuôi tên miền chứa ảnh của báo), kenh {chủ đề: [đường dẫn RSS]}
BAO = {
    'vtv': {'ten': 'VTV', 'may': 'vtv.vn', 'anh': ('vtv.vn', 'mediacdn.vn'),
            'kenh': _kenh('/rss/{}.rss', thoi_su='chinh-tri xa-hoi', kinh_te='kinh-te', giao_duc='giao-duc', suc_khoe='suc-khoe', cong_nghe='cong-nghe', van_hoa='van-hoa-giai-tri', the_thao='the-thao')},
    'chinhphu': {'ten': 'Báo Chính phủ', 'may': 'baochinhphu.vn', 'anh': ('baochinhphu.vn', 'chinhphu.vn', 'cdnchinhphu.vn'),
                 'kenh': _kenh('/rss/{}.rss', thoi_su='chinh-tri xa-hoi', kinh_te='kinh-te', van_hoa='van-hoa', cong_nghe='khoa-giao')},
    'nhandan': {'ten': 'Báo Nhân Dân', 'may': 'nhandan.vn', 'anh': ('nhandan.vn',), 'kenh': _kenh('/rss/{}.rss', thoi_su='home')},
    'vnexpress': {'ten': 'VnExpress', 'may': 'vnexpress.net', 'anh': ('vnecdn.net', 'vnexpress.net'),
                  'kenh': _kenh('/rss/{}.rss', thoi_su='thoi-su', kinh_te='kinh-doanh', giao_duc='giao-duc', suc_khoe='suc-khoe', cong_nghe='khoa-hoc-cong-nghe', van_hoa='giai-tri', the_thao='the-thao', du_lich='du-lich')},
    'tuoitre': {'ten': 'Tuổi Trẻ', 'may': 'tuoitre.vn', 'anh': ('tuoitre.vn', 'mediacdn.vn'),
                'kenh': _kenh('/rss/{}.rss', thoi_su='thoi-su', kinh_te='kinh-doanh', giao_duc='giao-duc', suc_khoe='suc-khoe', cong_nghe='khoa-hoc', van_hoa='van-hoa', the_thao='the-thao', du_lich='du-lich')},
    'thanhnien': {'ten': 'Thanh Niên', 'may': 'thanhnien.vn', 'anh': ('thanhnien.vn',),
                  'kenh': _kenh('/rss/{}.rss', thoi_su='thoi-su', kinh_te='kinh-te', giao_duc='giao-duc', suc_khoe='suc-khoe', cong_nghe='cong-nghe', van_hoa='van-hoa', the_thao='the-thao', du_lich='du-lich')},
}

RSS_NANG, ANH_NANG = 1_500_000, 1_000_000  # byte nhận tối đa, tính cả sau khi giải nén


def tai(url, may, tran, han=HAN):
    """Tải một địa chỉ thuộc các máy đã khai. may=None: máy nào cũng được, vẫn phải là địa chỉ công cộng."""
    return lay(url, may, tran, han)[0]
