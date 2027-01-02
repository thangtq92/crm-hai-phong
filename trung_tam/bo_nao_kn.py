"""Bản đồ "Bài học khi xây CRM" trên màn Bộ não: máy tự dựng từ kho bài học (kinh_nghiem/), không đợi Claude đọc, không ai nhập lại.

Mỗi vùng là một mảng, mỗi mục là một bài. Bài nối với nhau khi cùng dòng Sổ hoặc cùng chỗ mã. Máy chủ mở lên mà kho bài đã đổi thì nạp lại, nên bản nào lên là bộ não theo bản đó.
Không thuộc dự án nào nên chỉ Chủ hệ thống xem. Máy của khách thuê không nạp."""
import hashlib
import json

from . import bo_nao, goi_thue, kinh_nghiem as K, nen
from .nen import ghi

MA, TEN, CUOI = 'bai-hoc-crm', 'Bài học khi xây CRM', 900
NOI_TOI_DA = 4
# Chỗ của từng mảng trên hình não: (mô tả, ngang, dọc)
VUNG = {'hieu': ('Hỏi gì trước khi làm', .3, .2), 'quy_trinh': ('Giao, nhận, báo, chốt', .24, .42), 'kinh_doanh': ('Lời chào, giá, kịch bản, quảng cáo', .28, .64), 'du_lieu': ('Con số đúng và cùng một nguồn', .4, .82),
        'bao_mat': ('Khóa, quyền, chữ người lạ', .7, .2), 'giao_dien': ('Màn dễ hiểu, bấm là chạy', .76, .4), 'ma': ('Viết để không hỏng chỗ khác', .74, .6), 'kiem': ('Đạt phải là đạt thật', .66, .78), 'git': ('Gộp và đưa bản lên', .56, .9)}


def _mo(d):
    chan = 'Máy tự chặn: ' + d['chan']['noi'] if d['chan']['loai'] == 'kiem' else K.CHAN[d['chan']['loai']]
    ngay = ', '.join(f'{n[8:]}/{n[5:7]}/{n[:4]}' for n in d['lan'][-3:])
    return f"Lần sau: {d['lam']}\nChuyện đã xảy ra: {d['loi']}\nVì sao: {d['goc']}\n{chan}. Dành cho: {', '.join(K.CHO[c] for c in d['cho'])}. Gặp ngày {ngay}."


def _ma(i):
    """Mã mục chỉ theo mã bài, để thêm bài khác thì ghim, quý, phiếu giao của bài này không rơi."""
    return f"{i[3:25].rstrip('-')}-{hashlib.sha256(i.encode()).hexdigest()[:6]}"


def dung():
    """Gói bản đồ đúng dạng bo_nao.lam_sach nhận. Quá trần số mục thì bỏ bớt bài máy đã chặn, và ghi rõ đã bỏ mấy bài."""
    het = K.doc()
    bai = het[:bo_nao.MUC_TOI_DA]  # chưa chặn, phải nhớ đứng trước
    ma = {d['id']: _ma(d['id']) for d in bai}
    cho = {}
    for d in bai:
        for t in {*d['so'], *(t for t in d['tu'] if '/' in t)}:
            cho.setdefault(t, []).append(d['id'])
    vung = []
    for m, ten in K.MANG.items():
        muc = []
        for d in (d for d in bai if d['mang'] == m):
            gan = dict.fromkeys(i for t in (*d['so'], *d['tu']) for i in cho.get(t, ()) if i != d['id'])
            muc.append({'id': ma[d['id']], 'tt': 't' if d['chan']['loai'] == 'chua' else 'c', 'ten': d['ten'], 'mo': _mo(d), 'noi': [ma[i] for i in gan][:NOI_TOI_DA], 'link': ''})
        if muc:
            mo, x, y = VUNG[m]
            may = sum(d['chan']['loai'] == 'kiem' for d in bai if d['mang'] == m)
            mo += f'. {may} bài máy tự chặn, {len(muc) - may} bài còn phải nhớ'
            vung.append({'id': m.replace('_', '-'), 'ten': ten, 'mo': mo, 'x': x, 'y': y, 'muc': muc})
    bo = len(het) - len(bai)
    return {'vung': vung, 'quyet': [], 'chan': 'CRM tự dựng từ kho bài học, đổi theo từng bản.' + (f' Còn {bo} bài máy đã chặn không hiện ở đây, xem ở Phòng Công nghệ, thẻ Kinh nghiệm.' if bo else '')}


def tom():
    """Phần cho Chủ hệ thống đọc trước khi mở bản đồ: câu nhắc bằng lời thường xếp theo lúc cần tới (trường chu của bài), và số bài máy chặn, phải nhớ, đã gặp lại."""
    het = K.doc()
    may = sum(d['chan']['loai'] == 'kiem' for d in het)
    return {'may': may, 'nho': len(het) - may, 'lap': sum(len(d['lan']) > 1 for d in het),
            'nhac': [{'ten': ten, 'bai': [{'id': _ma(d['id']), 'cau': d['chu']['cau']} for d in het if d.get('chu', {}).get('khi') == k]} for k, ten in K.KHI.items()]}


def dong_bo():
    """Nạp lại khi kho bài đã đổi. Trả số bài đang có trên bản đồ, 0 nếu không cần nạp."""
    if goi_thue.LA_KHACH or not K.doc():
        return 0
    goi = dung()
    ban = hashlib.sha256(json.dumps(goi, ensure_ascii=False).encode()).hexdigest()[:12]
    cu = nen.db().execute('SELECT ban FROM bo_nao WHERE ma=?', (MA,)).fetchone()
    if cu and cu['ban'] == ban:
        return 0
    luc = nen.bay_gio()
    with ghi() as c:
        bo_nao.cat(c, MA, TEN, CUOI, ban, '', bo_nao.lam_sach(goi, luc[:10]), luc)
    return sum(len(v['muc']) for v in goi['vung'])
