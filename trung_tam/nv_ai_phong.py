"""Nhóm chat của bốn đội AI: bảng việc ai_ca, lập nhóm cho Phòng Marketing, Media, Quảng cáo, đưa vai mới vào nhóm, gửi một tin của agent. Chủ dự án yêu cầu 01/01/2027.

Giao chỗ đang kẹt cho người thật ở nv_ai_giao.py, người phụ trách ở nv_ai_phu_trach.py.
Mỗi đội một nhóm, lập đúng một lần. Mời Leader của đội ra khỏi nhóm, hoặc đóng nhóm, là tắt hẳn đội đó."""
import json
import logging

from . import kd_tu_giao, nen, nv_ai_ca as CA, nv_ai_chat as CHAT, nv_ai_khoa
from .nen import bay_gio, ghi

TEN = {'mkt': 'HPG - Phòng Marketing', 'media': 'HPG - Phòng Media', 'qc': 'HPG - Phòng Quảng cáo'}
# Cột thêm 02/01/2027, khi việc được giao cho người thật. da: dự án ('' là việc chung, '?' là dòng cũ chưa rõ dự án). nguoi: người được giao, trống là chưa có ai. do_luc: giờ của số đo.
# cach, dich: gợi ý và màn mở ở lần đo gần nhất, để gửi được tin riêng khi dự án không trả lời. truoc: người giữ việc liền trước. lan: lần giao thứ mấy, hạn và chuông tính theo từng lần. moc: số ở tin gần nhất, them: ngày gần nhất việc này được thêm tin.
# han: quá giờ này chưa nhận thì báo Chủ hệ thống. nhan: lúc bấm Tôi nhận. ly: lý do không nhận. bao: lúc đã báo Chủ hệ thống. tin_rieng: tin gửi riêng khi người đó không ở trong nhóm
COT = [(c, "TEXT NOT NULL DEFAULT ''") for c in ('da', 'do_luc', 'han', 'nhan', 'ly', 'bao', 'cach', 'dich')] + [(c, 'INTEGER') for c in ('nguoi', 'tin_rieng', 'truoc')] + [(c, 'INTEGER NOT NULL DEFAULT 0') for c in ('moc', 'lan')] + [('them', "TEXT NOT NULL DEFAULT ''")]


def khoi_tao():
    nen.db().executescript("""
-- doi: cn | mkt | media | qc, hoặc yc (việc người giao trong nhóm, nv_ai_nghe.py). tt: lam | soat (vừa đo thấy hết, chờ đo lại) | xong (hết kẹt) | thoi. ma: agent gợi ý cách làm. tin: tin mở chủ đề. nhe=1: gợi ý chung chung của bản cũ, không sinh nữa
CREATE TABLE IF NOT EXISTS ai_ca(id INTEGER PRIMARY KEY, doi TEXT NOT NULL, phong INTEGER NOT NULL, khoa TEXT NOT NULL, ma TEXT NOT NULL, ten TEXT NOT NULL, so INTEGER NOT NULL DEFAULT 0,
  nhe INTEGER NOT NULL DEFAULT 0, tt TEXT NOT NULL DEFAULT 'lam', tu TEXT NOT NULL, luc TEXT NOT NULL, xong TEXT NOT NULL DEFAULT '', tin INTEGER);
CREATE UNIQUE INDEX IF NOT EXISTS ai_ca_mo ON ai_ca(doi,khoa) WHERE tt IN('lam','soat');
CREATE INDEX IF NOT EXISTS ai_ca_ma ON ai_ca(ma,tu);""")
    d = nen.db()
    co = {r['name'] for r in d.execute('PRAGMA table_info(ai_ca)')}
    if co >= {c for c, _ in COT}:
        return
    with ghi() as d:
        for cot, kieu in COT:
            if cot not in co:
                d.execute(f'ALTER TABLE ai_ca ADD COLUMN {cot} {kieu}')
        if 'da' not in co:
            d.execute("UPDATE ai_ca SET da=CASE WHEN khoa GLOB 'kh:*' THEN '?' ELSE substr(khoa,4,instr(substr(khoa,4),':')-1) END WHERE khoa GLOB 'kh:*' OR khoa GLOB 'da:?*:*' OR khoa GLOB 'qc:?*:*'")


def nhom(d, doi):
    """Mã nhóm của đội: chưa đóng và Leader của đội còn ở trong. Không thì None."""
    if doi == 'cn':
        return CHAT._nhom(d)
    r = d.execute("""SELECT p.id FROM rieng r JOIN tc_phong p ON p.id=CAST(r.gia_tri AS INTEGER) AND p.kieu='nhom' AND p.an=0 JOIN tc_tv v ON v.phong_id=p.id AND v.ra=''
        JOIN tai_khoan k ON k.id=v.tk_id AND k.ai=? WHERE r.khoa=?""", (CA.TRUONG[doi], 'ai_nhom_' + doi)).fetchone()
    return r and r[0]


def doi_cua(d, pid):
    return next((k for k in CA.TRUONG if nhom(d, k) == pid), None)


def noi(d, pid, ma, nd, goc=None, dich='', nut='Mở để làm', ca=None, chinh=True, chi_chu=False, kin=False):
    """Một tin của agent. Trả mã tin, None khi agent đã bị mời ra. Trong chủ đề thì hiện thêm ở dòng chính khi hôm nay còn suất. ca: phần nút Tôi nhận, xem nv_ai_tin.nut. chinh=False: chỉ nằm trong chủ đề. chi_chu: nút chỉ gửi cho Chủ hệ thống (trao_doi.xep_tin). kin: xem nv_ai_tin.duong_nhom."""
    from . import trao_doi as T
    tk = CHAT.tai_khoan(d, None).get(ma)
    if tk not in T.nguoi_trong(pid, d):
        return None
    return T.ghi_tin(d, pid, tk, nd[:1500], goc=goc, ca_nhom=bool(goc) and chinh and CHAT.con_lai(d, pid) > 0, chuyen=json.dumps({'duong': dich, 'nut': nut} | ({'ca': ca} if ca else {}) | ({'chu': 1} if chi_chu else {}) | ({'kin': 1} if kin else {}), ensure_ascii=False) if dich else '')[0]


# ---------- Lập nhóm ----------
def lap(doi):
    """Lập nhóm của một đội rồi chào, đúng một lần. Có sẵn nhóm cùng tên do Chủ hệ thống làm trưởng thì dùng nhóm đó."""
    from . import nv_ai, nv_ai_nhom as N, trao_doi as T, trao_doi_phong as TP
    d, khoa = nen.db(), 'ai_nhom_' + doi
    if d.execute('SELECT 1 FROM rieng WHERE khoa=?', (khoa,)).fetchone() or not (chu := N.chu_du_an(d)):
        return
    with ghi() as d:
        if not d.execute("INSERT OR IGNORE INTO rieng VALUES(?,'0')", (khoa,)).rowcount:
            return
        nv_ai.them_tk(d)
        tk = {m: i for m, i in CHAT.tai_khoan(d, None).items() if CA.VAI.get(m, {}).get('doi') == doi}
        ds = N._tim(d, chu, TEN[doi])
        pid = ds[0] if ds else N.tao(d, chu, TEN[doi], f'Giao việc, soát việc và số hằng ngày của {TEN[doi][6:]}')
        kem = N.moi_cung(d, chu)
        co = {r[0] for r in d.execute('SELECT tk_id FROM tc_tv WHERE phong_id=?', (pid,))}
        them = [i for i in ([kem] if kem else []) + list(tk.values()) if i not in co]
        if them:
            TP._them(d, pid, them)
        d.execute('UPDATE rieng SET gia_tri=? WHERE khoa=?', (str(pid), khoa))
        CHAT.mot_lan(d, 'ai_cach_moi_' + doi, bay_gio())  # lời chào này đã nói cách làm mới
        truong = CA.TRUONG[doi]
        goc = noi(d, pid, truong, '\n'.join([f"Chào mừng <@{chu}>{f', <@{kem}>' if kem else ''} và {len(tk)} nhân sự AI vào nhóm {TEN[doi]}.",
                                             CACH_NHAC, cach_goi()]
                                            + ([] if kem else [f'<@{chu}> bấm Thêm người giúp tôi nhé, tôi chưa tìm được đúng tài khoản của người cần mời cùng.'])))
        for v in CA.DOI[doi].VAI if goc else ():
            if v['ma'] != truong:
                T.ghi_tin(d, pid, tk[v['ma']], f"Chào cả nhà, tôi là {v['nguoi']}, phụ trách {v['ten']}. Việc của tôi: {v['viec'][:1].lower()}{v['viec'][1:]}. {v['khong']}.", goc=goc)
        ai = T.nguoi_trong(pid, d)
    T.danh_thuc(ai)


def vao_them(doi):
    """Vai thêm vào đội sau khi nhóm đã lập: đưa vào nhóm, Leader chào, mỗi người giới thiệu một câu. Ai từng ở nhóm này, kể cả đã bị mời ra, thì không đụng tới."""
    from . import doi_lap_trinh, trao_doi as T, trao_doi_phong as TP
    vai = {v['ma']: v for v in (doi_lap_trinh if doi == 'cn' else CA.DOI[doi]).VAI}

    def thieu(d):
        pid = nhom(d, doi)
        co = {r[0] for r in d.execute('SELECT tk_id FROM tc_tv WHERE phong_id=?', (pid,))} if pid else ()
        return pid, {m: i for m, i in CHAT.tai_khoan(d, None).items() if m in vai and i not in co} if pid else {}
    if not thieu(nen.db())[1]:
        return
    with ghi() as d:
        pid, moi = thieu(d)
        if not moi:
            return
        TP._them(d, pid, list(moi.values()))
        goc = noi(d, pid, CA.TRUONG[doi], f"Đội có thêm {len(moi)} người: {', '.join(f'<@{i}>' for i in moi.values())}.")
        for m in moi:
            v = vai[m]
            T.ghi_tin(d, pid, moi[m], f"Chào cả nhà, tôi là {v['nguoi']}, phụ trách {v['ten']}. Việc của tôi: {v['viec'][:1].lower()}{v['viec'][1:]}. Không làm: {v['khong'].removeprefix('Không ')[:1].lower()}{v['khong'].removeprefix('Không ')[1:]}.", goc=goc)
        ai = T.nguoi_trong(pid, d)
    T.danh_thuc(ai)


CACH_NHAC = 'Trong ngày, chỗ nào có số báo kẹt thì tôi nhắc người phụ trách, mỗi việc một tin, kèm gợi ý cách làm. Người đó bấm Tôi nhận thì mới tính là đã có người làm, không làm được thì bấm Không nhận hoặc Trả lại việc.'
CACH_GIAO = 'Nhắc tên một nhân sự AI kèm việc cần làm: việc vào Sổ yêu cầu, có người duyệt là đội nhận. Hỏi "tới đâu rồi" thì trả lời theo sổ việc.'


def cach_goi():
    """Nói đúng tình trạng lúc này: trò chuyện bằng AI chỉ có khi đã gắn khóa, bật và còn mức tiền."""
    return CACH_GIAO + (' Hỏi câu khác kèm tên thì chúng tôi trả lời bằng AI.' if nv_ai_khoa.san() else ' Phần trò chuyện tự do chưa bật, người duyệt bản bật ở màn Báo cáo đội AI.')


def bao_cach_goi():
    """Nhóm Phòng Công nghệ đã chào từ bản trước, lời chào khi đó nói đội chưa đọc được tin: nói lại một lần."""
    from . import trao_doi as T
    d = nen.db()
    if not (pid := CHAT._nhom(d)) or d.execute("SELECT 1 FROM rieng WHERE khoa='ai_bao_nghe'").fetchone():
        return
    with ghi() as d:
        if d.execute("INSERT OR IGNORE INTO rieng VALUES('ai_bao_nghe',?)", (bay_gio(),)).rowcount:
            noi(d, pid, 'truong', 'Từ hôm nay đội đọc được tin nhắc tên. ' + cach_goi())
    T.danh_thuc(T.nguoi_trong(pid))


def bao_cach_moi(doi):
    """Nhóm lập từ bản trước còn nghe là nhân sự AI giao việc cho nhau: nói cách làm mới đúng một lần. Nhóm mới thì lời chào đã nói."""
    from . import trao_doi as T
    d, khoa = nen.db(), 'ai_cach_moi_' + doi
    if not (pid := nhom(d, doi)) or d.execute('SELECT 1 FROM rieng WHERE khoa=?', (khoa,)).fetchone():
        return
    with ghi() as d:
        if d.execute('INSERT OR IGNORE INTO rieng VALUES(?,?)', (khoa, bay_gio())).rowcount:
            noi(d, pid, CA.TRUONG[doi], 'Từ hôm nay đổi cách nhắc việc. ' + CACH_NHAC + ' Số đổi thì tôi sửa ngay ở tin đó, không nhắn thêm.')
    T.danh_thuc(T.nguoi_trong(pid))


def moi_doi(lam, cac):
    for doi in cac:
        try:
            lam(doi)
        except Exception:
            logging.exception('Đội AI: %s chưa chạy được cho đội %s', lam.__name__, doi)


def vong():
    """Gọi mỗi vòng của nv_ai_chat. Chỉ máy chủ thật của nhà mình tự chạy; máy thử và bài kiểm gọi thẳng từng hàm."""
    if not kd_tu_giao.duoc_chay():
        return
    moi_doi(lap, TEN)
    moi_doi(vao_them, CA.TRUONG)
