"""Báo cáo sáng: mỗi ngày làm việc từ 7:30, mỗi Chủ hệ thống, Giám đốc một báo cáo gồm nhiều nhất 3 việc cần quyết. Phần chọn việc ở bao_sang_chon.py.

Mức mặc định là soạn sẵn: báo cáo nằm ở màn Báo cáo sáng, không gửi gì. Chủ hệ thống bật thì mới có thêm một tin chuông. Chỉ trong CRM, không email, không kênh ngoài.
Tin chuông không ghi số tiền: quyền có thể bị rút sau khi gửi, còn màn thì kiểm lại quyền mỗi lần mở.
Một ngày một người một dòng trong bao_sang (khóa chính), tin chuông có khóa theo ngày, nên khởi động lại hay chạy hai lần cũng không ra báo cáo thứ hai."""
import datetime as dt
import json
import logging
import sqlite3
import threading

from . import bao_sang_chon as chon
from . import nen, thong_bao, tin_du_an, tro_ly
from . import ns_nen as N
from .nen import Loi, ghi, nhat_ky, one, route, rows, so_nguyen

TU, THU_LAI, DEN = '07:30', '07:50', '12:00'  # bắt đầu soạn; dự án chưa trả số thì hỏi lại tới giờ này; sau 12 giờ thì soạn để xem chứ không gửi
MUC = {'tat': 'Tắt', 'soan': 'Soạn sẵn để xem', 'gui': 'Tự gửi vào chuông'}
MAC_DINH = {'muc': 'soan', 'tat_da': []}
DAT, TUAN_DU = 1 / 3, 3  # dưới mức này là chọn việc chưa trúng; một tuần cần ít nhất ngần này ngày có báo cáo mới xét
CHO_MO = 10  # phút: máy chủ vừa mở lại sau THU_LAI thì vẫn chờ các dự án lên đủ, vì báo cáo soạn xong là không đổi nữa
_khoa = threading.Lock()
_dau = {}  # {ngày: lượt soạn đầu tiên của lần chạy này}
SCHEMA = """
-- viec: JSON các việc đã chọn (bao_sang_chon.py). thieu: JSON tên dự án chưa lấy đủ số. gui_luc: lúc gửi chuông. mo_luc: lần đầu người nhận mở
CREATE TABLE IF NOT EXISTS bao_sang(
  ngay TEXT NOT NULL, tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), viec TEXT NOT NULL, thieu TEXT NOT NULL DEFAULT '[]', luc TEXT NOT NULL,
  gui_luc TEXT NOT NULL DEFAULT '', mo_luc TEXT NOT NULL DEFAULT '', PRIMARY KEY(ngay, tai_khoan_id)) WITHOUT ROWID;
-- so: thứ tự của việc trong báo cáo, từ 1. Chỉ ghi khi bấm ngay trong ngày
CREATE TABLE IF NOT EXISTS bao_sang_bam(
  ngay TEXT NOT NULL, tai_khoan_id INTEGER NOT NULL, so INTEGER NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(ngay, tai_khoan_id, so)) WITHOUT ROWID;
"""


def khoi_tao():
    nen.db().executescript(SCHEMA)


def cai():
    r = nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='bao_sang'").fetchone()
    return MAC_DINH | (json.loads(r[0]) if r else {})


# ---------- Ai nhận, hôm nay có làm không ----------
def nguoi_nhan(luc):
    """Id các Chủ hệ thống, Giám đốc phải đi làm hôm nay: đã trừ ngày lễ, ngày nghỉ theo ca, đơn nghỉ được duyệt."""
    ids = thong_bao.vai('chu', 'lanh_dao')
    if not ids or not tin_du_an.di_lam(luc.date().isoformat()):
        return []
    ca = tro_ly.ca_nay(ids, luc)
    return [i for i in ids if ca.get(i, {}).get('co', True)]


def _tai_khoan(ids):
    return rows(nen.db().execute(f"SELECT * FROM tai_khoan WHERE hoat_dong=1 AND id IN({','.join('?' * len(ids))})", ids)) if ids else []


def _da_co(hom):
    return {r['tai_khoan_id']: r for r in rows(nen.db().execute('SELECT * FROM bao_sang WHERE ngay=?', (hom,)))}


def _con_viec(luc):
    """Còn ai chưa có báo cáo, hoặc có mà chưa gửi, để vòng nền khỏi mở luồng vô ích."""
    c, gio = cai(), luc.strftime('%H:%M')
    if c['muc'] == 'tat' or gio < TU:
        return False
    ids = nguoi_nhan(luc)
    co = _da_co(luc.date().isoformat()) if ids else {}
    return any(i not in co or c['muc'] == 'gui' and gio < DEN and not co[i]['gui_luc'] and co[i]['viec'] != '[]' for i in ids)


# ---------- Soạn, gửi ----------
def _con_cho(luc):
    """Dự án chưa trả lời thì còn chờ nữa không: tới THU_LAI, hoặc CHO_MO phút kể từ lượt đầu sau khi máy chủ mở."""
    hom = luc.date().isoformat()
    if hom not in _dau:
        _dau.clear()
        _dau[hom] = luc
    return luc.strftime('%H:%M') < THU_LAI or luc - _dau[hom] < dt.timedelta(minutes=CHO_MO)


def soan(luc, ids, tat):
    """Soạn cho những người chưa có báo cáo hôm nay. Dự án chưa trả đủ số thì để lượt sau, hết giờ chờ (_con_cho) thì soạn luôn và ghi rõ thiếu dự án nào."""
    hom = luc.date().isoformat()
    co = _da_co(hom)
    ds = _tai_khoan([i for i in ids if i not in co])
    if not ds:
        return
    cho, chung = _con_cho(luc), chon.lay_chung([u['id'] for u in ds], hom, tat)
    for u in ds:
        viec, thieu = chon.cua_nguoi(u, hom, chung, tat)
        if thieu and cho:
            continue
        nen.db().execute('INSERT OR IGNORE INTO bao_sang(ngay,tai_khoan_id,viec,thieu,luc) VALUES(?,?,?,?,?)',
                         (hom, u['id'], json.dumps(viec, ensure_ascii=False), json.dumps(thieu, ensure_ascii=False), luc.isoformat(timespec='seconds')))


def gui(luc, ids):
    """Báo chuông cho người có việc cần quyết. Kiểm lại quyền ngay trước khi gửi: vừa bị rút quyền, không còn việc nào được xem thì không gửi."""
    hom, co = luc.date().isoformat(), _da_co(luc.date().isoformat())
    for u in _tai_khoan([i for i in ids if i in co and not co[i]['gui_luc'] and co[i]['viec'] != '[]']):
        c = cai()  # Chủ hệ thống có thể vừa tắt
        if c['muc'] != 'gui':
            return
        con, an = chon.loc(u, json.loads(co[u['id']]['viec']), c['tat_da'])
        if not con or an and _con_cho(luc):
            continue
        khoa = f'bao-sang:{hom}'
        so = thong_bao.bao('bao_sang', [u['id']], f'Báo cáo sáng {chon.ngay_ngan(hom)}: {len(con)} việc cần quyết', 'Mở để xem từng việc, số tiền và chỗ xử lý.', 'bao-sang', 'Mở báo cáo', 'Ban lãnh đạo', khoa=khoa)
        if so or nen.db().execute('SELECT 1 FROM tb_tin WHERE tai_khoan_id=? AND khoa=?', (u['id'], khoa)).fetchone():
            nen.db().execute("UPDATE bao_sang SET gui_luc=? WHERE ngay=? AND tai_khoan_id=? AND gui_luc=''", (luc.isoformat(timespec='seconds'), hom, u['id']))


def lam(luc):
    """Một lượt soạn và gửi. Đang có lượt khác thì thôi."""
    if not _khoa.acquire(blocking=False):
        return
    try:
        c, gio = cai(), luc.strftime('%H:%M')
        if c['muc'] == 'tat' or gio < TU:
            return
        ids = nguoi_nhan(luc)
        soan(luc, ids, c['tat_da'])
        if c['muc'] == 'gui' and gio < DEN:
            gui(luc, ids)
            _nhac_cach_chon(luc)
    finally:
        _khoa.release()


def _nen_lam(luc):
    try:
        lam(luc)
    except Loi as e:  # dữ liệu hay ngày không hợp lệ, đã có câu chữ rõ: ghi một dòng, lượt sau làm lại
        logging.warning('Báo cáo sáng: %s', e)
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        logging.exception('Báo cáo sáng')


def soi():
    """Vòng nền của thong_bao gọi mỗi phút. Hỏi dự án có thể lâu nên làm ở luồng riêng, không giữ vòng chuông."""
    luc = N.gio()
    if not _khoa.locked() and _con_viec(luc):
        threading.Thread(target=_nen_lam, args=(luc,), daemon=True, name='bao-cao-sang').start()


# ---------- Đo: việc đưa ra có được bấm không ----------
def do_bam(hom):
    """Hai tuần trước hôm nay: {dua, bam, tuan: [[đưa, bấm] x 2], yeu}. Chỉ tính báo cáo đã tới tay người nhận (đã gửi hoặc đã mở). yeu: cả hai tuần đều đủ ngày và đều dưới 1 trên 3."""
    nay, tuan, du = dt.date.fromisoformat(hom), [], []
    for i in (14, 7):
        a, b = (nay - dt.timedelta(days=i)).isoformat(), (nay - dt.timedelta(days=i - 7)).isoformat()
        r = nen.db().execute("""SELECT COALESCE(SUM(json_array_length(viec)),0), COUNT(DISTINCT ngay),
              (SELECT COUNT(*) FROM bao_sang_bam m JOIN bao_sang s USING(ngay,tai_khoan_id) WHERE m.ngay>=? AND m.ngay<? AND (s.gui_luc<>'' OR s.mo_luc<>''))
            FROM bao_sang WHERE ngay>=? AND ngay<? AND viec<>'[]' AND (gui_luc<>'' OR mo_luc<>'')""", (a, b, a, b)).fetchone()
        tuan.append([r[0], r[2]])
        du.append(r[1] >= TUAN_DU and r[2] < r[0] * DAT)
    return {'dua': sum(t[0] for t in tuan), 'bam': sum(t[1] for t in tuan), 'tuan': tuan, 'yeu': all(du)}


def _nhac_cach_chon(luc):
    """Hai tuần liền ít người bấm thì báo Chủ hệ thống nên sửa cách chọn việc, hai tuần nhắc nhiều nhất một lần."""
    hom, d = luc.date().isoformat(), nen.db()
    if d.execute("SELECT 1 FROM tb_tin WHERE khoa GLOB 'bao-sang-do:*' AND khoa>?", (f"bao-sang-do:{(luc.date() - dt.timedelta(days=14)).isoformat()}",)).fetchone():
        return
    k = do_bam(hom)
    if k['yeu']:
        thong_bao.bao('bao_sang', thong_bao.vai('chu'), 'Báo cáo sáng ít được bấm, nên sửa cách chọn việc', f"Hai tuần qua đưa ra {k['dua']} việc, chỉ {k['bam']} việc được bấm trong ngày.", 'bao-sang', 'Mở báo cáo', 'Ban lãnh đạo',
                      khoa=f'bao-sang-do:{hom}')


# ---------- Màn ----------
def _dong(uid, hom):
    return one(nen.db().execute('SELECT * FROM bao_sang WHERE ngay=? AND tai_khoan_id=?', (hom, uid)))


def _bam(uid, hom):
    return {r[0] for r in nen.db().execute('SELECT so FROM bao_sang_bam WHERE ngay=? AND tai_khoan_id=?', (hom, uid))}


def _ghi_mo(uid, hom, luc):
    nen.db().execute("UPDATE bao_sang SET mo_luc=? WHERE ngay=? AND tai_khoan_id=? AND mo_luc=''", (luc.isoformat(timespec='seconds'), hom, uid))


def _cai_xem():
    c = cai()
    return {'muc': c['muc'], 'cac_muc': list(MUC.items()), 'du_an': [{'ma': d['ma'], 'ten': d['ten'], 'bat': d['ma'] not in c['tat_da']} for d in chon.cac_du_an()]}


@route('GET', '/tt/api/bao-sang', vai=('lanh_dao',))
def xem(x):
    """Báo cáo hôm nay của chính người gọi, quyền kiểm lại lúc mở. tt: tat | nghi (hôm nay không làm) | cho (chưa soạn xong) | xong."""
    luc, uid, c = N.gio(), x.user['id'], cai()
    hom = luc.date().isoformat()
    r = _dong(uid, hom) if c['muc'] != 'tat' else None
    kq = {'ngay': hom, 'tu': TU, 'tt': 'xong' if r else 'tat' if c['muc'] == 'tat' else 'cho' if uid in nguoi_nhan(luc) else 'nghi', 'luc': '', 'viec': [], 'thieu': [], 'an': 0}
    if r:
        con, kq['an'] = chon.loc(x.user, json.loads(r['viec']), c['tat_da'])
        bam, cua = _bam(uid, hom), set(chon.duoc_xem(x.user, c['tat_da']).values())
        kq |= {'luc': r['luc'], 'thieu': [t for t in json.loads(r['thieu']) if t in cua],
               'viec': [{k: v[k] for k in ('da', 'ten_da', 'cau', 'tien', 'chu', 'duong', 'nut', 'chua_chot')} | {'so': i + 1, 'da_bam': i + 1 in bam} for i, v in con]}
        if con:
            _ghi_mo(uid, hom, luc)
    return kq | ({'cai': _cai_xem(), 'do': do_bam(hom)} if x.la('chu') else {})


@route('POST', '/tt/api/bao-sang/bam', vai=('lanh_dao',))
def bam(x):
    """{ngay, so}: vừa bấm nút của một việc trong báo cáo của chính mình. Chỉ tính khi bấm trong ngày của báo cáo."""
    luc, uid, so = N.gio(), x.user['id'], so_nguyen(x.body.get('so'), 'Việc')
    hom = luc.date().isoformat()
    r = _dong(uid, hom)
    if x.body.get('ngay') != hom or not r or so > len(json.loads(r['viec'])):
        raise Loi('Việc này không còn trong báo cáo hôm nay. Tải lại rồi xem lại', 409)
    _luu_bam(uid, hom, so, luc)


def _luu_bam(uid, hom, so, luc):
    nen.db().execute('INSERT OR IGNORE INTO bao_sang_bam VALUES(?,?,?,?)', (hom, uid, so, luc.isoformat(timespec='seconds')))


@route('POST', '/tt/api/bao-sang/cai', vai=('chu',))
def dat_cai(x):
    """Mỗi lần một việc: {muc: tat|soan|gui} cho cả công ty, hoặc {ma, bat: bool} riêng một dự án. Chỉ Chủ hệ thống."""
    b = x.body
    if 'muc' in b:
        if not isinstance(b['muc'], str) or b['muc'] not in MUC:
            raise Loi('Mức của báo cáo sáng chưa đúng')
        _luu_cai(x.user['id'], {'muc': b['muc']}, MUC[b['muc']])
    else:
        d = next((d for d in chon.cac_du_an() if d['ma'] == b.get('ma')), None)
        if not d or not isinstance(b.get('bat'), bool):
            raise Loi('Chọn dự án và bật hoặc tắt')
        _luu_cai(x.user['id'], {'ma': d['ma'], 'bat': b['bat']}, f"{'Bật' if b['bat'] else 'Tắt'} dự án {d['ten']}")
    return _cai_xem()


def _luu_cai(uid, doi, chu):
    with ghi() as d:
        c = cai()
        if 'muc' in doi:
            c['muc'] = doi['muc']
        else:
            c['tat_da'] = sorted(set(c['tat_da']) - {doi['ma']} | (set() if doi['bat'] else {doi['ma']}))
        d.execute("INSERT OR REPLACE INTO rieng VALUES('bao_sang',?)", (json.dumps(c, ensure_ascii=False),))
        nhat_ky(uid, 'Cài báo cáo sáng', chu)
