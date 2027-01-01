"""Việc của cổng: nhận dạng đối tác, nhận khách, xem tình trạng. Không biết gì về HTTP ngoài mã lỗi."""
import datetime as dt
import hashlib
import hmac
import json
import re

from . import khoa as K
from .gioi_han import Dem
from .loi_api import LoiApi

SAI_KHOA = 'Khóa chưa đúng, đã hết hạn hoặc đã bị thu'
SAI_MOI_PHUT = 20
MA_LAN = re.compile(r'[A-Za-z0-9._:-]{8,64}')
MA = re.compile(r'[0-9a-f]{24}')
THEO_DOI = 90  # ngày kể từ lúc gửi
DON = ('cho_giao', 'dang_giao', 'thanh_cong', 'huy', 'hoan')


class DichVu:
    def __init__(self, ch, kho, crm):
        self.ch, self.kho, self.crm = ch, kho, crm
        self._luot, self._sai = Dem(), Dem()

    def _tu_choi(self, noi):
        if cho := self._sai.qua(noi, SAI_MOI_PHUT):
            raise LoiApi(429, 'Sai khóa nhiều lần. Chờ một phút rồi thử lại', cho)
        raise LoiApi(401, SAI_KHOA)

    def _vao(self, d):
        if cho := self._luot.qua(d['ma'], d['tran_phut']):
            raise LoiApi(429, f"Mỗi phút gọi tối đa {d['tran_phut']} lượt. Chờ rồi gọi lại", cho)
        return d

    def theo_khoa(self, dong, noi):
        """Đối tác của khóa. noi: địa chỉ người gọi, chỉ dùng để đếm lần sai."""
        t = K.tach(dong)
        d = self.kho.theo_khoa(t[0]) if t else None
        if not t or not K.khop(t[1], d and d['bam']):
            self._tu_choi(noi)
        return self._vao(d)

    def theo_chu_ky(self, ma, luc, ma_lan, than, ky, noi):
        d = self.kho.theo_ma(ma) if self.ch.webhook and re.fullmatch(r'[0-9a-f]{12}', ma or '') else None
        if not d or not d['webhook'] or not K.webhook_dung(K.bi_mat_webhook(self.ch.webhook, d['ma'], d['webhook_lan']), luc, ma_lan or '', than, ky):
            self._tu_choi(noi)
        return self._vao(d)

    def gui_khach(self, d, ma_lan, k):
        """k: dict đã kiểm. Trả (mã lượt, lần này có phải lần đầu). Dự án lấy từ kho của cổng, không từ người gọi."""
        if not MA_LAN.fullmatch(ma_lan or ''):
            raise LoiApi(422, 'Thiếu Idempotency-Key: 8 tới 64 chữ, số, dấu . _ : - và khác nhau ở mỗi khách')
        dau = hmac.new(self.kho.khoa_than, json.dumps(k, sort_keys=True).encode(), hashlib.sha256).hexdigest()
        ma, xong = self.kho.giu_luot(d, ma_lan, dau)
        if xong:
            return ma, False
        try:
            kq = self.crm.goi('khach', {'ma': d['du_an'], 'ma_gui': 'dt:' + ma, 'ten': k['ten'], 'sdt': k['sdt'], 'nhu_cau': k['nhu_cau'], 'trang': 'Đối tác ' + d['ten'], 'utm_campaign': k['chien_dich']})
        except LoiApi as e:
            if e.ma == 422:
                self.kho.chot_luot(ma, 'tu_choi')
            elif e.ma == 404:  # dự án đã bị xóa hay đổi loại: lỗi phía mình, đối tác không sửa được
                raise LoiApi(503, 'Nơi nhận khách đang tạm dừng. Liên hệ người cấp khóa', 3600) from None
            raise
        self.kho.chot_luot(ma, 'xong', '' if kq.get('nhan') is True else 'da_tu_choi_lien_he')  # đối tác vẫn thấy như mọi khách khác
        return ma, True

    def tinh_trang(self, d, ma):
        r = self.kho.luot_cua(d['ma'], ma) if MA.fullmatch(ma) else None
        if not r:
            raise LoiApi(404, 'Không có lượt gửi này')
        if r['tt'] != 'xong':
            return {'ma': ma, 'trang_thai': 'du_lieu_sai' if r['tt'] == 'tu_choi' else 'dang_gui', 'don': None}
        if (dt.date.today() - dt.date.fromisoformat(r['luc'][:10])).days > THEO_DOI:
            return {'ma': ma, 'trang_thai': 'het_theo_doi', 'don': None}
        try:
            kq = self.crm.goi('tinh-trang', {'ma': d['du_an'], 'ma_gui': 'dt:' + ma})
        except LoiApi as e:
            if e.ma in (404, 422):  # cửa bên CRM đóng, dự án đổi: không phải lỗi của mã đối tác gửi
                raise LoiApi(503, 'Chưa xem được lúc này. Thử lại sau', 60) from None
            raise
        don = kq.get('don')  # chỉ chép trường đã biết: CRM thêm trường mới thì không tự lọt ra ngoài
        if not isinstance(don, dict):  # khách mới chưa mua, số đã có, số từ chối liên hệ: giống hệt nhau
            return {'ma': ma, 'trang_thai': 'da_nhan', 'don': None}
        return {'ma': ma, 'trang_thai': 'da_mua', 'don': {t: int(don.get(t) or 0) for t in DON}}
