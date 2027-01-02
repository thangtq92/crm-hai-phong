"""Chuỗi bước của Trợ lý chuyên môn: lượt này xong thì tự mở lượt của vai kế, mang theo bản chốt. Bảng ở dv_tc_bang.py.

Chuỗi dừng chờ người ở mọi cổng, và ở bước nào máy soát chưa yên tâm (chua_qua). Bước tự qua mang trạng thái riêng 'qua', không phải 'dat', nên không đường nào đưa đi đâu được.
Qua cổng cuối là người đã duyệt cả bài: bài được ghi Đạt theo người đó rồi thành bản NHÁP ở Lịch nội dung. Không tự gửi duyệt, không tự đăng.
Lượt không thuộc chuỗi nào thì tệp này không đụng tới."""
import json

from . import bao_tin, dv_bai, dv_mkt as M, dv_tc as T, dv_tc_bang as B, dv_tc_chay as R, dv_tc_luot as LU
from .core import Loi, bay_gio, chen, nhat_ky, one, rows, sua


def _buoc(c):
    return B.CHUOI[c['loai']]['buoc']


def _vai(db, ma):
    """{mã: dòng skill đang bật} của các mã này."""
    return {r['ma']: r for r in rows(db.execute('SELECT * FROM dv_tc_skill WHERE bat=1 AND ma IN(SELECT value FROM json_each(?))', (json.dumps(list(ma)),)))}


def o_cua(sk):
    return json.loads(sk['dau_vao'])


def thieu(sk, vao):
    """Ô bắt buộc còn trống: [{k, ten}]."""
    return [dict(k=o['k'], ten=o['ten']) for o in o_cua(sk) if o['bat_buoc'] and not str(vao.get(o['k']) or '').strip()]


def _doc_vao(skill, vao):
    """Giữ ô mà ít nhất một vai trong chuỗi có; ô lạ thì từ chối."""
    o = {x['k']: x['ten'] for s in skill for x in o_cua(s)}
    if not isinstance(vao or {}, dict) or set(vao or {}) - set(o):
        raise Loi('Đầu vào không khớp với skill. Mở lại phiếu rồi điền')
    return {k: s for k, v in (vao or {}).items() if (s := T.doc_dai(v, o[k], LU.DAI_VAO))}


def o_chuoi(ds):
    """Ô cần cho chuỗi gồm các skill này: mọi ô của bước đầu, rồi ô bắt buộc của bước sau ghi là không bắt buộc (điền trước thì chuỗi khỏi dừng giữa chừng). [{k, ten, goi_y, bat_buoc, dau}]"""
    ra = {}
    for n, s in enumerate(ds):
        for o in o_cua(s):
            if not n or o['bat_buoc']:
                ra.setdefault(o['k'], dict(k=o['k'], ten=o['ten'], goi_y=o.get('goi_y') or '', bat_buoc=bool(o['bat_buoc']) and not n, dau=not n))
    return list(ra.values())


def mo_duoc(db):
    """{mã vai: {ten, skill: mã bước đầu, buoc: [{ten, cong}], o: như o_chuoi}}: các vai chạy được cả chuỗi lúc này, cho ô chọn ở phiếu. Thiếu một vai trong chuỗi thì không mời."""
    co, ra = _vai(db, {m for c in B.CHUOI.values() for m in (c['truong'], *(b[0] for b in c['buoc']))}), {}
    for c in B.CHUOI.values():
        for ma in (c['truong'], *(b[0] for b in c['buoc'][:-1])):
            con = c['buoc'][B.cua(ma)[1]:]
            if ma in co and all(b[0] in co for b in con):
                ra[ma] = dict(ten=c['ten'], buoc=[dict(ten=b[1], cong=c['cong'].get(b[2], '')) for b in con], skill=con[0][0], o=o_chuoi([co[b[0]] for b in con]))
    return ra


# ---------- Mở ----------
def dang_giu(db, ids):
    """Mã các hạng mục đang có chuỗi chạy. Đội nhân sự AI (dv_ai.giao) không nhận các việc này."""
    return {r[0] for r in db.execute("SELECT DISTINCT l.hm_id FROM dv_tc_chuoi c JOIN dv_tc_luot l ON l.chuoi_id=c.id WHERE c.tt='chay' AND l.hm_id IN(SELECT value FROM json_each(?))", (json.dumps(ids),))}


def chuan_bi(db, skill, vao):
    """(mã chuỗi, bước đầu, {mã: skill}, đầu vào đã kiểm). Thiếu vai nào thì nêu tên vai đó trước khi tốn tiền."""
    if not (v := B.cua(skill)):
        raise Loi('Vai này không mở đầu chuỗi nào. Bỏ chọn Làm cả chuỗi rồi chạy')
    con = B.CHUOI[v[0]]['buoc'][v[1]:]
    co = _vai(db, [b[0] for b in con])
    if mat := [b[1] for b in con if b[0] not in co]:
        raise Loi(f"Dự án chưa có, hoặc đang tắt, vai: {', '.join(mat)}. Quản lý nhập gói hoặc bật lên rồi chạy chuỗi", 404)
    return *v, co, _doc_vao(co.values(), vao)


def mo(x, b):
    """{skill, de, dau_vao, so_luong, cong_lam, cong_kiem, hm_id} -> {id: lượt đầu, chuoi}. skill là Leader thì chạy từ bước đầu của đội."""
    db = x.db
    loai, dau, co, vao = chuan_bi(db, b.get('skill'), b.get('dau_vao'))
    if ten := LU.doi_cam(db, LU.doc_hm(x, b)):  # mọi phép từ chối đứng trước _mo_buoc: mở rồi mới từ chối là đã có luồng chờ gọi AI
        raise Loi(f'Hạng mục này đang giao cho {ten}. Dừng nhân sự AI hoặc giao người khác ở Kế hoạch rồi mới chạy chuỗi cho nó', 409)
    c = dict(loai=loai, dau=dau, buoc=dau, de=T.doc_dai(b.get('de'), 'Yêu cầu', 4000), vao=T.gon(vao), nguoi=x.user['id'], created=bay_gio(), updated=bay_gio())
    c['id'] = chen(db, 'dv_tc_chuoi', c)
    i = _mo_buoc(x, c, dau, b)
    nhat_ky(db, x.user['id'], 'Mở chuỗi việc cho trợ lý', f"{B.CHUOI[loai]['ten']}: {c['de'][:200]}")
    return dict(id=i, chuoi=c['id'])


def _mo_buoc(x, c, vt, cu, truoc=None):
    """Mở lượt ở bước vt. Không mở được thì ném Loi trước khi ghi gì. cu: phiếu người dùng vừa gửi, hoặc lượt bước trước, để dùng lại số luồng, cổng AI, hạng mục."""
    db, ma = x.db, _buoc(c)[vt][0]
    if cu_ := one(db.execute('SELECT * FROM dv_tc_luot WHERE chuoi_id=? AND chuoi_buoc=?', (c['id'], vt))):
        return _lam_lai(db, cu_, truoc)
    if db.execute('SELECT COUNT(*) FROM dv_tc_luot WHERE chuoi_id=?', (c['id'],)).fetchone()[0] >= B.TRAN:
        raise Loi(f'Chuỗi này đã đủ {B.TRAN} lượt')
    sk, vao = T.lay(db, 'skill', ma), json.loads(c['vao'])
    if t := thieu(sk, vao):
        raise Loi(f"Bước {_buoc(c)[vt][1]} còn thiếu: {', '.join(o['ten'] for o in t)}")
    hm = cu.get('hm_id')
    if truoc and hm and not (db.execute('SELECT 1 FROM dv_hm WHERE id=? AND bo=0', (hm,)).fetchone() and (x.co('xem_het') or dv_bai._thay(x, 'hm_id', hm))):
        hm = None  # hạng mục bị bỏ, hoặc đã giao người khác, thì chuỗi vẫn đi tiếp
    return LU.tao(x, dict(skill=ma, de=c['de'], dau_vao={o['k']: vao[o['k']] for o in o_cua(sk) if o['k'] in vao}, so_luong=cu.get('so_luong'), cong_lam=cu.get('cong_lam'), cong_kiem=cu.get('cong_kiem'), hm_id=hm),
                  dict(chuoi_id=c['id'], chuoi_buoc=vt, truoc_id=truoc))['id']


def _lam_lai(db, l, truoc):
    """Bước sau đã có lượt từ lần trước, bài vừa viết lại theo góp ý: kiểm lại từ đầu trên bài mới, ở vòng mới của chính lượt đó."""
    if l['vong'] >= R.VONG_TOI_DA:
        raise Loi(f'Bước này đã làm {R.VONG_TOI_DA} vòng. Mở chuỗi mới với yêu cầu rõ hơn', 409)
    gop = db.execute('SELECT v.gop_y FROM dv_tc_vong v JOIN dv_tc_luot t ON t.id=v.luot_id AND t.vong=v.so WHERE t.id=?', (truoc,)).fetchone()[0]
    sua(db, 'dv_tc_luot', l['id'], dict(vong=l['vong'] + 1, truoc_id=truoc, tt='cho_ai', xong='', updated=bay_gio()))
    R.them_vong(db, l, l['vong'] + 1, f'Bản ở bước trước đã được làm lại. Làm lại từ đầu trên bản mới trong <dau_vao>, soi xem góp ý này đã sửa chưa: {gop}'[:4000])
    R.tiep(db, l['id'])
    return l['id']


# ---------- Tự sang bước ----------
def chua_qua(db, l):
    """Câu nói vì sao bước này phải chờ người, '' là máy soát cho qua. Thiếu một điều cũng dừng."""
    ca = R.cac_buoc(db, l)
    bs = [b for b in ca if b['kiem']]
    kiem = [json.loads(b['kiem']) for b in bs]
    r = db.execute('SELECT may FROM dv_tc_vong WHERE luot_id=? AND so=?', (l['id'], l['vong'])).fetchone()
    may = json.loads(r[0]) if r and r[0] else None
    if not kiem or not may:
        return 'Chưa có đủ kết quả kiểm nên chờ người xem'
    vi = [(any(b['cong'] == 'chep' for b in bs), 'kết quả kiểm do người dán vào'), (any(b['cong'] == 'chep' for b in ca if not b['kiem']), 'bài do người dán vào'), (l['loi_nang'], f"có {l['loi_nang']} lỗi nặng"), (l['lech'], 'hai người kiểm chưa thống nhất'), (not all(k['dat'] for k in kiem), 'người kiểm chưa cho đạt'),
          (may['tu_cam'], 'còn câu cấm'), (may['so_la'], 'có con số không rõ nguồn'), (may['can_xn'], 'còn chỗ cần xác nhận')]
    ds = [c for co, c in vi if co]
    return f"Chưa tự qua bước vì {', '.join(ds)}. Chờ người duyệt" if ds else ''


def khop(db, lid):
    """Chạy sau mỗi lần một lượt đổi trạng thái (R.SAU_DOI), khi đang giữ khóa ghi."""
    l = one(db.execute('SELECT * FROM dv_tc_luot WHERE id=?', (lid,)))
    if not l or l['chuoi_id'] is None:
        return
    c = one(db.execute('SELECT * FROM dv_tc_chuoi WHERE id=?', (l['chuoi_id'],)))
    if not c or c['tt'] != 'chay' or l['chuoi_buoc'] < c['buoc']:
        return
    cong, d = _buoc(c)[l['chuoi_buoc']][2], dict(buoc=l['chuoi_buoc'], luot_id=lid, ly='', updated=bay_gio())
    if l['tt'] == 'huy':
        d |= dict(tt='dung', ly='Lượt đang làm đã bị hủy nên chuỗi dừng')
    elif l['tt'] == 'hong':
        d['ly'] = next((b['loi'] for b in R.cac_buoc(db, l) if b['tt'] == 'hong'), '')
    elif l['tt'] == 'cho_duyet':
        d['ly'] = f"Chờ người ở cổng {cong}: {B.CHUOI[c['loai']]['cong'][cong]}" if cong else chua_qua(db, l)
        if not d['ly']:
            l['tt'] = 'qua'
            sua(db, 'dv_tc_luot', lid, dict(tt='qua', xong=bay_gio(), updated=bay_gio()))
    sua(db, 'dv_tc_chuoi', c['id'], d)
    if l['tt'] not in ('qua', 'dat'):
        return
    if l['chuoi_buoc'] + 1 == len(_buoc(c)):
        return _xong(db, c, l)
    try:
        _mo_buoc(M.nguoi_goi(db, c['nguoi'], 'lich-noi-dung', 'ghi'), c, l['chuoi_buoc'] + 1, l, lid)
    except Loi as e:  # bước vừa xong vẫn giữ; người dùng sửa chỗ thiếu rồi bấm Làm tiếp
        sua(db, 'dv_tc_chuoi', c['id'], dict(ly=e.msg))


R.SAU_DOI.append(khop)


def bai_cua(db, c, o='bai'):
    """Lượt viết ra bài của chuỗi, None khi chuỗi này không có bài đem vào Lịch nội dung. o='tra': lượt làm ra thứ được duyệt ở cổng cuối, None khi chuỗi mở từ sau bước đó."""
    ma = B.CHUOI[c['loai']][o]
    vt = next((i for i, b in enumerate(_buoc(c)) if b[0] == ma), None)
    return None if vt is None else one(db.execute("SELECT * FROM dv_tc_luot WHERE chuoi_id=? AND chuoi_buoc=? AND tt IN('qua','dat')", (c['id'], vt)))


def _xong(db, c, l):
    """Người duyệt vừa bấm Đạt ở cổng cuối. Bài thành nháp đứng tên người mở chuỗi."""
    d, a = dict(tt='xong', ly='', updated=bay_gio()), bai_cua(db, c)
    if a:
        if a['tt'] == 'qua':
            sua(db, 'dv_tc_luot', a['id'], dict(tt='dat', duyet_id=l['duyet_id'], updated=bay_gio()))
        try:
            _nhap(M.nguoi_goi(db, c['nguoi'], 'lich-noi-dung', 'ghi'), a, l['id'])
        except Loi as e:
            d['ly'] = f'Đã duyệt nhưng chưa tạo được bài nháp: {e.msg}. Bấm Đưa vào Lịch nội dung để tạo'
    sua(db, 'dv_tc_chuoi', c['id'], d)


def _nhap(x, a, cuoi):
    """Bài của chuỗi thành nháp. Lấy thẳng lượt viết bài của chuỗi đã kiểm, không lọc theo người gửi: chuỗi vừa chuyển cho người khác thì lượt đã duyệt vẫn mang tên người cũ."""
    i = LU.tao_nhap(x, a)
    sua(x.db, 'dv_tc_luot', cuoi, dict(bai_id=i))  # bấm đưa đi ở bước soát cũng mở đúng bài này


def dua(x, b):
    """Như LU.dua. Ở chuỗi đã xong thì bấm từ bước viết hay bước soát đều ra đúng bài của chuỗi, không lấy bản nhận xét của bước soát làm bài."""
    l, db = LU.lay(x, b.get('id')), x.db
    c = b.get('noi') == 'lich' and l['chuoi_id'] and one(db.execute("SELECT * FROM dv_tc_chuoi WHERE id=? AND tt='xong'", (l['chuoi_id'],)))
    a = bai_cua(db, c) if c else None
    if not a or l['id'] not in (a['id'], c['luot_id']):
        return LU.dua(x, b)
    _nhap(x, a, c['luot_id'])
    sua(db, 'dv_tc_chuoi', c['id'], dict(ly='', updated=bay_gio()))
    return {'link': '#lich-noi-dung'}


# ---------- Người duyệt ----------
def duyet(x, b):
    """Như LU.duyet, thêm ve: 'bai' | 'buoc' khi trả lại ở cổng cuối của chuỗi. bai (mặc định): về bước làm ra bài, phim, mẫu (cột tra ở dv_tc_bang), làm lại theo góp ý rồi tự soát lại; buoc: chỉ làm lại bước soát."""
    l, db = LU.lay(x, b.get('id')), x.db
    ve = M.doc_chon(b.get('ve') or 'bai', ('bai', 'buoc'), 'Làm lại từ đâu')
    c = l['chuoi_id'] and one(db.execute("SELECT * FROM dv_tc_chuoi WHERE id=? AND tt='chay' AND luot_id=?", (l['chuoi_id'], l['id'])))
    a = bai_cua(db, c, 'tra') if c and ve == 'bai' and l['chuoi_buoc'] + 1 == len(_buoc(c)) else None
    LU.duyet(x, b, (lambda l, gop: _tra_bai(x, c, a, l, gop)) if a else None)


def _tra_bai(x, c, a, l, gop):
    """Trả về bước làm ra bài. Lượt soát đứng chờ (tra_lai), không duyệt, không chạy được, tới khi bài mới viết xong thì mở vòng mới."""
    db, luc = x.db, bay_gio()
    if a['vong'] >= R.VONG_TOI_DA:
        raise Loi(f'Bước trước đã làm {R.VONG_TOI_DA} vòng. Mở chuỗi mới với yêu cầu rõ hơn', 409)
    sua(db, 'dv_tc_luot', a['id'], dict(vong=a['vong'] + 1, duyet_id=x.user['id'], tt='cho_ai', xong='', bai_id=None, tri_id=None, updated=luc))  # bài cũ đã đưa đi giữa chừng thì để nguyên đó, bản mới thành bài mới
    R.them_vong(db, a, a['vong'] + 1, gop)
    sua(db, 'dv_tc_luot', l['id'], dict(tt='tra_lai', duyet_id=x.user['id'], updated=luc))
    sua(db, 'dv_tc_chuoi', c['id'], dict(buoc=a['chuoi_buoc'], luot_id=a['id'], ly='', updated=luc))
    nhat_ky(db, x.user['id'], 'Trả lại bài của trợ lý', gop[:500])
    R.tiep(db, a['id'])


# ---------- Người dùng điều khiển ----------
def _cua(x, b):
    l = LU.lay(x, b.get('id'))
    LU._cua_minh(x, l)
    c = l['chuoi_id'] and one(x.db.execute('SELECT * FROM dv_tc_chuoi WHERE id=?', (l['chuoi_id'],)))
    if not c:
        raise Loi('Lượt này không thuộc chuỗi nào', 404)
    if c['tt'] != 'chay':
        raise Loi('Chuỗi này đã xong' if c['tt'] == 'xong' else 'Chuỗi này đã dừng', 409)
    return c


def dung(x, b):
    """{id: mã một lượt trong chuỗi}: không mở thêm bước nào. Lượt đang làm vẫn chạy nốt rồi chờ duyệt như một lượt lẻ."""
    c = _cua(x, b)
    sua(x.db, 'dv_tc_chuoi', c['id'], dict(tt='dung', ly='Đã bấm Dừng chuỗi', updated=bay_gio()))
    nhat_ky(x.db, x.user['id'], 'Dừng chuỗi việc của trợ lý', c['de'][:200])


def tiep(x, b):
    """{id, dau_vao?}: mở bước kế sau khi chuỗi dừng vì thiếu ô, quá trần, cổng AI chưa dùng được. -> {id: lượt mới}"""
    c, db = _cua(x, b), x.db
    l = one(db.execute('SELECT * FROM dv_tc_luot WHERE id=?', (c['luot_id'],)))
    if not l or l['tt'] not in ('qua', 'dat'):
        raise Loi('Bước đang làm chưa xong nên chưa mở bước sau', 409)
    if b.get('dau_vao'):
        c['vao'] = T.gon(json.loads(c['vao']) | _doc_vao([T.lay(db, 'skill', _buoc(c)[c['buoc'] + 1][0])], b['dau_vao']))
        sua(db, 'dv_tc_chuoi', c['id'], dict(vao=c['vao']))
    return dict(id=_mo_buoc(M.nguoi_goi(db, c['nguoi'], 'lich-noi-dung', 'ghi'), c, c['buoc'] + 1, l, l['id']))


# ---------- Đọc ----------
def xem(x, lid):
    """Cho màn một lượt: None, hoặc {id, ten, tt, ly, buoc, tong, ds: [{ten, cong, luot, tt}], dung, tiep, thieu, bai, tra, chay}. Gọi sau khi đã kiểm quyền xem lượt; mọi lượt trong chuỗi cùng một người gửi.
    bai {id, ten, md}: có ở lượt đứng trước cổng cuối, vì bấm Đạt ở đó là duyệt luôn bài này. tra: tên bước sẽ làm lại nếu Trả lại ở cổng cuối, '' là chỉ làm lại chính bước này. chay: bước đang đứng còn tự chạy hoặc tự thử lại, màn cứ hỏi tiếp dù đang mở bước khác."""
    db = x.db
    l = one(db.execute('SELECT id,tt,chuoi_id,chuoi_buoc,nguoi FROM dv_tc_luot WHERE id=?', (lid,)))
    c = l['chuoi_id'] and one(db.execute('SELECT * FROM dv_tc_chuoi WHERE id=?', (l['chuoi_id'],)))
    if not c:
        return None
    co, ds, ten = {r['chuoi_buoc']: r for r in rows(db.execute('SELECT id,tt,chuoi_buoc FROM dv_tc_luot WHERE chuoi_id=?', (c['id'],)))}, _buoc(c), B.CHUOI[c['loai']]
    minh, nghi = (l['nguoi'] == x.user['id'] or T.la_ql(x)) and x.co('ghi'), c['tt'] == 'chay' and co.get(c['buoc'], {}).get('tt') in ('qua', 'dat')
    sk = one(db.execute('SELECT * FROM dv_tc_skill WHERE ma=?', (ds[c['buoc'] + 1][0],))) if nghi else None
    cuoi = c['tt'] == 'chay' and l['tt'] == 'cho_duyet' and l['chuoi_buoc'] + 1 == len(ds)
    a, tra = (bai_cua(db, c), bai_cua(db, c, 'tra')) if cuoi else (None, None)
    return dict(id=c['id'], ten=ten['ten'], tt=c['tt'], ly=c['ly'], buoc=c['buoc'] - c['dau'] + 1, tong=len(ds) - c['dau'], day=l['chuoi_buoc'] - c['dau'] + 1, dung=minh and c['tt'] == 'chay', tiep=minh and nghi, thieu=thieu(sk, json.loads(c['vao'])) if sk else [],
                ds=[dict(ten=b[1], cong=ten['cong'].get(b[2], ''), luot=co.get(i, {}).get('id'), tt=co.get(i, {}).get('tt', '')) for i, b in enumerate(ds) if i >= c['dau']],
                chay=c['tt'] == 'chay' and bool(db.execute(f"SELECT 1 FROM dv_tc_luot l WHERE l.chuoi_id=? AND l.chuoi_buoc=? AND (l.tt IN('cho_ai','dang') OR l.tt='hong' AND {LU.HEN}<>'')", (c['id'], c['buoc'])).fetchone()),
                tra=ds[tra['chuoi_buoc']][1] if tra else '', bai=a and dict(id=a['id'], ten=ds[a['chuoi_buoc']][1], md=LU._bai(db, a)))


def tin(db, ng):
    """Chuỗi dừng giữa hai bước: không lượt nào đang chờ nên chuông của lượt không nhắc, phải nhắc riêng."""
    cua, vao = {}, set(ng.co('lich-noi-dung'))
    for i, u in db.execute("SELECT c.luot_id,c.nguoi FROM dv_tc_chuoi c JOIN dv_tc_luot l ON l.id=c.luot_id WHERE c.tt='chay' AND l.tt IN('qua','dat') ORDER BY c.id DESC LIMIT 200"):
        if u in vao:
            cua.setdefault(u, []).append(i)
    return [bao_tin.mo('dv_tc_chuoi', 'dv_tc', [u], ids, f'{len(ids)} chuỗi việc của trợ lý đang dừng', 'Mở ra xem còn thiếu gì rồi bấm Làm tiếp.', f'#tro-ly-cm?luot={ids[0]}', 'Xem', 30) for u, ids in cua.items()]
