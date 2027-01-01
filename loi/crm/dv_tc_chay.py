"""Chạy các luồng của một lượt: làm -> kiểm (một, hoặc hai người song song) -> chốt -> CRM tự soi -> chờ người duyệt. Chỉ hàm ở tệp này đổi trạng thái bước.

Mỗi bước gọi AI chạy ở một luồng nền: lệnh soạn sẵn khi còn giữ khóa, gọi mạng không giữ khóa, lưu kết quả thì giữ khóa rồi mở bước kế.
Sổ dv_tc_goi giữ chỗ mức tốn cao nhất lúc gọi, xong thì sửa thành số thật. Mã lần gọi nằm ở bước: kết quả về trễ của lần gọi cũ (đã hủy, đã chạy lại) chỉ ghi tiền, không ghi bài."""
import datetime as dt
import json
import logging
import threading

from . import core, dv_tc as T, dv_tc_cong as C, dv_tc_lenh as L, dv_tc_may, dv_tc_mo
from .core import Loi, bay_gio, chen, hom_nay, one, rows, sua

CHU_MOT_TOKEN = 2  # tiếng Việt có dấu: khoảng 2 chữ cái một token, tính dư để không báo thấp hơn thật
RA_UOC = {'lam': 4000, 'chot': 4500, 'soi': 2500, 'soi_so': 2000, 'soi_loi': 2000}  # token trả lời thường gặp
TREO = 6           # phút: lâu hơn hạn chờ mạng, vượt là máy chủ đã mở lại giữa chừng
VONG_TOI_DA = 10
THU_SAU = (2, 10)   # phút: lỗi tạm thời thì tự thử lại sau từng này, hết danh sách thì chờ người
HEN = '. CRM tự thử lại lúc '
TREO_CAU = 'Luồng này dừng giữa chừng'
HET_KHOA = 'Luồng này dừng giữa chừng. Bấm Chạy lại bước này'


def luong_kiem(so):
    return ['soi_so', 'soi_loi'] if so == 3 else ['soi']


def them_vong(db, l, so, gop_y=''):
    """Mở một vòng với đủ các bước đang chờ."""
    chen(db, 'dv_tc_vong', dict(luot_id=l['id'], so=so, gop_y=gop_y))
    for k in ('lam', *luong_kiem(l['so_luong']), 'chot', 'may'):
        chen(db, 'dv_tc_buoc', dict(luot_id=l['id'], vong=so, k=k, cong='may' if k == 'may' else l['cong_kiem'] if k in L.KIEM else l['cong_lam']))


def cac_buoc(db, l, vong=None):
    return rows(db.execute('SELECT * FROM dv_tc_buoc WHERE luot_id=? AND vong=? ORDER BY id', (l['id'], vong or l['vong'])))


def toi_luot(bs):
    """Các bước đang chờ mà mọi bước trước đã xong."""
    tt = {b['k']: b['tt'] for b in bs}
    kiem = [k for k in tt if k in L.KIEM]
    can = {'lam': [], 'chot': ['lam', *kiem], 'may': ['chot'], **{k: ['lam'] for k in kiem}}
    return [b for b in bs if b['tt'] == 'cho' and all(tt[k] == 'xong' for k in can[b['k']])]


def vong_nay(db, l, bs):
    """Phần dữ liệu của vòng này cho dv_tc_lenh.soan. Người kiểm chỉ nhận bản nháp, xem soan."""
    b = {x['k']: x for x in bs}
    truoc = db.execute("SELECT md FROM dv_tc_buoc WHERE luot_id=? AND vong=? AND k='chot' AND tt='xong'", (l['id'], l['vong'] - 1)).fetchone()
    g = db.execute('SELECT gop_y FROM dv_tc_vong WHERE luot_id=? AND so=?', (l['id'], l['vong'])).fetchone()
    return dict(gop_y=g[0], truoc=truoc[0] if truoc else '', lam=b['lam']['md'], kiem=[(k, json.loads(x['kiem'])) for k, x in b.items() if x['kiem']])


# ---------- Trần chi ----------
GOC_GOI_Y = 900_000_000  # mã lượt từ số này là lần nhờ AI điền phiếu (dv_ap_goi_y), không phải lượt của Trợ lý


def da_dung(db):
    """(số lượt, USD) hôm nay. Gợi ý điền phiếu chỉ tính tiền, không ăn vào số lượt. Một vòng của một lượt tính là một lượt; bước đang chạy tính theo mức cao nhất."""
    r = db.execute('SELECT COUNT(DISTINCT CASE WHEN luot_id<? THEN luot_id*100+vong END),COALESCE(SUM(usd),0) FROM dv_tc_goi WHERE ngay=?', (GOC_GOI_Y, hom_nay())).fetchone()
    return r[0], round(r[1], 4)


def han(db):
    c = T.cai(db)
    lan, usd = da_dung(db)
    return dict(tran_lan=c['tran_lan'], tran_usd=c['tran_usd'], lan=lan, usd=usd, nguong=c['nguong'])


def qua_tran(db, cao, da_tinh=False):
    """Câu báo khi thêm mức cao này là vượt trần, '' là còn chạy được. da_tinh: vòng này đã tính vào số lượt hôm nay."""
    h = han(db)
    if (da_tinh or h['lan'] < h['tran_lan']) and h['usd'] + (cao or 0) <= h['tran_usd']:
        return ''
    s = lambda n: f'{n:.2f}'.replace('.', ',')  # noqa: E731
    return f"Hôm nay đã dùng {h['lan']} lượt, {s(h['usd'])} USD, thêm bước này là quá trần {h['tran_lan']} lượt hoặc {s(h['tran_usd'])} USD mỗi ngày. Mai chạy tiếp, nhờ quản lý nâng trần, hoặc dùng cổng Chép sang AI khác"


def uoc(db, l):
    """Ước chi phí cả vòng đầu. l như một dòng dv_tc_luot (chưa cần lưu). -> {usd, cao, chu, ctx_bo, canh}. usd None: có cổng chưa nhập giá."""
    s = L.soan(db, l, 'lam', {})
    nen = len(s['ctx']) + len(s['he']) + len(s['nd'])
    thuong, cao, thieu = 0, 0, set()
    for k in ('lam', *luong_kiem(l['so_luong']), 'chot'):
        cong = l['cong_kiem'] if k in L.KIEM else l['cong_lam']
        m = C.model(db, cong) if cong in C.API else ''
        vao, them = nen // CHU_MOT_TOKEN + 1000, 0 if k == 'lam' else RA_UOC['lam'] + (2000 if k == 'chot' else 0)
        u, c = C.tien(db, cong, m, vao + them, RA_UOC[k]), C.tien(db, cong, m, vao + (0 if k == 'lam' else C.RA_TOI_DA * (3 if k == 'chot' else 1)), C.RA_TOI_DA)
        if u is None:
            thieu.add(C.TEN[cong])
        else:
            thuong, cao = thuong + u, cao + c
    canh = [f"Chưa nhập giá của {', '.join(sorted(thieu))} nên chưa ước được chi phí"] if thieu else []
    if s['bo']:
        canh.append(f"{len(s['bo'])} tệp nội bộ không gửi cho AI. Chỗ thiếu thông tin sẽ có thẻ {L.CAN}")
    if {l['cong_lam'], l['cong_kiem']} & set(C.API) and (q := qua_tran(db, cao)):
        canh.append(q)
    if l['cong_lam'] == l['cong_kiem']:
        canh.append('Người làm và người kiểm dùng chung một AI. Có AI khác thì chọn cho người kiểm để soi độc lập hơn')
    return dict(usd=None if thieu else round(thuong, 4), cao=None if thieu else round(cao, 4), chu=nen, ctx_bo=s['bo'], canh=canh)


# ---------- Mở bước ----------
def cua_doi(db, lid):
    """Lượt của nhân sự AI nhận hạng mục ở Kế hoạch: dv_ai.py giữ việc thử lại, đếm lượt, xếp hàng."""
    return bool(db.execute('SELECT 1 FROM dv_ai WHERE luot_id=?', (lid,)).fetchone())


def _hong(db, b, loi, tam=False):
    """tam: bên AI bận, mất mạng. Ghi sẵn giờ thử lại để vòng nền làm. Hết tiền, sai khóa, quá trần thì không bao giờ tự thử lại. Lượt của đội AI thì không hẹn ở đây, kẻo một bước bị hai vòng cùng chạy lại."""
    thu, luc = b['thu'], ''
    if tam:
        loi = loi.replace(', CRM tự thử lại sau', '').replace(', thử lại sau ít phút', '')
        if cua_doi(db, b['luot_id']):
            pass
        elif thu < len(THU_SAU):
            luc = _sau(THU_SAU[thu])
            loi, thu = f'{loi}{HEN}{luc[11:16]}', thu + 1
        else:
            loi += f'. Đã tự thử lại {thu} lần, bấm Chạy lại bước này khi bên đó hết bận'
    sua(db, 'dv_tc_buoc', b['id'], dict(tt='hong', loi=loi, xong=bay_gio(), thu=thu, thu_luc=luc))


def _sau(phut):
    return (dt.datetime.now() + dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def _mo(db, l, b, bs):
    """Soạn lệnh, giữ chỗ tiền, giao cho một luồng nền. Không chạy được thì bước hỏng kèm lý do."""
    try:
        if ly := C.san(db, b['cong']):
            raise Loi(ly)
        m, s = C.model(db, b['cong']), L.soan(db, l, b['k'], vong_nay(db, l, bs))
        cao = C.tien(db, b['cong'], m, (len(s['ctx']) + len(s['he']) + len(s['nd'])) // CHU_MOT_TOKEN, C.RA_TOI_DA)
        da = db.execute('SELECT 1 FROM dv_tc_goi WHERE ngay=? AND luot_id=? AND vong=? LIMIT 1', (hom_nay(), l['id'], l['vong'])).fetchone()
        if q := qua_tran(db, cao, bool(da)):
            raise Loi(q)
    except Loi as e:
        return _hong(db, b, e.msg)
    g = chen(db, 'dv_tc_goi', dict(buoc_id=b['id'], luot_id=l['id'], vong=l['vong'], ngay=hom_nay(), cong=b['cong'], model=m, usd=cao, luc=bay_gio()))
    sua(db, 'dv_tc_buoc', b['id'], dict(tt='dang', model=m, bat_dau=bay_gio(), xong='', loi='', goi_id=g))
    threading.Thread(target=_nen, args=(g, b['id'], b['cong'], m, C.khoa(b['cong']), s), daemon=True, name='tro-ly').start()


SAU_DOI = []  # hàm(db, mã lượt) chạy sau mỗi lần một lượt đổi trạng thái, ví dụ dv_ap_ke_hoach.khop


def bao(db, lid):
    for ham in SAU_DOI:
        ham(db, lid)


def tiep(db, lid, gui='can'):
    """Mở mọi bước tới lượt, rồi tính lại trạng thái cả lượt. Gọi khi đang giữ khóa ghi, sau mỗi lần một bước đổi.
    gui: bước cổng phien tới lượt thì 'can' mở phiên nếu chưa có phiên nào đang làm, 'luon' mở phiên mới, '' không mở vì phiên đang ở đây."""
    l = one(db.execute('SELECT * FROM dv_tc_luot WHERE id=?', (lid,)))
    if l['tt'] in ('dat', 'huy', 'nop', 'qua'):
        return
    bs = cac_buoc(db, l)
    for b in toi_luot(bs):
        if b['cong'] in C.API:
            _mo(db, l, b, bs)
        elif b['k'] == 'may':
            _may(db, l, b, bs)
    bs = cac_buoc(db, l)
    if gui and any(b['cong'] == 'phien' for b in toi_luot(bs)):
        dv_tc_mo.mo(db, l, gui == 'luon')
    tt = {b['tt'] for b in bs}
    moi = 'dang' if 'dang' in tt else 'hong' if 'hong' in tt else 'cho_ai' if 'cho' in tt else 'cho_duyet'
    sua(db, 'dv_tc_luot', lid, dict(tt=moi, updated=bay_gio(), **tom(bs), xong=bay_gio() if moi in ('cho_duyet', 'hong') else ''))
    bao(db, lid)


def tom(bs):
    """Điểm lấy người chấm thấp nhất; lệch là một bên cho đạt, một bên không."""
    k = [json.loads(b['kiem']) for b in bs if b['kiem']]
    return dict(diem=min((x['diem'] for x in k), default=None), loi_nang=sum(e['muc'] == 'nang' for x in k for e in x['loi']), lech=int(len({x['dat'] for x in k}) > 1))


def cau_lech(bs):
    k = [(L.TEN[b['k']], json.loads(b['kiem'])) for b in bs if b['kiem']]
    if len({d['dat'] for _, d in k}) < 2:
        return []
    return [f"{t}: {d['diem']} điểm, {'cho đạt' if d['dat'] else 'chưa đạt'}, {sum(e['muc'] == 'nang' for e in d['loi'])} lỗi nặng" for t, d in k] + [f"Lệch nhau {abs(k[0][1]['diem'] - k[1][1]['diem'])} điểm"]


def _may(db, l, b, bs):
    sk = one(db.execute('SELECT * FROM dv_tc_skill WHERE id=?', (l['skill_id'],)))
    m = dv_tc_may.soi(db, l, sk, vong_nay(db, l, bs)['gop_y'], next(x['md'] for x in bs if x['k'] == 'chot'))
    db.execute('UPDATE dv_tc_vong SET may=? WHERE luot_id=? AND so=?', (T.gon(m), l['id'], l['vong']))
    sua(db, 'dv_tc_buoc', b['id'], dict(tt='xong', bat_dau=bay_gio(), xong=bay_gio()))


# ---------- Nhận kết quả ----------
def nhan(db, b, chu):
    """Đọc và lưu kết quả của một bước, dùng chung cho cả bốn cổng. Sai dạng thì ném Loi, không ghi gì."""
    s, d = L.doc_chu(chu), dict(sua_gi='', kiem='')
    if b['k'] in L.KIEM:
        k = L.doc_kiem(s, T.cai(db)['nguong'])
        d |= dict(kiem=T.gon(k), md=k['nhan_xet'])
    elif b['k'] == 'chot':
        d['md'], d['sua_gi'] = L.doc_chot(s)
    else:
        d['md'] = L.doc_lam(s)
    sua(db, 'dv_tc_buoc', b['id'], d | dict(tt='xong', loi='', thu_luc='', xong=bay_gio(), bat_dau=b['bat_dau'] or bay_gio()))


def _nen(g, bid, cong, m, khoa, s):
    """Luồng nền. Chờ được khóa nghĩa là lệnh mở bước đã lưu xong; lệnh đó hỏng thì không có dòng sổ, không gọi ra ngoài."""
    with core.LOCK:
        if not core.db().execute("SELECT 1 FROM dv_tc_goi g JOIN dv_tc_buoc b ON b.id=g.buoc_id AND b.goi_id=g.id AND b.tt='dang' WHERE g.id=?", (g,)).fetchone():
            return
    r, loi, mat, tam = None, '', False, False
    try:
        r = C.hoi(cong, m, khoa, s)
        loi = r['loi']
    except C.LoiAI as e:
        loi, mat, tam = e.msg, e.mat, e.tam
    except Exception:  # noqa: BLE001 - luồng nền không được chết lặng, người dùng phải thấy câu báo
        logging.exception('Trợ lý chuyên môn, cổng %s', cong)
        loi, mat = 'AI trả lời sai dạng nên chưa đọc được. Bấm Chạy lại bước này', True
    with core.LOCK:
        db = core.db()
        try:
            _luu(db, g, bid, cong, m, r, loi, mat, tam)
            db.commit()
        except Exception:  # noqa: BLE001
            db.rollback()
            logging.exception('Lưu kết quả trợ lý chuyên môn')
            db.execute("UPDATE dv_tc_buoc SET tt='hong',loi='Chưa lưu được kết quả. Bấm Chạy lại bước này',xong=? WHERE id=? AND goi_id=?", (bay_gio(), bid, g))
            db.execute("UPDATE dv_tc_luot SET tt='hong' WHERE id=(SELECT luot_id FROM dv_tc_buoc WHERE id=? AND goi_id=? AND tt='hong') AND tt='dang'", (bid, g))
            db.commit()


def chot_tien(db, g, cong, m, r, loi, mat):
    """Gọi xong: thay số giữ chỗ trong sổ bằng số thật. Dùng chung với dv_ap_goi_y."""
    if r:
        usd = r['usd'] if r['usd'] is not None else C.tien(db, cong, m, r['vao'], r['ra'])
        sua(db, 'dv_tc_goi', g, dict(tt='hong' if loi else 'xong', vao=r['vao'], ra=r['ra'], usd=usd))
    else:  # không nhận được trả lời thì có thể vẫn bị tính tiền: giữ mức cao nhất đã giữ chỗ
        sua(db, 'dv_tc_goi', g, dict(tt='hong', **({} if mat else {'usd': 0})))


def _luu(db, g, bid, cong, m, r, loi, mat, tam):
    chot_tien(db, g, cong, m, r, loi, mat)
    b = one(db.execute("SELECT * FROM dv_tc_buoc WHERE id=? AND goi_id=? AND tt='dang'", (bid, g)))
    if not b:
        return
    if not loi:
        try:
            nhan(db, b, r['chu'])
        except Loi as e:
            loi = e.msg
    if loi:
        _hong(db, b, loi, tam)
    tiep(db, b['luot_id'], 'luon')


def don_treo(db, lid=None):
    """Bước chạy quá lâu là máy chủ đã mở lại giữa chừng: cho hỏng, hẹn giờ tự thử lại như lỗi tạm thời."""
    moc = _sau(-TREO)
    ds = rows(db.execute("SELECT * FROM dv_tc_buoc WHERE tt='dang' AND bat_dau<? AND (? IS NULL OR luot_id=?) LIMIT 200", (moc, lid, lid)))
    if ds:
        ma = json.dumps([r['id'] for r in ds])
        db.execute("UPDATE dv_tc_goi SET tt='hong' WHERE tt='dang' AND buoc_id IN(SELECT value FROM json_each(?))", (ma,))
        for b in ds:
            _hong(db, b, TREO_CAU if b['thu'] < len(THU_SAU) else HET_KHOA, b['thu'] < len(THU_SAU))
        for i in {r['luot_id'] for r in ds}:
            tiep(db, i)


def thu_lai(db):
    """Chạy lại các bước tới giờ hẹn. Cùng vòng còn bước hỏng phải chờ người (sai khóa, hết tiền), hay lượt đã xong, đã sang vòng khác, thì bỏ hẹn chứ không gọi thêm."""
    ds = rows(db.execute("""SELECT b.id,b.luot_id,b.tt='hong' AND l.vong=b.vong AND l.tt NOT IN('dat','huy','nop','qua') AND NOT EXISTS(SELECT 1 FROM dv_tc_buoc c WHERE c.luot_id=b.luot_id AND c.vong=b.vong AND c.tt='hong' AND c.thu_luc='') chay
        FROM dv_tc_buoc b JOIN dv_tc_luot l ON l.id=b.luot_id WHERE b.thu_luc<>'' AND b.thu_luc<=? ORDER BY b.thu_luc LIMIT 20""", (bay_gio(),)))
    di, thoi = (json.dumps([r['id'] for r in ds if bool(r['chay']) is c]) for c in (True, False))
    db.execute("UPDATE dv_tc_buoc SET thu_luc='',loi=substr(loi,1,instr(loi||?,?)-1)||'. Bấm Chạy lại bước này' WHERE id IN(SELECT value FROM json_each(?))", (HEN, HEN, thoi))
    db.execute("UPDATE dv_tc_buoc SET tt='cho',thu_luc='' WHERE id IN(SELECT value FROM json_each(?))", (di,))
    for i in {r['luot_id'] for r in ds if r['chay']}:
        tiep(db, i)


def nhip():
    """Vòng nền gọi: dọn bước treo, thử lại bước tới giờ, không cần ai mở màn. Hỏi bằng kết nối đọc trước nên lúc rảnh không giành khóa ghi."""
    with core.doc() as db:
        if not db.execute("SELECT 1 FROM dv_tc_buoc WHERE tt='dang' AND bat_dau<? UNION ALL SELECT 1 FROM dv_tc_buoc WHERE thu_luc<>'' AND thu_luc<=? LIMIT 1", (_sau(-TREO), bay_gio())).fetchone():
            return
    with core.LOCK:
        db = core.db()
        try:
            don_treo(db)
            thu_lai(db)
            db.commit()
        except BaseException:
            db.rollback()
            raise


core.NHIP.append(nhip)
