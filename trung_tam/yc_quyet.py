"""Câu đội cần chủ dự án quyết: dòng Chờ bạn trong Sổ yêu cầu hiện ở thẻ Duyệt việc kèm câu hỏi (van_de) và đề xuất (giai_phap), bấm Đồng ý đề xuất hoặc gõ ý khác. Chủ dự án yêu cầu 31/12/2026.

Trả lời xong là việc đã duyệt, sang Chờ đội nhận. Phiên Claude đọc câu trả lời kèm mã dòng sổ qua khóa đọc yêu cầu (yc_tu_xa.py). Tệp sổ trên máy chủ chỉ đọc nên câu trả lời nằm ở yc_muc."""
import datetime as dt
import hashlib
import json
import re

from . import nen, so_yeu_cau as S, yc_ls_ghi as G
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen

DAI, CHAT_CU = 1000, 24  # chữ của câu trả lời; câu chat im quá bấy nhiêu giờ thì không tự thành yêu cầu
DONG_Y = 'Đồng ý đề xuất'
CHAT = ('claude', 'crm')
# tra: câu trả lời. tra_dau: dấu của câu hỏi lúc trả lời, để biết đội đã hỏi sang câu khác
COT = (('tra', "TEXT NOT NULL DEFAULT ''"), ('tra_dau', "TEXT NOT NULL DEFAULT ''"))


def dau(d):
    return hashlib.blake2b(f"{d['van_de']}\n{d['giai_phap']}".encode(), digest_size=8).hexdigest()


def cho():
    """{'so:<mã dòng>': dòng sổ} của các dòng đang chờ chủ dự án."""
    return {'so:' + d['id']: d for d in S.doc() if d['tt'] == 'cho_ban'}


def cau(khoa, ds):
    """{dong, hoi, de_xuat, dau} cho màn, None khi mục không phải câu chờ quyết. ds: cho()."""
    d = ds.get(khoa)
    return {'dong': d['id'], 'hoi': d['van_de'], 'de_xuat': d['giai_phap'], 'dau': dau(d)} if d else None


def dau_cua(ids):
    """{số việc: dấu câu hỏi} của các mục đang chờ quyết, cho màn nào có nút Duyệt: lúc duyệt phải gửi lại đúng dấu đã thấy."""
    hoi = cho()
    return {r['id']: dau(hoi[r['khoa']]) for r in nen.db().execute("SELECT id,khoa FROM yc_muc WHERE nguon='so' AND id IN(SELECT value FROM json_each(?))", (json.dumps(ids),)) if r['khoa'] in hoi}


def co_de_xuat(d):
    """Sổ bắt buộc ghi giai_phap nên dòng không có đề xuất thì ghi Không có."""
    return not re.fullmatch(r'(?i)không có\W*', d['giai_phap'].strip())


def chat_cu(d):
    """Câu nói trong chat đã im quá CHAT_CU giờ và không gắn mã YC nào: phần lớn là lời qua lại cũ, không phải yêu cầu. Vẫn xem được ở Lịch sử và Việc chờ làm."""
    moi = max([d['luc'], *(b['luc'] for b in d['tien_trinh'] if b.get('luc'))])
    return d['nguon'] in CHAT and not d.get('duyet') and moi < (dt.datetime.now() - dt.timedelta(hours=CHAT_CU)).isoformat(timespec='minutes')


def hoi_lai(c, uid):
    """Gọi trong ghi(). Đội hỏi sang câu khác ở đúng dòng đã quyết (trả lời, duyệt hay loại trừ) thì mục về lại Chờ duyệt, kẻo câu hỏi mới nằm khuất.
    Việc chưa giao mà không rõ đã quyết câu nào (duyệt từ bản cũ) cũng về. -> số mục."""
    ds, luc = cho(), bay_gio()
    lai = [r for r in rows(c.execute("SELECT id,khoa,nguon,tt,tra_dau FROM yc_muc WHERE nguon='so' AND (tra_dau<>'' OR tt='hang') AND tt IN('hang','gui','tam','loai')")) if r['khoa'] in ds and dau(ds[r['khoa']]) != r['tra_dau']]
    c.executemany("UPDATE yc_muc SET tt='moi',doi=?,gui='',phien='',nhan='',tra='',tra_dau='' WHERE id=?", [(luc, r['id']) for r in lai])
    G.ghi_doi(c, lai, 'moi', uid, luc)
    return len(lai)


def khop(r, ds):
    """Mục r (khoa, tra_dau) được quyết cho đúng câu đội đang hỏi. ds: cho(). Dòng không còn chờ thì False."""
    return r['khoa'] in ds and dau(ds[r['khoa']]) == r['tra_dau']


def soat(uid=None):
    """hoi_lai trong lần ghi riêng, có nhật ký. Chạy lúc mở máy (sổ chỉ đổi khi lên bản) và trước khi tải Google, nên Google hỏng cũng không giữ câu cũ."""
    with ghi() as c:
        if n := hoi_lai(c, uid):
            nhat_ky(uid, 'Sổ yêu cầu', f'{n} câu đội hỏi lại, đưa về Chờ duyệt')
    return n


def cung_viec():
    """{'so:<mã dòng>': {số YC}}: dòng đang chờ quyết là câu hỏi cho chính các yêu cầu đó, nên cả hai mục là một việc."""
    return {k: {int(m[3:]) for m in d.get('duyet') or []} for k, d in cho().items()}


def khoi_tao():
    soat()


def tra(uid, i, dau_, chu):
    """chu trống là đồng ý đề xuất. -> {ma}. Việc đã gọi mà chưa rõ kết quả thì chưa nhận câu trả lời: giờ duyệt mới làm mất dấu, máy sẽ giao lần hai."""
    from . import yc_giao_doi  # tệp đó đọc lại yc_duyet, yc_duyet đọc tệp này
    with ghi() as c:
        r = one(c.execute("SELECT id,khoa,nguon,tt FROM yc_muc WHERE id=? AND tt<>'xoa'", (i,)))
        d = cho().get(r['khoa']) if r else None
        if not d:
            raise Loi('Câu này không còn chờ bạn quyết. Tải lại trang', 409)
        if not chu and not co_de_xuat(d):
            raise Loi('Câu này chưa có đề xuất. Gõ câu trả lời')
        if i in yc_giao_doi.treo():
            raise Loi('Chưa rõ đội đã nhận việc này chưa. Xử lý ở khối báo phía trên danh sách rồi hãy trả lời', 409)
        if r['tt'] == 'gui':
            raise Loi('Đội đã nhận việc này. Muốn đổi ý thì đưa lại vào hàng rồi trả lời', 409)
        if dau_ != dau(d):
            raise Loi('Đội vừa đổi câu hỏi. Tải lại, đọc rồi trả lời', 409)
        luc = bay_gio()
        c.execute("UPDATE yc_muc SET tt='hang',doi=?,doi_boi=?,gui='',phien='',nhan='',tra=?,tra_dau=? WHERE id=?", (luc, uid, chu or f"{DONG_Y}: {d['giai_phap']}", dau_, i))
        G.ghi_doi(c, [r], 'hang', uid, luc)
        nhat_ky(uid, 'Sổ yêu cầu', f"Trả lời YC-{i}: {'ý khác' if chu else DONG_Y.lower()}")
    return {'ma': f'YC-{i}'}


@route('POST', '/tt/api/so-yeu-cau/quyet', vai=('chu',))
def lam(x):
    """{id, dau: dấu của câu hỏi đang xem, dong_y: true} hoặc {id, dau, chu: ý khác} -> {ma}. Mục sang Chờ đội nhận."""
    if not S.duoc_xem(x.user):
        raise Loi('Màn này chỉ dành cho người giao việc cho Claude', 403)
    b = x.body
    chu, dong_y = b.get('chu', ''), b.get('dong_y') is True
    if not isinstance(chu, str) or len(chu) > DAI or not isinstance(b.get('dau'), str):
        raise Loi(f'Câu trả lời tối đa {DAI} ký tự')
    chu = chuoi(chu, DAI)
    if dong_y == bool(chu) or chu and len(chu) < 2:
        raise Loi('Bấm Đồng ý đề xuất, hoặc gõ ý khác')
    return tra(x.user['id'], so_nguyen(b.get('id'), 'Yêu cầu'), b['dau'], chu)
