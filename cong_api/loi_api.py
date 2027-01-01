"""Lỗi trả cho đối tác: câu dễ hiểu, không kèm chi tiết hệ thống."""


class LoiApi(Exception):
    def __init__(self, ma, cau, cho=0):
        super().__init__(cau)
        self.ma, self.cau, self.cho = ma, cau, cho  # cho: số giây nên chờ, gửi ở Retry-After
