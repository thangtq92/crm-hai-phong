"""Nhóm chat của đội AI: lập nhóm, chào người mới, giao việc đầu ngày. Chủ dự án yêu cầu 31/12/2026.

Lập nhóm chạy đúng một lần: tìm nhóm TEN do một Chủ hệ thống làm trưởng và có chủ dự án ở trong, không có thì tạo. Đã tắt nhắn vào nhóm thì thôi.
Lời nhắn chỉ dựng từ sổ việc (nv_ai.py), không gọi AI. Đội chưa đọc được tin người nhắn trong nhóm, lời chào nói rõ điều đó."""
import hashlib
import logging

from . import nen, nv_ai_chat as CHAT, so_yeu_cau as S
from .nen import bay_gio, chen, ghi, hom_nay, lui_ngay, rows

TEN, MO, CHAO = 'HPG - Phòng Công Nghệ', 'ai_mo_nhom', 'ai_chao'
MOI_CUNG = 'e29b18e5d7f6c50e'  # người chủ dự án dặn mời cùng: dấu băm hai chữ cuối của tên, vì kho mã công khai
SANG = ('08:15', '11:00')
CON_MO = 14  # ngày: việc im lâu hơn thì không nhắc mỗi sáng


def _gon(s):
    from . import trao_doi as T
    return ' '.join(T.bo_dau(s).split())


def moi_cung(d, tru):
    """Mã của người được mời cùng. Không có, hoặc có hai người trùng tên thì None, không đoán."""
    ds = [r[0] for r in d.execute("SELECT id,ten FROM tai_khoan WHERE hoat_dong=1 AND ai='' AND id<>?", (tru,)) if hashlib.sha256(' '.join(_gon(r[1]).split()[-2:]).encode()).hexdigest()[:16] == MOI_CUNG]
    return ds[0] if len(ds) == 1 else None


def _tim(d, chu):
    """Các nhóm mang tên này, trưởng nhóm là Chủ hệ thống và chủ dự án đang ở trong. Ai cũng đặt được tên nhóm nên chỉ xét tên là chưa đủ."""
    return [r['id'] for r in rows(d.execute("""SELECT p.id,p.ten FROM tc_phong p JOIN tc_tv v ON v.phong_id=p.id AND v.ra='' AND v.tk_id=? WHERE p.kieu='nhom' AND p.an=0 AND p.da=''
        AND EXISTS(SELECT 1 FROM tc_tv t JOIN tai_khoan k ON k.id=t.tk_id WHERE t.phong_id=p.id AND t.ra='' AND t.truong=1 AND k.hoat_dong=1 AND k.vai_he_thong='chu')""", (chu,))) if _gon(r['ten']) == _gon(TEN)]


def lap_nhom():
    from . import trao_doi as T, trao_doi_phong as TP
    d = nen.db()
    if d.execute('SELECT 1 FROM rieng WHERE khoa=?', (MO,)).fetchone():
        return
    chu = next((u['id'] for u in rows(d.execute("SELECT id,ten_dang_nhap,vai_he_thong FROM tai_khoan WHERE hoat_dong=1 AND vai_he_thong='chu' ORDER BY id")) if S.duoc_xem(u)), None)
    if not chu:
        return
    with ghi() as d:
        if not d.execute('INSERT OR IGNORE INTO rieng VALUES(?,?)', (MO, bay_gio())).rowcount:
            return
        pid = CHAT._nhom(d)
        if not pid and d.execute('SELECT 1 FROM rieng WHERE khoa=?', (CHAT.KHOA,)).fetchone():  # đã tắt, hoặc đội đã bị mời ra
            return
        if not pid:
            ds = _tim(d, chu)
            if len(ds) > 1:
                logging.warning('Đội AI: có %s nhóm cùng tên, chưa biết vào nhóm nào', len(ds))
                return
            pid = ds[0] if ds else chen(d, 'tc_phong', dict(kieu='nhom', ten=TEN, da='', mo_ta='Giao việc, soát việc và báo cáo của Phòng Công nghệ', tao_boi=chu, tao=bay_gio(), stt=T.stt(d)))
            if not ds:
                TP._them(d, pid, [chu])
                d.execute('UPDATE tc_tv SET truong=1 WHERE phong_id=? AND tk_id=?', (pid, chu))
        kem = moi_cung(d, chu)
        if kem and kem not in T.nguoi_trong(pid, d):
            TP._them(d, pid, [kem])
        CHAT.vao(d, pid)
        _chao_dau(d, pid, chu, kem)
        ai = T.nguoi_trong(pid, d)
    T.danh_thuc(ai)


def _chao_dau(d, pid, chu, kem):
    """Trưởng dự án AI chào cả nhóm, mỗi agent tự giới thiệu một câu trong chủ đề đó để dòng chính không bị trôi."""
    from . import doi_lap_trinh as DOI, nv_ai, trao_doi as T
    tk = CHAT.tai_khoan(d)
    loi = [f"Chào mừng <@{chu}>{f', <@{kem}>' if kem else ''} và {len(tk) - 1} nhân sự AI vào nhóm {TEN}.",
           'Mỗi việc một chủ đề: tôi giao, người nhận báo khi xong, người soát trả lời đạt hay chưa. Vướng thì nhắc tên nhau ngay tại đây.',
           'Sáng có danh sách việc, cuối ngày có tổng kết.',
           f'<@{chu}> giữ hai cổng: duyệt yêu cầu và duyệt đưa lên. Chúng tôi chưa đọc được tin nhắn trong nhóm, muốn giao việc thì gửi ở Sổ yêu cầu.']
    if not kem:
        loi.append(f'<@{chu}> bấm Thêm người giúp tôi nhé, tôi chưa tìm được đúng tài khoản của người cần mời cùng.')
    goc = T.ghi_tin(d, pid, tk['truong'], '\n'.join(loi))[0]
    for v in DOI.VAI:
        if v['ma'] != 'truong' and v['ma'] in tk:
            soat = nv_ai.TEN.get(nv_ai.NGUOI_DUYET.get(v['ma'], ''), '')
            T.ghi_tin(d, pid, tk[v['ma']], f"Chào cả nhà, tôi là {v['ten']}. Việc của tôi: {v['viec'][:1].lower()}{v['viec'][1:]}." + (f' {soat} soát việc cho tôi.' if soat else ''), goc=goc)


def chao_moi():
    """Người mới vào nhóm thì được chào một lần, gọi đúng tên."""
    from . import trao_doi as T
    d = nen.db()
    pid = CHAT._nhom(d)
    moc = d.execute('SELECT gia_tri FROM rieng WHERE khoa=?', (CHAO,)).fetchone()
    if not pid or moc and not d.execute("SELECT 1 FROM tc_tv v JOIN tai_khoan k ON k.id=v.tk_id AND k.ai='' WHERE v.phong_id=? AND v.ra='' AND v.vao>?", (pid, moc[0])).fetchone():
        return
    with ghi() as d:
        moc = d.execute('SELECT gia_tri FROM rieng WHERE khoa=?', (CHAO,)).fetchone()
        ds = rows(d.execute("SELECT v.tk_id i,v.vao FROM tc_tv v JOIN tai_khoan k ON k.id=v.tk_id AND k.ai='' WHERE v.phong_id=? AND v.ra='' AND v.vao>? ORDER BY v.vao", (pid, moc[0]))) if moc else []
        d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (CHAO, max((r['vao'] for r in ds), default=moc[0] if moc else bay_gio())))
        if not ds:
            return
        T.ghi_tin(d, pid, CHAT.tai_khoan(d)['truong'], 'Chào mừng ' + ', '.join(f"<@{r['i']}>" for r in ds[:10]) + ' vào nhóm. Xem việc đang làm ở từng chủ đề; muốn giao việc cho đội thì gửi ở Sổ yêu cầu.')
    T.danh_thuc(T.nguoi_trong(pid))


def dau_ngay():
    """Một tin mỗi sáng, do Điều phối gửi: ai làm tiếp việc gì, ai cần soát, việc nào đang vướng. Không còn việc nào thì không nhắn."""
    from . import trao_doi as T
    d, nay = nen.db(), hom_nay()
    if not SANG[0] <= bay_gio()[11:16] < SANG[1] or not (pid := CHAT._nhom(d)):
        return
    with ghi() as d:
        ds = rows(d.execute("SELECT ma,duyet,ten,tt FROM ai_viec WHERE tt<>'xong' AND luc>=? ORDER BY id DESC LIMIT 500", (lui_ngay(CON_MO),)))
        if not ds or not CHAT.mot_lan(d, 'ai_dau_ngay', nay):
            return
        tk, gom = CHAT.tai_khoan(d), {}
        for v in ds:
            ai, viec = (v['duyet'], 'soát giúp') if v['tt'] == 'duyet' else (v['ma'], 'sửa lại' if v['tt'] == 'tra' else 'gỡ chỗ vướng' if v['tt'] == 'vuong' else 'làm tiếp')
            if ai in tk:
                gom.setdefault((ai, viec), []).append(v['ten'])
        xep = ('gỡ chỗ vướng', 'sửa lại', 'soát giúp', 'làm tiếp')
        dong = [f"<@{tk[ai]}> {viec}: {t[0]}{f' và {len(t) - 1} việc nữa' if len(t) > 1 else ''}" for (ai, viec), t in sorted(gom.items(), key=lambda r: (xep.index(r[0][1]), -len(r[1])))]
        T.ghi_tin(d, pid, tk['dieu-phoi'], (f'Việc ngày {nay[8:10]}/{nay[5:7]}\n' + '\n'.join(dong))[:3000])
    T.danh_thuc(T.nguoi_trong(pid))
