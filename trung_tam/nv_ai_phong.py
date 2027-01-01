"""Giao việc liên tục trong nhóm chat của bốn đội AI, và lập nhóm cho Phòng Marketing, Media, Quảng cáo. Chủ dự án yêu cầu 01/01/2027.

Mười phút một lượt, trong giờ GIO: đo số thật (nv_ai_ca.py), chỗ nào mới kẹt thì Leader giao đúng agent, số đổi thì agent báo, hết kẹt thì agent nộp, lượt sau người soát đo lại rồi mới khép. Không gọi AI, không nói điều chưa xảy ra.
Agent không tự bấm duyệt, đăng bài, đổi tiền quảng cáo: tin có nút mở đúng chỗ cho người làm.
Mỗi đội một nhóm, lập đúng một lần. Mời Leader của đội ra khỏi nhóm, hoặc đóng nhóm, là tắt hẳn đội đó."""
import datetime as dt
import json
import logging

from . import kd_tu_giao, nen, nv_ai_ca as CA, nv_ai_chat as CHAT, nv_ai_khoa
from .nen import bay_gio, chen, ghi, hom_nay, lui_ngay, one, rows, sua

TEN = {'mkt': 'HPG - Phòng Marketing', 'media': 'HPG - Phòng Media', 'qc': 'HPG - Phòng Quảng cáo'}
GIO, NHIP = ('07:30', '21:00'), 600
MO, MO_NHE = 10, 3       # việc cùng mở trong một nhóm; trong đó gợi ý hằng ngày
MO_RIENG, NHE_RIENG = {'cn': 26}, {'cn': 15}  # đội Công nghệ 15 người, mỗi người đều phải có phần
GAP = 5                  # việc gấp được giao thêm khi đã đủ MO
MOI = 2                  # việc giao mới mỗi lượt, để tin không dồn một lúc
BO = 7                   # ngày không đo được thì thôi theo
GIUA = ('13:30', '15:30')
_luot = {'luc': None}


def khoi_tao():
    nen.db().executescript("""
-- doi: cn | mkt | media | qc, hoặc yc (việc người giao trong nhóm, nv_ai_nghe.py). tt: lam | soat (chờ đo lại) | xong | thoi (gợi ý qua ngày). tin: tin mở chủ đề
CREATE TABLE IF NOT EXISTS ai_ca(id INTEGER PRIMARY KEY, doi TEXT NOT NULL, phong INTEGER NOT NULL, khoa TEXT NOT NULL, ma TEXT NOT NULL, ten TEXT NOT NULL, so INTEGER NOT NULL DEFAULT 0,
  nhe INTEGER NOT NULL DEFAULT 0, tt TEXT NOT NULL DEFAULT 'lam', tu TEXT NOT NULL, luc TEXT NOT NULL, xong TEXT NOT NULL DEFAULT '', tin INTEGER);
CREATE UNIQUE INDEX IF NOT EXISTS ai_ca_mo ON ai_ca(doi,khoa) WHERE tt IN('lam','soat');
CREATE INDEX IF NOT EXISTS ai_ca_ma ON ai_ca(ma,tu);""")


def nhom(d, doi):
    """Mã nhóm của đội: chưa đóng và Leader của đội còn ở trong. Không thì None."""
    if doi == 'cn':
        return CHAT._nhom(d)
    r = d.execute("""SELECT p.id FROM rieng r JOIN tc_phong p ON p.id=CAST(r.gia_tri AS INTEGER) AND p.kieu='nhom' AND p.an=0 JOIN tc_tv v ON v.phong_id=p.id AND v.ra=''
        JOIN tai_khoan k ON k.id=v.tk_id AND k.ai=? WHERE r.khoa=?""", (CA.TRUONG[doi], 'ai_nhom_' + doi)).fetchone()
    return r and r[0]


def doi_cua(d, pid):
    return next((k for k in CA.TRUONG if nhom(d, k) == pid), None)


def noi(d, pid, ma, nd, goc=None, dich='', nut='Mở để làm'):
    """Một tin của agent. Trả mã tin, None khi agent đã bị mời ra. Trong chủ đề thì hiện thêm ở dòng chính khi hôm nay còn suất."""
    from . import trao_doi as T
    tk = CHAT.tai_khoan(d, None).get(ma)
    if tk not in T.nguoi_trong(pid, d):
        return None
    return T.ghi_tin(d, pid, tk, nd[:1500], goc=goc, ca_nhom=bool(goc) and CHAT.con_lai(d, pid) > 0, chuyen=json.dumps({'duong': dich, 'nut': nut}, ensure_ascii=False) if dich else '')[0]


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
        truong = CA.TRUONG[doi]
        goc = noi(d, pid, truong, '\n'.join([f"Chào mừng <@{chu}>{f', <@{kem}>' if kem else ''} và {len(tk)} nhân sự AI vào nhóm {TEN[doi]}.",
                                             'Trong ngày, chỗ nào có số báo kẹt thì tôi giao ngay cho đúng người, mỗi việc một chủ đề. Xong thì người soát đo lại rồi mới khép.', cach_goi()]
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


CACH_GIAO = 'Nhắc tên một nhân sự AI kèm việc cần làm: việc vào Sổ yêu cầu, có người duyệt là đội nhận. Việc có sẵn trong Kế hoạch của dự án thì giao thẳng ở đó. Hỏi "tới đâu rồi" thì trả lời theo sổ việc.'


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


# ---------- Một lượt giao việc ----------
def _cu(d, doi, pid, v, nay, ten):
    """Một việc đang mở, đo lại thấy nay (việc cùng khóa, so = 0 là hết kẹt). Trả True khi có nhắn."""
    luc, s = bay_gio(), CA.nguoi_soat(doi, v['ma'])
    if nay['so']:
        if v['tt'] == 'soat':
            sua(d, 'ai_ca', v['id'], {'tt': 'lam', 'so': nay['so'], 'ten': nay['ten'], 'luc': luc})
            return noi(d, pid, s, f"Chưa đạt, đo lại vẫn thấy: {nay['ten']}. {ten[v['ma']]} làm tiếp giúp.", v['tin'], nay['dich'])
        if nay['so'] != v['so']:
            sua(d, 'ai_ca', v['id'], {'so': nay['so'], 'ten': nay['ten'], 'luc': luc})
            return noi(d, pid, v['ma'], f"{'Đã giảm' if nay['so'] < v['so'] else 'Tăng thêm'}, từ {v['so']} {'còn' if nay['so'] < v['so'] else 'lên'} {nay['so']}: {nay['ten']}.", v['tin'], nay['dich'])
        return None
    if v['nhe']:
        sua(d, 'ai_ca', v['id'], {'tt': 'xong', 'luc': luc, 'xong': luc})
        return noi(d, pid, v['ma'], 'Đã có việc ghi tên tôi. Tôi khép gợi ý này.' if doi == 'cn' else 'Đã có lượt chạy mới. Tôi khép gợi ý này, bản kết quả vẫn qua người duyệt.', v['tin'])
    if v['tt'] == 'soat':
        sua(d, 'ai_ca', v['id'], {'tt': 'xong', 'luc': luc, 'xong': luc})
        return noi(d, pid, s, 'Đo lại lần nữa vẫn không còn, tôi khép việc.', v['tin'])
    sua(d, 'ai_ca', v['id'], {'tt': 'soat', 'luc': luc})
    return noi(d, pid, v['ma'], f"Số vừa đo không còn chỗ này. {ten[s]} đo lại giúp tôi trước khi khép.", v['tin'])


def _chon_moi(d, doi, ds, mo, con=None):
    """Việc giao thêm lượt này: gấp trước, rồi người đang trống trước người đã có việc. Gợi ý hằng ngày xoay vòng, mỗi việc một ngày một lần.
    con: các vai còn ở trong nhóm. Lọc trước khi cắt MOI, không thì vai đã bị mời ra cứ chiếm suất mà không giao được."""
    cu = {r[0]: r[1] for r in d.execute('SELECT khoa,MAX(tu) FROM ai_ca WHERE doi=? GROUP BY khoa', (doi,))}
    dang, ban, toi_da, toi_nhe = {v['khoa'] for v in mo}, {v['ma'] for v in mo}, MO_RIENG.get(doi, MO), NHE_RIENG.get(doi, MO_NHE)
    ds = [v for v in ds if v['so'] and v['gap'] >= 0 and v['khoa'] not in dang and not (v['nhe'] and cu.get(v['khoa'], '') >= hom_nay()) and (con is None or v['ma'] in con)]
    that = sorted((v for v in ds if not v['nhe']), key=lambda v: -v['gap'])
    nhe = sorted((v for v in ds if v['nhe'] and not (doi == 'cn' and v['ma'] in ban)), key=lambda v: cu.get(v['khoa'], ''))[:max(0, min(1, toi_nhe - sum(v['nhe'] for v in mo)))]
    cho = max(0, toi_da - len(mo))
    gap = [v for v in that if v['gap'] > 0][:max(0, toi_da + GAP - len(mo))][:MOI]
    thuong, ra = [v for v in that if not v['gap']] + nhe, []
    while thuong and len(ra) < min(cho, MOI) - len(gap):
        co = ban | {v['ma'] for v in gap + ra}
        v = next((v for v in thuong if v['ma'] not in co), thuong[0])
        thuong.remove(v)
        ra.append(v)
    return gap + ra


def mot_luot(doi):
    from . import trao_doi as T
    if not nhom(nen.db(), doi):
        return
    ds = CA.do(doi)  # ngoài ghi(): có hỏi sang dự án
    theo, co = {v['khoa']: v for v in ds}, False
    with ghi() as d:
        if not (pid := nhom(d, doi)):
            return
        ten = CHAT.goi_ten(d, pid)
        for v in rows(d.execute("SELECT * FROM ai_ca WHERE doi=? AND tt IN('lam','soat') ORDER BY id", (doi,))):
            if v['phong'] != pid:  # đội đã đổi nhóm: việc mở ở nhóm cũ khép lại, còn kẹt thì giao lại ở nhóm mới
                sua(d, 'ai_ca', v['id'], {'tt': 'thoi', 'luc': bay_gio()})
            elif v['nhe'] and v['tu'] < hom_nay():
                sua(d, 'ai_ca', v['id'], {'tt': 'thoi', 'luc': bay_gio()})
            elif v['khoa'] in theo:
                co = bool(_cu(d, doi, pid, v, theo[v['khoa']], ten)) or co
            elif v['tu'] < lui_ngay(BO):  # lâu không đo được nữa: nhánh đã xóa, dự án đã gỡ. Thôi theo, không nói là xong
                sua(d, 'ai_ca', v['id'], {'tt': 'thoi', 'luc': bay_gio()})
        mo = rows(d.execute("SELECT khoa,ma,nhe FROM ai_ca WHERE doi=? AND tt IN('lam','soat')", (doi,)))
        for v in _chon_moi(d, doi, ds, mo, ten):
            if CHAT.con_lai(d, pid) <= 0 and not v['gap'] or v['ma'] not in ten:
                continue
            tin = noi(d, pid, CA.TRUONG[doi], f"{'Tôi nhận' if v['ma'] == CA.TRUONG[doi] else ten[v['ma']] + (' hôm nay làm' if v['nhe'] else ' nhận việc')}: {CHAT.sach(v['ten'], 300)}.\nCách làm: {v['cach']}.", dich=v['dich'])
            if tin:
                chen(d, 'ai_ca', {'doi': doi, 'phong': pid, **{k: v[k] for k in ('khoa', 'ma', 'ten', 'so', 'nhe')}, 'tu': bay_gio(), 'luc': bay_gio(), 'tin': tin})
                co = True
        d.execute("DELETE FROM ai_ca WHERE tt IN('xong','thoi') AND luc<?", (lui_ngay(400),))
        ai = T.nguoi_trong(pid, d) if co else ()
    CHAT.danh_thuc(ai)


# ---------- Điểm việc sáng, giữa ngày, cuối ngày ----------
def _dong(d, doi, ten):
    gom = {}
    for v in rows(d.execute("SELECT ma,ten,tt FROM ai_ca WHERE doi=? AND tt IN('lam','soat') ORDER BY nhe,id", (doi,))):
        gom.setdefault(v['ma'], []).append(CHAT.sach(v['ten'], 90) + (' (chờ đo lại)' if v['tt'] == 'soat' else ''))
    return [f"{ten[m]}: {'; '.join(t[:2])}{f' và {len(t) - 2} việc nữa' if len(t) > 2 else ''}" for m, t in gom.items() if m in ten]


def diem_viec():
    """Sáng và cuối ngày cho ba đội mới (đội Công nghệ có nv_ai_nhom.dau_ngay, nv_ai_chat.tong_ket); giữa ngày cho cả bốn. Không còn việc nào mở, hôm nay chưa xong việc nào thì không nhắn."""
    from . import nv_ai_nhom as N, trao_doi as T
    gio, nay = bay_gio()[11:16], hom_nay()
    for khoa, tu, den, tua, cac in (('sang', *N.SANG, 'Việc ngày', TEN), ('giua', *GIUA, 'Điểm việc giữa ngày', CA.TRUONG), ('toi', CHAT.TONG_KET, '24:00', 'Tổng kết ngày', TEN)):
        for doi in cac if tu <= gio < den else ():
            if not (pid := nhom(nen.db(), doi)):
                continue
            with ghi() as d:
                dong = _dong(d, doi, CHAT.goi_ten(d, pid))
                xong = d.execute("SELECT COUNT(*) FROM ai_ca WHERE doi=? AND tt='xong' AND xong>=?", (doi, nay)).fetchone()[0]
                if not (dong or xong) or not CHAT.mot_lan(d, f'ai_{khoa}_{doi}', nay):
                    continue
                dau = [f'{tua} {nay[8:10]}/{nay[5:7]}'] + ([f'Hôm nay đã khép {xong} việc.'] if xong else []) + ([f'Còn {len(dong)} người đang giữ việc:'] if dong and khoa == 'toi' else [])
                noi(d, pid, CA.TRUONG[doi], '\n'.join(dau + dong[:N.DONG]))
            T.danh_thuc(T.nguoi_trong(pid))


def viec_cua(d, ma):
    return rows(d.execute("SELECT ten,tt,tu FROM ai_ca WHERE ma=? AND tt IN('lam','soat') ORDER BY nhe,id LIMIT 6", (ma,)))


def _moi_doi(lam, cac):
    for doi in cac:
        try:
            lam(doi)
        except Exception:
            logging.exception('Đội AI: %s chưa chạy được cho đội %s', lam.__name__, doi)


def vong():
    """Gọi mỗi vòng của nv_ai_chat. Chỉ máy chủ thật của nhà mình tự chạy; máy thử và bài kiểm gọi thẳng từng hàm."""
    if not kd_tu_giao.duoc_chay():
        return
    _moi_doi(lap, TEN)
    _moi_doi(vao_them, CA.TRUONG)
    nay = dt.datetime.now()
    if GIO[0] <= bay_gio()[11:16] < GIO[1] and (not _luot['luc'] or (nay - _luot['luc']).total_seconds() >= NHIP):
        _luot['luc'] = nay
        _moi_doi(mot_luot, CA.TRUONG)
    diem_viec()
