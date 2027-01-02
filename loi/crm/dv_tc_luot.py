"""Một lượt của Trợ lý chuyên môn: tạo, xem, chép tay, chạy lại, duyệt, đưa kết quả đi. Chạy các luồng ở dv_tc_chay.py.
Người gửi thấy lượt của mình; người duyệt, quản lý, người có quyền xem hết thấy mọi lượt. AI không tự duyệt, người gửi không tự duyệt trừ khi không còn ai khác."""
import hashlib
import json

from . import bao_tin, dich_vu, dv_bai, dv_mkt as M, dv_tc as T, dv_tc_chay as R, dv_tc_cong as C, dv_tc_lenh as L, dv_tc_mo, dv_tc_so as S
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, hom_nay, nhat_ky, one, rows, sua
from .dv_ai_doi import DOI

TT = {'nhap': 'bản nháp', 'cho_ai': 'chờ AI làm', 'dang': 'đang chạy', 'cho_duyet': 'chờ duyệt', 'dat': 'đạt', 'tra_lai': 'trả lại', 'hong': 'hỏng', 'huy': 'đã hủy', 'nop': 'đã nộp về Kế hoạch, duyệt ở hạng mục', 'qua': 'đã qua bước trong chuỗi'}  # qua: máy soát cho sang bước sau, chưa người nào duyệt nên không đưa đi đâu được
LOC = {'dang': "l.tt IN('cho_ai','dang')", 'tra_lai': "l.vong>1 AND l.tt NOT IN('dat','huy','nop','qua')"}  # bộ lọc rộng hơn trạng thái: đang chạy gồm cả chờ người dán; trả lại là đang làm lại từ vòng hai
DAI_VAO = 20_000  # chữ cái một ô đầu vào
DAI_TRI = 4000    # chữ cái một mục Kho tri thức


def thay_het(x):
    return x.co('xem_het') or x.co('hm_duyet') or T.la_ql(x)


def pham_vi(x):
    return ('1=1', []) if thay_het(x) else ('l.nguoi=?', [x.user['id']])


def lay(x, v):
    dk, a = pham_vi(x)
    l = one(x.db.execute(f'SELECT l.* FROM dv_tc_luot l WHERE l.id=? AND {dk}', (doc_int(v, 'Mã lượt'), *a)))
    if not l:
        raise Loi('Không có lượt này, hoặc bạn không được xem', 404)
    return l


def _cua_minh(x, l):
    if l['nguoi'] != x.user['id'] and not T.la_ql(x):
        raise Loi('Chỉ người gửi lượt này hoặc quản lý dự án làm được', 403)


def cua_doi(db, l, chan=True):
    """Lượt của nhân sự AI nhận việc ở Kế hoạch thì duyệt, chạy lại ở hạng mục. Dán tay, duyệt riêng ở đây làm sai dấu vết ai làm và làm lệch các bước sau."""
    co = R.cua_doi(db, l['id'])
    if co and chan:
        raise Loi('Lượt này do nhân sự AI làm cho một hạng mục. Mở hạng mục ở Kế hoạch để duyệt hoặc cho chạy lại', 409)
    return co


def duoc_duyet(x, l):
    return l['tt'] == 'cho_duyet' and not cua_doi(x.db, l, False) and x.co('hm_duyet') and (l['nguoi'] != x.user['id'] or not dich_vu.nguoi_duyet(x.db) - {x.user['id']})


# ---------- Tạo ----------
def _doc(x, b):
    """Kiểm phiếu yêu cầu -> dòng dv_tc_luot chưa lưu."""
    db, ma = x.db, b.get('skill')
    try:
        sk = T.lay(db, 'skill', ma)
    except Loi as e:
        if not isinstance(ma, str) or ma not in DOI:
            raise
        raise Loi(f"Dự án chưa có kỹ năng của {DOI[ma]['nguoi']}, {DOI[ma]['ten']}. Nhờ quản lý vào Trợ lý chuyên môn, Kho bối cảnh, bấm Nhập gói bản mới, rồi giao lại. Cần ngay thì giao ở Kế hoạch, mục Giao cho nhân sự AI", 404) from e
    if not sk['bat']:
        raise Loi('Skill này đang tắt', 409)
    vao, o = b.get('dau_vao') or {}, {k['k']: k for k in json.loads(sk['dau_vao'])}
    if not isinstance(vao, dict) or set(vao) - set(o):
        raise Loi('Đầu vào không khớp với skill. Mở lại phiếu rồi điền')
    so = doc_int(b.get('so_luong') or 3, 'Số luồng')
    if so not in (2, 3):
        raise Loi('Chọn 2 hoặc 3 luồng. Lượt nào cũng phải có người kiểm chéo')
    dau = {k: s for k in o if (s := T.doc_dai(vao.get(k), o[k]['ten'], DAI_VAO))}
    return sk, o, dict(skill_id=sk['id'], skill_ban=sk['ban'], de=T.doc_dai(b.get('de'), 'Yêu cầu', 4000), dau_vao=T.gon(dau), so_luong=so, cong_lam=C.doc_cong(db, b.get('cong_lam'), 'lam'), cong_kiem=C.doc_cong(db, b.get('cong_kiem'), 'kiem'))


def doc_hm(x, b):
    """Mã hạng mục muốn gắn, đã kiểm người này thấy được; None là không gắn."""
    hm = M.doc_gan(x.db, 'hm', b.get('hm_id'))
    if hm and not x.co('xem_het') and not dv_bai._thay(x, 'hm_id', hm):
        raise Loi('Bạn không được gắn lượt này vào hạng mục đó', 403)
    return hm


def doi_cam(db, hm):
    """Tên nhân sự AI đang được giao hạng mục này, '' là không có."""
    r = hm and db.execute("SELECT lam_ngoai FROM dv_hm WHERE id=? AND ai<>''", (hm,)).fetchone()
    return (r[0] or 'nhân sự AI') if r else ''


def uoc(x, b):
    """Như R.uoc; gắn vào hạng mục đội AI đang cầm thì thêm câu nhắc, người dùng vẫn mở được."""
    u, ten = R.uoc(x.db, _doc(x, b)[2]), doi_cam(x.db, doc_hm(x, b))
    if ten:
        u['canh'].insert(0, f'Hạng mục này đang giao cho {ten}. Chạy thêm ở đây là hai bên cùng làm một việc, tốn hai lần. Nên dừng bên kia trước')
    return u


def tao(x, b, them=None):
    """{skill, de, dau_vao, so_luong, cong_lam, cong_kiem, hm_id?} -> {id}. them: cột chuỗi do dv_tc_chuoi.py gắn, không bao giờ lấy từ trình duyệt. Quá trần thì từ chối trước khi gọi ra ngoài."""
    db = x.db
    sk, o, d = _doc(x, b)
    if not d['de']:
        raise Loi('Ghi rõ bạn cần việc gì')
    if thieu := [v['ten'] for k, v in o.items() if v['bat_buoc'] and k not in json.loads(d['dau_vao'])]:
        raise Loi(f"Còn thiếu: {', '.join(thieu)}")
    u = R.uoc(db, d)
    if {d['cong_lam'], d['cong_kiem']} & set(C.API) and (q := R.qua_tran(db, u['cao'])):
        raise Loi(q, 429)
    if 'phien' in (d['cong_lam'], d['cong_kiem']) and not dv_tc_mo.ly_do(db) and (q := S.het_lan(db)):
        raise Loi(q, 429)
    hm = doc_hm(x, b)
    i = chen(db, 'dv_tc_luot', d | (them or {}) | dict(hm_id=hm, nguoi=x.user['id'], created=bay_gio(), updated=bay_gio()))
    R.them_vong(db, d | {'id': i}, 1)
    nhat_ky(db, x.user['id'], 'Gửi việc cho trợ lý chuyên môn', f"{sk['ten']}: {d['de'][:200]}")
    R.tiep(db, i)
    return {'id': i}


# ---------- Đọc ----------
_USD = 'SELECT SUM(g.usd) FROM dv_tc_goi g WHERE g.luot_id=l.id'
# Giờ CRM sẽ tự thử lại lượt đang hỏng, '' là phải có người bấm. Một bước không hẹn thì cả lượt chờ người, như R.thu_lai; lượt của đội AI thì dv_ai giữ giờ
HEN = """COALESCE(NULLIF((SELECT CASE WHEN MIN(b.thu_luc)='' THEN '' ELSE MAX(b.thu_luc) END FROM dv_tc_buoc b WHERE b.luot_id=l.id AND b.vong=l.vong AND b.tt='hong'),''),(SELECT v.sau FROM dv_ai v WHERE v.luot_id=l.id AND v.tt='cho_lai'),'')"""
_COT = f"""l.id,l.de,l.tt,l.vong,l.diem,l.loi_nang,l.lech,l.nguoi,l.created tao,l.xong,COALESCE(s.ma,'') skill,COALESCE(s.ten,'Skill đã bỏ') ten_skill,COALESCE(u.name,'') ten_nguoi,
  CASE WHEN EXISTS(SELECT 1 FROM dv_tc_goi g WHERE g.luot_id=l.id AND g.usd IS NULL) THEN NULL ELSE COALESCE(({_USD}),0) END usd,CASE WHEN l.tt='hong' THEN {HEN} ELSE '' END hen"""
_TU = 'dv_tc_luot l LEFT JOIN dv_tc_skill s ON s.id=l.skill_id LEFT JOIN users u ON u.id=l.nguoi'


def ds(x):
    """?tt=<trạng thái> &skill=<mã> &cua=toi|het &q= &trang= &moi_trang="""
    q, db = x.q, x.db
    R.don_treo(db)
    dk, a = pham_vi(x)
    if q.get('cua') == 'toi':
        dk, a = dk + ' AND l.nguoi=?', [*a, x.user['id']]
    if t := q.get('tt'):
        if t not in TT:
            raise Loi('Mục lọc không hợp lệ')
        dk, a = (f'{dk} AND {LOC[t]}', a) if t in LOC else (dk + ' AND l.tt=?', [*a, t])
    if q.get('skill'):
        dk, a = dk + ' AND s.ma=?', [*a, chuoi(q['skill'], 60)]
    if t := chuoi(q.get('q'), 80):
        dk, a = dk + ' AND (instr(bo_dau(l.de),bo_dau(?))>0 OR instr(bo_dau(s.ten),bo_dau(?))>0)', [*a, t, t]
    moi, trang = M.trang(q)
    r = rows(db.execute(f'SELECT {_COT} FROM {_TU} WHERE {dk} ORDER BY l.id DESC LIMIT ? OFFSET ?', (*a, moi, (trang - 1) * moi)))
    bu = {}
    for i, k, tt in db.execute('SELECT b.luot_id,b.k,b.tt FROM dv_tc_buoc b JOIN dv_tc_luot l ON l.id=b.luot_id AND l.vong=b.vong WHERE l.id IN(SELECT value FROM json_each(?)) ORDER BY b.id', (json.dumps([v['id'] for v in r]),)):
        bu.setdefault(i, []).append(dict(k=k, tt=tt))
    return dict(ds=[v | dict(buoc=bu.get(v['id'], [])) for v in r], tong=db.execute(f'SELECT COUNT(*) FROM {_TU} WHERE {dk}', a).fetchone()[0], trang=trang, moi_trang=moi)


def dem(x):
    dk, a = pham_vi(x)
    r = x.db.execute(f"SELECT COALESCE(SUM(l.tt IN('cho_ai','dang')),0),COALESCE(SUM(l.tt='cho_duyet'),0),COALESCE(SUM(l.tt='dat'),0) FROM dv_tc_luot l WHERE {dk}", a).fetchone()
    return dict(dang=r[0], cho_duyet=r[1], xong=r[2])


def mot(x):
    db, i = x.db, lay(x, x.q.get('id'))['id']
    R.don_treo(db, i)
    l = one(db.execute(f'SELECT {_COT},l.dau_vao,l.so_luong,l.cong_lam,l.cong_kiem,l.hm_id,l.skill_ban,l.bai_id,l.tri_id FROM {_TU} WHERE l.id=?', (i,)))
    l['dau_vao'] = json.loads(l['dau_vao'])
    gop, khach, may, buoc = {}, {}, {}, {}
    for v in db.execute('SELECT so,gop_y,khach,may FROM dv_tc_vong WHERE luot_id=? ORDER BY so', (i,)):
        gop[v['so']], khach[v['so']], may[v['so']] = v['gop_y'], v['khach'], json.loads(v['may']) if v['may'] else None
    cuoi = []
    for b in rows(db.execute("""SELECT b.id,b.vong,b.k,b.cong,b.model,b.tt,b.bat_dau,b.xong,b.loi,b.thu_luc,b.md,b.sua_gi,b.kiem,CASE WHEN COUNT(g.id)>COUNT(g.usd) THEN NULL ELSE COALESCE(SUM(g.usd),0) END usd
            FROM dv_tc_buoc b LEFT JOIN dv_tc_goi g ON g.buoc_id=b.id WHERE b.luot_id=? GROUP BY b.id ORDER BY b.id""", (i,))):
        so = b.pop('vong')
        if so == l['vong']:
            cuoi.append(dict(b))
        b |= dict(ten=L.TEN.get(b['k'], 'CRM tự soi'), kiem=json.loads(b['kiem']) if b['kiem'] else None)
        buoc.setdefault(so, []).append(b)
    minh = l['nguoi'] == x.user['id'] or T.la_ql(x)
    l['dau'] = dau(db, i)
    return dict(luot=l, vong=[dict(so=s, gop_y=g, khach=khach[s], buoc=buoc.get(s, []), may=may[s]) for s, g in gop.items()], lech=R.cau_lech(cuoi), gui=dv_tc_mo.xem(db, l),
                quyen=dict(duyet=duoc_duyet(x, l), chay_lai=minh and not cua_doi(x.db, l, False) and l['tt'] in ('hong', 'cho_duyet', 'cho_ai'), huy=minh and l['tt'] not in ('dat', 'huy', 'nop', 'qua')))


# ---------- Người gửi điều khiển ----------
def _tim_buoc(bs, v):
    b = next((b for b in bs if str(v) in (str(b['id']), b['k'])), None)
    if not b or b['k'] == 'may':
        raise Loi('Không có bước này trong vòng đang làm', 404)
    return b


def chay_lai(x, b):
    """{id, buoc?, cong_lam?, cong_kiem?}: không nói bước thì làm lại các bước hỏng; có bước thì làm lại bước đó và mọi bước sau."""
    l, db = lay(x, b.get('id')), x.db
    _cua_minh(x, l)
    cua_doi(db, l)
    if l['tt'] not in ('hong', 'cho_duyet', 'cho_ai'):  # tra_lai: đang chờ bài được viết lại ở bước trước của chuỗi
        raise Loi(f"Lượt này {TT[l['tt']]}, không chạy lại được", 409)
    bs = R.cac_buoc(db, l)
    if b.get('buoc'):
        k = _tim_buoc(bs, b['buoc'])['k']
        lai = [c for c in bs if c['k'] == k or k == 'lam' or c['k'] == 'may' or c['k'] == 'chot' and k in L.KIEM]
    else:
        lai = [c for c in bs if c['tt'] == 'hong'] or ([] if l['tt'] == 'cho_ai' else bs)
    cong = {k: C.doc_cong(db, b[k], 'lam') for k in ('cong_lam', 'cong_kiem') if b.get(k)}
    l |= cong
    if (doi := {k: v for k, v in cong.items()}):
        sua(db, 'dv_tc_luot', l['id'], doi)
    for vai, nhom in (('cong_lam', ('lam', 'chot')), ('cong_kiem', L.KIEM)):
        db.execute("UPDATE dv_tc_buoc SET cong=?,model='' WHERE luot_id=? AND vong=? AND k IN(SELECT value FROM json_each(?)) AND (tt<>'xong' OR id IN(SELECT value FROM json_each(?)))", (l[vai], l['id'], l['vong'], json.dumps(nhom), json.dumps([c['id'] for c in lai])))
    db.execute("UPDATE dv_tc_buoc SET tt='cho',loi='',md='',sua_gi='',kiem='',bat_dau='',xong='',goi_id=NULL,thu=0,thu_luc='' WHERE id IN(SELECT value FROM json_each(?))", (json.dumps([c['id'] for c in lai]),))
    if any(c['k'] == 'may' for c in lai):
        db.execute("UPDATE dv_tc_vong SET may='' WHERE luot_id=? AND so=?", (l['id'], l['vong']))
    R.tiep(db, l['id'])


def huy(x, b):
    l, db = lay(x, b.get('id')), x.db
    _cua_minh(x, l)
    if l['tt'] in ('dat', 'huy', 'nop', 'qua'):
        raise Loi(f"Lượt này {TT[l['tt']]} rồi", 409)
    db.execute("UPDATE dv_tc_buoc SET tt='hong',loi='Đã hủy',xong=? WHERE luot_id=? AND tt IN('dang','cho') AND k<>'may'", (bay_gio(), l['id']))
    sua(db, 'dv_tc_luot', l['id'], dict(tt='huy', updated=bay_gio(), xong=bay_gio()))
    R.bao(db, l['id'])
    nhat_ky(db, x.user['id'], 'Hủy lượt trợ lý chuyên môn', l['de'][:200])


def gui(x, b):
    """{id}: gửi các bước đang chờ sang Claude, thay cho chép tay. Bước và các vòng sau của lượt này chuyển từ cổng chep sang phien."""
    l, db = lay(x, b.get('id')), x.db
    _cua_minh(x, l)
    cua_doi(db, l)
    if l['tt'] not in ('cho_ai', 'dang'):
        raise Loi(f"Lượt này {TT[l['tt']]}, không còn bước nào chờ gửi", 409)
    if ly := dv_tc_mo.ly_do(db):
        raise Loi(f'Chưa gửi tự động được: {ly[0].lower()}{ly[1:]}', 409)
    if dv_tc_mo.dang_song(dv_tc_mo.doc(db, l)):
        raise Loi('Claude đang nhận lượt này. Chờ vài phút, chưa thấy bài về thì gửi lại', 409)
    db.execute("UPDATE dv_tc_buoc SET cong='phien',model='' WHERE luot_id=? AND vong=? AND tt='cho' AND cong='chep'", (l['id'], l['vong']))
    sua(db, 'dv_tc_luot', l['id'], {k: 'phien' for k in ('cong_lam', 'cong_kiem') if l[k] == 'chep'} | dict(updated=bay_gio()))
    if not any(c['cong'] == 'phien' for c in R.toi_luot(R.cac_buoc(db, l))):
        raise Loi('Đang chờ AI khác làm xong bước trước, chưa có gì để gửi', 409)
    nhat_ky(db, x.user['id'], 'Gửi việc trợ lý sang Claude', l['de'][:200])
    R.tiep(db, l['id'])


# ---------- Cổng chép tay ----------
def _cho_dan(x, l, bs, v):
    """Các bước mà lệnh này gồm: một bước đã tới lượt, hoặc 'het' là cả vòng khi chưa có bước nào làm."""
    _cua_minh(x, l)
    cua_doi(x.db, l)
    if l['tt'] in ('dat', 'huy', 'nop', 'qua', 'cho_duyet'):
        raise Loi(f"Lượt này {TT[l['tt']]}, không nhận thêm kết quả", 409)
    if v == 'het':
        if any(b['tt'] in ('xong', 'dang') for b in bs):
            raise Loi('Đã có bước làm rồi, chép tiếp từng bước', 409)
        return [b for b in bs if b['k'] != 'may']
    b = _tim_buoc(bs, v)
    if b['id'] not in {c['id'] for c in R.toi_luot([c | ({'tt': 'cho'} if c['id'] == b['id'] and c['tt'] == 'hong' else {}) for c in bs])}:
        raise Loi('Bước này đang chạy hoặc đã xong' if b['tt'] in ('dang', 'xong') else 'Chưa tới bước này, làm xong bước trước đã', 409)
    return [b]


def lenh(x):
    """?id=&buoc=<mã bước>|het -> {chu}. het: một lệnh cho cả vòng, kém độc lập hơn chép từng bước."""
    l, v = lay(x, x.q.get('id')), x.q.get('buoc') or 'het'
    bs = R.cac_buoc(x.db, l)
    lam = _cho_dan(x, l, bs, v)
    vong = R.vong_nay(x.db, l, bs)
    return {'chu': L.ca_goi(x.db, l, R.luong_kiem(l['so_luong']), vong) if v == 'het' else L.mot_khoi(L.soan(x.db, l, lam[0]['k'], vong))}


def dan(x, b):
    """{id, buoc, chu}: kết quả đi qua đúng phép đọc của các cổng khác."""
    l, db, v = lay(x, b.get('id')), x.db, b.get('buoc')
    lam = _cho_dan(x, l, R.cac_buoc(db, l), v)
    phan = L.tach_goi(L.doc_chu(b.get('chu')), [c['k'] for c in lam]) if v == 'het' else {lam[0]['k']: b.get('chu')}
    for c in lam:
        sua(db, 'dv_tc_buoc', c['id'], dict(cong='chep', model=''))
        R.nhan(db, c, phan[c['k']])
    R.tiep(db, l['id'])


# ---------- Duyệt, đưa đi ----------
def dau(db, i):
    """Dấu của thứ đang được duyệt: bản chốt của lượt, cùng mọi bản chốt trong chuỗi vì duyệt cổng cuối là duyệt cả bài ở bước trước. Chạy lại trong cùng một vòng cũng đổi dấu."""
    h, c = hashlib.sha256(), db.execute('SELECT chuoi_id FROM dv_tc_luot WHERE id=?', (i,)).fetchone()[0]
    for r in db.execute(f"SELECT b.id,b.goi_id,b.xong,b.md FROM dv_tc_luot l JOIN dv_tc_buoc b ON b.luot_id=l.id AND b.vong=l.vong AND b.k='chot' WHERE {'l.chuoi_id=?' if c else 'l.id=?'} ORDER BY b.id", (c or i,)):
        h.update(json.dumps(list(r), ensure_ascii=False).encode())
    return h.hexdigest()[:16]


def duyet(x, b, tra=None):
    """{id, dat, gop_y, vong?, dau}. dau: dấu bản chốt đang xem, lấy ở /luot/mot, lệch thì 409; duyệt Đạt thì bắt buộc. tra(l, góp ý): cách trả lại riêng của chuỗi, thay cho mở vòng mới ở chính lượt này. Trả lại thì mở vòng mới, giữ nguyên các vòng cũ. vong: vòng người duyệt đang nhìn, lệch thì không nhận, để không duyệt nhầm bản chưa xem."""
    l, db, uid = lay(x, b.get('id')), x.db, x.user['id']
    if not x.co('hm_duyet'):
        raise Loi('Bạn chưa có quyền duyệt', 403)
    if l['tt'] != 'cho_duyet':
        raise Loi(f"Lượt này {TT[l['tt']]}, không phải đang chờ duyệt", 409)
    cua_doi(db, l)
    if not duoc_duyet(x, l):
        raise Loi('Người gửi không tự duyệt lượt của mình', 403)
    if 'vong' in b and doc_int(b['vong'], 'Vòng') != l['vong']:
        raise Loi('Đã có bản mới hơn bản bạn đang xem. Đóng, mở lại rồi xem bản mới', 409)
    if 'dau' in b and b['dau'] != dau(db, l['id']):
        raise Loi('Bài vừa được làm lại nên khác bản bạn đang xem. Đóng, mở lại rồi xem bản mới', 409)
    if not isinstance(b.get('dat'), bool):
        raise Loi('Chọn Đạt hoặc Trả lại')
    if b['dat'] and 'dau' not in b:
        raise Loi('Thiếu dấu của bản đang xem. Tải lại trang, đọc bản chốt rồi bấm Đạt')
    if b['dat']:
        sua(db, 'dv_tc_luot', l['id'], dict(tt='dat', duyet_id=uid, xong=bay_gio(), updated=bay_gio()))
        R.bao(db, l['id'])
        return nhat_ky(db, uid, 'Duyệt kết quả trợ lý', l['de'][:200])
    gop = T.doc_dai(b.get('gop_y'), 'Góp ý', 4000)
    if len(gop) < 5:
        raise Loi('Ghi rõ cần sửa gì để vòng sau không lặp lại lỗi cũ')
    if l['vong'] >= R.VONG_TOI_DA:
        raise Loi(f'Lượt này đã làm {R.VONG_TOI_DA} vòng. Tạo lượt mới với yêu cầu rõ hơn', 409)
    if tra:
        return tra(l, gop)
    sua(db, 'dv_tc_luot', l['id'], dict(vong=l['vong'] + 1, duyet_id=uid))
    R.them_vong(db, l, l['vong'] + 1, gop)
    nhat_ky(db, uid, 'Trả lại kết quả trợ lý', gop[:500])
    R.tiep(db, l['id'])


def _bai(db, l):
    return db.execute("SELECT md FROM dv_tc_buoc WHERE luot_id=? AND vong=? AND k='chot'", (l['id'], l['vong'])).fetchone()[0]


def _cat(s, dai, ten):
    if len(s) > dai:
        raise Loi(f"Bản chốt dài {f'{len(s):,}'.replace(',', '.')} chữ, {ten} nhận tối đa {f'{dai:,}'.replace(',', '.')}. Dùng nút Tải tệp .md")
    return s


def tao_nhap(x, l):
    """Bài nháp ở Lịch nội dung từ một lượt đã Đạt, đứng tên x. Đã có bài thì giữ bài đó. Nơi gọi đã kiểm x được đụng lượt này. Trả mã bài."""
    db = x.db
    if not l['bai_id'] or not db.execute('SELECT 1 FROM dv_bai WHERE id=? AND bo=0', (l['bai_id'],)).fetchone():
        hm = l['hm_id'] and db.execute('SELECT id FROM dv_hm WHERE id=? AND bo=0', (l['hm_id'],)).fetchone()
        l['bai_id'] = dv_bai.luu(x, dict(ten=l['de'].splitlines()[0][:150], kenh='khac', nd=_cat(_bai(db, l), 20_000, 'Lịch nội dung'), hm_id=hm[0] if hm and (x.co('xem_het') or dv_bai._thay(x, 'hm_id', hm[0])) else None), may=True)
        sua(db, 'dv_tc_luot', l['id'], dict(bai_id=l['bai_id']))
    return l['bai_id']


def dua(x, b):
    """{id, noi: lich|tri_thuc} -> {link}. Chỉ kết quả đã duyệt; bấm lại thì mở đúng mục đã tạo."""
    l, db = lay(x, b.get('id')), x.db
    if l['tt'] != 'dat':
        raise Loi('Kết quả phải được duyệt Đạt rồi mới đưa đi', 409)
    noi = M.doc_chon(b.get('noi'), ('lich', 'tri_thuc'), 'Nơi nhận')
    if noi == 'lich':
        tao_nhap(x, l)
        return {'link': '#lich-noi-dung'}
    ten = l['de'].splitlines()[0][:150]
    if not x.co('tri_sua'):
        raise Loi('Bạn chưa có quyền sửa Kho tri thức', 403)
    if not l['tri_id'] or not db.execute('SELECT 1 FROM dv_tri WHERE id=? AND bo=0', (l['tri_id'],)).fetchone():
        if db.execute('SELECT COUNT(*) FROM dv_tri WHERE bo=0').fetchone()[0] >= 5000:
            raise Loi('Kho đã đầy 5.000 mục. Bỏ bớt mục cũ')
        l['tri_id'] = chen(db, 'dv_tri', dict(loai='tl', ten=ten, nd=_cat(_bai(db, l), DAI_TRI, 'Kho tri thức'), nguon=f"#tro-ly-cm?luot={l['id']}", tt='', boi=x.user['id'], updated=bay_gio()))
        sua(db, 'dv_tc_luot', l['id'], dict(tri_id=l['tri_id']))
        nhat_ky(db, x.user['id'], 'Thêm tài liệu', ten)
    return {'link': '#tri-thuc'}


# ---------- Báo ở chuông ----------
def tin(db, ng):
    """Lượt chờ duyệt báo người duyệt (không báo người gửi duyệt bài mình, trừ khi chỉ có họ); lượt hỏng (trừ lượt CRM còn tự thử lại), lượt chờ duyệt từ lúc vừa xong, lượt không mở được phiên Claude (hết lượt giờ, lượt ngày, lỗi kết nối) báo người gửi. Lượt của đội AI thì CRM tự mở lại nên không báo; người gửi đã chuyển sang chép tay, hoặc đã dán tay một bước, thì cũng thôi báo."""
    cho = rows(db.execute("SELECT id,nguoi FROM dv_tc_luot WHERE tt='cho_duyet' ORDER BY id DESC LIMIT 200"))
    hong = rows(db.execute("SELECT id,nguoi FROM dv_tc_luot WHERE tt='hong' AND updated>=? AND NOT EXISTS(SELECT 1 FROM dv_tc_buoc b WHERE b.luot_id=dv_tc_luot.id AND b.vong=dv_tc_luot.vong AND b.thu_luc<>'') ORDER BY id DESC LIMIT 200", (cong_ngay(hom_nay(), -3),)))
    ket = rows(db.execute("""SELECT l.id,l.nguoi FROM dv_tc_luot l JOIN dv_tc_vong v ON v.luot_id=l.id AND v.so=l.vong WHERE l.tt='cho_ai' AND v.mo<>'' AND json_extract(v.mo,'$.tt')='hong' AND json_extract(v.mo,'$.luc')>=?
        AND EXISTS(SELECT 1 FROM dv_tc_buoc b WHERE b.luot_id=l.id AND b.vong=l.vong AND b.tt='cho' AND b.cong='phien')
        AND NOT EXISTS(SELECT 1 FROM dv_tc_buoc b WHERE b.luot_id=l.id AND b.vong=l.vong AND b.tt='xong' AND b.cong='chep' AND CASE WHEN b.k IN('lam','chot') THEN l.cong_lam ELSE l.cong_kiem END='phien')
        AND NOT EXISTS(SELECT 1 FROM dv_ai a WHERE a.luot_id=l.id AND a.tt IN('dang','cho_lai')) ORDER BY l.id DESC LIMIT 200""", (cong_ngay(hom_nay(), -3),)))
    ra, duyet, vao = [], set(ng.co('hm_duyet', 'lich-noi-dung')), set(ng.co('lich-noi-dung'))
    for u in sorted(duyet):
        if ids := [r['id'] for r in cho if r['nguoi'] != u or not duyet - {u}]:
            ra.append(bao_tin.mo('dv_tc', 'dv_tc', [u], ids, f'{len(ids)} kết quả của trợ lý chờ bạn duyệt', 'Đã có người kiểm chéo, đọc bản chốt rồi bấm Đạt hoặc Trả lại.', '#tro-ly-cm?tab=duyet', 'Duyệt ngay', 30))
    for ma, ds_, cau, nd in (('dv_tc_xong', cho, 'việc bạn nhờ trợ lý đã làm xong', 'Đang chờ người duyệt xem.'), ('dv_tc_hong', hong, 'việc bạn nhờ trợ lý bị dừng', 'Mở ra xem lý do rồi chạy lại bước đó.'),
                              ('dv_tc_ket', ket, 'việc bạn nhờ trợ lý chưa gửi được sang Claude', 'CRM không tự gửi lại. Mở ra xem lý do rồi bấm Gửi lại, hoặc chép tay.')):
        cua = {}
        for r in ds_:
            if r['nguoi'] in vao:
                cua.setdefault(r['nguoi'], []).append(r['id'])
        ra += [bao_tin.mo(ma, 'dv_tc', [u], ids, f'{len(ids)} {cau}', nd, f'#tro-ly-cm?luot={ids[0]}', 'Xem', 30) for u, ids in cua.items()]
    return ra
