"""Hạng mục của dự án Dịch vụ hiện thành phiếu giao việc cho người làm. Hạng mục ở dự án là gốc, phiếu là bản chiếu: tên, hạn, người làm, trạng thái luôn theo dự án.
Người làm bấm ở phiếu hay ở dự án đều như nhau: bấm ở phiếu thì dự án kiểm quyền và ghi trước, phiếu theo sau. Dự án đang tắt thì không bấm được, tránh hai nơi lệch nhau.
Ai được giao hạng mục là do quyền "Lập kế hoạch, giao người làm" trong dự án, không theo người quản lý trực tiếp như phiếu thường."""
import logging
import threading

from . import du_an, nen, thong_bao, viec_nguoi, viec_phan_hoi
from .nen import Loi, bay_gio, chen, ghi, one, rows, sua

CHO, LAM, DUYET, XONG = range(4)
NHIP = 60  # giây
LOAT = 3  # một người nhận từ bấy nhiêu việc trong một lượt thì gộp một chuông, không đếm hạn phản hồi từng việc
MOI_LAN = 300  # bằng TOI_DA ở loi/crm/dv_noi_bo.py
SANG_DU_AN = {'xong': 'gui', 'duyet': 'duyet', 'tra': 'tra'}
_khoa = {}


def khoi_tao():
    d = nen.db()
    co = {r['name'] for r in d.execute('PRAGMA table_info(giao_viec)')}
    for cot in ('da_id', 'hm_id'):
        if cot not in co:
            d.execute(f'ALTER TABLE giao_viec ADD COLUMN {cot} INTEGER')
    if 'dv_duyet' not in co:  # ',3,8,': tài khoản duyệt được hạng mục đang chờ. Trống là chưa hỏi dự án
        d.execute("ALTER TABLE giao_viec ADD COLUMN dv_duyet TEXT NOT NULL DEFAULT ''")
    if 'han_goc' not in co:  # hạn trước khi lùi, trống là chưa lùi. Chỉ điểm nhân sự dùng, xem viec_han.py
        d.execute("ALTER TABLE giao_viec ADD COLUMN han_goc TEXT NOT NULL DEFAULT ''")
    d.executescript("""CREATE INDEX IF NOT EXISTS gv_hm ON giao_viec(da_id,hm_id) WHERE hm_id IS NOT NULL;
        CREATE TABLE IF NOT EXISTS dv_dong(du_an_id INTEGER PRIMARY KEY, v INTEGER NOT NULL);""")
    if 'goc' not in {r['name'] for r in d.execute('PRAGMA table_info(dv_dong)')}:  # 1: đã đọc lại một lượt để lấy hạn gốc của việc cũ
        d.execute('ALTER TABLE dv_dong ADD COLUMN goc INTEGER NOT NULL DEFAULT 0')


def dong_bo(ma, ai=None):
    """Kéo các hạng mục vừa đổi về phiếu. ai: tài khoản vừa bấm, để lịch sử ghi đúng người. Gọi lại bao nhiêu lần cũng ra một kết quả."""
    da = du_an.theo_ma(ma)
    with _khoa.setdefault(ma, threading.Lock()):
        r = nen.db().execute('SELECT v,goc FROM dv_dong WHERE du_an_id=?', (da['id'],)).fetchone()
        v, goc = (r[0], r[1]) if r else (0, 0)
        ng = {r[0]: r[1] for r in nen.db().execute('SELECT v.nguoi_id,v.tai_khoan_id FROM thanh_vien v JOIN tai_khoan t ON t.id=v.tai_khoan_id WHERE v.du_an_id=? AND v.nguoi_id IS NOT NULL AND v.mo>0 AND t.hoat_dong=1', (da['id'],))}
        while True:
            kq = du_an.goi(ma, 'GET', f'/noi-bo/dv/doi?v={v}')
            if kq['moi'] < v:  # dữ liệu dự án vừa được khôi phục về bản cũ: đọc lại từ đầu
                v = 0
                continue
            if kq.get('co_goc') and not goc:  # dự án vừa lên bản có gửi hạn gốc: phiếu cũ chưa có, đọc lại từ đầu một lượt
                v, goc = 0, 1
                continue
            bao, moi = [], {}
            with ghi() as d:
                for h in kq['ds']:
                    _mot(d, da, h, ng, [ng[i] for i in kq['duyet'] if i in ng], ai, bao, moi)
                    v = h['v']
                for r in rows(d.execute('SELECT id,hm_id,dv_duyet FROM giao_viec WHERE da_id=? AND hm_id IS NOT NULL AND bo=0 AND tt=?', (da['id'], DUYET))):
                    ai_duyet = ''.join(f'{i},' for i in sorted({ng[i] for i in kq['cho'].get(str(r['hm_id']), ()) if i in ng}))
                    if (ai_duyet := ',' + ai_duyet) != r['dv_duyet']:
                        sua(d, 'giao_viec', r['id'], {'dv_duyet': ai_duyet})
                for i in (i for ds in moi.values() if len(ds) >= LOAT for i, _ in ds):
                    viec_phan_hoi.bo_cho(d, 'phieu', i)
                d.execute('INSERT OR REPLACE INTO dv_dong(du_an_id,v,goc) VALUES(?,?,?)', (da['id'], v, goc))
            for tk, ds in moi.items():
                if len(ds) >= LOAT:
                    ten = ', '.join(t for _, t in ds[:3])
                    bao.append((('viec_moi', [tk], f'Bạn có {len(ds)} việc mới', ten + (f' và {len(ds) - 3} việc khác' if len(ds) > 3 else ''), 'muc-tieu?tab=toi', 'Xem việc', da['ten']), {'khoa': f'viec-loat:{ds[0][0]}'}))
                    bo = {f'viec-moi:{i}' for i, _ in ds}
                    bao = [b for b in bao if b[1].get('khoa') not in bo]
            for b in bao:
                thong_bao.bao(*b[0], **b[1])
            if len(kq['ds']) < MOI_LAN:
                return


def _mot(d, da, h, ng, duyet, boi, bao, moi):
    """Đưa một hạng mục về phiếu. Gọi trong khóa ghi; tin cần báo thêm vào bao, phiếu mới thêm vào moi, gửi sau khi ghi xong."""
    from . import giao_viec as G
    cu = one(d.execute('SELECT * FROM giao_viec WHERE da_id=? AND hm_id=? AND bo=0 ORDER BY id DESC LIMIT 1', (da['id'], h['id'])))
    ai = None if h['bo'] else ng.get(h['lam_id'])
    ten, noi = h['ten'][:120], da['ten']

    def tin(loai, tk, tieu, nd, i=None, **k):
        if tk != boi:
            bao.append(((loai, [tk], tieu, nd, f'muc-tieu?tab=toi&viec={i}' if i else 'muc-tieu?tab=toi', 'Xem việc', noi), k))
    if cu and cu['ai'] != ai:  # đổi người, bỏ hạng mục, hoặc người làm không còn trong dự án. Phần đã xong thì giữ làm thành tích
        if cu['tt'] < XONG:
            sua(d, 'giao_viec', cu['id'], {'bo': 1})
            G._buoc(d, cu['id'], boi, 'bo', 'Hạng mục đã bỏ khỏi kế hoạch' if h['bo'] else 'Đã giao cho người khác')
            viec_phan_hoi.bo_cho(d, 'phieu', cu['id'])
            thong_bao.xong([cu['ai']], khoa=f"viec-moi:{cu['id']}")
            tin('viec_kq', cu['ai'], 'Một việc của bạn đã được hủy' if h['bo'] else 'Một việc của bạn đã chuyển cho người khác', ten)
        cu = None
    if not ai or not cu and h['tt'] >= 2:
        return
    dich = {0: LAM, 1: DUYET}.get(h['tt'], XONG)
    con = [i for i in duyet if i != ai]
    giao = next((i for i in (ng.get(h['duyet_id']), ng.get(h['boi']), *con) if i in con), ai)
    o = {'ten': ten, 'xong_khi': (h['xong_khi'] or 'Người duyệt của dự án đồng ý')[:200], 'mo_ta': (h['mo_ta'] or '')[:2000], 'han': h['han'], 'han_goc': h.get('han_goc') or '', 'giao': giao}
    if not cu:
        tt = CHO if dich == LAM and ai != boi else dich
        i = chen(d, 'giao_viec', o | {'ai': ai, 'tt': tt, 'tao': bay_gio(), 'da_id': da['id'], 'hm_id': h['id'], 'tra': h['tra'] or ''})
        G._buoc(d, i, boi or ng.get(h['boi']), 'giao')
        if tt == CHO:
            moi.setdefault(ai, []).append((i, ten))
            viec_phan_hoi.them(d, 'phieu', i, [ai], boi or giao)
        tin('viec_moi', ai, f"Bạn có việc mới, hạn {G._ngay(h['han'])}", ten, i, khoa=f'viec-moi:{i}')
        return
    i, nho = cu['id'], [t for k, t in (('ten', 'tên việc'), ('xong_khi', 'thế nào là xong'), ('mo_ta', 'mô tả')) if cu[k] != o[k]]
    if cu['han'] != h['han']:
        nho.append(f"hạn {G._ngay(cu['han'])} thành {G._ngay(h['han'])}")
    if nho:
        b = G._buoc(d, i, boi, 'sua', 'Đổi ' + ', '.join(nho))
        if cu['han'] != h['han'] and dich == LAM:
            tin('viec_moi', ai, f"Việc đổi hạn sang {G._ngay(h['han'])}", ten, i, khoa=f'viec-doi:{i}:{b}')
    if dich == LAM and cu['tt'] >= DUYET:
        o |= {'tt': LAM, 'tra': (h['tra'] or '')[:300], 'xong_luc': ''}
        G._buoc(d, i, boi, 'tra', o['tra'])
        tin('viec_kq', ai, 'Việc của bạn bị trả lại', f"{ten}. Cần sửa: {o['tra']}", i)
    elif dich == DUYET and (cu['tt'] != DUYET or cu['lan'] != h['lan']):
        o |= {'tt': DUYET, 'lan': h['lan'], 'xong_luc': ''}
        G._buoc(d, i, boi or ai, 'gui', (h['bao'] or '')[:1000])
        thong_bao.xong([ai], khoa=f'viec-moi:{i}')
    elif dich == XONG and cu['tt'] != XONG:
        o |= {'tt': XONG, 'xong_luc': bay_gio(), 'tra': ''}
        G._buoc(d, i, boi, 'duyet', 'Đang chờ khách duyệt' if h['tt'] == 2 else '')
        thong_bao.xong([ai], khoa=f'viec-moi:{i}')
        tin('viec_kq', ai, 'Việc của bạn đã được duyệt', ten + ('. Đang chờ khách duyệt, khách yêu cầu sửa thì việc mở lại.' if h['tt'] == 2 else ''), i)
    sua(d, 'giao_viec', i, o)


# ---------- Bấm ở phiếu ----------
def buoc(x, v, viec, ly_do, tep):
    """Người ở phiếu bấm Gửi duyệt, Duyệt, Trả lại: dự án kiểm quyền và ghi, rồi kéo về phiếu."""
    da = one(nen.db().execute('SELECT d.ma,t.nguoi_id FROM du_an d LEFT JOIN thanh_vien t ON t.du_an_id=d.id AND t.tai_khoan_id=? AND t.mo=1 WHERE d.id=?', (x.user['id'], v['da_id'])))
    if not da or not da['nguoi_id']:
        raise Loi('Bạn chưa có tên trong dự án này', 403)
    link = next((t['nd'] for t in tep if t['kieu'] == 'link' and len(t['nd']) <= 500), '')
    try:
        du_an.goi(da['ma'], 'POST', '/noi-bo/dv/buoc', {'id': v['hm_id'], 'viec': SANG_DU_AN[viec], 'nguoi': da['nguoi_id'], 'nd': ly_do or ('Kết quả gửi kèm ở phiếu giao việc' if tep and not link else ''), 'link': link})
    finally:  # dự án từ chối vì vừa đổi bước thì phiếu cũng cần kéo lại
        thu(da['ma'], x.user['id'])
    if tep:
        with ghi() as d:
            b = d.execute("SELECT MAX(id) FROM giao_viec_buoc WHERE viec_id=? AND viec='gui'", (v['id'],)).fetchone()[0]
            viec_nguoi.ghi_tep(d, v['id'], tep, x.user['id'], b)
    return {'tt': nen.db().execute('SELECT tt FROM giao_viec WHERE id=?', (v['id'],)).fetchone()[0]}


def duyet_duoc(u, v):
    """Ai có quyền duyệt hạng mục này trong dự án thì duyệt được ở phiếu, không riêng người được ghi tên. Người làm thì không."""
    if v['ai'] == u['id']:  # dự án chỉ có một mình Chủ thì phiếu ghi Chủ là người giao luôn, như trước
        return v['giao'] == u['id'] and u['vai_he_thong'] == 'chu'
    return f",{u['id']}," in v['dv_duyet'] if v['dv_duyet'] else v['giao'] == u['id']


def nut(u, v):
    """Nút của phiếu gắn hạng mục. Sửa, hủy, đổi người thì làm ở dự án."""
    if v['ai'] == u['id'] and v['tt'] < DUYET:
        return ['nhan'] if v['tt'] == CHO else ['xong']
    return ['duyet', 'tra'] if v['tt'] == DUYET and duyet_duoc(u, v) else []


def noi(ds):
    """{id dự án: {ma, ten}} của các phiếu gắn hạng mục."""
    ids = {v['da_id'] for v in ds if v['hm_id']}
    return {r['id']: r for r in rows(nen.db().execute(f"SELECT id,ma,ten FROM du_an WHERE id IN({','.join('?' * len(ids))})", tuple(ids)))} if ids else {}


# ---------- Vòng nền ----------
def thu(ma, ai=None):
    try:
        dong_bo(ma, ai)
    except Loi as e:
        if e.code not in (503, 504):
            logging.warning('Phiếu của dự án %s: %s', ma, e.msg)
    except Exception:  # noqa: BLE001 - lượt sau kéo lại, không làm hỏng việc người dùng vừa bấm
        logging.exception('Phiếu của dự án %s', ma)


def _vong():
    while True:
        nen.nghi(NHIP)
        for r in rows(nen.db().execute('SELECT ma FROM du_an WHERE bat=1')):
            if du_an.loai(r['ma']) == 'dich_vu' and du_an.dang_chay(r['ma']):
                thu(r['ma'])


def chay():
    threading.Thread(target=_vong, daemon=True, name='viec-dv').start()
