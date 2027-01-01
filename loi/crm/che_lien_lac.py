"""Che số điện thoại, email trong mọi chữ sắp gửi cho AI. Một chỗ cho cả lõi: ai_chat.hoi, dv_tc_cong.hoi (cửa gọi AI), dv_mc._che, media_lenh.soan (lệnh để chép đi) đều qua đây.

Chỉ che thứ chắc chắn là số liên lạc, nên giá tiền, mã hàng, số đo, ngày, số hợp đồng giữ nguyên. Tên và địa chỉ trong hội thoại của khách do ai_chat.che lo."""
import re

SO, THU = '[số điện thoại]', '[email]'
_N = r'[ \t\u00a0.()\-\u2010-\u2015]{0,3}'  # dấu ngăn giữa các cụm số: 0912 - 345 - 678, (0912) 345 678
_DUOI = rf'(?:{_N}\d)'
# 84.500.000.000 tròn nghìn là tiền, không phải số có mã nước 84.
# Sau số 0 phải là đầu số thật và hai chữ số đầu viết liền, để "0.5 1.250.000" không thành số điện thoại
_SDT = re.compile(rf'(?<!\d)(?:0[35789]\d{{8}}|02\d{{9}})(?!\d)'
                  rf'|(?<!\d)(?<!\d[.,])(?:\(?(?:\+|00)84\)?{_N}(?:\(?0\)?)?{_N}|\(?0)(?:[35789]\d{_DUOI}{{7}}|2\d{_DUOI}{{8}})(?!{_N}\d)'
                  rf'|(?<![\w.,])(?!84(?P<t>[.,])\d{{3}}(?P=t)\d{{3}}(?P=t)000(?!\d))84{_N}[35789]\d{_DUOI}{{7}}(?!{_N}\d)(?!\s*(?:đồng(?! ý)|vnđ|vnd|đ|₫)(?![\w/]))', re.I)
# Số viết theo cụm quen thuộc thì che cả khi ngay sau đó còn số khác: "0912 345 678 12 Lê Lợi". Chỉ nhận đúng cách ngắt cụm của số di động để ngày giờ "05.12.2026 15" không bị che nhầm
_G = r'[ \t\u00a0.,/\-\u2010-\u2015]{1,3}'
_CUM = re.compile(rf'(?<!\w)(?<!\d[.,])(?:(?:\+|00)84(?:{_G})?0?|\(?[0oO] ?)[35789](?:\d\d\)?(?:{_G}\d{{3}}){{2}}|\d{_G}\d{{3}}{_G}\d{{4}}|\d{_G}\d{{4}}{_G}\d{{3}}|\d\d(?:{_G}\d\d){{3}}|\d\d{_G}\d{{6}}|\d{{3}}{_G}\d{{5}}|\d{{5}}{_G}\d{{3}}|\d{{8}})(?!\d)'
                  rf'|(?<!\w)(?<!\d[.,])0[35789](?P<n>[ .\-])\d\d(?:(?P=n)\d\d){{3}}(?!\d)'
                  rf'|(?<![\w.,])84 [35789]\d\d \d{{3}} \d{{3}}(?!\d)(?!\s*(?:đồng(?! ý)|vnđ|vnd|đ|₫)(?![\w/]))')
_THU = re.compile(r'(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63})+')


def che(chu, so=SO, thu=THU):
    """Chữ đã che. so, thu: chữ thay vào, cho nơi đã có cách ghi riêng."""
    return _CUM.sub(so, _SDT.sub(so, _THU.sub(thu, chu)))


class DaChe(str):
    """Chữ nơi soạn đã tự che theo luật riêng nên cửa gọi AI để nguyên. Ghép thêm chữ khác thì thành chuỗi thường, lại bị che."""


def che_goi(v):
    """Che mọi chuỗi trong một gói dict, list sắp gửi đi, giữ nguyên dạng gói."""
    if isinstance(v, str):
        return v if isinstance(v, DaChe) else che(v)
    if isinstance(v, dict):
        return {k: che_goi(c) for k, c in v.items()}
    return [che_goi(c) for c in v] if isinstance(v, (list, tuple)) else v
