"""Việc đúng hạn: một nơi duy nhất nói hạn nào để chấm, thế nào là đúng hạn, và một người trong một kỳ có mấy việc tới hạn. Bảng giao_viec đặt tên là v.
Đúng hạn tính theo lúc người làm nộp, không bắt họ chịu thời gian chờ duyệt. Việc bị trả lại rồi nộp lại thì lấy lần nộp cuối. Việc không có bước nộp (đóng thẳng, dữ liệu cũ) thì lấy lúc xong.
Việc đang chờ duyệt mà không có bước nộp (hạng mục đã gửi duyệt ở dự án trước khi có phiếu) thì không biết nộp lúc nào: Chưa có số, không đúng cũng không trễ, nơi tính tỷ lệ lọc bằng CO_SO.
Nhắc hạn, báo trễ cho người đang làm thì KHÔNG dùng tệp này: vẫn theo v.han, vì đó là ngày họ phải nộp."""
from . import ns_nen as N

NOP = "NULLIF(COALESCE((SELECT MAX(luc) FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.viec IN('gui','xong')),v.xong_luc),'')"
# Việc dự án Dịch vụ tính theo hạn gốc từ ngày này, lùi hạn không làm việc trễ thành đúng hạn (chủ dự án duyệt 02/01/2027). Hạn gốc trước ngày này thì vẫn theo hạn đang ghi, như luật lúc đó.
# Mỗi việc có đúng một hạn để chấm nên không bao giờ nằm ở hai kỳ. Việc không gắn dự án thì han_goc luôn trống
GOC_TU = '2027-01-01'
HAN = f"CASE WHEN v.han_goc>='{GOC_TU}' THEN v.han_goc ELSE v.han END"
DUNG = f'(v.tt>=2 AND substr({NOP},1,10)<={HAN})'  # đã nộp, kể cả đang chờ duyệt, và nộp không muộn hơn ngày hạn
CO_SO = f'(v.tt<2 OR {NOP} IS NOT NULL)'  # chưa nộp, hoặc đã nộp và biết lúc nộp


def vang(ds, tu, den):
    """{tài khoản: tập ngày không đi làm}: nghỉ trọn ngày có đơn đã duyệt, trước ngày vào, sau ngày nghỉ việc. ds: dòng nhan_vien có tài khoản. Việc, lời nhắc rơi vào các ngày này thì không tính là trễ."""
    if not ds:
        return {}
    tk, ngay = {n['id']: n['tai_khoan_id'] for n in ds}, N.cac_ngay(tu, den)
    nghi = [k for k, v in N.LOAI_DON.items() if v.get('nghi')]
    kq = {n['tai_khoan_id']: {i for i in ngay if not N.dang_lam(n, i)} for n in ds}
    for r in N.db().execute(f"SELECT nv_id,tu,den FROM don WHERE trang_thai='duyet' AND buoi='' AND loai IN({_o(nghi)}) AND tu<=? AND den>=? AND nv_id IN({_o(tk)})", (*nghi, den, tu, *tk)):
        kq[tk[r['nv_id']]] |= {i for i in ngay if r['tu'] <= i <= r['den']}
    return kq


def _o(ds):
    return ','.join('?' * len(ds))


def toi_han(d, tks, tu, den, nay, nghi=None):
    """{tài khoản: [tới hạn, đúng hạn, không bị trả]} của việc người khác giao có hạn chấm từ tu tới den: đã nộp, hoặc đã quá hạn. Điểm nhân sự, Vinh danh, Văn phòng cùng dùng.
    Gồm phiếu giao việc và việc giao trong chat chưa mở phiếu. Không gồm việc tự giao, phiếu gỡ vướng, việc đã hủy, việc nhóm đã đóng vì không còn ai theo. nghi: kết quả của vang(), bỏ trống thì tự lấy."""
    tks, kq = list(tks), {}
    if not tks:
        return kq
    if nghi is None:
        nghi = vang([dict(r) for r in N.db().execute(f'SELECT id,tai_khoan_id,ngay_vao,nghi_viec,ngay_nghi FROM nhan_vien WHERE tai_khoan_id IN({_o(tks)})', tks)], tu, den)
    for r in d.execute(f"""SELECT v.ai tk,{HAN} han,{DUNG} dung,(v.tt>=2 AND NOT EXISTS(SELECT 1 FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.viec='tra')) dat FROM giao_viec v
            WHERE v.bo=0 AND v.ai IN({_o(tks)}) AND v.giao<>v.ai AND {HAN} BETWEEN ? AND ? AND (v.tt>=2 OR {HAN}<?) AND {CO_SO} AND v.id NOT IN(SELECT phieu_id FROM viec_ngay_vuong)
            UNION ALL SELECT w.tk_id,substr(w.han,1,10),(w.xong<>'' AND substr(w.xong,1,length(w.han))<=w.han),(w.xong<>'') FROM tc_viec w LEFT JOIN tc_tin t ON t.id=w.tin_id
            WHERE w.viec_id IS NULL AND w.dong=0 AND w.tk_id IN({_o(tks)}) AND w.boi<>w.tk_id AND w.han BETWEEN ? AND ? AND (w.xong<>'' OR w.han<?) AND (t.xoa='' OR w.han<'{GOC_TU}')""",
                       (*tks, tu, den, nay, *tks, tu, den + 'T99', nay)):  # việc trong chat đã thu hồi thì thôi tính, từ GOC_TU; tháng trước giữ nguyên số
        if r['dung'] or r['han'] not in nghi.get(r['tk'], ()):
            o = kq.setdefault(r['tk'], [0, 0, 0])
            o[0] += 1
            o[1] += r['dung'] or 0
            o[2] += r['dat'] or 0
    return kq


def thieu(d, tks, tu, den):
    """{tài khoản: số việc người khác giao tới hạn, đang chờ duyệt mà chưa có số lúc nộp}. Các việc này không nằm trong toi_han."""
    tks = list(tks)
    return {r[0]: r[1] for r in d.execute(f"SELECT v.ai,COUNT(*) FROM giao_viec v WHERE v.bo=0 AND v.ai IN({_o(tks)}) AND v.giao<>v.ai AND {HAN} BETWEEN ? AND ? AND NOT {CO_SO} AND v.id NOT IN(SELECT phieu_id FROM viec_ngay_vuong) GROUP BY v.ai", (*tks, tu, den))}
