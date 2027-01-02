"""Cổng đối tác, phần XEM: nơi DUY NHẤT trả dữ liệu cho người phía khách. Phần họ bấm ở dv_cong_bam.py. Trung tâm gọi qua đường nội bộ sau khi đã kiểm phiên của họ (trung_tam/doi_tac.py).

Luật: mặc định không thấy. Mỗi lượt gọi kiểm lại người đó còn trong dv_dt, vai của họ, và mục đó còn chia=1. Cột trả ra khai tay từng cái, không bao giờ SELECT *.
Khách KHÔNG thấy: tên nhân viên phía mình, giờ làm, ghi chú nội bộ, lý do trả sửa nội bộ, mức vướng, ưu tiên, tiền (trừ khi bật), rủi ro, đánh giá năng lực, hạng mục chưa chia.
Lớp chắn cuối là _che: tên nhân viên lỡ nằm trong chữ tự do cũng được thay bằng tên công ty trước khi ra ngoài."""
import hashlib
import json
import re

from . import dich_vu as dv, dv_chia_lai, dv_hd_ky, dv_ht as ht, dv_mkt as M, dv_yc, nhan, nhan_dien, quyen
from .core import Loi, chuoi, cong_ngay, doc_int, hom_nay, one, rows

MOI = 20
KHOA_TIEN = 'dv_cong_tien'  # settings: '1' thì người quyết định và đầu mối thấy số tiền, điều khoản thanh toán, link hợp đồng
CHINH = ('quyet', 'dau_moi')
COT = """h.id,h.ten,h.nhom,g.ten gd,h.tu,h.han,h.tt,h.ben,h.khach_han,h.khach_lan,h.link,h.lam_id IS NOT NULL OR h.lam_ngoai<>'' co_nguoi,h.dt_lam,h.dt_duyet,h.xong_luc,
    (SELECT ten FROM dv_dt WHERE id=h.dt_lam) ten_lam,(SELECT ten FROM dv_dt WHERE id=h.dt_duyet) ten_duyet"""
TU = 'FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0'
LOC = {'': '1', 'cho_ban': 'h.tt=2', 'ben_khach': "h.ben='khach' AND h.tt<2", 'ben_minh': "h.ben='hp' AND h.tt<2", 'xong': 'h.tt=3', 'can': ''}
TT_YC = ['Mới gửi, chờ trả lời', 'Đang chờ bạn bổ sung', 'Đã nhận làm', 'Chưa làm được', 'Đã xong']
# Dòng lịch sử do nhân viên bấm mà khách được thấy: câu gốc -> (câu cho khách đọc, có đưa nội dung ra không). Câu không có ở đây thì chỉ hiện "Cập nhật", không kèm nội dung
CAU = {dv.BUOC['duyet'][1]: ('Gửi bạn duyệt', 0), 'Tự duyệt, dự án chưa có người duyệt khác': ('Gửi bạn duyệt', 0), dv.BUOC['tra'][1]: ('Nhờ bên bạn sửa lại', 1), 'Nhắn cho khách': ('Trao đổi', 1)}
_TIEN = re.compile(r'(?:\$|usd\s*)\s*\d[\d.,]*|(?<![\d.,])(?:\d{1,3}(?:[.,]\d{3}){2,}(?![.,]?\d)|\d[\d.,]*\s*(?:đồng|vnđ|vnd|nghìn|ngàn|triệu|tỷ|tỉ|usd|tr|đ|k|\$)(?:\s*(?:đồng|vnđ|vnd))?)(?!\w)(?!\s*(?:lượt|người|khách|view|hiển thị|đơn vị|sản phẩm|bản))', re.I)


def nguoi(db, id_, moc):
    """Người phía khách đang gọi. moc: lúc họ được thêm vào danh sách; mã số có thể được dùng lại sau khi xóa dữ liệu mẫu, nên phải khớp cả hai."""
    r = one(db.execute('SELECT id,ten,chuc,vai,created FROM dv_dt WHERE id=? AND bo=0', (doc_int(id_, 'Người'),)))
    if not r or not moc or r.pop('created') != moc:
        raise Loi('Bạn không còn trong danh sách phía khách của dự án này', 403)
    r['duyet'], r['lam'] = ht.VAI[r['vai']][2:]
    return r


def pham_vi(t):
    """Người duyệt chuyên môn chỉ thấy hạng mục có tên mình. Vai khác thấy mọi hạng mục đã chia."""
    if t['vai'] == 'duyet':
        return 'h.bo=0 AND h.chia=1 AND (h.dt_lam=? OR h.dt_duyet=?)', [t['id']] * 2
    return 'h.bo=0 AND h.chia=1', []


def nut(t, h):
    """Việc người này bấm được. Có tên người duyệt thì chỉ người đó, hoặc người quyết định, được duyệt. Sửa ở đây thì sửa cả _can."""
    ds = []
    if h['tt'] == dv.KHACH and t['duyet'] and (h['dt_duyet'] == t['id'] or t['vai'] == 'quyet' or h['dt_duyet'] is None and t['vai'] == 'dau_moi'):
        ds += ['khach_duyet', 'khach_tra']
    if h['ben'] == 'khach' and h['tt'] == dv.LAM and t['lam'] and (h['dt_lam'] == t['id'] or t['vai'] in CHINH):
        ds.append('gui')
    return ds


def _can(t):
    """nut() viết bằng SQL: các hạng mục đang chờ chính người này bấm. Lọc ngay trong câu hỏi, để việc đứng sau dòng thứ mấy cũng không bị sót."""
    dk, a = [], []
    if t['duyet']:
        dk.append('h.tt=2' if t['vai'] == 'quyet' else 'h.tt=2 AND (h.dt_duyet=? OR h.dt_duyet IS NULL)' if t['vai'] == 'dau_moi' else 'h.tt=2 AND h.dt_duyet=?')
        a += [t['id']] * (t['vai'] != 'quyet')
    if t['lam']:
        dk.append("h.ben='khach' AND h.tt=0" + ('' if t['vai'] in CHINH else ' AND h.dt_lam=?'))
        a += [t['id']] * (t['vai'] not in CHINH)
    return '(' + (' OR '.join(f'({d})' for d in dk) or '0') + ')', a


def ban(h):
    """Dấu của bản khách đang xem. Bấm duyệt phải gửi kèm: nội dung vừa đổi thì phải xem lại, không duyệt nhầm bản chưa thấy."""
    return hashlib.sha256(json.dumps([h[k] for k in ('id', 'tt', 'ten', 'mo_ta', 'xong_khi', 'link', 'lan', 'khach_lan')], ensure_ascii=False).encode()).hexdigest()[:16]


def _tron(t, h):
    nay = hom_nay()
    han = h['khach_han'] if h['tt'] == dv.KHACH else h['han'] if h['ben'] == 'khach' and h['tt'] == dv.LAM else ''
    return {k: h[k] for k in ('id', 'ten', 'nhom', 'gd', 'tu', 'han', 'ben', 'khach_han', 'khach_lan')} | {
        'tt': 'xong' if h['tt'] == dv.XONG else 'cho_ban' if h['tt'] == dv.KHACH else 'kiem' if h['tt'] == dv.HP else 'chua' if h['ben'] == 'hp' and not h['co_nguoi'] else 'lam',
        'link': h['link'] if h['ben'] == 'khach' or h['tt'] >= dv.KHACH else '',  # bản đang làm dở không đưa ra
        'ai': h['ten_duyet'] if h['tt'] == dv.KHACH else h['ten_lam'] if h['ben'] == 'khach' else None,  # tên người phía khách, không bao giờ là nhân viên
        'cua_toi': t['id'] in (h['dt_lam'], h['dt_duyet']), 'nut': nut(t, h), 'tre': bool(han) and han < nay, 'xong': h['xong_luc'][:10]}


def lay(db, t, id_):
    dk, a = pham_vi(t)
    h = one(db.execute(f"SELECT {COT},h.mo_ta,h.xong_khi,h.tra,h.lan {TU} WHERE h.id=? AND {dk}", (doc_int(id_, 'Hạng mục'), *a)))
    if not h:
        raise Loi('Không có hạng mục này, hoặc chưa được chia cho bạn', 404)
    return h


# ---------- Các màn ----------
def tong(db, t, b):
    (dk, a), (can, ca), nay = pham_vi(t), _can(t), hom_nay()
    so = one(db.execute(f"""SELECT COUNT(*) tong, COALESCE(SUM(h.tt=3),0) xong, COALESCE(SUM(h.tt=2),0) cho_duyet, COALESCE(SUM({LOC['ben_khach']}),0) ben_khach,
        COALESCE(SUM(h.ben='hp' AND h.tt<2),0) ben_minh, COALESCE(SUM({ht.KHACH_TRE.format(h='h.')}),0) tre, COALESCE(SUM({can}),0) can FROM dv_hm h WHERE {dk}""", (nay, *ca, *a)))
    viec = rows(db.execute(f"SELECT {COT} {TU} WHERE {dk} AND {can} ORDER BY COALESCE(NULLIF(CASE WHEN h.tt=2 THEN h.khach_han ELSE h.han END,''),'9999'),h.id LIMIT 12", (*a, *ca)))
    sap = rows(db.execute(f"SELECT {COT} {TU} WHERE {dk} AND h.ben='hp' AND h.tt<2 AND h.han>=? AND h.han<=? ORDER BY h.han,h.id LIMIT 8", (*a, nay, cong_ngay(nay, 14))))
    gd = rows(db.execute(f'SELECT g.ten,COUNT(h.id) tong,SUM(h.tt=3) xong FROM dv_hm h JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0 WHERE {dk} GROUP BY g.id ORDER BY g.thu_tu,g.id LIMIT 20', a))
    yc, ya = _yc_dk(t)
    hoi = rows(db.execute(f'SELECT id,ten,tra_loi FROM dv_yc WHERE {yc} AND tt=1 ORDER BY id LIMIT 12', ya)) if t['lam'] else []
    co = lambda cau: bool(db.execute(f'SELECT EXISTS({cau})').fetchone()[0])  # noqa: E731
    return {'toi': {k: t[k] for k in ('ten', 'chuc', 'vai', 'duyet', 'lam')} | {'ten_vai': ht.VAI[t['vai']][0]}, 'ben_minh': nhan.TEN, 'khach': dv.TEN_KHACH, 'so': so, 'can': [_tron(t, h) for h in viec], 'hoi': hoi,
            'co': {'yeu_cau': bool(t['lam']), 'hop_dong': t['vai'] in CHINH and co('SELECT 1 FROM dv_hd WHERE bo=0 AND chia=1 AND tt>0'),
                   'chi_so': t['vai'] != 'duyet' and co('SELECT 1 FROM dv_cs WHERE bo=0 AND chia=1'), 'ho_so': co("SELECT 1 FROM dv_mc WHERE chia=1 AND tt=2 AND nd<>''")},
            'sap': [_tron(t, h) for h in sap], 'gd': gd, 'yc_mo': db.execute(f'SELECT COUNT(*) FROM dv_yc WHERE {yc} AND tt<3', ya).fetchone()[0]}


def ds(db, t, b):
    """{q, tt: ''|can|cho_ban|ben_khach|ben_minh|xong, trang}"""
    (dk, a), tt = pham_vi(t), b.get('tt') or ''
    if not isinstance(tt, str) or tt not in LOC:
        raise Loi('Mục lọc không hợp lệ')
    loc, la = _can(t) if tt == 'can' else (LOC[tt], [])
    if q := chuoi(b.get('q'), 80):
        dk += ' AND instr(bo_dau(h.ten),bo_dau(?))>0'
        a.append(q)
    trang = doc_int(b.get('trang') or 1, 'Trang', 1, 10**4)
    n = db.execute(f'SELECT COUNT(*) FROM dv_hm h WHERE {dk} AND {loc}', (*a, *la)).fetchone()[0]
    d = rows(db.execute(f"SELECT {COT} {TU} WHERE {dk} AND {loc} ORDER BY h.tt=3,h.han='',h.han,h.id LIMIT ? OFFSET ?", (*a, *la, MOI, (trang - 1) * MOI)))
    return {'ds': [_tron(t, h) for h in d], 'tong': n, 'trang': trang, 'moi': MOI}


def _dong(r):
    """Một dòng lịch sử cho khách đọc. Dòng của người phía khách giữ nguyên; dòng của nhân viên chỉ đưa ra phần viết cho khách."""
    d = {'luc': r['luc'], 'cua_minh': bool(r['ten'])}
    if r['ten']:
        return d | {'ai': r['ten'], 'viec': r['viec'], 'nd': r['nd'], 'link': r['link']}
    if r['viec'].startswith(dv.BUOC['khach_duyet'][1] + ': '):  # nhân viên ghi hộ: cho khách biết đang đứng tên ai, để họ phản hồi nếu sai
        return d | {'ai': nhan.TEN, 'viec': 'Ghi nhận bên bạn đã duyệt ngoài cổng, ' + r['viec'].split(': ', 1)[1], 'nd': '', 'link': ''}
    viec, ra = CAU.get(r['viec'], ('Cập nhật', 0))
    return d | {'ai': nhan.TEN, 'viec': viec, 'nd': r['nd'] if ra else '', 'link': r['link'] if ra else ''}


def mot(db, t, b):
    h = lay(db, t, b.get('id'))
    ls = rows(db.execute('SELECT b.viec,b.nd,b.link,b.luc,d.ten FROM dv_buoc b LEFT JOIN dv_dt d ON d.id=b.dt_id WHERE b.hm_id=? AND b.chung=1 ORDER BY b.id DESC LIMIT 100', (h['id'],)))
    tra = h['ben'] == 'khach' and h['tt'] == dv.LAM and any(r['viec'] == dv.BUOC['tra'][1] and r['nd'] == h['tra'] for r in ls)  # chỉ lời trả sửa viết cho khách
    return _tron(t, h) | {'mo_ta': h['mo_ta'], 'xong_khi': h['xong_khi'], 'tra': h['tra'] if tra else '', 'vong': ht.SO_VONG, 'ban': ban(h), 'nhan': t['vai'] != 'xem', 'lich_su': [_dong(r) for r in ls]}


def _yc_dk(t):
    """Đội nội bộ thấy yêu cầu mình gửi. Đầu mối, người quyết định thấy mọi yêu cầu do phía khách gửi."""
    return ('bo=0 AND dt_id IS NOT NULL', []) if t['vai'] in CHINH else ('bo=0 AND dt_id=?', [t['id']])


def yeu_cau(db, t, b):
    dk, a = _yc_dk(t)
    trang = doc_int(b.get('trang') or 1, 'Trang', 1, 10**4)
    d = rows(db.execute(f"""SELECT y.id,y.ten,y.nd,y.link,y.mong,y.hen,y.tt,y.pham_vi,y.tra_loi,y.created,y.boi IS NOT NULL ghi_ho,d.ten ai,(SELECT h.id FROM dv_hm h WHERE h.id=y.hm_id AND h.bo=0 AND h.chia=1) hm_id
        FROM (SELECT * FROM dv_yc WHERE {dk}) y LEFT JOIN dv_dt d ON d.id=y.dt_id ORDER BY y.tt>2,y.tt<>1,y.id DESC LIMIT ? OFFSET ?""", (*a, MOI, (trang - 1) * MOI)))
    for y in d:
        y |= {'ten_tt': TT_YC[y['tt']], 'bo_sung': y['tt'] == dv_yc.HOI and bool(t['lam']), 'pham_vi': dv_yc.PHAM_VI.get(y['pham_vi'], '') if y['tt'] >= dv_yc.NHAN else ''}
        if y['ghi_ho']:  # nhân viên ghi lại lời khách, có thể kèm nhận xét riêng: chỉ đưa tên yêu cầu
            y['nd'] = y['link'] = ''
    return {'ds': d, 'tong': db.execute(f'SELECT COUNT(*) FROM dv_yc WHERE {dk}', a).fetchone()[0], 'trang': trang, 'moi': MOI, 'gui': bool(t['lam'])}


# Cột của hợp đồng, điều khoản mà hop_dong() đưa ra và người sửa đổi được. Đưa thêm cột ra cổng thì khai ở đây, dv_hd.py dựa vào để đưa mục vừa sửa về nội bộ
KHACH_THAY = {'hd': ('ten', 'so', 'tu', 'den', 'link', 'tien'), 'dk': ('ten', 'so', 'nd', 'nhom', 'ben', 'chu_ky', 'han', 'sl', 'don_vi')}


def khach_thay(db, loai, r):
    """Các cột khách đang thấy ở bản ghi này. Chưa bật cho xem tiền thì giá trị, link, điều khoản thanh toán không ra cổng."""
    if thay_tien(db):
        return list(KHACH_THAY[loai])
    return ['nhom'] if r.get('nhom') == 'thanh_toan' else [k for k in KHACH_THAY[loai] if k not in ('link', 'tien')]


def thay_tien(db):
    return db.execute("SELECT 1 FROM settings WHERE key=? AND value='1'", (KHOA_TIEN,)).fetchone() is not None


def _khong_tien(k):
    """Bỏ con số tiền khỏi một điều khoản. Lượng tính bằng tiền thì bỏ cả lượng."""
    if _TIEN.search(f"1 {k['don_vi']}"):
        k |= {'sl': None, 'don_vi': '', 'cac_ky': []}
    return k | {c: _TIEN.sub('(số tiền, xem ở bản ký)', k[c]) for c in ('ten', 'nd')}


def hop_dong(db, t, b):
    """Chỉ người quyết định và đầu mối. Chưa bật cho xem tiền thì không có số tiền, điều khoản thanh toán, link bản hợp đồng (trong bản đó có giá)."""
    if t['vai'] not in CHINH:
        raise Loi('Phần hợp đồng chỉ mở cho người quyết định và đầu mối', 403)
    tien = thay_tien(db)
    hd = rows(db.execute('SELECT id,loai,cha_id,so,ten,tu,den,tt,link,tien FROM dv_hd WHERE bo=0 AND chia=1 AND tt>0 ORDER BY cha_id IS NOT NULL,tu,id LIMIT 60'))
    for h in hd:
        h |= {'ten_loai': dv_hd_ky.LOAI.get(h['loai'], ''), 'ten_tt': dv_hd_ky.TT[h['tt']]}
        if not tien:
            h |= {'ten': _TIEN.sub('(số tiền)', h['ten']), 'link': ''}
            del h['tien']
    co, chia = {h['id'] for h in hd}, {r[0] for r in db.execute('SELECT id FROM dv_dk WHERE bo=0 AND chia=1')}
    # nap() biết điều khoản nào đã được bản đang hiệu lực thay; bản thay còn nháp thì khách vẫn thấy bản đang chạy
    dk = [d for d in dv_hd_ky.nap(db)[0] if d['id'] in chia and d['hd_id'] in co and not d['thay_boi'] and (tien or d['nhom'] != 'thanh_toan')][:300]
    ky = {}
    for r in rows(db.execute(f"SELECT dk_id,ky,giao,nhan FROM dv_dk_ky WHERE dk_id IN({','.join('?' * len(dk))}) ORDER BY ky DESC LIMIT 600", [k['id'] for k in dk])):
        ky.setdefault(r['dk_id'], []).append({'ky': r['ky'], 'giao': r['giao'], 'nhan': r['nhan'], 'ten_ky': ht.ten_ky(r['ky'])})
    dk = [{c: k[c] for c in ('id', 'hd_id', 'so', 'ten', 'nd', 'ben', 'han', 'sl', 'don_vi')} | {'nhom': dv_hd_ky.NHOM.get(k['nhom'], ''), 'chu_ky': ht.CHU_KY.get(k['chu_ky'], ''), 'cac_ky': ky.get(k['id'], [])[:6]} for k in dk]
    return {'hd': hd, 'dk': dk if tien else [_khong_tien(k) for k in dk], 'tien': tien}


def ho_so(db, t, b):
    """Phần Master Context đã chốt và đã chia. Phần đề xuất không đưa ra."""
    from . import dv_mc
    ten = {p[0]: p[1] for p in dv_mc.PHAN}
    return {'mc': [{'ten': ten.get(r['phan'], r['phan']), 'nd': r['nd'], 'ngay': r['chot_ngay']} for r in rows(db.execute("SELECT phan,nd,chot_ngay FROM dv_mc WHERE chia=1 AND tt=2 AND nd<>'' ORDER BY id"))]}


def chi_so(db, t, b):
    if t['vai'] == 'duyet':
        raise Loi('Phần chỉ số chưa mở cho vai của bạn', 403)
    from . import dv_ky
    loai = M.doc_chon(b.get('loai') or 'thang', ('tuan', 'thang', 'quy', 'nam'), 'Kỳ')
    ky = b.get('ky') or ht.ma_ky(loai, hom_nay())
    if ht.ma_ky(loai, ht.khoang(ky)[0]) != ky:
        raise Loi('Kỳ không hợp lệ')
    truoc, sau = cong_ngay(ht.khoang(ky)[0], -1), cong_ngay(ht.khoang(ky)[1], 1)
    return {'loai': loai, 'ky': ky, 'ten_ky': ht.ten_ky(ky), 'truoc': ht.ma_ky(loai, truoc), 'sau': ht.ma_ky(loai, sau) if sau <= hom_nay() else '', 'ds': dv_ky.cho_chia(db, loai, ky)}


XEM = {'tong': tong, 'ds': ds, 'mot': mot, 'yeu_cau': yeu_cau, 'hop_dong': hop_dong, 'chi_so': chi_so, 'ho_so': ho_so}


# ---------- Cửa ----------
def _che(db, kq):
    """Thay họ tên đầy đủ của nhân viên, kể cả người đã nghỉ, bằng tên công ty ở mọi chữ trả ra. Người phía khách trùng tên thì để nguyên."""
    khach = {r[0].strip().lower() for r in db.execute('SELECT ten FROM dv_dt')}
    ten = sorted({n for (n,) in db.execute('SELECT name FROM users') if ' ' in n.strip() and n.strip().lower() not in khach}, key=len, reverse=True)
    if not ten:
        return kq
    mau = re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(n.strip()) for n in ten) + r')(?!\w)', re.I)

    def di(v):
        return mau.sub(nhan.TEN, v) if isinstance(v, str) else {k: di(x) for k, x in v.items()} if isinstance(v, dict) else [di(x) for x in v] if isinstance(v, list) else v
    return di(kq)


def xem(db, b, q):
    """GET /noi-bo/dv/cong?dt=&moc=&viec=&b=<json>: kết nối chỉ đọc, nên khách xem không bao giờ ghi được gì và không chặn người đang lưu."""
    t, viec, than = nguoi(db, q.get('dt'), q.get('moc')), q.get('viec'), json.loads(q.get('b') or '{}')
    if viec not in XEM or not isinstance(than, dict):
        raise Loi('Không có chức năng này', 404)
    kq = _che(db, XEM[viec](db, t, than))
    return {'kq': kq | {'nhan_dien': nhan_dien.cho_cong(db)} if viec == 'tong' else kq}  # thêm sau _che: màu và logo không phải chữ, thay chữ vào là hỏng ảnh


def quyen_moi(db, b, q):
    """GET /noi-bo/dv/cong-quyen?nguoi=&chu=&dt=: được quản lý cổng không (Chủ hệ thống, hoặc vai Quản lý dự án), và người phía khách đang chọn. Không được thì không trả tên ai."""
    u = one(db.execute('SELECT role FROM users WHERE id=? AND active=1', (doc_int(q.get('nguoi'), 'Mã người'),)))
    if q.get('chu') != '1' and not (u and u['role'] == 'quanly'):
        return {'duoc': False}
    p = one(db.execute('SELECT id,ten,chuc,vai,created moc,mau FROM dv_dt WHERE id=? AND bo=0', (doc_int(q.get('dt'), 'Người'),)))
    if not p:
        raise Loi('Không có người này trong danh sách phía khách', 404)
    chia = one(db.execute("""SELECT (SELECT COUNT(*) FROM dv_hm WHERE bo=0 AND chia=1) hm, (SELECT COUNT(*) FROM dv_hd WHERE bo=0 AND chia=1 AND tt>0) hd, (SELECT COUNT(*) FROM dv_cs WHERE bo=0 AND chia=1) cs,
        (SELECT COUNT(*) FROM dv_mc WHERE chia=1 AND tt=2 AND nd<>'') mc"""))
    doi = [] if thay_tien(db) else dv_chia_lai.doi_so(db)
    if q.get('chu') != '1' and 'hd_tien' not in quyen.cua(db, u['role']):
        doi = [r | {'tien': None, 'an_tien': True} for r in doi]
    return {'duoc': True, 'dt': p | {'ten_vai': ht.VAI[p['vai']][0]}, 'chia': chia, 'tien': thay_tien(db), 'tien_doi': doi}
