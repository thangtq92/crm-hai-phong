"""Câu trả lời JSON gửi về trình duyệt: nén, và dấu ETag để nội dung không đổi thì chỉ trả vài chục byte.
Dự án (core.py, server.py) và Trung tâm (may_chu.py) dùng chung nên tệp này không nạp gì của dự án."""
import gzip
import hashlib

NEN_TU, MUC = 1500, 6  # dài hơn ngần này byte thì nén. Đo với danh sách 50 đơn: mức 6 nhỏ hơn mức 1 khoảng 20%, thời gian như nhau


def dau(chu):
    """Dấu của nội dung, đặt ở ETag. Nội dung y như cũ thì dấu y như cũ, dù ai hỏi, hỏi lúc nào."""
    return f'"{hashlib.blake2b(chu, digest_size=9).hexdigest()}"'


def nen(chu):
    return gzip.compress(chu, MUC, mtime=0)


class San(bytes):
    """Câu trả lời đóng gói sẵn để cất trong RAM. Dài thì cất bản nén (da_nen): chỉ còn một phần năm tới một phần tám RAM, lượt sau gửi luôn khỏi nén lại."""
    da_nen, the = False, ''

    @classmethod
    def goi(cls, chu):
        k = cls(nen(chu) if len(chu) > NEN_TU else chu)
        k.da_nen, k.the = len(chu) > NEN_TU, dau(chu)
        return k

    def goc(self):
        return gzip.decompress(self) if self.da_nen else bytes(self)


def san_gui(data, chiu_nen):
    """(nội dung gửi, tiêu đề thêm) của một câu trả lời JSON. chiu_nen: trình duyệt đọc được bản nén."""
    if isinstance(data, San) and data.da_nen:
        return (data, [('Content-Encoding', 'gzip')]) if chiu_nen else (data.goc(), [])
    if chiu_nen and len(data) > NEN_TU:
        return nen(data), [('Content-Encoding', 'gzip')]
    return data, []
