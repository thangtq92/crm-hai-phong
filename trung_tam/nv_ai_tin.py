"""Câu chữ và tin giao việc của đội AI: dựng lời giao, sửa tại chỗ tin đang mở, che tin ở nhóm có người không vào được dự án. Giao ở nv_ai_giao.py.

Luật che, một chỗ: kin() đúng thì tin nhóm không có tên dự án, tên việc, số, đường mở; chi tiết chỉ ở tin riêng và chuông của người giữ. Chỗ nào viết vào nhóm cũng phải qua ten_da(), cau(), dau_giao(), duong_nhom().
Tin giao gồm phần đầu (ai, việc, số, giờ đo, gợi ý) và dòng cuối là tình trạng. Số đổi thì sửa phần đầu, nhận hay trả thì sửa dòng cuối, không nhắn thêm."""
import collections
import json
import re

from . import nen, nv_ai_ca as CA, nv_ai_chat as CHAT
from .nen import bay_gio, rows, sua

CHUA, KHAC, CHON_NGUOI = 'Chưa ai nhận.', 'Một việc ở dự án khác', 'phong-lap-trinh?the=doi-bc&khoi=phu-trach'
MO_VIEC = "tt IN('lam','soat') AND nhe=0"
# Bối cảnh của nơi sẽ đọc tin. da: {mã dự án: tên}. mo: các dự án nói số được, None là nói được hết (tin riêng cho người vào được dự án). ten: {tài khoản: tên}
Boi = collections.namedtuple('Boi', 'da mo ten')


def ten_ai(ma):
    return CA.VAI[ma]['nguoi'] if ma in CA.VAI else CHAT.ten_agent(ma)


def gio(luc):
    """Giờ phút; khác hôm nay thì thêm ngày."""
    return luc[11:16] + ('' if luc[:10] == bay_gio()[:10] else f' ngày {luc[8:10]}/{luc[5:7]}')


def boi(d, pid, nguoi=()):
    """Boi của một nhóm. Có người trong nhóm không vào được dự án thì không nói gì riêng của dự án đó; Chủ hệ thống vốn xem được số của mọi dự án."""
    ds = d.execute("""SELECT d.ma,d.ten,EXISTS(SELECT 1 FROM tc_tv v JOIN tai_khoan k ON k.id=v.tk_id AND k.ai='' AND k.hoat_dong=1 AND k.vai_he_thong<>'chu' WHERE v.phong_id=? AND v.ra=''
        AND NOT EXISTS(SELECT 1 FROM thanh_vien t WHERE t.tai_khoan_id=k.id AND t.du_an_id=d.id AND t.mo=1 AND t.nguoi_id IS NOT NULL)) FROM du_an d""", (pid,)).fetchall()
    return Boi({r[0]: r[1] for r in ds}, {'', *(r[0] for r in ds if not r[2])}, _ten(nguoi))


def _ten(ids):
    from . import trao_doi as T
    return collections.defaultdict(lambda: 'Người đã xóa', {i: CHAT.sach(t, 60) for i, t in T.ten_nguoi({i for i in ids if i}).items()})


def kin(v, b):
    """Nơi sẽ đọc có người không vào được dự án của việc này."""
    return b.mo is not None and v['da'] not in b.mo


def ten_da(v, b):
    return '' if not v['da'] else 'Dự án khác' if kin(v, b) else b.da.get(v['da'], 'Một dự án')


def cau(v, b, dai=160, kem_da=True):
    """Tên việc kèm tên dự án; che thì chỉ nói chung."""
    if kin(v, b):
        return KHAC
    da = ten_da(v, b) + ': '
    ten = da if v['da'] and kem_da else ''
    return CHAT.sach(ten + v['ten'].removeprefix(da).rstrip('.'), dai)  # việc của bản cũ có sẵn tên dự án trong tên việc


def goi_y(n):
    return n['cach'] and f"Gợi ý của {ten_ai(n['ma'])} (AI): {n['cach'][:1].lower()}{n['cach'][1:]}."


def dau_giao(n, b, goi, luc, truoc=None):
    """Phần đầu của tin giao. goi: cách gọi người được giao, trống ở tin riêng. truoc: người giữ việc trước đó."""
    cu = f' Chuyển từ {b.ten[truoc]}.' if truoc else ''
    dau = f'{goi}, ' if goi else ''
    if kin(n, b):
        return f'{dau}{KHAC.lower() if dau else KHAC}.{cu} Trong nhóm có người không vào dự án này nên chi tiết nằm ở tin riêng của người phụ trách.'
    return f'{dau}{cau(n, b, 400)}, đo lúc {gio(luc)}.{cu} {goi_y(n)}'.rstrip()


def dich(n):
    return n['dich'].removeprefix('/admin#')  # chỉ mã màn: màn tự sang đúng khu theo vai, nhân viên thường không vào được /admin


def toi_tin(tin):
    r = tin and nen.db().execute('SELECT phong_id FROM tc_tin WHERE id=?', (tin,)).fetchone()
    return f'chat-nb?p={r[0]}&tin={tin}' if r else 'chat-nb'


def duong_nhom(n, b, rieng):
    """Đường mở và chữ nút của tin ở nhóm. Đường có mã dự án nên khi che thì trỏ vào tin riêng, màn chỉ hiện nút đó cho người giữ (chuyen.kin)."""
    return {'duong': toi_tin(rieng), 'nut': 'Mở tin riêng', 'kin': 1} if kin(n, b) else {'duong': dich(n), 'nut': 'Mở để làm'}


def tinh_trang(v, b):
    """(dòng cuối, loại nút) đúng với việc đang mở: đã nhận, đã từ chối, hay chưa ai nhận."""
    ten = b.ten[v['nguoi']]
    return (f"{ten} nhận lúc {gio(v['nhan'])}.", 3) if v['nhan'] else (f'{ten} không nhận việc này. {CHUA}', 2) if v['ly'] else (CHUA, 1)


def nut(i, nguoi, loai):
    """loai: 1 Tôi nhận và Không nhận, 2 chỉ Tôi nhận (đã từ chối hoặc đã trả lại), 3 Trả lại việc (đã nhận), 0 hết nút."""
    return {'id': i, 'nguoi': nguoi, 'nut': loai}


def viet(d, v, dau=None, cuoi=None, loai=None, nguoi=None, mo=None):
    """Sửa tại chỗ tin giao ở nhóm và tin riêng của một việc. dau: (phần đầu ở nhóm, phần đầu ở tin riêng), cuoi: dòng tình trạng, loai: nút; None thì giữ nguyên.
    nguoi: đổi luôn người được nhắc. mo: duong_nhom() cho tin ở nhóm. Trả các phòng có tin vừa đổi. Gọi trong ghi()."""
    from . import trao_doi as T
    phong = []
    for t in rows(d.execute("SELECT id,phong_id,tk_id,nd,chuyen FROM tc_tin WHERE xoa='' AND id IN(?,?)", (v['tin'], v['tin_rieng']))):
        c = json.loads(t['chuyen'] or '{}')
        if 'ca' not in c:  # tin giao của bản cũ, chưa có dòng tình trạng
            continue
        a, z = t['nd'].rsplit('\n', 1)
        nd = (a if dau is None else dau[t['id'] != v['tin']]) + '\n' + (z if cuoi is None else cuoi)
        c['ca'] = nut(v['id'], nguoi or v['nguoi'], c['ca']['nut'] if loai is None else loai)
        if mo and t['id'] == v['tin']:
            c = {k: i for k, i in c.items() if k != 'kin'} | mo
        kem = json.dumps(c, ensure_ascii=False)
        if (nd, kem) == (t['nd'], t['chuyen']):
            continue
        sua(d, 'tc_tin', t['id'], {'nd': nd, 'tim': T.bo_dau(T.chu_thuong(nd)), 'chuyen': kem, 'stt': T.stt(d)})
        if nguoi:
            T.ghi_nhac(d, t['id'], nd, T.nguoi_trong(t['phong_id'], d), t['tk_id'])
        phong.append(t['phong_id'])
    return phong


def che(d, doi, pid, b):
    """Có người trong nhóm vừa mất quyền vào một dự án: che lại mọi tin giao của dự án đó còn nêu tên, kể cả việc đã hết kẹt, đã chuyển, dự án đang không trả lời. Trả True khi có tin đổi."""
    from . import trao_doi as T
    moc, ds = nen.lui_ngay(30), []
    if set(b.da) - b.mo:
        viec = {r['id']: r for r in rows(d.execute("SELECT id,da,tin,tin_rieng FROM ai_ca WHERE doi=? AND luc>=? AND da<>''", (doi, moc))) if kin(r, b)}
        for t in rows(d.execute("SELECT id,nd,chuyen FROM tc_tin WHERE phong_id=? AND kieu='tin' AND xoa='' AND luc>=? AND chuyen LIKE '%\"ca\": {%' AND chuyen NOT LIKE '%\"kin\": 1%'", (pid, moc))) if viec else ():
            if v := viec.get(json.loads(t['chuyen'])['ca']['id']):
                ds.append(t | {'da': v['da'], 'rieng': v['tin_rieng'] if v['tin'] == t['id'] else None})
    for t in ds:
        dau, cuoi = t['nd'].rsplit('\n', 1)
        cu = re.search(r' Chuyển từ [^.]+\.', dau)
        nd = dau_giao(t | {'cach': ''}, b, dau.split(', ', 1)[0], '') + '\n' + re.sub(r', số từ \d+ về 0', '', cuoi)
        nd = nd.replace(KHAC.lower() + '.', KHAC.lower() + '.' + cu[0], 1) if cu else nd
        sua(d, 'tc_tin', t['id'], {'nd': nd, 'tim': T.bo_dau(T.chu_thuong(nd)), 'stt': T.stt(d), 'chuyen': json.dumps(json.loads(t['chuyen']) | duong_nhom(t, b, t['rieng']), ensure_ascii=False)})
        d.execute("UPDATE tc_tin SET nd=?,tim=?,stt=? WHERE goc_id=? AND chuyen='' AND nd LIKE '%, tăng từ % lên %'", ('Số của việc này vừa tăng.', 'so cua viec nay vua tang.', T.stt(d), t['id']))
    return bool(ds)
