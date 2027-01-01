"""Hạng mục Kế hoạch giao cho nhân sự AI: xếp hàng, chạy thật bằng lượt của Trợ lý chuyên môn, xong thì tự giao bước sau cho đồng đội, hết bước thì nộp cho người duyệt. Nhịp mỗi phút, chạy lại, dừng ở dv_ai_nhip.py; API ở api_dv_ai.py, danh sách người và lời dặn ở dv_ai_doi.py.

Mỗi dòng dv_ai là một bước của một người: hang (xếp hàng) -> dang -> xong | cho_lai (hỏng, tự thử lại) -> hong | huy. Trong một hạng mục các bước chạy lần lượt, bước sau nhận kết quả bước trước.
Giới hạn: mỗi lần giao tối đa BUOC_TOI_DA bước, mỗi người một bước nên không giao vòng tròn; cùng lúc SONG lượt; trần lượt, trần tiền mỗi ngày của Trợ lý.
AI không tự duyệt: bước cuối xong thì hạng mục chờ người duyệt. Việc chỉ người thật làm được thì tách thành hạng mục riêng khi duyệt xong. Không tự đăng, gửi, trả tiền."""
import datetime as dt
import json

from . import core, dich_vu as V, dv_ai_doi as D, dv_quan_ly as ql, dv_tc as T, dv_tc_chay as R, dv_tc_cong as C, dv_tc_lenh as L, dv_tc_mo as M
from .core import Loi, bay_gio, chen, cong_ngay, hom_nay, nhat_ky, one, rows, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_ai(id INTEGER PRIMARY KEY, hm_id INTEGER NOT NULL, dot INTEGER NOT NULL DEFAULT 1, ai TEXT NOT NULL, tu_ai TEXT NOT NULL DEFAULT '', nd TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL DEFAULT 'hang', luot_id INTEGER,
  thu INTEGER NOT NULL DEFAULT 0, sau TEXT NOT NULL DEFAULT '', loi TEXT NOT NULL DEFAULT '', can TEXT NOT NULL DEFAULT '[]', boi INTEGER, created TEXT NOT NULL, bat TEXT NOT NULL DEFAULT '', xong TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS dvai_hm ON dv_ai(hm_id, id);
CREATE INDEX IF NOT EXISTS dvai_tt ON dv_ai(tt, id);
CREATE INDEX IF NOT EXISTS dvai_luot ON dv_ai(luot_id);
CREATE INDEX IF NOT EXISTS dvai_bat ON dv_ai(bat);
"""
BUOC_TOI_DA, SONG, THU_LAI, CHO_LAI = 6, 3, 2, 10  # bước mỗi lần giao; lượt chạy cùng lúc; số lần tự thử lại; phút chờ trước khi thử lại
MO = "('hang','dang','cho_lai','hong')"  # bước còn chưa khép
TRUOC, DAI_TRUOC = 'Kết quả các bước trước', 20_000
NHOM_NGUOI = 'Cần người làm'


def _sau(phut):
    return (dt.datetime.now() + dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


# ---------- Chạy được không ----------
def cong(db):
    """(cổng làm, cổng kiểm, '') hoặc ('', '', vì sao chưa chạy được)."""
    c = C.mac_dinh(db)
    if c['lam'] in C.API or c['lam'] == 'phien' and not M.ly_do(db):
        return c['lam'], c['kiem'], ''
    return '', '', C.CHAN_MAU if not C.kho_that(db) else 'Chưa nối AI cho dự án này. Mở Trợ lý chuyên môn, mục Kết nối, nối Claude một lần là đội AI tự chạy'


def tinh_trang(db):
    """{san, ly_do, hang, dang, hong, hom_nay, tran}: ly_do khác '' là đội AI đang đứng chờ, kèm vì sao."""
    lam, _, ly = cong(db)
    dem = dict(db.execute(f'SELECT v.tt,COUNT(*) FROM dv_ai v JOIN dv_hm h ON h.id=v.hm_id AND h.bo=0 WHERE v.tt IN{MO} GROUP BY 1').fetchall())
    nay, tran = db.execute('SELECT COUNT(*) FROM dv_ai WHERE bat>=?', (hom_nay(),)).fetchone()[0], T.cai(db)['tran_lan']
    if not ly and nay >= tran:
        ly = f'Hôm nay đội AI đã nhận {nay} lượt, bằng trần mỗi ngày. Việc còn lại tự chạy tiếp ngày mai, hoặc nâng trần ở Trợ lý chuyên môn'
    if not ly and lam in C.API:
        ly = R.qua_tran(db, 0)
    return dict(san=not ly, ly_do=ly, hang=dem.get('hang', 0), dang=dem.get('dang', 0) + dem.get('cho_lai', 0), hong=dem.get('hong', 0), hom_nay=nay, tran=tran)


# ---------- Giao, dừng ----------
def giao(db, uid, ids, ma):
    """ids: mã hạng mục; ma: mã nhân sự AI hoặc 'tu'. -> {so, bo_qua: [{ten, ly}], nguoi: {mã: số việc}}. Dòng không giao được thì bỏ qua kèm lý do, dòng khác vẫn giao."""
    if not isinstance(ids, list) or not 1 <= len(ids) <= 100:
        raise Loi('Chọn từ 1 đến 100 hạng mục')
    if ma != D.TU and (not isinstance(ma, str) or ma not in D.DOI):
        raise Loi('Không có nhân sự AI này, chọn lại')
    bo, nguoi = [], {}
    for i in dict.fromkeys(ids):
        h = V.lay(db, i)
        ly = 'là ấn phẩm, đã có thợ AI làm ở Xưởng' if h['ap_id'] else 'là việc phía khách làm' if h['ben'] == 'khach' else 'đã gửi duyệt hoặc đã xong' if h['tt'] != V.LAM else ''
        ai = D.chon(h) if ma == D.TU else ma
        if not ly and h['ai'] and (h['ai'] == ai or ma == D.TU) and db.execute("SELECT 1 FROM dv_ai WHERE hm_id=? AND tt IN('hang','dang','cho_lai')", (h['id'],)).fetchone():
            ly = 'đang được AI làm'
        if ly:
            bo.append(dict(ten=h['ten'], ly=ly))
            continue
        thoi(db, h['id'])
        V.cl.luu(db, h['id'], [])
        _them(db, h['id'], ai, '', '', uid, _dot(db, h['id']) + 1)
        V._ghi(db, h['id'], dict(ai=ai, lam_id=None, lam_ngoai=D.ten(ai), vuong='', vuong_luc='', hoan=''))
        V.ghi_buoc(db, h['id'], uid, 'Giao nhân sự AI', D.ten(ai))
        nguoi[ai] = nguoi.get(ai, 0) + 1
    if nguoi:
        nhat_ky(db, uid, 'Giao việc cho nhân sự AI', f'{sum(nguoi.values())} hạng mục')
        chay(db)
    return dict(so=sum(nguoi.values()), bo_qua=bo, nguoi=nguoi)


def loat(db, user, b):
    """Đổi nhiều hạng mục như dv_quan_ly.loat, thêm dat.ai. Hạn, mức gấp ghi trước để AI nhận việc đã có đủ."""
    dat = dict(b['dat']) if isinstance(b.get('dat'), dict) else b.get('dat')
    ma = dat.pop('ai', None) if isinstance(dat, dict) else None
    if ma and dat.get('lam_id'):
        raise Loi('Chọn một trong hai: người trong dự án hoặc nhân sự AI')
    so, bo_qua = ql.loat(db, user, {**b, 'dat': dat}) if dat or b.get('lui') or not ma else (0, 0)
    if not ma:
        return dict(so=so, bo_qua=bo_qua)
    kq = giao(db, user['id'], b.get('ids'), ma)
    return dict(so=max(so, kq['so']), bo_qua=bo_qua, ai=kq | dict(tinh_trang=tinh_trang(db)))


def _dot(db, hm):
    return db.execute('SELECT COALESCE(MAX(dot),0) FROM dv_ai WHERE hm_id=?', (hm,)).fetchone()[0]


def _them(db, hm, ai, nd, tu_ai, boi, dot):
    return chen(db, 'dv_ai', dict(hm_id=hm, dot=dot, ai=ai, tu_ai=tu_ai, nd=nd, boi=boi, created=bay_gio()))


def thoi(db, hm):
    """Hủy mọi bước chưa xong của hạng mục, lượt đang chạy thì dừng. Kết quả về trễ không còn được nhận."""
    for v in rows(db.execute(f'SELECT id,luot_id FROM dv_ai WHERE hm_id=? AND tt IN{MO}', (hm,))):
        sua(db, 'dv_ai', v['id'], dict(tt='huy', xong=bay_gio()))
        if v['luot_id'] and db.execute("UPDATE dv_tc_luot SET tt='huy',updated=?,xong=? WHERE id=? AND tt IN('cho_ai','dang','hong','cho_duyet')", (bay_gio(), bay_gio(), v['luot_id'])).rowcount:
            db.execute("UPDATE dv_tc_buoc SET tt='hong',loi='Đã hủy',xong=? WHERE luot_id=? AND tt IN('dang','cho') AND k<>'may'", (bay_gio(), v['luot_id']))


def _doi_nguoi(db, hm, d):
    """Trước mỗi lần ghi hạng mục: giao cho người khác hoặc bỏ hạng mục thì AI thôi làm."""
    if 'ai' in d or not (d.get('lam_id') or 'lam_ngoai' in d or d.get('bo')):
        return
    h = one(db.execute("SELECT ai,lam_ngoai FROM dv_hm WHERE id=? AND ai<>''", (hm,)))
    if h and (d.get('lam_id') or d.get('bo') or d['lam_ngoai'] != h['lam_ngoai']):
        thoi(db, hm)
        d['ai'] = ''


V.TRUOC_GHI.append(_doi_nguoi)


# ---------- Mở lượt ----------
def chay(db):
    """Mở các bước tới lượt, việc gấp và hạn gần trước. Hết chỗ, hết trần hay chưa nối AI thì để nguyên trong hàng."""
    lam, kiem, ly = cong(db)
    for _ in range(SONG):
        if ly or not tinh_trang(db)['san'] or db.execute("SELECT COUNT(*) FROM dv_ai WHERE tt='dang'").fetchone()[0] >= SONG:
            return
        v = one(db.execute("""SELECT v.* FROM dv_ai v JOIN dv_hm h ON h.id=v.hm_id AND h.bo=0 AND h.tt=0 AND h.hoan='' LEFT JOIN dv_hm p ON p.id=h.truoc_id AND p.bo=0
            WHERE v.tt='hang' AND (p.id IS NULL OR p.tt=3) AND NOT EXISTS(SELECT 1 FROM dv_ai k WHERE k.hm_id=v.hm_id AND k.tt IN('dang','cho_lai','hong'))
            ORDER BY h.uu DESC,h.han='',h.han,v.id LIMIT 1"""))
        if not v or not _mo(db, v, lam, kiem):
            return


def _mo(db, v, lam, kiem):
    """True: bước này đã rời hàng. False: hết trần tiền, để nguyên trong hàng."""
    h, sk = one(db.execute('SELECT * FROM dv_hm WHERE id=?', (v['hm_id'],))), D.ky_nang(db, v['ai'], v['boi'])
    if not sk:
        _dung(db, v, 'Kỹ năng của vai này đang tắt ở Trợ lý chuyên môn. Bật lại hoặc giao người khác')
        return True
    phan = (('Hạng mục', h['ten']), ('Phần việc của bạn', v['nd'] or ('Chia hạng mục này cho đúng người' if D.DOI[v['ai']]['truong'] else 'Làm trọn hạng mục này')), ('Loại', h['nhom']), ('Mô tả', h['mo_ta'][:2000]), ('Xong khi', h['xong_khi']), ('Hạn', h['han'] and core.ngay_vn(h['han'])), ('Người duyệt yêu cầu sửa', h['tra'][:1000]))
    vao = {TRUOC: t} if (t := _truoc(db, v)) else {}
    d = dict(skill_id=sk['id'], skill_ban=sk['ban'], de='\n'.join(f'{k}: {s}' for k, s in phan if s)[:4000], dau_vao=T.gon(vao), so_luong=2, cong_lam=lam, cong_kiem=kiem)
    if {lam, kiem} & set(C.API) and R.qua_tran(db, R.uoc(db, d | dict(id=0))['cao']):
        return False
    luc = bay_gio()
    i = chen(db, 'dv_tc_luot', d | dict(hm_id=h['id'], nguoi=v['boi'], created=luc, updated=luc))
    sua(db, 'dv_ai', v['id'], dict(tt='dang', luot_id=i, bat=luc, sau=_sau(CHO_LAI)))
    R.them_vong(db, d | {'id': i}, 1)
    R.tiep(db, i)
    return True


def _truoc(db, v):
    """Bài của tối đa bốn bước xong gần nhất, cũ trước mới sau."""
    ra = []
    for k in reversed(rows(db.execute("SELECT v.ai,v.nd,l.id,l.vong FROM dv_ai v JOIN dv_tc_luot l ON l.id=v.luot_id WHERE v.hm_id=? AND v.tt='xong' ORDER BY v.id DESC LIMIT 4", (v['hm_id'],)))):
        ra.append(f"### {D.DOI[k['ai']]['ten']}{': ' + k['nd'] if k['nd'] else ''}\n{D.tach(_bai(db, k))[0][:DAI_TRUOC]}")
    return '\n\n'.join(ra)


def _bai(db, l):
    r = db.execute("SELECT md FROM dv_tc_buoc WHERE luot_id=? AND vong=? AND k='chot'", (l['id'], l['vong'])).fetchone()
    return r[0] if r else ''


def _dan(db, l, k):
    """Phần dặn thêm cho lượt của nhân sự AI, dv_tc_lenh.soan gọi."""
    v = l.get('id') and one(db.execute('SELECT hm_id,dot,ai FROM dv_ai WHERE luot_id=?', (l['id'],)))
    if not v:
        return ''
    if k in L.KIEM:
        return D.DAN_KIEM
    da = [r[0] for r in db.execute("SELECT ai FROM dv_ai WHERE hm_id=? AND dot=? AND tt<>'huy'", (v['hm_id'], v['dot']))]
    return D.dan(v['ai'], da, BUOC_TOI_DA - len(da))


L.DAN_THEM.append(_dan)


# ---------- Lượt đổi trạng thái ----------
def khop(db, lid):
    v = one(db.execute("SELECT * FROM dv_ai WHERE luot_id=? AND tt IN('dang','cho_lai')", (lid,)))
    l = v and one(db.execute('SELECT id,tt,vong FROM dv_tc_luot WHERE id=?', (lid,)))
    if not l or l['tt'] in ('cho_ai', 'dang'):
        return
    if l['tt'] == 'cho_duyet':
        _xong(db, v, l)
    elif l['tt'] == 'hong':
        loi = db.execute("SELECT loi FROM dv_tc_buoc WHERE luot_id=? AND vong=? AND tt='hong' ORDER BY id LIMIT 1", (lid, l['vong'])).fetchone()
        _hong(db, v, loi[0] if loi else 'Lượt bị dừng giữa chừng')
    else:
        _dung(db, v, 'Lượt này vừa bị hủy ở Trợ lý chuyên môn')
    chay(db)


R.SAU_DOI.append(khop)


def _xong(db, v, l):
    """Một bước xong: nhận lời giao tiếp, mở bước sau, hết bước thì nộp cho người duyệt."""
    bai, giao_, can = D.tach(_bai(db, l))
    sua(db, 'dv_ai', v['id'], dict(tt='xong', xong=bay_gio(), can=T.gon(can), loi=''))
    sua(db, 'dv_tc_luot', l['id'], dict(tt='nop'))  # không chờ duyệt ở Trợ lý nữa, người duyệt xem cả hạng mục ở Kế hoạch
    dot = rows(db.execute("SELECT ai,tt FROM dv_ai WHERE hm_id=? AND dot=? AND tt<>'huy'", (v['hm_id'], v['dot'])))
    da, moi = {k['ai'] for k in dot}, []
    for ma, nd in giao_:
        if ma not in da and len(dot) + len(moi) < BUOC_TOI_DA:
            da.add(ma)
            moi.append(f'{D.ten(ma)}: {nd}')
            _them(db, v['hm_id'], ma, nd, v['ai'], v['boi'], v['dot'])
    if moi:
        V.ghi_buoc(db, v['hm_id'], None, f"{D.ten(v['ai'])} giao tiếp", '\n'.join(moi)[:2000])
    sau = one(db.execute("SELECT ai FROM dv_ai WHERE hm_id=? AND tt='hang' ORDER BY id LIMIT 1", (v['hm_id'],)))
    if sau:
        return V._ghi(db, v['hm_id'], dict(ai=sau['ai'], lam_ngoai=D.ten(sau['ai']), vuong='', vuong_luc=''))
    h, luc = one(db.execute('SELECT lan FROM dv_hm WHERE id=?', (v['hm_id'],))), bay_gio()
    V._ghi(db, v['hm_id'], dict(tt=V.HP, lan=h['lan'] + 1, gui_luc=luc, tra='', vuong='', vuong_luc='', hoan='', **V.cap.VE_DAU))
    V.dv_ket_qua.luu(db, v['hm_id'], h['lan'] + 1, None, [dict(loai='chu', nd=bai[:4000], ten=D.DOI[v['ai']]['ten'][:120])] if bai else [])
    V.ghi_buoc(db, v['hm_id'], None, 'Đội AI nộp kết quả', f'{len(dot) + len(moi)} bước đã xong, chờ người duyệt')


def _hong(db, v, loi):
    """Hết trần thì chờ sang ngày, lỗi khác thì tự thử lại vài lần rồi mới báo vướng."""
    tran = 'quá trần' in loi
    if not tran and v['thu'] >= THU_LAI:
        return _dung(db, v, loi)
    sua(db, 'dv_ai', v['id'], dict(tt='cho_lai', loi=loi[:500], **(dict(sau=cong_ngay(hom_nay(), 1) + 'T00:05:00') if tran else dict(sau=_sau(CHO_LAI), thu=v['thu'] + 1))))


def _dung(db, v, loi):
    sua(db, 'dv_ai', v['id'], dict(tt='hong', loi=loi[:500]))
    V._ghi(db, v['hm_id'], dict(vuong=f"{D.ten(v['ai'])} bị dừng: {loi}"[:500], vuong_luc=bay_gio()))
    V.ghi_buoc(db, v['hm_id'], None, 'Nhân sự AI bị dừng', loi)


# ---------- Người duyệt ----------
def _tra(db, h, uid, nd):
    """Người duyệt, khách trả lại hoặc mở lại: người làm gần nhất làm tiếp theo góp ý, được giao tiếp cho đồng đội từ đầu."""
    if not h['ai']:
        return
    lam = [r[0] for r in db.execute("SELECT ai FROM dv_ai WHERE hm_id=? AND tt='xong' ORDER BY id DESC LIMIT 20", (h['id'],))]
    ai = next((m for m in lam if m not in D.SOAT and not D.DOI[m]['truong']), h['ai'])
    _them(db, h['id'], ai, f'Sửa theo góp ý của người duyệt: {nd}'[:1000], '', uid, _dot(db, h['id']) + 1)
    V._ghi(db, h['id'], dict(ai=ai, lam_ngoai=D.ten(ai)))
    chay(db)


V.SAU_TRA.append(_tra)


def _duyet(db, h):
    """Hạng mục được duyệt xong: các bài thành Đạt ở Trợ lý để đem dùng, việc cần người thật mở thành hạng mục riêng."""
    if not h['ai']:
        return
    dot, luc = _dot(db, h['id']), bay_gio()
    ds = rows(db.execute("SELECT luot_id,can,boi FROM dv_ai WHERE hm_id=? AND dot=? AND tt='xong' ORDER BY id", (h['id'], dot)))
    db.execute("UPDATE dv_tc_luot SET tt='dat',xong=?,updated=? WHERE tt='nop' AND id IN(SELECT value FROM json_each(?))", (luc, luc, json.dumps([v['luot_id'] for v in ds])))
    can = list(dict.fromkeys(c for v in ds for c in json.loads(v['can'])))[:40]
    if can and not db.execute('SELECT 1 FROM dv_hm WHERE truoc_id=? AND nhom=? AND bo=0', (h['id'], NHOM_NGUOI)).fetchone():
        boi = ds[-1]['boi'] if db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (ds[-1]['boi'],)).fetchone() else None
        i = V._ghi(db, None, dict(ten=f"Người làm nốt: {h['ten']}"[:160], gd_id=h['gd_id'], nhom=NHOM_NGUOI, mo_ta='Đội AI đã soạn xong phần của mình, kết quả ở hạng mục đứng trước. Còn lại là việc chỉ người thật làm được.', xong_khi='Đã tích hết các việc bên dưới', lam_id=boi, tu=hom_nay(), han=h['han'] if h['han'] > hom_nay() else '', khach_duyet=0, truoc_id=h['id'], boi=boi))
        for c in can:
            chen(db, 'dv_muc', dict(hm_id=i, ten=c))
        V.ghi_buoc(db, i, None, 'Tạo hạng mục', 'Tự tạo khi duyệt kết quả của đội AI')


V.SAU_XONG.append(_duyet)


# ---------- Đọc ----------
def cua_hm(db, hm):
    """Các bước của một hạng mục cho ngăn chi tiết, cũ trước. md: bản chốt, chỉ có khi bước đã xong."""
    ra = rows(db.execute('SELECT v.id,v.dot,v.ai,v.tu_ai,v.nd,v.tt,v.luot_id,v.loi,v.sau,v.can,v.bat,v.xong,l.vong FROM dv_ai v LEFT JOIN dv_tc_luot l ON l.id=v.luot_id WHERE v.hm_id=? ORDER BY v.id DESC LIMIT 30', (hm,)))[::-1]
    for v in ra:
        v |= dict(ten=D.ten(v['ai']), tu=D.ten(v['tu_ai']) if v['tu_ai'] else '', can=json.loads(v['can']), md=D.tach(_bai(db, dict(id=v['luot_id'], vong=v.pop('vong'))))[0] if v['tt'] == 'xong' else '')
    return ra
