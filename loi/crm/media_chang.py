"""Phòng Media: đoán khung của một video mẫu từ lời của nó: đoạn nào mở, đoạn nào nêu vấn đề, giải pháp, bằng chứng, kêu gọi.

Đoán theo từ khóa và vị trí, nên luôn kèm độ chắc. Dưới 50 thì người xem nên tự sửa lại.
"""
from .marketing import _gon as gon
from .media_chu import am_tiet, mau_tu, tach_cau

CHANG = {'mo': 'Mở đầu', 'van_de': 'Vấn đề', 'giai_phap': 'Giải pháp', 'bang_chung': 'Bằng chứng', 'keu_goi': 'Kêu gọi'}
_THU_TU = list(CHANG)
_TU = {'mo': 'có biết,bạn có,chị nào,ai đang,đừng,dừng lại,nghe nè,xem này,coi nè,hóa ra,sự thật,bí mật,sai lầm',
       'van_de': 'bực,mệt,khổ,đau,lo,sợ,ngại,phiền,mãi không,không được,hỏng,mất thời gian,tốn,thử đủ,đã thử,vẫn không,vẫn vậy,trước đây,trước đó,hồi trước,rụng,bết,nóng,chật,trễ,phát sinh,vướng',
       'giai_phap': 'nên mình,cho đến khi,từ khi,chỉ cần,bước,đầu tiên,sau đó,tiếp theo,cách,dùng,bôi,gội,bấm,lắp,thiết kế,phương án,giải pháp,thành phần,nhờ,có thêm,chất vải,công nghệ,tính năng',
       'bang_chung': 'kiểm nghiệm,chứng nhận,biên bản,nghiệm thu,khách,đánh giá,sau 1 tuần,sau 2 tuần,sau một,sau hai,sau khi dùng,kết quả,thấy khác,thử nghiệm,đo được,bảo hành,đơn vị,năm nay,đã giao,học viên',
       'keu_goi': 'nhắn,inbox,đặt,mua ngay,bấm vào,giỏ hàng,link,đăng ký,liên hệ,để lại,theo dõi,follow,ghé,gọi ngay,ưu đãi,tặng,freeship,hôm nay,số lượng có hạn,lưu lại'}
_TU = {k: mau_tu(v.split(',')) for k, v in _TU.items()}
_VI_TRI = {'mo': 0, 'van_de': .2, 'giai_phap': .48, 'bang_chung': .72, 'keu_goi': .96}


def _diem(chu, vi_tri):
    s = gon(chu)
    kq = {k: 1.2 * min(3, len(_TU[k].findall(s))) + 1.6 * (1 - abs(vi_tri - _VI_TRI[k])) for k in _THU_TU}
    kq['mo'] += (1.5 if vi_tri == 0 else -2) + .6 * ('?' in chu)
    kq['keu_goi'] -= 2.5 if vi_tri < .5 else 0
    return kq


def chang(loi_co_moc):
    """[{tu, den, loi, chang, ten_chang, chac}]. Nhận danh sách đoạn {tu, den, loi} hoặc một đoạn chữ dài (tự tách câu, khi đó không có mốc giây)."""
    if isinstance(loi_co_moc, str):
        ds = [dict(tu=None, den=None, loi=c) for c in tach_cau(loi_co_moc)]
    else:
        ds = [dict(tu=c.get('tu'), den=c.get('den'), loi=str(c.get('loi') or '').strip()) for c in loi_co_moc or [] if isinstance(c, dict)]
        ds = [c for c in ds if c['loi']]
    ds = ds[:400]
    if not ds:
        return []
    dai, qua, vt = [am_tiet(c['loi']) for c in ds], 0, []
    for d in dai:
        vt.append(qua / max(1, sum(dai) - dai[-1]))
        qua += d
    bang = [_diem(c['loi'], min(1, v)) for c, v in zip(ds, vt, strict=True)]
    # Đi theo thứ tự năm chặng, được bỏ qua chặng; lùi lại thì mất điểm (có video đưa bằng chứng trước giải pháp)
    tot = {k: (bang[0][k], [k]) for k in _THU_TU}
    for b in bang[1:]:
        moi = {}
        for j, k in enumerate(_THU_TU):
            d, duong = max(((d - (3 if t > j else .2 * (j - t > 1)), dg) for t, (d, dg) in enumerate(tot.values())), key=lambda x: x[0])
            moi[k] = (d + b[k], [*duong, k])
        tot = moi
    kq = []
    for c, k, b in zip(ds, max(tot.values(), key=lambda x: x[0])[1], bang, strict=True):
        khac = max(v for o, v in b.items() if o != k)
        kq.append(dict(**c, chang=k, ten_chang=CHANG[k], chac=max(20, min(95, round(50 + 16 * (b[k] - khac))))))
    return kq


def tom_chang(ds):
    """Gộp các câu liền nhau cùng chặng thành khối: [{ten, tu, den, phan_tram}]. Để đưa khung mẫu vào lệnh mà không đưa lời."""
    ds = [c for c in ds or [] if isinstance(c, dict) and c.get('chang') in CHANG]
    kq, tong = [], sum(am_tiet(c.get('loi')) for c in ds) or 1
    for c in ds:
        if not kq or kq[-1]['ten'] != CHANG[c['chang']]:
            kq.append(dict(ten=CHANG[c['chang']], tu=c.get('tu'), den=c.get('den'), phan_tram=0))
        kq[-1]['den'] = c.get('den')
        kq[-1]['phan_tram'] += am_tiet(c.get('loi')) / tong * 100
    return [{**k, 'phan_tram': round(k['phan_tram'])} for k in kq]
