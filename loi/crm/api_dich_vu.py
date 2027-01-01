"""API giai đoạn, hạng mục, duyệt của dự án Dịch vụ. Luật nằm ở dich_vu.py. Xem GIAO-KEO.md mục 9."""
from . import dich_vu as dv, dv_ai, dv_ai_de, dv_ben_khach, dv_cung_lam, dv_danh_muc, dv_duyet_cap, dv_ht, dv_ket_qua, dv_loc_ky, dv_mkt, dv_suc, dv_trao_doi, dv_vai
from .core import Loi, chen, chuoi, doc_int, doc_ngay, hom_nay, nhat_ky, one, route, rows, sua

MAN = ('dashboard', 'ke-hoach', 'cho-duyet')
COT = f"""SELECT {dv_cung_lam.COT},h.id,h.ten,h.gd_id,g.ten gd,h.nhom,h.lam_id,h.lam_ngoai,h.duyet_id,h.boi,h.tu,h.han,h.tt,h.khach_duyet,h.lan,h.tra,h.link,h.gui_luc,h.duyet_luc,h.khach_ten,h.khach_ngay,h.xong_luc,h.updated,h.bo,h.ben,h.chia,h.dt_lam,h.dt_duyet,h.dk_id,h.yc_id,h.khach_han,h.khach_lan,h.tre_khach,h.han_goc,h.lui,h.uu,h.gio,h.truoc_id,h.vuong,h.vuong_luc,h.cd_id,h.cha_id,h.hoan,h.duyet2_id,h.duyet3_id,h.cap,h.cap_ai,h.ai,CASE WHEN h.ai<>'' AND h.tt=0 THEN (SELECT CASE WHEN MAX(v.tt='hong') THEN 'hong' WHEN MAX(v.tt='dang') THEN 'dang' WHEN MAX(v.tt='cho_lai') THEN 'cho_lai' WHEN MAX(v.tt='hang') THEN 'hang' END FROM dv_ai v WHERE v.hm_id=h.id) END ai_tt,{dv_ai_de.THEO_KHACH} theo_khach,c.ten cd,
    p.ten truoc_ten,p.tt truoc_tt,(SELECT COUNT(*) FROM dv_muc m WHERE m.hm_id=h.id) muc,(SELECT COUNT(*) FROM dv_muc m WHERE m.hm_id=h.id AND m.xong<>'') muc_xong
    FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0 LEFT JOIN dv_hm p ON p.id=h.truoc_id AND p.bo=0 LEFT JOIN dv_cd c ON c.id=h.cd_id AND c.bo=0"""
TU = 'FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0'
TRE = "h.tt<2 AND h.ben='hp' AND h.han<>'' AND h.han<?"  # phần mình trễ: đã qua khách duyệt, hoặc việc khách làm, thì không tính
CHUA = "h.tt=0 AND h.lam_id IS NULL AND h.lam_ngoai=''"  # chưa bắt đầu: chưa giao ai, giống dv.chua_giao
KHACH_TRE = dv_ht.KHACH_TRE.format(h='h.')
XEP = {'uu': "h.tt=3, h.uu DESC, h.han='', h.han, h.id", 'han': "h.tt=3, h.han='', h.han, h.id", 'moi': 'h.updated DESC, h.id DESC', 'cho': "CASE h.tt WHEN 1 THEN h.gui_luc ELSE h.duyet_luc END, h.id"}


def nut(x, ds):
    duyet, nay = dv.nguoi_duyet(x.db), hom_nay()
    for h in ds:
        h['nut'] = dv.duoc_lam(h, x.user, duyet)
        h['chua'] = dv.chua_giao(h)
        h['cho_viec'] = h['tt'] == dv.LAM and h.get('truoc_tt') is not None and h['truoc_tt'] < dv.XONG
        h['tre'] = h['tt'] < dv.KHACH and h['ben'] == 'hp' and bool(h['han']) and h['han'] < nay
        han = h['khach_han'] if h['tt'] == dv.KHACH else h['han'] if h['tt'] == dv.LAM and h['ben'] == 'khach' else ''
        h['khach_tre'] = bool(han) and han < nay
        h['tre_ngay'] = dv_ht.tre_ngay(h, nay)
        dv_duyet_cap.hien(h)
        dv_cung_lam.hien(h)
        del h['bo']
    return ds


@route('GET', '/api/dv/tong', quyen='dashboard')
def tong(x):
    """Tổng quan: số chung, từng giai đoạn, và tối đa 8 dòng mỗi nhóm đang cần để ý."""
    dk, a = dv.pham_vi(x)
    nay = hom_nay()

    def lay(them, b=(), xep='han'):
        return nut(x, rows(x.db.execute(f'{COT} WHERE {dk} AND {them} ORDER BY {XEP[xep]} LIMIT 8', (*a, *b))))
    lam = rows(x.db.execute(f"""SELECT h.lam_id id, h.lam_ngoai ngoai, COUNT(*) so, SUM({TRE}) tre FROM dv_hm h WHERE {dk} AND h.tt<3 GROUP BY 1,2 ORDER BY 3 DESC LIMIT 12""", (nay, *a)))
    t = dv.tong(x.db, dk, a)
    return t | {'dk': dv_suc.tinh(x, t), 'cho_hp_ds': lay('h.tt=1', xep='cho'), 'cho_khach_ds': lay('h.tt=2', xep='cho'), 'tre_ds': lay(f'h.tt=0 AND {TRE}', (nay,)),
                                   'sap_ds': lay("h.tt=0 AND h.han>=?", (nay,)), 'nguoi': lam, 'xem_het': x.co('xem_het')}


TG_COT = {'han': 'h.han', 'gui': "CASE WHEN h.tt=2 AND h.duyet_luc<>'' THEN h.duyet_luc ELSE h.gui_luc END"}


def _dk_goc(x):
    """(điều kiện, tham số) theo ô tìm, giai đoạn, loại, người làm, mức ưu tiên. Chưa gồm trạng thái."""
    dk, a = dv.pham_vi(x)
    q, dks = x.q, [dk]
    if t := chuoi(q.get('q'), 80):
        dks.append("instr(bo_dau(h.ten),bo_dau(?))>0")
        a.append(t)
    if q.get('gd') == '0':
        dks.append('g.id IS NULL')
    elif q.get('gd'):
        dks.append('h.gd_id=?')
        a.append(doc_int(q['gd'], 'Giai đoạn'))
    if n := chuoi(q.get('nhom'), 40):
        dks.append('h.nhom=?')
        a.append(n)
    lam = q.get('lam') or ''
    if lam == 'ai':
        dks.append("h.ai<>''")
    elif lam in ('ngoai', 'chua'):
        dks.append("h.lam_id IS NULL AND h.lam_ngoai" + ("<>'' AND h.ai=''" if lam == 'ngoai' else "=''"))
    elif lam[:1] == 'k':  # người phía khách: đang làm, duyệt hoặc cùng tham gia
        i = doc_int(lam[1:], 'Người phía khách')
        dks.append(f'(h.dt_lam=? OR h.dt_duyet=? OR {dv_ben_khach.CUNG})')
        a += [i, i, i]
    elif lam[:1] == 'n':  # đúng một đội ngoài hay một nhân sự AI, theo tên ghi trên việc
        dks.append('h.lam_id IS NULL AND h.lam_ngoai=?')
        a.append(chuoi(lam[1:], 200))
    elif lam[:1] == 'c':  # chỉ người làm chính, như ô Ai đang giữ việc ở Tổng quan
        dks.append('h.lam_id=?')
        a.append(doc_int(lam[1:], 'Người làm chính', 1))
    elif lam:
        dks.append(dv_cung_lam.LAM)  # tính cả người cùng làm
        a += [x.user['id'] if lam == 'toi' else doc_int(lam, 'Người làm')] * 2
    if q.get('cd'):
        dks.append('h.cd_id=?')
        a.append(doc_int(q['cd'], 'Chiến dịch'))
    if q.get('ben'):
        dks.append('h.ben=?')
        a.append(dv_mkt.doc_chon(q['ben'], dv_ht.BEN, 'Bên làm'))
    if q.get('dk'):  # 0: chưa gắn điều khoản nào
        dks.append('COALESCE(h.dk_id,0)=?')
        a.append(doc_int(q['dk'], 'Điều khoản'))
    if q.get('uu'):
        dks.append('h.uu=?')
        a.append(doc_int(q['uu'], 'Mức ưu tiên', 0, 2))
    return ' AND '.join(dks), a


def _dk(x):
    """Như _dk_goc, thêm lọc thời gian ?tg= theo hạn; ?tg_cot=gui thì theo ngày gửi duyệt (đang chờ khách thì là ngày gửi khách)."""
    (dk, a), cot = _dk_goc(x), dv_mkt.doc_chon(x.q.get('tg_cot') or 'han', TG_COT, 'Cột ngày')
    k, ak = dv_loc_ky.loc(x.q, TG_COT[cot])
    return dk + k, a + ak


def _ngoai_ky(x):
    """Số việc chưa xong, chưa có hạn, bị lọc thời gian bỏ ra ngoài. Chỉ gửi khi đang lọc theo hạn."""
    if not x.q.get('tg') or x.q.get('tg_cot') == 'gui':
        return {}
    dk, a = _dk_goc(x)
    return {'ngoai_ky': x.db.execute(f"SELECT COUNT(*) FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0 WHERE {dk} AND h.tt<3 AND h.han=''", a).fetchone()[0]}


@route('GET', '/api/dv/hm', quyen=MAN)
def ds(x):
    """?q= &gd= &tt=0..3|chua|dang|mo|tre|cho|vuong|hoan|khong_han|khach_tre &lam=<id>|c<id, chỉ người làm chính>|k<mã người phía khách>|toi|ngoai|ai|chua|n<tên đội ngoài, nhân sự AI> &nhom= &uu= &cd= &ben=hp|khach &dk=<điều khoản>|0 &tg=<kỳ, xem dv_loc_ky> &tg_cot=han|gui &xep=han|uu|moi|cho &trang= &moi_trang=
    &gom=1: xếp theo giai đoạn, kèm gom [{id, ten, tong, xong, tre}] từng giai đoạn; &gap=3,0: các giai đoạn đang thu gọn, không trả dòng (0 là chưa xếp).
    &gom=nguoi|ben|nhom|dk|cha: gom theo người làm, bên làm, loại, điều khoản; mỗi dòng có gk là khóa nhóm của nó."""
    q, (truoc, a) = x.q, _dk(x)
    a0 = list(a)  # số trên các ô lọc trạng thái không đổi theo chính ô đang chọn
    so = one(x.db.execute(f"""SELECT COUNT(*) tong, COALESCE(SUM(h.tt=0),0) lam, COALESCE(SUM(h.tt=1),0) hp, COALESCE(SUM(h.tt=2),0) khach, COALESCE(SUM(h.tt=3),0) xong,
        COALESCE(SUM(h.tt<2 AND h.ben='hp' AND h.han<>'' AND h.han<?),0) tre,
        COALESCE(SUM(h.tt=0 AND h.vuong<>''),0) vuong, COALESCE(SUM(h.tt=0 AND h.hoan<>''),0) hoan, COALESCE(SUM(h.tt<3 AND h.han=''),0) khong_han, COALESCE(SUM({CHUA}),0) chua, COALESCE(SUM({KHACH_TRE}),0) khach_tre FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0 WHERE {truoc}""", (hom_nay(), hom_nay(), *a0)))
    tt = q.get('tt') or ''
    loc = {'': '1', 'chua': CHUA, 'dang': f'h.tt=0 AND NOT ({CHUA})', 'mo': 'h.tt<3', 'cho': 'h.tt IN(1,2)', 'vuong': "h.tt=0 AND h.vuong<>''", 'hoan': "h.tt=0 AND h.hoan<>''", 'khong_han': "h.tt<3 AND h.han=''", 'khach_tre': KHACH_TRE, 'tre': TRE, **{str(i): f'h.tt={i}' for i in range(4)}}.get(tt)
    if loc is None or q.get('xep', 'han') not in XEP:
        raise Loi('Mục lọc không hợp lệ')
    if tt in ('tre', 'khach_tre'):
        a.append(hom_nay())
    moi, trang = doc_int(q.get('moi_trang') or 20, 'Số dòng', 1, 100), doc_int(q.get('trang') or 1, 'Trang', 1, 10**5)
    xep, gom = XEP[q.get('xep', 'han')], None
    cot = COT
    if q.get('gom') not in (None, '', '0'):
        khoa, xep_nhom, ten = dv_ht.doc_gom(q['gom'], x.co('hop-dong'))
        cot = COT.replace('SELECT ', f'SELECT {khoa} gk,', 1)
        gom = rows(x.db.execute(f"""SELECT {khoa} id, {ten} ten, COUNT(*) tong, SUM(h.tt=3) xong, SUM(h.tt<2 AND h.ben='hp' AND h.han<>'' AND h.han<?) tre, SUM({CHUA}) chua {TU}
            WHERE {truoc} AND {loc} GROUP BY 1 ORDER BY {xep_nhom} LIMIT 200""", (hom_nay(), *a)))
        xep = f'{xep_nhom}, {xep}'
        if gap := [doc_int(i, 'Nhóm') if q['gom'] in ('1', 'dk', 'cha') else chuoi(i, 60) for i in (q.get('gap') or '').split(',' if q['gom'] in ('1', 'dk', 'cha') else '|')[:60] if i]:
            loc += f" AND {khoa} NOT IN({','.join('?' * len(gap))})"
            a += gap
    n = x.db.execute(f'SELECT COUNT(*) {TU} WHERE {truoc} AND {loc}', a).fetchone()[0]
    d = rows(x.db.execute(f"{cot} WHERE {truoc} AND {loc} ORDER BY {xep} LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    return ({'gom': gom} if gom is not None else {}) | _ngoai_ky(x) | {'cd': rows(x.db.execute('SELECT id,ten FROM dv_cd WHERE bo=0 AND id IN(SELECT cd_id FROM dv_hm WHERE bo=0) ORDER BY ten LIMIT 100')) if x.co('xem_het') else [], 'dt': dv_ht.ds_dt(x.db) if x.co('xem_het') else [], 'dk': dv_ht.ds_dk(x.db, True) if x.co('hop-dong') else [], 'ds': nut(x, d), 'tong': n, 'trang': trang, 'moi': moi, 'so': so, 'gd': rows(x.db.execute('SELECT id,ten,tu,den FROM dv_gd WHERE bo=0 ORDER BY thu_tu,id')),
            'nhom': [r[0] for r in x.db.execute("SELECT DISTINCT nhom FROM dv_hm WHERE bo=0 AND nhom<>'' ORDER BY nhom LIMIT 60")]}


@route('GET', '/api/dv/hm/mot', quyen=MAN)
def mot(x):
    dk, a = dv.pham_vi(x)
    h = dv.lay(x.db, x.q.get('id'), dk, a)
    g = one(x.db.execute('SELECT ten FROM dv_gd WHERE id=? AND bo=0', (h['gd_id'],)))
    ls = rows(x.db.execute('SELECT b.id,b.tra_id,b.user_id,b.viec,b.nd,b.link,b.luc,b.chung,b.dt_id,d.ten dt_ten FROM dv_buoc b LEFT JOIN dv_dt d ON d.id=b.dt_id WHERE b.hm_id=? ORDER BY b.id DESC LIMIT 100', (h['id'],)))
    p = one(x.db.execute('SELECT ten truoc_ten,tt truoc_tt FROM dv_hm WHERE id=? AND bo=0', (h['truoc_id'],))) or {}
    p['cd'] = (one(x.db.execute('SELECT ten FROM dv_cd WHERE id=? AND bo=0', (h['cd_id'],))) or {}).get('ten')
    muc = rows(x.db.execute('SELECT id,ten,xong,xong_boi FROM dv_muc WHERE hm_id=? ORDER BY id', (h['id'],)))
    p |= dv_ht.ten_hai_ben(x.db, h, x.co('hop-dong')) | dv_vai.chi_tiet(x, h)
    viec = dv_ai.cua_hm(x.db, h['id'])
    return nut(x, [h | p])[0] | {'nhan_khach': bool(h['chia']) and x.co('ghi') and x.co('hm_giao', 'hm_khach'), 'ds_muc': muc, 'ai_viec': viec, 'theo_khach': dv_ai_de.theo_khach(h, viec), 'ket_qua': dv_ket_qua.ds(x.db, h['id']), 'ghi_nx': dv_ket_qua.duoc_ghi(x, h), 'gd': g and g['ten'], 'lich_su': ls, 'nho': dv_trao_doi.dang_nho(x.db, h['id']) if h['vuong'] else [], 'nguoi_duyet': sorted(dv.nguoi_duyet(x.db))}


@route('GET', '/api/dv/chon', quyen='hm_giao')
def chon(x):
    """Dữ liệu cho hộp thêm, sửa hạng mục."""
    return dv_ht.chon_hm(x.db, x.co('hop-dong')) | {'danh_muc': [d['ten'] for d in dv_danh_muc.doc(x.db)], 'cha': dv_vai.lam_cha(x.db), 'gd': rows(x.db.execute('SELECT id,ten,tu,den FROM dv_gd WHERE bo=0 ORDER BY thu_tu,id')), 'nguoi_duyet': sorted(dv.nguoi_duyet(x.db)), 'mo': rows(x.db.execute('SELECT id,ten FROM dv_hm WHERE bo=0 AND tt<3 ORDER BY ten LIMIT 300')),
            'cd': rows(x.db.execute('SELECT id,ten FROM dv_cd WHERE bo=0 AND tt<3 ORDER BY ten LIMIT 200')),
            'nhom': [r[0] for r in x.db.execute("SELECT DISTINCT nhom FROM dv_hm WHERE bo=0 AND nhom<>'' ORDER BY nhom LIMIT 60")]}


@route('POST', '/api/dv/hm', quyen='hm_giao')
def luu(x):
    return dv_mkt.mot_lan(x, 'hm', lambda: dv_ai.luu(x.db, x.user, x.body))


@route('POST', '/api/dv/hm/buoc', quyen=MAN)
def buoc(x):
    return {'tt': dv.buoc(x.db, x.user, x.body.get('id'), x.body.get('viec'), x.body)['tt']}


@route('POST', '/api/dv/hm/loi', quyen=MAN)
def loi(x):
    """{id, nd, chung, tra_id}: ghi chú nội bộ, tra_id thì trả lời ngay dưới dòng đó; chỉ người Hải Phong thấy. chung: true thì khách cùng thấy, chỉ ở hạng mục đã chia và người có quyền."""
    dk, a = dv.pham_vi(x)
    h, nd = dv.lay(x.db, x.body.get('id'), dk, a), chuoi(x.body.get('nd'), 2000)
    if not nd:
        raise Loi('Chưa nhập ghi chú')
    chung, tra = x.body.get('chung') is True, dv_trao_doi.goc(x.db, h['id'], x.body.get('tra_id'))
    if chung and tra and not tra['chung']:
        raise Loi('Dòng này là trao đổi nội bộ, khách không thấy. Muốn nhắn khách thì viết lời nhắn mới')
    if chung and not h['chia']:
        raise Loi('Hạng mục này chưa cho khách xem nên khách không thấy lời nhắn')
    if chung and not x.co('hm_giao', 'hm_khach'):
        raise Loi('Bạn chưa có quyền nhắn cho khách. Nhờ người điều phối dự án', 403)
    dv.ghi_buoc(x.db, h['id'], x.user['id'], 'Nhắn cho khách' if chung else 'Trả lời' if tra else 'Ghi chú nội bộ', nd, '', int(chung), tra and tra['id'])


@route('POST', '/api/dv/hm/bo', quyen='hm_giao')
def bo(x):
    dv.bo(x.db, x.user, x.body.get('id'))


@route('POST', '/api/dv/gd', quyen='hm_giao')
def gd(x):
    b = x.body
    d = dict(ten=chuoi(b.get('ten'), 80), tu=doc_ngay(b.get('tu'), 'Ngày bắt đầu', False), den=doc_ngay(b.get('den'), 'Ngày kết thúc', False))
    if not d['ten']:
        raise Loi('Nhập tên giai đoạn')
    if d['tu'] and d['den'] and d['tu'] > d['den']:
        raise Loi('Ngày kết thúc phải sau ngày bắt đầu')
    if b.get('id'):
        i = doc_int(b['id'], 'Giai đoạn')
        if not x.db.execute('SELECT 1 FROM dv_gd WHERE id=? AND bo=0', (i,)).fetchone():
            raise Loi('Không có giai đoạn này', 404)
        sua(x.db, 'dv_gd', i, d)
    else:
        so = x.db.execute('SELECT COUNT(*), COALESCE(MAX(thu_tu),0)+1 FROM dv_gd WHERE bo=0').fetchone()
        if so[0] >= 40:
            raise Loi('Tối đa 40 giai đoạn')
        i = chen(x.db, 'dv_gd', d | dict(thu_tu=so[1]))
    nhat_ky(x.db, x.user['id'], 'Sửa giai đoạn' if b.get('id') else 'Thêm giai đoạn', d['ten'])
    return {'id': i}


@route('POST', '/api/dv/gd/bo', quyen='hm_giao')
def gd_bo(x):
    i = doc_int(x.body.get('id'), 'Giai đoạn')
    g = one(x.db.execute('SELECT ten FROM dv_gd WHERE id=? AND bo=0', (i,)))
    if not g:
        raise Loi('Không có giai đoạn này', 404)
    if n := x.db.execute('SELECT COUNT(*) FROM dv_hm WHERE gd_id=? AND bo=0', (i,)).fetchone()[0]:
        raise Loi(f'Giai đoạn còn {n} hạng mục. Chuyển sang giai đoạn khác trước')
    sua(x.db, 'dv_gd', i, dict(bo=1))
    nhat_ky(x.db, x.user['id'], 'Bỏ giai đoạn', g['ten'])
