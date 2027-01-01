"""Gọi vào Trung tâm CRM trên cùng máy, có chữ ký. Bên nhận: trung_tam/cua_cong_api.py."""
import hashlib
import hmac
import http.client
import json
import time

from .loi_api import LoiApi

HAN = 15  # giây chờ CRM. Dự án trả lời chậm quá thì đối tác gửi lại cùng mã, không sinh khách thứ hai
BAN = 'CRM chưa trả lời. Chờ một phút rồi gửi lại với đúng Idempotency-Key cũ'


class Crm:
    def __init__(self, dia_chi, khoa):
        self.dia_chi, self.khoa = dia_chi, khoa

    def goi(self, viec, b):
        """Trả dict. CRM không nhận (400) thì LoiApi 422, không có thì 404, còn lại 503. Câu của CRM không chuyển cho đối tác: có câu nói về khách đã có trong hệ thống."""
        duong, than, luc = '/tt/cong-api/' + viec, json.dumps(b, ensure_ascii=False).encode(), str(int(time.time()))
        ky = hmac.new(self.khoa, f'{luc}\n{duong}\n{hashlib.sha256(than).hexdigest()}'.encode(), hashlib.sha256).hexdigest()
        c = http.client.HTTPConnection(*self.dia_chi, timeout=HAN)
        try:
            c.request('POST', duong, than, {'Content-Type': 'application/json', 'X-HP-Cong': f'{luc}.{ky}'})
            r = c.getresponse()
            ma, d = r.status, json.loads(r.read(100_000))
        except (OSError, http.client.HTTPException, ValueError):
            raise LoiApi(503, BAN, 60) from None
        finally:
            c.close()
        if ma == 200 and isinstance(d, dict):
            return d
        if ma == 400:
            raise LoiApi(422, 'Số điện thoại hoặc tên khách chưa đúng, sửa rồi gửi lại')
        if ma == 404:
            raise LoiApi(404, 'Không tìm thấy')
        raise LoiApi(503, BAN, 60)
