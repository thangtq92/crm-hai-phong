"""Nhóm chat của đội AI: lập nhóm, chào người mới, giao việc đầu ngày. Chủ dự án yêu cầu 31/12/2026.

Lập nhóm chạy đúng một lần: tìm nhóm TEN chỉ do Chủ hệ thống làm trưởng và có chủ dự án ở trong, không có thì tạo. Đã tắt nhắn vào nhóm, hoặc đội đang ở nhóm khác, thì để nguyên.
Ai đã ra khỏi nhóm thì không đưa vào lại.
Lời nhắn chỉ dựng từ sổ việc (nv_ai.py), không gọi AI."""
import hashlib
import json

from . import nen, nv_ai_chat as CHAT, so_yeu_cau as S
from .nen import bay_gio, chen, ghi, hom_nay, lui_ngay, rows

TEN, MO, CHAO = 'HPG - Phòng Công Nghệ', 'ai_mo_nhom', 'ai_chao'
MOI_CUNG = 'e29b18e5d7f6c50e'  # người chủ dự án dặn mời cùng: dấu băm hai chữ cuối của tên, vì kho mã công khai
SANG = ('08:15', '11:00')
DONG = 20  # dòng của tin sáng
CON_MO = 14  # ngày: việc im lâu hơn thì không nhắc mỗi sáng


def _gon(s):
    from . import trao_doi as T
    return ' '.join(T.bo_dau(s).split())


def moi_cung(d, tru):
    """Mã của người được mời cùng. Không có, hoặc có hai người trùng tên thì None, không đoán."""
    ds = [r[0] for r in d.execute("SELECT id,ten FROM tai_khoan WHERE hoat_dong=1 AND ai='' AND id<>?", (tru,)) if hashlib.sha256(' '.join(_gon(r[1]).split()[-2:]).encode()).hexdigest()[:16] == MOI_CUNG]
    return ds[0] if len(ds) == 1 else None


def _tim(d, chu, ten=None):
    """Các nhóm mang tên này, trưởng nhóm là Chủ hệ thống và chủ dự án đang ở trong, nhóm dùng gần đây đứng trước. Ai cũng đặt được tên nhóm và phong được trưởng nhóm, nên mọi trưởng nhóm đều phải là Chủ hệ thống."""
    return [r['id'] for r in rows(d.execute("""SELECT p.id,p.ten FROM tc_phong p JOIN tc_tv v ON v.phong_id=p.id AND v.ra='' AND v.tk_id=? WHERE p.kieu='nhom' AND p.an=0 AND p.da=''
        AND EXISTS(SELECT 1 FROM tc_tv t WHERE t.phong_id=p.id AND t.ra='' AND t.truong=1)
        AND NOT EXISTS(SELECT 1 FROM tc_tv t JOIN tai_khoan k ON k.id=t.tk_id WHERE t.phong_id=p.id AND t.ra='' AND t.truong=1 AND NOT(k.hoat_dong=1 AND k.vai_he_thong='chu')) ORDER BY p.cuoi_id DESC,p.id""", (chu,))) if _gon(r['ten']) == _gon(ten or TEN)]


def chu_du_an(d):
    return next((u['id'] for u in rows(d.execute("SELECT id,ten_dang_nhap,vai_he_thong FROM tai_khoan WHERE hoat_dong=1 AND vai_he_thong='chu' ORDER BY id")) if S.duoc_xem(u)), None)


def tao(d, chu, ten, mo_ta):
    """Nhóm mới do Chủ dự án làm trưởng. Gọi trong ghi()."""
    from . import trao_doi as T, trao_doi_phong as TP
    pid = chen(d, 'tc_phong', dict(kieu='nhom', ten=ten, da='', mo_ta=mo_ta, tao_boi=chu, tao=bay_gio(), stt=T.stt(d)))
    TP._them(d, pid, [chu])
    d.execute('UPDATE tc_tv SET truong=1 WHERE phong_id=? AND tk_id=?', (pid, chu))
    return pid


def lap_nhom():
    from . import trao_doi as T, trao_doi_phong as TP
    d = nen.db()
    if d.execute('SELECT 1 FROM rieng WHERE khoa=?', (MO,)).fetchone():
        return
    chu = chu_du_an(d)
    if not chu:
        return
    with ghi() as d:
        if not d.execute('INSERT OR IGNORE INTO rieng VALUES(?,?)', (MO, bay_gio())).rowcount:
            return
        pid = CHAT._nhom(d)
        if not pid and d.execute('SELECT 1 FROM rieng WHERE khoa=?', (CHAT.KHOA,)).fetchone():  # đã tắt, hoặc đội đã bị mời ra
            return
        cu = bool(pid)
        if cu and pid not in _tim(d, chu):  # đội đang ở nhóm khác do Chủ hệ thống chọn
            return
        if not pid:
            ds = _tim(d, chu)
            pid = ds[0] if ds else tao(d, chu, TEN, 'Giao việc, soát việc và báo cáo của Phòng Công nghệ')
        kem = moi_cung(d, chu)
        if kem and not d.execute('SELECT 1 FROM tc_tv WHERE phong_id=? AND tk_id=?', (pid, kem)).fetchone():
            TP._them(d, pid, [kem])
        if not cu:
            CHAT.vao(d, pid)
        kem = kem if kem in T.nguoi_trong(pid, d) else None
        ghi_chao(d, pid)
        _chao_dau(d, pid, chu, kem)
        ai = T.nguoi_trong(pid, d)
    T.danh_thuc(ai)


def _chao_dau(d, pid, chu, kem):
    """Leader dự án AI chào cả nhóm, mỗi agent tự giới thiệu một câu trong chủ đề đó để dòng chính không bị trôi."""
    from . import doi_lap_trinh as DOI, nv_ai, nv_ai_phong as PH, trao_doi as T
    tk = CHAT.tai_khoan(d)
    d.execute("INSERT OR IGNORE INTO rieng VALUES('ai_cach_moi_cn',?)", (bay_gio(),))
    d.execute("INSERT OR IGNORE INTO rieng VALUES('ai_bao_nghe',?)", (bay_gio(),))  # lời chào này đã nói cách gọi
    loi = [f"Chào mừng <@{chu}>{f', <@{kem}>' if kem else ''} và {len(tk) - 1} nhân sự AI vào nhóm {TEN}.",
           'Việc của nhân sự AI, mỗi việc một chủ đề: ai nhận thì báo khi xong, người soát trả lời đạt hay chưa.',
           PH.CACH_NHAC,
           'Sáng có danh sách việc, cuối ngày có tổng kết.',
           f'<@{chu}> giữ hai cổng: duyệt yêu cầu và duyệt đưa lên. ' + PH.cach_goi()]
    if not kem:
        loi.append(f'<@{chu}> bấm Thêm người giúp tôi nhé, tôi chưa tìm được đúng tài khoản của người cần mời cùng.')
    goc = T.ghi_tin(d, pid, tk['truong'], '\n'.join(loi))[0]
    for v in DOI.VAI:
        if v['ma'] != 'truong' and v['ma'] in tk:
            soat = nv_ai.TEN.get(nv_ai.NGUOI_DUYET.get(v['ma'], ''), '')
            T.ghi_tin(d, pid, tk[v['ma']], f"Chào cả nhà, tôi là {v['nguoi']}, phụ trách {v['ten']}. Việc của tôi: {v['viec'][:1].lower()}{v['viec'][1:]}." + (f' {soat} soát việc cho tôi.' if soat else ''), goc=goc)


def _nguoi(d, pid):
    return [r[0] for r in d.execute("SELECT v.tk_id FROM tc_tv v JOIN tai_khoan k ON k.id=v.tk_id AND k.ai='' WHERE v.phong_id=? AND v.ra='' ORDER BY v.vao,v.tk_id", (pid,))]


def _da_chao(d, pid):
    """Mã những người của nhóm này không cần chào nữa. None: chưa có danh sách cho nhóm này."""
    r = d.execute('SELECT gia_tri FROM rieng WHERE khoa=?', (CHAO,)).fetchone()
    o = json.loads(r[0]) if r else {}
    return o['ai'] if o.get('phong') == pid else None


def ghi_chao(d, pid, them=None):
    """Nhớ ai đã được chào. Lần đầu ở một nhóm: mọi người đang có mặt đều coi như đã chào. Gọi trong ghi()."""
    cu = _da_chao(d, pid)
    if cu is None or them:
        d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (CHAO, json.dumps({'phong': pid, 'ai': _nguoi(d, pid) if cu is None else sorted({*cu, *them})})))


def chao_moi():
    """Người mới vào nhóm thì được chào một lần, gọi đúng tên. Mỗi lượt mười người, còn lại để lượt sau."""
    from . import trao_doi as T
    d = nen.db()
    pid = CHAT._nhom(d)
    if not pid or (cu := _da_chao(d, pid)) is not None and set(_nguoi(d, pid)) <= set(cu):
        return
    with ghi() as d:
        cu = _da_chao(d, pid)
        ds = [i for i in _nguoi(d, pid) if i not in cu][:10] if cu is not None else []
        ghi_chao(d, pid, ds)
        if not ds:
            return
        T.ghi_tin(d, pid, CHAT.tai_khoan(d)['truong'], 'Chào mừng ' + ', '.join(f'<@{i}>' for i in ds) + ' vào nhóm. Xem việc đang làm ở từng chủ đề; muốn giao việc thì nhắc tên một nhân sự AI kèm việc cần làm.')
    T.danh_thuc(T.nguoi_trong(pid))


def dau_ngay():
    """Một tin mỗi sáng, do Điều phối gửi: ai làm tiếp việc gì, ai cần soát, việc nào đang vướng, rồi tới chỗ kẹt đã có người nhận hay chưa. Không còn gì thì không nhắn."""
    from . import nv_ai_diem as DV, trao_doi as T
    d, nay = nen.db(), hom_nay()
    if not SANG[0] <= bay_gio()[11:16] < SANG[1] or not (pid := CHAT._nhom(d)):
        return
    with ghi() as d:
        ds = rows(d.execute("SELECT ma,duyet,ten,tt FROM ai_viec WHERE tt<>'xong' AND luc>=? ORDER BY id DESC LIMIT 500", (lui_ngay(CON_MO),)))
        ket = DV.ke(*DV.tinh_trang(d, 'cn', pid))
        if not ds and not ket or not CHAT.mot_lan(d, 'ai_dau_ngay', nay):
            return
        tk, ten, gom = CHAT.tai_khoan(d), CHAT.goi_ten(d, pid), {}
        for v in ds:
            ai, viec = (v['duyet'], 'soát giúp') if v['tt'] == 'duyet' else (v['ma'], 'sửa lại' if v['tt'] == 'tra' else 'gỡ chỗ vướng' if v['tt'] == 'vuong' else 'đang chờ' if v['tt'] == 'cho' else 'làm tiếp')
            if ai in tk:
                gom.setdefault((ai, viec), []).append(CHAT.sach(v['ten'], 80))
        xep = ('gỡ chỗ vướng', 'sửa lại', 'soát giúp', 'làm tiếp', 'đang chờ')
        dong = [f"{ten[ai]} {viec}: {t[0]}{f' và {len(t) - 1} việc nữa' if len(t) > 1 else ''}" for (ai, viec), t in sorted(gom.items(), key=lambda r: (xep.index(r[0][1]), -len(r[1])))]
        if len(dong) > DONG:
            dong[DONG:] = [f'Và {len(dong) - DONG} dòng nữa ở Báo cáo đội AI']
        T.ghi_tin(d, pid, CHAT.nguoi_noi(d, pid), f'Việc ngày {nay[8:10]}/{nay[5:7]}\n' + '\n'.join(dong + ket))
    T.danh_thuc(T.nguoi_trong(pid))
