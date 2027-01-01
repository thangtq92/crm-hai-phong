"""Hồ sơ từng agent: cấp bậc, hạng trong đội, huy hiệu, việc gần đây. phong_lap_trinh.tong() kèm vào từng vai, màn Đội agent hiện ra (web/js/pl-doi.js).

Tính hết từ trường agent của Sổ yêu cầu, không ai chấm tay và không có bảng riêng. Việc không ghi agent nào làm thì không tính cho ai, không đoán.
Người làm lấy từ trường agent, thêm những ai được ghi ở từng bước (tien_trinh.ai) đã xong của việc đó.
Chất lượng (chat): việc đã xong hoặc đã bị trả lại thì tính, đạt ngay lần đầu là chưa bị trả lần nào. Chỉ là số đo: không chặn việc, không đổi quyền, không cộng trừ điểm.
Điểm: việc đã lên bản 10, làm xong chờ lên bản 5, có ghi bài học thêm 3. Mỗi agent một lần cho mỗi việc."""
from . import so_yeu_cau as S
from .doi_lap_trinh import VAN_HANH
from .nen import lui_ngay

DIEM = {'xong': 10, 'cho_len': 5}
BAI = 3
CAP = ((1, 'Lính mới', 0), (2, 'Vào guồng', 30), (3, 'Cứng tay', 100), (4, 'Cao thủ', 250), (5, 'Huyền thoại', 600))  # (số cấp, tên, từ bao nhiêu điểm)
HUY = (  # (mã, tên, điều kiện, cần bao nhiêu)
    ('mo_hang', 'Mở hàng', 'Làm xong việc đầu tiên', 1),
    ('chay_may', 'Cháy máy', 'Xong 3 việc trong một ngày', 3),
    ('deu_tay', 'Đều tay', '5 trong 7 ngày gần nhất có việc xong', 5),
    ('muot', 'Mượt', '10 việc gần nhất không việc nào vướng', 10),
    ('chia_se', 'Chia sẻ', '5 việc có ghi bài học', 5),
    ('tram_tran', 'Trăm trận', 'Làm xong 100 việc', 100))
GAN = 5
DU = 10  # dưới từng này việc thì chưa nói tỷ lệ: một việc hỏng đã kéo lệch quá nhiều
KIEM = ('kiem-thu', 'bao-mat', 'trai-nghiem', 'pho-chat-luong')  # người kiểm: báo hỏng là làm đúng việc, không bị tính là phải làm lại
KHONG_LAM = (*KIEM, 'dieu-phoi', 'pho-xay-dung', 'pho-chat-luong', 'dua-len', *VAN_HANH)  # kiểm, chia việc, ghép, đưa lên, trông bản đang chạy: lỗi của bài không phải do họ viết
RONG = ('', 'không có', 'khong co', 'chưa có')


def _co(v):
    """Câu có nội dung thật, không phải "Không có"."""
    return str(v or '').strip().rstrip('.').lower() not in RONG


def cap(diem):
    """{so, ten, tu, ke: {ten, tu} hoặc None khi đã cao nhất}."""
    i = max(k for k, c in enumerate(CAP) if diem >= c[2])
    return {'so': CAP[i][0], 'ten': CAP[i][1], 'tu': CAP[i][2], 'ke': {'ten': CAP[i + 1][1], 'tu': CAP[i + 1][2]} if i + 1 < len(CAP) else None}


def _ngay(d):
    return (d.get('xong_luc') or d['luc'])[:10]


def _huy(xong, tuan):
    """Mỗi huy hiệu đi tới đâu. xong: việc đã xong của một agent, mới nhất trước."""
    ngay, muot = {}, 0
    for d in xong:
        ngay[_ngay(d)] = ngay.get(_ngay(d), 0) + 1
    for d in xong:
        if d.get('loai_vd'):
            break
        muot += 1
    co = {'mo_hang': len(xong), 'chay_may': max(ngay.values(), default=0), 'deu_tay': sum(n >= tuan for n in ngay), 'muot': muot, 'chia_se': sum(_co(d.get('bai_hoc')) for d in xong), 'tram_tran': len(xong)}
    return [{'ma': m, 'ten': t, 'mo': mo, 'co': min(co[m], can), 'can': can, 'dat': co[m] >= can} for m, t, mo, can in HUY]


def nguoi(d):
    """{mã: {ma, viec, ket_qua}} của mọi agent được ghi trong một dòng Sổ, mỗi người một lần. Bước chưa làm (luc trống) thì không tính."""
    kq = {a['ma']: a for a in d.get('agent') or []}
    for b in d.get('tien_trinh') or ():
        ai = b.get('ai') or ()
        for m in (ai if isinstance(ai, list) else [ai]) if b.get('luc') else ():
            if m in S.AGENT:
                kq.setdefault(m, {'ma': m, 'viec': b['ten'], 'ket_qua': b.get('kq') or 'Đã xong bước này'})
    return kq


def chat_luong(lan, dat1, lai):
    """lan: việc đã có người kiểm ghi kết quả, dat1: đạt ngay lần đầu, lai: số lần phải làm lại -> {lan, dat1, lai, pt: phần trăm hoặc None khi chưa đủ số, chu}. Dùng chung cho cả bốn phòng AI.
    lan None: chưa ai gửi số, nói Chưa có số chứ không thay bằng 0."""
    if lan is None:
        return {'lan': 0, 'dat1': 0, 'lai': 0, 'pt': None, 'chu': 'Chưa có số'}
    pt = dat1 * 100 // lan if lan >= DU else None
    chu = 'Chưa có số: chưa việc nào được người kiểm ghi đạt hay trả lại' if not lan else f'Chưa đủ số, mới {lan} việc, cần từ {DU}' if pt is None else f'Đạt ngay lần đầu {dat1} trên {lan} việc, {pt}%'
    return {'lan': lan, 'dat1': dat1, 'lai': lai, 'pt': pt, 'chu': f'{chu}. Phải làm lại {lai} lần' if lai else chu}


def lam_kiem(b):
    """Bước do đúng người kiểm ghi. Người làm tự ghi đạt cho mình thì không tính."""
    ai = b.get('ai') or ()
    return bool(set(ai if isinstance(ai, list) else [ai]) & set(KIEM))


def tra_lai(d):
    """{mã người làm: số lần bị trả} của một dòng Sổ, 0 là đạt ngay. Chỉ tính dòng mà bước kiểm có ghi "hong" là 0 hoặc 1: dòng không ghi thì không biết đạt hay không, không coi là đạt.
    Lỗi tính cho bước làm gần nhất đứng trước. Không rõ ai làm thì cả dòng không tính cho ai, không đoán."""
    buoc = [b for b in d.get('tien_trinh') or () if b.get('luc')]
    lam = lambda ai: {m for m in (ai if isinstance(ai, list) else [ai]) if m in S.AGENT and m not in KHONG_LAM}  # noqa: E731
    chung = lam([a['ma'] for a in d.get('agent') or []])
    kiem = [i for i, b in enumerate(buoc) if 'hong' in b and lam_kiem(b)]
    if not kiem:
        return {}
    buoc = buoc[:kiem[-1] + 1]  # phần làm sau lần kiểm cuối chưa ai kiểm, không tính
    kq = dict.fromkeys(set().union(*(lam(b.get('ai') or ()) for b in buoc)) or (chung if len(chung) == 1 else ()), 0)
    for i in kiem:
        if buoc[i]['hong']:
            ai = next((x for t in reversed(buoc[:i]) if (x := lam(t.get('ai') or ()))), chung if len(chung) == 1 else ())
            if not ai:
                return {}
            for m in ai:
                kq[m] = kq.get(m, 0) + 1
    return kq


def co_viec(tu):
    """Những agent có việc ghi tên từ ngày này, tính cả việc đang làm."""
    return set().union(*(nguoi(d) for d in S.doc() if d['kieu'] != 'tu_hoc' and _ngay(d) >= tu))


def ho_so():
    return tinh(map(S.da_len, S.doc()), lui_ngay(6)[:10])


def luat():
    return {'diem': {**DIEM, 'bai': BAI}, 'cap': [{'so': s, 'ten': t, 'tu': d} for s, t, d in CAP]}


def tinh(so, tuan):
    """so: các dòng Sổ. tuan: ngày đầu của 7 ngày gần nhất. -> {mã agent: hồ sơ}."""
    cua, tra = {m: [] for m in S.AGENT}, {m: [] for m in S.AGENT}  # tra: số lần bị trả của từng việc đã có kết quả
    for d in sorted((d for d in so if d['kieu'] != 'tu_hoc'), key=lambda d: d['luc'], reverse=True):
        lai = tra_lai(d)
        for a in nguoi(d).values():
            cua[a['ma']].append((d, a))
            if a['ma'] in lai and (d['tt'] in DIEM or lai[a['ma']]):
                tra[a['ma']].append(lai[a['ma']])
    kq = {}
    for m, ds in cua.items():
        xong = [d for d, _ in ds if d['tt'] in DIEM]
        diem = sum(DIEM[d['tt']] + BAI * _co(d.get('bai_hoc')) for d in xong)
        kq[m] = {'ma': m, 'viec': len(ds), 'xong': sum(d['tt'] == 'xong' for d in xong), 'cho_len': sum(d['tt'] == 'cho_len' for d in xong), 'tuan': sum(_ngay(d) >= tuan for d in xong), 'diem': diem, 'cap': cap(diem), 'huy': _huy(xong, tuan), 'chat': chat_luong(len(tra[m]), tra[m].count(0), sum(tra[m])) | ({'chu': 'Không đo ở vai này: người kiểm, chia việc, ghép, đưa lên, trông bản đang chạy không tự viết bài'} if m in KHONG_LAM else {}),
                 'gan': [{'id': d['id'], 'luc': d['luc'], 'tt': d['tt'], 'ban': d.get('ban', ''), 'viec': a['viec'], 'ket_qua': a['ket_qua']} for d, a in ds[:GAN]]}
    for r in kq.values():  # bằng điểm thì cùng hạng; chưa có điểm thì chưa xếp
        r['hang'] = 1 + sum(o['diem'] > r['diem'] for o in kq.values()) if r['diem'] else None
    return kq

