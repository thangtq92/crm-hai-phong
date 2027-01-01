"""AI điền giúp phiếu đặt ở Xưởng ấn phẩm: người dùng ghi tên sản phẩm và vài dòng mô tả, AI trả ba phương án cho mọi ô, người dùng sửa rồi mới gửi cho thợ.

Một lần hỏi lấy luôn ba phương án, nên nút Tạo lại đổi phương án ngay, không tốn thêm lần hỏi; hết ba mới hỏi tiếp.
Hỏi bằng AI có khóa của dự án trước (vài chục giây). Chưa có khóa thì nhờ phiên Claude Code đã nối (một, hai phút): việc gợi ý đi chung đường dv_tc_phien.py, mã bắt đầu từ GOC để không lẫn với mã lượt.
Chỉ người hỏi đọc được gợi ý của mình. AI không thấy số liệu dán tay, không được tự nghĩ ra giá, bằng chứng: số lạ ở các ô đó bị bỏ trống."""
import datetime as dt
import hashlib
import json
import logging
import re
import secrets
import threading

from . import core, dv_ap as A, dv_ap_ke_hoach as KH, dv_tc as T, dv_tc_chay as R, dv_tc_cong as C, dv_tc_lenh as L, dv_tc_may, dv_tc_mo, dv_tc_so as S
from .chong_don import ChongDon
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, hom_nay, nhat_ky, one, rows, sua
from .nguon import goi_lich

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_ap_gy(id INTEGER PRIMARY KEY, nguoi INTEGER, loai TEXT NOT NULL, sp TEXT NOT NULL, mo_ta TEXT NOT NULL, vao TEXT NOT NULL DEFAULT '{}', cong TEXT NOT NULL, tt TEXT NOT NULL DEFAULT 'dang', kq TEXT NOT NULL DEFAULT '', loi TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL, xong TEXT NOT NULL DEFAULT '', ma TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS dvapg_nguoi ON dv_ap_gy(nguoi, id);
"""
GOC = R.GOC_GOI_Y  # mã việc gợi ý gửi cho phiên và ghi ở sổ tiền = GOC + id
SO_PA, GIU_NGAY = 3, 90
MOI_NGAY = 200  # lần hỏi của cả dự án trong một ngày
HAN = {'phien': 10}  # phút chờ; AI có khóa thì theo R.TREO
DAI = {'ten': 150, 'de': A.DAI_DE}
DAI_O, DAI_SP, DAI_MT = 2000, 150, 2000
KHONG_DIEN = ('so_lieu',)  # chỉ người dùng đưa số liệu vào
SU_THAT = ('gia', 'bang_chung', 'dinh_nghia')  # ô chỉ được chép từ điều người dùng hoặc bối cảnh đã nói
MAC_NHANH = 'claude-sonnet-5-6'
_CO = re.compile(r'\d[\d.]*\s*[:x×]\s*\d[\d.]*', re.I)  # cỡ ảnh như 4:5, 1080 x 1350 không phải số liệu
_chan = ChongDon(Loi)
HONG = 'AI trả lời chưa đúng dạng. Bấm Tạo lại'


# ---------- Soạn lệnh ----------
def _skill(db, loai):
    s = one(db.execute('SELECT * FROM dv_tc_skill WHERE ma=? AND bat=1', (A.LOAI[loai][1],)))
    if not s:
        raise Loi(f'Thợ {A.LOAI[loai][0].lower()} chưa có trong dự án hoặc đang tắt', 409)
    return s


def _o(s):
    return [o for o in json.loads(s['dau_vao']) if o['k'] not in KHONG_DIEN]


def soan(db, g):
    """Dòng dv_ap_gy -> {ctx, he, nd} như dv_tc_lenh.soan. Tệp nội bộ chưa cho AI đọc thì không vào, cả lệnh đi qua hàm che."""
    s, che, v = _skill(db, g['loai']), L.sach(db), json.loads(g['vao'])
    gui, bo = L.ctx_gui(db, s)
    gui = [c for c in gui if not c['ma'].startswith('xuong-')]  # khuôn dựng là việc của thợ, điền phiếu không cần
    o = '\n'.join(f'- "{i["k"]}": {i["ten"]}{". Bắt buộc có" if i["bat_buoc"] else ""}. {i["goi_y"]}' for i in _o(s))
    he = f"""Bạn giúp người dùng điền phiếu đặt làm {A.LOAI[g['loai']][0].lower()}. Họ chỉ ghi tên sản phẩm và vài dòng mô tả, bạn điền mọi ô để họ xem và sửa. Bạn không làm ấn phẩm đó.

{L.LUAT}

Cách điền:
- Viết {SO_PA} phương án khác hẳn nhau về góc nhìn: khác tình huống của khách, khác ý chính, khác lời mời. Không chỉ đổi chữ.
- "ten": tên ngắn để tìm lại, tối đa 12 chữ. "de": ai xem, họ đang vướng gì, ý duy nhất cần nói, xem xong làm gì. Ba tới năm câu, cụ thể, lời thường.
- Các ô còn lại ngắn, dùng được ngay. Ô không bắt buộc mà chưa đủ thông tin thì để chuỗi rỗng, không viết {L.CAN}.
- Giá, ưu đãi, bằng chứng, số đo, tên khách, link chỉ chép khi có trong <yeu_cau>, <dau_vao> hoặc <boi_canh>. Không có thì để chuỗi rỗng.
- Không hứa kết quả, không khen rỗng.
- Ô đã có trong <dau_vao> là người dùng đã sửa: giữ nguyên ý đó và viết các ô khác cho khớp.

Các ô:
{o}

Chỉ trả về đúng một khối JSON, không thêm chữ nào khác:
{{"phuong_an": [{{"ten": "...", "de": "...", "vao": {{"<mã ô>": "..."}}}}]}}"""
    ten = {i['k']: i['ten'] for i in _o(s)} | {'ten': 'Tên ấn phẩm', 'de': 'Đề bài'}
    nd = [L._the('yeu_cau', f"Sản phẩm: {g['sp']}\n\n{g['mo_ta']}"), L._the('dau_vao', '\n\n'.join(f'## {ten[k]}\n{c}' for k, c in v.get('giu', {}).items() if k in ten))]
    if v.get('tranh'):
        nd.append(L._the('ban_truoc', 'Các hướng đã đưa, lần này viết hướng khác:\n' + '\n'.join('- ' + c for c in v['tranh'])))
    if v.get('khuon'):
        nd.append(L._the('boi_canh', v['khuon'], ' ten="Khuôn đã chọn, phải giữ"'))
    for ten_, ds in v.get('hoc', {}).items():
        nd.append(L._the('boi_canh', '\n'.join('- ' + c for c in ds), f' ten="{ten_}"'))
    return dict(ctx=che(L._boi_canh(gui, len(bo))), he=che(he), nd=che('\n\n'.join(c for c in nd if c)))


def doc_kq(db, g, chu):
    """Chữ AI trả về -> [{ten, de, vao, la}]. Chỉ nhận ô có thật, cắt theo trần; ô sự thật có số không nằm trong nguồn thì bỏ trống. la: số lạ ở các ô khác, để người dùng kiểm."""
    o, ra, n = {i['k'] for i in _o(_skill(db, g['loai']))}, [], L.doc_chu(chu)
    d = next((v for m in list(re.finditer(r'\{', n))[:20] if (v := _thu(n, m.start())) is not None), None)
    sg = soan(db, g | {'vao': T.gon(json.loads(g['vao']) | {'tranh': [], 'hoc': {}})})  # hướng AI đã đưa không phải nguồn, nếu không số bịa lần trước thành thật ở lần sau
    nguon = sg['ctx'] + sg['nd']
    cat = lambda v, dai: v.replace('\0', '').encode('utf-8', 'ignore').decode().strip()[:dai] if isinstance(v, str) else ''  # noqa: E731
    for p in (d or {}).get('phuong_an', [])[:SO_PA]:
        if not isinstance(p, dict) or not isinstance(p.get('vao') or {}, dict):
            continue
        r = {k: cat(p.get(k), m) for k, m in DAI.items()}
        r['vao'] = {k: c for k, v in (p.get('vao') or {}).items() if k in o and (c := cat(v, DAI_O)) and not (k in SU_THAT and dv_tc_may.so_la(c, nguon))}
        r['la'] = dv_tc_may.so_la(_CO.sub(' ', '\n'.join([r['ten'], r['de'], *r['vao'].values()])), nguon)[:6]
        if r['ten'] and len(r['de']) >= 10:
            ra.append(r)
    if not ra:
        raise Loi(HONG)
    return ra


def _thu(s, i):
    try:
        d = json.JSONDecoder().raw_decode(s, i)[0]
    except (ValueError, RecursionError):
        return None
    return d if isinstance(d, dict) and isinstance(d.get('phuong_an'), list) else None


# ---------- Hỏi ----------
def cong(db):
    """(cổng dùng để gợi ý, '') hoặc ('', vì sao chưa có)."""
    if not C.kho_that(db):
        return 'mau', ''
    if c := next((c for c in C.API if not C.san(db, c)), ''):
        return c, ''
    return ('', ly) if (ly := dv_tc_mo.ly_do(db)) else ('phien', '')


def _doc_giu(v, o):
    if not isinstance(v, dict) or set(v) - o:
        raise Loi('Phiếu không khớp với loại ấn phẩm. Mở lại hộp đặt rồi thử lại')
    return {k: c for k, x in v.items() if (c := T.doc_dai(x, 'Ô đã điền', A.DAI_DE))}


def _hoc(x, loai):
    """Điều rút ra từ các đơn trước mà người này được xem: phiếu đã đạt, lý do trả lại, kết quả sau khi dùng."""
    pv = A.pham_vi_hoc(x)
    d = {'Phiếu của các đơn đã đạt, học cách viết': [f'{t}: {de}' for t, de in KH.da_dat(x.db, loai, *pv)], 'Lý do trả lại gần đây, đừng lặp lại': KH.tra_lai(x.db, loai, *pv), 'Kết quả, bài học sau khi dùng': KH.bai_hoc(x.db, loai, *pv)}
    return {k: [' '.join(c.split())[:500] for c in ds] for k, ds in d.items() if ds}


def hoi(x, b):
    """{loai, sp, mo_ta, khuon_id?, giu? {ô: chữ người dùng đã sửa}, tranh? [đề bài đã đưa]} -> {id}"""
    db, loai = x.db, A.doc_loai(b.get('loai'))
    sp, mo_ta = ' '.join(T.doc_dai(b.get('sp'), 'Tên sản phẩm', DAI_SP).split()), T.doc_dai(b.get('mo_ta'), 'Mô tả', DAI_MT)
    if len(sp) < 2:
        raise Loi('Ghi tên sản phẩm')
    s, k, tr = _skill(db, loai), A.khuon(db, loai, b.get('khuon_id')), b.get('tranh') or []
    if not isinstance(tr, list) or len(tr) > 9:
        raise Loi('Danh sách hướng đã đưa không đúng dạng')
    vao = dict(giu=_doc_giu(b.get('giu') or {}, {i['k'] for i in _o(s)} | set(DAI)), tranh=[chuoi(c, 300) for c in tr], khuon=f"{k['ten']}. {k['giu']}" if k else '', hoc=_hoc(x, loai))
    c, ly = cong(db)
    if not c:
        raise Loi(f'Chưa có AI để điền giúp: {ly[0].lower()}{ly[1:]}', 409)
    _chan.qua(f"{x.user['id']}", 'goi_y', [(3600, 30, 'Bạn đã hỏi AI 30 lần trong một giờ. Sửa tay, hoặc chờ thêm rồi hỏi lại')])
    if db.execute('SELECT COUNT(*) FROM dv_ap_gy WHERE luc>=?', (hom_nay(),)).fetchone()[0] >= MOI_NGAY:
        raise Loi(f'Hôm nay cả dự án đã nhờ AI điền {MOI_NGAY} lần. Tự điền, hoặc mai hỏi tiếp', 429)
    db.execute('DELETE FROM dv_ap_gy WHERE luc<?', (cong_ngay(hom_nay(), -GIU_NGAY),))
    g = dict(nguoi=x.user['id'], loai=loai, sp=sp, mo_ta=mo_ta, vao=T.gon(vao), cong=c, luc=bay_gio(), ma=secrets.token_hex(8))
    g['id'] = chen(db, 'dv_ap_gy', g)
    nhat_ky(db, x.user['id'], 'Nhờ AI điền phiếu ấn phẩm', sp)  # trước khi mở luồng: sau đó không còn gì có thể hỏng
    if c == 'mau':
        sua(db, 'dv_ap_gy', g['id'], dict(tt='xong', xong=bay_gio(), kq=T.gon(_mau(s, sp, loai))))
    elif c == 'phien':
        soan(db, g)  # bối cảnh quá dài thì báo ngay, không mở phiên vô ích
        dv_tc_mo.nhip_phu()
        threading.Thread(target=_nen_phien, args=(g['id'], g['ma']), daemon=True, name='ap-goi-y').start()
    else:
        _hoi_api(db, g)
    return dict(id=g['id'])


def _hoi_api(db, g):
    """Giữ chỗ tiền ở sổ dv_tc_goi như một bước của Trợ lý, rồi gọi ở luồng nền."""
    s, c, n = soan(db, g), g['cong'], GOC + g['id']
    m = MAC_NHANH if c == 'claude' else C.model(db, c)
    cao = C.tien(db, c, m, sum(map(len, s.values())) // R.CHU_MOT_TOKEN + 1000, C.RA_TOI_DA)
    if q := R.qua_tran(db, cao, True):
        raise Loi(q, 429)
    so = S.ghi(db, buoc_id=n, luot_id=n, vong=1, cong=c, model=m, usd=cao)
    threading.Thread(target=_nen_api, args=(g['id'], so, c, m, C.khoa(c), s), daemon=True, name='ap-goi-y').start()


def _con(db, i):
    return one(db.execute("SELECT * FROM dv_ap_gy WHERE id=? AND tt='dang'", (i,)))


def _ghi(i, lam):
    """Luồng nền ghi kết quả khi giữ khóa. lam(db) trả các ô cần ghi của dòng gợi ý."""
    with core.LOCK:
        db = core.db()
        try:
            d = lam(db)
            if d and _con(db, i):
                sua(db, 'dv_ap_gy', i, d | dict(xong=bay_gio()))
            db.commit()
        except Exception:  # noqa: BLE001 - luồng nền không được chết lặng
            db.rollback()
            logging.exception('Lưu gợi ý ấn phẩm')
            db.execute("UPDATE dv_ap_gy SET tt='hong',loi='Chưa lưu được gợi ý. Bấm Tạo lại',xong=? WHERE id=? AND tt='dang'", (bay_gio(), i))
            db.commit()


def _nen_api(i, so, c, m, khoa, s):
    with core.LOCK:  # chờ được khóa là lệnh hỏi đã lưu xong; lệnh đó hỏng thì không có dòng sổ, không gọi ra ngoài. Mã gợi ý có thể đã cấp lại cho lần hỏi sau nên phải xét mã sổ
        if not _con(core.db(), i) or not core.db().execute('SELECT 1 FROM dv_tc_goi WHERE id=?', (so,)).fetchone():
            return
    r, loi, mat = None, '', False
    try:
        r = C.hoi(c, m, khoa, s)
        loi = r['loi']
    except C.LoiAI as e:
        loi, mat = e.msg, e.mat
    except Exception:  # noqa: BLE001
        logging.exception('Gợi ý ấn phẩm, cổng %s', c)
        loi, mat = HONG, True

    def luu(db):
        R.chot_tien(db, so, c, m, r, loi, mat)
        return dict(tt='hong', loi=loi) if loi else _xong(db, i, r['chu'])
    _ghi(i, luu)


def _xong(db, i, chu):
    g = _con(db, i)
    try:
        return g and dict(tt='xong', loi='', kq=T.gon(doc_kq(db, g, chu)))
    except Loi as e:
        return dict(tt='hong', loi=e.msg)


def _nen_phien(i, ma):
    with core.LOCK:  # lệnh hỏi bị hoàn lại thì mã gợi ý được cấp lại cho lần hỏi sau: phải đúng mã ngẫu nhiên của lần này mới mở phiên
        g = _con(core.db(), i)
        if not g or g['ma'] != ma:
            return
    try:
        goi_lich.goi(f'Lượt {GOC + i}')
    except goi_lich.ChuaRo:
        pass  # có thể đã mở: chờ tới hạn
    except Loi as e:
        cau = e.msg
        _ghi(i, lambda db: dict(tt='hong', loi=cau))
    except Exception:  # noqa: BLE001
        logging.exception('Gửi việc gợi ý ấn phẩm sang Claude')
        _ghi(i, lambda db: dict(tt='hong', loi='Chưa gửi được sang Claude. Bấm Tạo lại'))


# ---------- Phiên Claude Code lấy và nộp ----------
def _treo(g):
    phut = HAN.get(g['cong'], R.TREO)
    return g['luc'] < (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def _dau(g):
    return hashlib.sha256(f"{g['id']} {g['luc']} {g['vao']}".encode()).hexdigest()[:16]


def viec(db, ma):
    """Một việc gợi ý cho phiên, cùng dạng với bước của lượt; [] khi không còn chờ."""
    g = _con(db, ma - GOC)
    if not g or g['cong'] != 'phien' or _treo(g):
        return []
    try:
        lenh = L.mot_khoi(soan(db, g))
    except Loi:
        return []
    return [dict(id=ma, de='Điền phiếu ấn phẩm', buoc=ma, dau=_dau(g), ten='Điền phiếu', lenh=lenh)]


def nop(db, ma, b):
    g = _con(db, ma - GOC)
    if not g or g['cong'] != 'phien' or _treo(g) or doc_int(b.get('buoc'), 'Mã bước') != ma or b.get('dau') and b['dau'] != _dau(g):
        raise Loi('Không có bước này đang chờ', 404)
    sua(db, 'dv_ap_gy', g['id'], dict(tt='xong', xong=bay_gio(), kq=T.gon(doc_kq(db, g, b.get('ket_qua')))))


# ---------- Đọc ----------
def mot(x):
    """?id= -> {tt: dang|xong|hong, cong, loi, pa: [{ten, de, vao, la}], hoc: số điều rút từ đơn trước}. Chỉ của chính người hỏi."""
    g = one(x.db.execute('SELECT * FROM dv_ap_gy WHERE id=? AND nguoi=?', (doc_int(x.q.get('id'), 'Mã gợi ý'), x.user['id'])))
    if not g:
        raise Loi('Không có gợi ý này', 404)
    if g['tt'] == 'dang' and _treo(g):
        g |= dict(tt='hong', loi='AI chưa trả lời kịp. Bấm Tạo lại, hoặc gửi luôn để thợ tự điền')
    return dict(tt=g['tt'], cong=g['cong'], loi=g['loi'], pa=json.loads(g['kq'] or '[]'), hoc=sum(map(len, json.loads(g['vao']).get('hoc', {}).values())))


def san(x):
    """Cho đầu hộp đặt: {cong, ly_do, gan_day: [{sp, mo_ta}]} năm sản phẩm người này vừa ghi."""
    c, ly = cong(x.db)
    r = rows(x.db.execute('SELECT sp,mo_ta FROM dv_ap_gy WHERE id IN(SELECT MAX(id) FROM dv_ap_gy WHERE nguoi=? GROUP BY sp) ORDER BY id DESC LIMIT 5', (x.user['id'],)))
    return dict(cong=c, ly_do=ly, gan_day=r)


def _mau(s, sp, loai):
    """Gợi ý bịa cho kho mẫu: không gọi AI, để thử được màn."""
    goc = ('khách cũ lâu chưa quay lại', 'khách mới chưa biết bên mình', 'khách đang phân vân giữa hai nơi')
    return [dict(ten=f'{A.LOAI[loai][0]} {sp} (mẫu {i})'[:150], de=f'Người xem là {g}. Ý duy nhất: {sp} giải quyết đúng việc họ đang vướng. Xem xong thì nhắn tin hỏi. Đây là gợi ý mẫu.', vao={o['k']: f'Gợi ý mẫu {i} cho ô {o["ten"]}' for o in _o(s) if o['k'] not in SU_THAT}, la=[]) for i, g in enumerate(goc, 1)]
