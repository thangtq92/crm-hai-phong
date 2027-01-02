"""Câu chữ và tin giao việc của đội AI: dựng lời giao, sửa tại chỗ tin đang mở, giấu số ở nhóm có người không vào được dự án. Giao ở nv_ai_giao.py.

Tin giao gồm phần đầu (ai, việc, số, giờ đo, gợi ý) và dòng cuối là tình trạng. Số đổi thì sửa phần đầu, nhận hay trả thì sửa dòng cuối, không nhắn thêm."""
import collections
import json

from . import nv_ai_ca as CA, nv_ai_chat as CHAT
from .nen import bay_gio, rows, sua

CHUA, CHON_NGUOI = 'Chưa ai nhận.', 'phong-lap-trinh?the=doi-bc&khoi=phu-trach'
MO_VIEC = "tt IN('lam','soat') AND nhe=0"
# Bối cảnh của nơi sẽ đọc tin. da: {mã dự án: tên}. mo: các dự án nói số được, None là nói được hết (tin riêng cho người vào được dự án). ten: {tài khoản: tên}
Boi = collections.namedtuple('Boi', 'da mo ten')


def ten_ai(ma):
    return CA.VAI[ma]['nguoi'] if ma in CA.VAI else CHAT.ten_agent(ma)


def gio(luc):
    """Giờ phút; khác hôm nay thì thêm ngày."""
    return luc[11:16] + ('' if luc[:10] == bay_gio()[:10] else f' ngày {luc[8:10]}/{luc[5:7]}')


def boi(d, pid, nguoi=()):
    """Boi của một nhóm. Có người trong nhóm không vào được dự án thì không nói số của dự án đó; Chủ hệ thống vốn xem được số của mọi dự án."""
    ds = d.execute("""SELECT d.ma,d.ten,EXISTS(SELECT 1 FROM tc_tv v JOIN tai_khoan k ON k.id=v.tk_id AND k.ai='' AND k.hoat_dong=1 AND k.vai_he_thong<>'chu' WHERE v.phong_id=? AND v.ra=''
        AND NOT EXISTS(SELECT 1 FROM thanh_vien t WHERE t.tai_khoan_id=k.id AND t.du_an_id=d.id AND t.mo=1 AND t.nguoi_id IS NOT NULL)) FROM du_an d""", (pid,)).fetchall()
    return Boi({r[0]: r[1] for r in ds}, {'', *(r[0] for r in ds if not r[2])}, _ten(nguoi))


def _ten(ids):
    from . import trao_doi as T
    return collections.defaultdict(lambda: 'Người đã xóa', {i: CHAT.sach(t, 60) for i, t in T.ten_nguoi({i for i in ids if i}).items()})


def kin(v, b):
    return b.mo is not None and v['da'] not in b.mo


def ten_da(v, b):
    return b.da.get(v['da'], 'Một dự án') if v['da'] else ''


def cau(v, b, dai=160, kem_da=True):
    """Tên việc kèm tên dự án, bỏ số khi nhóm có người không vào được dự án."""
    da = ten_da(v, b) + ': '
    ten = da if v['da'] and kem_da else ''
    return ten + 'có việc cần xem' if kin(v, b) else CHAT.sach(ten + v['ten'].removeprefix(da).rstrip('.'), dai)  # việc của bản cũ có sẵn tên dự án trong tên việc


def goi_y(n):
    return f"Gợi ý của {ten_ai(n['ma'])} (AI): {n['cach'][:1].lower()}{n['cach'][1:]}."


def dau_giao(n, b, goi, luc, truoc=None):
    """Phần đầu của tin giao. goi: cách gọi người được giao, trống ở tin riêng. truoc: người giữ việc trước đó."""
    cu = f' Chuyển từ {b.ten[truoc]}.' if truoc else ''
    dau = f'{goi}, ' if goi else ''
    if kin(n, b):
        return f'{dau}{cau(n, b)}.{cu} Trong nhóm có người không vào dự án này nên số không ghi ở đây, bấm Mở để làm để xem.'
    return f'{dau}{cau(n, b, 400)}, đo lúc {gio(luc)}.{cu} {goi_y(n)}'


def nut(i, nguoi, loai):
    """loai: 1 Tôi nhận và Không nhận, 2 chỉ Tôi nhận (đã từ chối hoặc đã trả lại), 3 Trả lại việc (đã nhận), 0 hết nút."""
    return {'id': i, 'nguoi': nguoi, 'nut': loai}


def viet(d, v, dau=None, cuoi=None, loai=None, nguoi=None):
    """Sửa tại chỗ tin giao ở nhóm và tin riêng của một việc. dau: (phần đầu ở nhóm, phần đầu ở tin riêng), cuoi: dòng tình trạng, loai: nút; None thì giữ nguyên.
    nguoi: đổi luôn người được nhắc. Trả các phòng có tin vừa đổi. Gọi trong ghi()."""
    from . import trao_doi as T
    phong = []
    for t in rows(d.execute("SELECT id,phong_id,tk_id,nd,chuyen FROM tc_tin WHERE xoa='' AND id IN(?,?)", (v['tin'], v['tin_rieng']))):
        c = json.loads(t['chuyen'] or '{}')
        if 'ca' not in c:  # tin giao của bản cũ, chưa có dòng tình trạng
            continue
        a, z = t['nd'].rsplit('\n', 1)
        nd = (a if dau is None else dau[t['id'] != v['tin']]) + '\n' + (z if cuoi is None else cuoi)
        c['ca'] = nut(v['id'], nguoi or v['nguoi'], c['ca']['nut'] if loai is None else loai)
        kem = json.dumps(c, ensure_ascii=False)
        if (nd, kem) == (t['nd'], t['chuyen']):
            continue
        sua(d, 'tc_tin', t['id'], {'nd': nd, 'tim': T.bo_dau(T.chu_thuong(nd)), 'chuyen': kem, 'stt': T.stt(d)})
        if nguoi:
            T.ghi_nhac(d, t['id'], nd, T.nguoi_trong(t['phong_id'], d), t['tk_id'])
        phong.append(t['phong_id'])
    return phong
