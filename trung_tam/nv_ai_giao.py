"""Giao chỗ đang kẹt trong nhóm chat của bốn đội AI cho người thật. Chủ dự án yêu cầu 02/01/2027.

Mười phút một lượt, trong giờ GIO, trừ ngày nghỉ: đo số thật (nv_ai_ca.py), chỗ nào kẹt thì Leader nhắc người phụ trách (nv_ai_phu_trach.py), nhân sự AI chỉ gợi ý cách làm. Bấm Tôi nhận (nv_ai_nhan.py) mới là đã giao.
Mỗi việc luôn có nhiều nhất một người giữ. Chủ hệ thống đổi người, người giữ bị khóa, nghỉ việc, mất quyền, rút khỏi dự án thì lượt kế tiếp việc rời người đó, kể cả khi đã nhận.
Nhóm không ngập tin: số đổi, hết kẹt thì sửa tại chỗ tin đang mở (nv_ai_tin.viet). Cùng người mà kẹt lại trong ngày thì mở lại đúng việc cũ, không chuông, không bắt nhận lại. Tin mới chỉ khi giao lần đầu, chuyển người, tăng gấp đôi; hết suất trong ngày thì gửi riêng cho người được giao.
Chưa có người phụ trách thì mỗi đội mỗi ngày một tin đếm số việc. Không gọi AI. Hỏi dự án, tính giờ làm, gửi chuông đều ở ngoài ghi()."""
import datetime as dt
import json

from . import kd_tu_giao, nen, nv_ai_ca as CA, nv_ai_chat as CHAT, nv_ai_diem as DV, nv_ai_phong as PH, nv_ai_phu_trach as PT, nv_ai_tin as TN, thong_bao
from .nen import bay_gio, chen, ghi, hom_nay, lui_ngay, rows, sua

GIO, NHIP = ('07:30', '21:00'), 600
MO, GAP = 10, 5        # việc đã giao cùng mở trong một nhóm; việc gấp được giao thêm khi đã đủ
MOI = 2                # việc giao mới mỗi lượt, để tin không dồn một lúc
BO = 7                 # ngày không đo được thì thôi theo
SUAT, THEM = 11, 20    # mỗi nhóm một ngày: tin giao ở dòng chính (cùng tin đếm và ba tin điểm việc là 15); việc được thêm tin (chuyển người, tăng gấp đôi)
_luot = {'luc': None}


# ---------- Việc đang mở ----------
def _cu(d, doi, pid, v, n, b, luc):
    """Một việc đang mở, vừa đo được n (cùng khóa): ghi số và sửa tại chỗ tin đang mở. Trả các phòng có tin đổi."""
    from . import trao_doi as T
    do, co_tin = n.get('luc') or luc, v['tin'] or v['tin_rieng']
    dem, ten = n.get('dem', True), b.ten[v['nguoi']]
    if not n['so']:
        if v['tt'] == 'lam':  # số có lúc rớt về 0 một nhịp: chờ lượt sau đo lại
            sua(d, 'ai_ca', v['id'], {'tt': 'soat', 'luc': luc, 'da': n['da']})
            return []
        sua(d, 'ai_ca', v['id'], {'tt': 'xong', 'luc': luc, 'xong': luc, 'do_luc': do})
        so = f", số từ {v['so']} về 0" if dem and not TN.kin(n, b) else ''
        return TN.viet(d, v, cuoi=f'Đã hết kẹt{so}, đo lúc {TN.gio(do)}. ' + (f"{ten} đã nhận việc này lúc {TN.gio(v['nhan'])}." if v['nhan'] else 'Chưa có ai bấm nhận việc này.'), loai=0) if co_tin else []
    sua(d, 'ai_ca', v['id'], {'tt': 'lam', 'xong': '', 'so': n['so'], 'ten': n['ten'], 'da': n['da'], 'cach': n['cach'], 'dich': n['dich'], 'do_luc': do, 'luc': luc})
    lai = v['tt'] == 'xong'  # kẹt lại trong ngày: trả tin về đúng tình trạng trước lúc hết kẹt
    mo_lai = not TN.kin(n, b) and '"kin": 1' in (v['kem'] or '')  # mọi người lại vào được dự án
    if not (v['nguoi'] and co_tin) or not (lai or mo_lai or dem and n['so'] != v['so']):
        return []
    cuoi, loai = TN.tinh_trang(v, b) if lai else (None, None)
    trong = v['nguoi'] in T.nguoi_trong(pid, d)
    goi = f"<@{v['nguoi']}>" if trong else ten
    phong = TN.viet(d, v, dau=(TN.dau_giao(n, b, goi, do, v['truoc']), TN.dau_giao(n, b._replace(mo=None), '', do, v['truoc'])), cuoi=cuoi, loai=loai, mo=TN.duong_nhom(n, b, v['tin_rieng']))
    if dem and v['tin'] and v['moc'] and n['so'] >= 2 * v['moc'] and not TN.kin(n, b) and _con_them(d, doi, v['them']):
        nd = f"{goi}, tăng từ {v['moc']} lên {n['so']}, đo lúc {TN.gio(do)}: {TN.cau(n, b)}."
        if PH.noi(d, pid, v['ma'], nd, v['tin'], chinh=False) or PH.noi(d, pid, CA.TRUONG[doi], nd, v['tin'], chinh=False):
            sua(d, 'ai_ca', v['id'], {'them': hom_nay(), 'moc': n['so']})
            phong.append(pid)
    return phong


def _con_them(d, doi, them):
    """Việc này hôm nay chưa thêm tin nào, và cả đội còn suất thêm."""
    return them != hom_nay() and d.execute('SELECT COUNT(*) FROM ai_ca WHERE doi=? AND them=?', (doi, hom_nay())).fetchone()[0] < THEM


def _roi(d, v, n, chon, duoc, con, b):
    """Người đang giữ phải rời việc: Chủ hệ thống đã đổi hay bỏ người, hoặc người đó không còn làm được. Trả hàm gửi chuông cho người đã nhận, False khi không phải rời.
    n: số vừa đo, None là dự án chưa trả lời; khi đó vẫn kiểm được tài khoản, tư cách thành viên và người đang được chọn."""
    ai, da = v['nguoi'], n['da'] if n else v['da']
    hong = (ai, da) not in con or n and duoc.get((ai, da, n['dich'])) is False
    if not ai or not hong and (da == '?' or chon.get(da) == ai):
        return False
    TN.viet(d, v, cuoi=f'{b.ten[ai]} không còn phụ trách việc này. {TN.CHUA}', loai=0)
    sua(d, 'ai_ca', v['id'], {k: '' for k in ('nhan', 'han', 'ly', 'bao')} | {'nguoi': None, 'truoc': ai})
    if not v['nhan']:
        return lambda: None
    tieu, tin = f"Việc đã chuyển, bạn không cần làm nữa: {TN.cau(v, b._replace(mo=None))}", v['tin_rieng'] or v['tin']
    return lambda: thong_bao.bao('viec_moi', [ai], tieu, 'Chủ hệ thống đã đổi người phụ trách, hoặc bạn không còn mở được màn của việc này.', TN.toi_tin(tin), 'Mở chat', 'Đội AI', khoa=f"ai-ca-roi:{v['id']}.{v['lan']}")


# ---------- Giao ----------
def _chon_moi(ds, dang, ban):
    """Việc giao lượt này: gấp trước, rồi việc của vai chưa có chỗ kẹt nào đang giao. dang: số việc đã giao còn mở. ban: các vai của chúng."""
    xep = sorted(ds, key=lambda v: (-v['gap'], v['ma'] in ban))
    return [v for i, v in enumerate(xep) if dang + i < MO + (GAP if v['gap'] > 0 else 0)][:MOI]


def _gui_rieng(d, doi, i, n, ai, b, do, truoc, cuoi=TN.CHUA, loai=1):
    """Tin riêng của Leader AI cho người được giao, đủ nút. Trả mã tin."""
    from . import trao_doi as T, trao_doi_phong as TP
    truong = CHAT.tai_khoan(d, None)[CA.TRUONG[doi]]
    kem = {'duong': TN.dich(n) or 'chat-nb', 'nut': 'Mở để làm', 'ca': TN.nut(i, ai, loai)}
    return T.ghi_tin(d, TP.phong_rieng(d, truong, ai), truong, TN.dau_giao(n, b._replace(mo=None), '', do, truoc) + '\n' + cuoi, chuyen=json.dumps(kem, ensure_ascii=False))[0]


def _chuong_giao(doi, n, ai, b, do, tin):
    """Chưa gửi ngay: nhiều việc cho một người trong một lượt thì _gui_chuong gộp thành một chuông."""
    return ai, TN.cau(n, b._replace(mo=None)), f'Đo lúc {TN.gio(do)}. {TN.goi_y(n)}', tin, TN.ten_ai(CA.TRUONG[doi])


def _gui_chuong(ds):
    """Gửi sau ghi(). ds: hàm gửi, hoặc gói của _chuong_giao."""
    theo = {}
    for c in ds:
        if callable(c):
            c()
        else:
            theo.setdefault(c[0], []).append(c)
    for ds in theo.values():
        _gui_mot(ds)


def _gui_mot(ds, gop=True):
    """Một chuông cho các việc của cùng một người. gop: còn chuông chưa đọc trỏ vào cùng phòng chat thì dồn vào đó, không thêm dòng."""
    (ai, viec, nd, tin, tu), n = ds[0], len(ds)
    duong = TN.toi_tin(tin)
    thong_bao.bao('viec_moi', [ai], f'{n} việc chờ bạn nhận' if n > 1 else f'Việc chờ bạn nhận: {viec}', '. '.join(c[1] for c in ds[:5]) + (f'. Và {n - 5} việc nữa.' if n > 5 else '.') if n > 1 else nd, duong, 'Mở chat', tu,
                  gop='ai-viec:' + duong.split('&')[0] if gop else '', nhieu='{n} việc chờ bạn nhận', khoa=f'ai-ca-giao:{tin}.{n}', cong=n)


def _giao(d, doi, pid, n, cu, ai, b, luc, han):
    """Ghi việc đã giao cho người ai và nhắn. cu: dòng ai_ca đang mở mà chưa có người, hoặc None. Trả chuông để _gui_chuong gửi SAU ghi()."""
    from . import trao_doi as T, trao_doi_chuong
    do, trong, nay = n.get('luc') or luc, ai in T.nguoi_trong(pid, d), hom_nay()
    if not cu:
        cu = {'id': None, 'tin': None, 'tin_rieng': None, 'them': '', 'truoc': None, 'lan': 0}
    if not cu['lan']:  # tin của bản cũ nhắc nhân sự AI, không có nút: nhắn tin mới
        cu = cu | {'tin': None}
    truoc = cu['truoc'] if cu['truoc'] != ai else None
    o = {'phong': pid, 'da': n['da'], 'ma': n['ma'], 'ten': n['ten'], 'so': n['so'], 'moc': n['so'], 'tt': 'lam', 'luc': luc, 'do_luc': do, 'cach': n['cach'], 'dich': n['dich'], 'nguoi': ai, 'truoc': truoc, 'lan': cu['lan'] + 1, 'han': han, 'nhan': '', 'ly': '', 'bao': '', 'tin_rieng': None, 'them': cu['them']}
    if cu['id']:
        sua(d, 'ai_ca', cu['id'], o)
    i = cu['id'] or chen(d, 'ai_ca', o | {'doi': doi, 'khoa': n['khoa'], 'tu': luc})
    dau, tin, rieng = TN.dau_giao(n, b, f'<@{ai}>' if trong else b.ten[ai], do, truoc), None, None
    if not trong or TN.kin(n, b):
        rieng = _gui_rieng(d, doi, i, n, ai, b, do, truoc)
    mo = TN.duong_nhom(n, b, rieng)
    suat = SUAT - d.execute("""SELECT COUNT(*) FROM tc_tin WHERE phong_id=? AND kieu='tin' AND luc>=? AND goc_id IS NULL AND chuyen LIKE '%"ca": {%'""", (pid, nay)).fetchone()[0]
    if suat > 0 and CHAT.con_lai(d, pid) > 0 and (not cu['tin'] or _con_them(d, doi, cu['them'])):
        if cu['tin']:
            o['them'] = nay
            if truoc:
                TN.viet(d, cu, cuoi=f'Đã chuyển cho {b.ten[ai]}.', loai=0)
        tin = PH.noi(d, pid, CA.TRUONG[doi], dau + '\n' + TN.CHUA, dich=mo['duong'], nut=mo['nut'], ca=TN.nut(i, ai, 1), kin=TN.kin(n, b))
    moi = bool(tin)
    if not moi and cu['tin']:  # hết suất: viết lại tin đang có cho người mới
        TN.viet(d, cu | {'id': i, 'nguoi': ai, 'tin_rieng': None}, (dau, dau), TN.CHUA, 1, ai, mo)
        tin = cu['tin']
    rieng = rieng or (None if tin else _gui_rieng(d, doi, i, n, ai, b, do, truoc))
    sua(d, 'ai_ca', i, {'tin': tin, 'tin_rieng': rieng, 'them': o['them']})
    if moi and trong and not TN.kin(n, b):
        nhom, truong = nen.one(d.execute('SELECT id,kieu,ten,da FROM tc_phong WHERE id=?', (pid,))), CHAT.tai_khoan(d, None)[CA.TRUONG[doi]]
        return lambda: trao_doi_chuong._bao_nhac({'id': truong, 'ten': TN.ten_ai(CA.TRUONG[doi])}, nhom, tin, [ai], '')
    return _chuong_giao(doi, n, ai, b, do, rieng or tin)


def _ngoai_nhom(d, doi, pid, v, n, b, luc):
    """Người đang giữ đã ra khỏi nhóm, hoặc tin nhóm vừa phải che: gửi tin riêng đủ nút. n: số vừa đo, hoặc None khi dự án không trả lời thì lấy lần đo trước ở v. Trả chuông cần gửi, None khi không có tin nào mới."""
    from . import trao_doi as T
    n = n or v | {'luc': v['do_luc'], 'dich': v['dich'] or json.loads(v['kem'] or '{}').get('duong', '')}
    trong = v['nguoi'] in T.nguoi_trong(pid, d)
    if not v['nguoi'] or v['tin_rieng'] or trong and not TN.kin(n, b):
        return None
    (cuoi, loai), do = TN.tinh_trang(v, b), n.get('luc') or luc
    t = _gui_rieng(d, doi, v['id'], n, v['nguoi'], b, do, v['truoc'], cuoi, loai)
    sua(d, 'ai_ca', v['id'], {'tin_rieng': t})
    if TN.kin(n, b):
        TN.viet(d, v | {'tin_rieng': t}, mo=TN.duong_nhom(n, b, t))
    goi = _chuong_giao(doi, n, v['nguoi'], b, do, t)
    return lambda: _gui_mot([goi], False) if loai == 1 and not trong else None  # không dồn: chuông phải trỏ đúng vào tin riêng này


def _dem_chua_nguoi(d, doi, pid, thieu, vuong, b):
    """Một tin mỗi ngày: còn mấy việc chưa có ai phụ trách. Chỉ nêu tên dự án mà mọi người trong nhóm đều vào được, các dự án còn lại gộp một câu."""
    from . import nv_ai_nhom as N, trao_doi as T
    n, m = sum(thieu.values()), sum(vuong.values())
    if not n or CHAT.con_lai(d, pid) <= 0 or not CHAT.mot_lan(d, f'ai_chua_nguoi_{doi}', hom_nay()):
        return False
    ro = [f"{b.da.get(da, 'Một dự án') if da else 'việc chung'} {k}" for da, k in sorted(thieu.items(), key=lambda r: -r[1]) if da in b.mo]
    khac = sum(k for da, k in thieu.items() if da not in b.mo)
    noi = (': ' + ', '.join(ro) + (f', và {khac} việc ở dự án khác' if khac else '')) if ro else ' ở dự án khác'
    chu = N.chu_du_an(d)
    nd = f'{n} việc chưa có người phụ trách{noi}.' + (f' Trong đó {m} việc đã chọn người nhưng người đó chưa mở được màn của việc.' if m else '') + (f' <@{chu}> chọn người giúp.' if chu in T.nguoi_trong(pid, d) else ' Chủ hệ thống chọn người.')
    return bool(PH.noi(d, pid, CA.TRUONG[doi], nd, dich='/admin#' + TN.CHON_NGUOI, nut='Chọn người', chi_chu=True))


# ---------- Một lượt ----------
def mot_luot(doi, cham=True):
    if not PH.nhom(nen.db(), doi):
        return
    ds, luc = CA.do(doi), bay_gio()
    theo, chon = {v['khoa']: v for v in ds}, PT.dang_chon(doi)
    giu = {r[0]: r[1] for r in nen.db().execute("SELECT khoa,nguoi FROM ai_ca WHERE doi=? AND nhe=0 AND (tt IN('lam','soat') OR tt='xong' AND xong>=?) ORDER BY id", (doi, hom_nay()))}
    duoc = PT.duoc({(ai, v['da'], v['dich']) for v in ds if v['so'] for ai in {giu.get(v['khoa']), chon.get(v['da'])} if ai})
    han, chuong, phong, thieu, vuong, la = DV.han(set(chon.values())), [], set(), {}, {}, PT.con_lam()
    with ghi() as d:
        if not (pid := PH.nhom(d, doi)):
            return
        b = TN.boi(d, pid)
        phong |= {pid} if TN.che(d, doi, pid, b) else set()
        mo = rows(d.execute("SELECT c.*,t.chuyen kem FROM ai_ca c LEFT JOIN tc_tin t ON t.id=c.tin WHERE c.doi=? AND c.tt IN('lam','soat') ORDER BY c.id", (doi,)))
        dang_mo = {v['khoa'] for v in mo}
        nghi = {v['khoa']: v for v in rows(d.execute("SELECT c.*,t.chuyen kem FROM ai_ca c LEFT JOIN tc_tin t ON t.id=c.tin WHERE c.doi=? AND c.tt='xong' AND c.nhe=0 AND c.xong>=? AND c.phong=? AND c.nguoi IS NOT NULL AND c.lan>0 ORDER BY c.id", (doi, hom_nay(), pid)))}
        mo += [v for k, v in nghi.items() if k not in dang_mo and theo.get(k, {}).get('so')]  # kẹt lại trong ngày: mở lại đúng việc cũ
        b, con, vao = TN.boi(d, pid, {*(v[k] for v in mo for k in ('nguoi', 'truoc')), *chon.values()}), {}, PT.ho_so(d)
        la = {(i, da) for i in la for da in ('', '?')} | {(i, da) for da, ng in vao.items() for i in ng if i in la}
        for v in mo:
            n = theo.get(v['khoa'])
            if v['nhe']:  # gợi ý chung chung của bản cũ: đóng, không nhắn
                sua(d, 'ai_ca', v['id'], {'tt': 'thoi', 'luc': luc})
                continue
            if v['phong'] != pid or not n and v['luc'] < lui_ngay(BO):  # đội đã đổi nhóm, hoặc lâu không đo được nữa. Thôi theo, không nói là đã hết kẹt
                sua(d, 'ai_ca', v['id'], {'tt': 'thoi', 'luc': luc})
                phong |= set(TN.viet(d, v, cuoi='Thôi theo việc này ở đây.', loai=0))
                continue
            if (not n or n['so']) and (gui := _roi(d, v, n, chon, duoc, la, b)):
                chuong.append(gui)
                phong |= {pid}
                v |= {'nguoi': None, 'truoc': v['nguoi'], 'nhan': '', 'roi': True}
            if n:
                phong |= set(_cu(d, doi, pid, v, n, b, luc))
            if (not n or n['so']) and (gui := _ngoai_nhom(d, doi, pid, v, n, b, luc)):
                chuong.append(gui)
                phong |= {pid}
            if not n or n['so'] or v['tt'] == 'lam':
                con[v['khoa']] = v
        sap, chuyen = [], []
        for n in ds:
            cu, ai = con.get(n['khoa']), chon.get(n['da'])
            if not n['so'] or (cu['nguoi'] if cu else n['gap'] < 0):
                continue
            kq = duoc.get((ai, n['da'], n['dich'])) if ai else False
            if kq:
                (chuyen if cu and cu['truoc'] else sap).append(n)
            elif kq is False:
                thieu[n['da']] = thieu.get(n['da'], 0) + 1
                vuong[n['da']] = vuong.get(n['da'], 0) + bool(ai)
        dang = [v for v in con.values() if v['nguoi']]
        for n in chuyen + _chon_moi(sap, len(dang) + len(chuyen), {v['ma'] for v in dang}):  # việc đang chuyển người không phải chờ suất của việc mới
            chuong.append(_giao(d, doi, pid, n, con.get(n['khoa']), chon[n['da']], b, luc, han[chon[n['da']]]))
            phong |= {pid}
        if _dem_chua_nguoi(d, doi, pid, thieu, vuong, b):
            phong |= {pid}
        PT.ghi_vuong(d, doi, vuong)
        d.execute("DELETE FROM ai_ca WHERE tt IN('xong','thoi') AND luc<?", (lui_ngay(400),))
        phong |= {r[0] for r in d.execute('SELECT t.phong_id FROM ai_ca c JOIN tc_tin t ON t.id=c.tin_rieng WHERE c.doi=? AND c.luc=?', (doi, luc))} if phong else set()
        can = {r[0] for r in d.execute(f"SELECT tk_id FROM tc_tv WHERE ra='' AND phong_id IN({','.join('?' * len(phong))})", list(phong))}
    CHAT.danh_thuc(can)
    _gui_chuong(chuong)
    if cham:
        DV.bao_cham(doi)


def _luot_gop(doi):
    mot_luot(doi, cham=False)


def vong():
    """Gọi mỗi vòng của nv_ai_chat. Chỉ máy chủ thật của nhà mình tự chạy; máy thử và bài kiểm gọi thẳng từng hàm. Chủ nhật, ngày lễ thì nghỉ."""
    if not kd_tu_giao.duoc_chay() or DV.ngay_nghi():
        return
    nay = dt.datetime.now()
    if GIO[0] <= bay_gio()[11:16] < GIO[1] and (not _luot['luc'] or (nay - _luot['luc']).total_seconds() >= NHIP):
        _luot['luc'] = nay
        PH.moi_doi(PH.bao_cach_moi, CA.TRUONG)
        PH.moi_doi(_luot_gop, CA.TRUONG)
        DV.bao_cham()
    DV.diem_viec()
