"""Giao chỗ đang kẹt trong nhóm chat của bốn đội AI cho người thật. Chủ dự án yêu cầu 02/01/2027.

Mười phút một lượt, trong giờ GIO: đo số thật (nv_ai_ca.py), chỗ nào kẹt thì Leader nhắc người phụ trách (nv_ai_phu_trach.py), nhân sự AI chỉ gợi ý cách làm. Bấm Tôi nhận (nv_ai_nhan.py) mới là đã giao.
Chưa có người phụ trách thì không giao từng việc, mỗi đội mỗi ngày một tin đếm số việc. Số về 0 hai lượt liền thì ghi Đã hết kẹt, không khẳng định ai làm, không tính công cho nhân sự AI.
Không gọi AI. Hỏi dự án, tính giờ làm, gửi chuông đều ở ngoài ghi()."""
import collections
import datetime as dt
import json

from . import kd_tu_giao, nen, nv_ai_ca as CA, nv_ai_chat as CHAT, nv_ai_phong as PH, nv_ai_phu_trach as PT, thong_bao
from .nen import bay_gio, chen, ghi, hom_nay, lui_ngay, rows, sua

GIO, NHIP = ('07:30', '21:00'), 600
HAN_NHAN = 120  # phút giờ làm của người được giao: quá chừng này chưa nhận thì báo Chủ hệ thống
MO, GAP = 10, 5  # việc đã giao cùng mở trong một nhóm; việc gấp được giao thêm khi đã đủ
MOI = 2          # việc giao mới mỗi lượt, để tin không dồn một lúc
BO = 7           # ngày không đo được thì thôi theo
GIUA = ('13:30', '15:30')
DONG = 5         # việc kể tên trong một tin điểm việc, mỗi loại
CHUA, CHON_NGUOI = 'Chưa ai nhận.', 'phong-lap-trinh?the=doi-bc&khoi=phu-trach'
MO_VIEC = "tt IN('lam','soat') AND nhe=0"
_luot = {'luc': None}
# Bối cảnh của nhóm sẽ đọc tin. da: {mã dự án: tên}. mo: các dự án nói số được, None là nói được hết (tin riêng cho người vào được dự án). ten: {tài khoản: tên}
Boi = collections.namedtuple('Boi', 'da mo ten')


# ---------- Câu chữ ----------
def ten_ai(ma):
    return CA.VAI[ma]['nguoi'] if ma in CA.VAI else CHAT.ten_agent(ma)


def gio(luc, so=''):
    """Giờ phút; khác ngày với mốc so thì thêm ngày."""
    return luc[11:16] + ('' if luc[:10] == (so or bay_gio())[:10] else f' ngày {luc[8:10]}/{luc[5:7]}')


def boi(d, pid, nguoi=()):
    """Boi của một nhóm. Có người trong nhóm không vào được dự án thì không nói số của dự án đó; Chủ hệ thống vốn xem được số của mọi dự án."""
    ds = d.execute("""SELECT d.ma,d.ten,EXISTS(SELECT 1 FROM tc_tv v JOIN tai_khoan k ON k.id=v.tk_id AND k.ai='' AND k.hoat_dong=1 AND k.vai_he_thong<>'chu' WHERE v.phong_id=? AND v.ra=''
        AND NOT EXISTS(SELECT 1 FROM thanh_vien t WHERE t.tai_khoan_id=k.id AND t.du_an_id=d.id AND t.mo=1 AND t.nguoi_id IS NOT NULL)) FROM du_an d""", (pid,)).fetchall()
    return Boi({r[0]: r[1] for r in ds}, {'', *(r[0] for r in ds if not r[2])}, _ten(nguoi))


def _ten(ids):
    from . import trao_doi as T
    return collections.defaultdict(lambda: 'Người đã xóa', {i: CHAT.sach(t, 60) for i, t in T.ten_nguoi({i for i in ids if i}).items()})


def _kin(v, b):
    return b.mo is not None and v['da'] not in b.mo


def cau(v, b, dai=160):
    """Tên việc kèm tên dự án, bỏ số khi nhóm có người không vào được dự án."""
    ten = b.da.get(v['da'], 'Một dự án') if v['da'] else ''
    if _kin(v, b):
        return f'{ten}: có việc cần xem'
    return CHAT.sach((ten + ': ' if ten else '') + v['ten'].rstrip('.'), dai)


def _goi_y(v):
    return f"Gợi ý của {ten_ai(v['ma'])} (AI): {v['cach'][:1].lower()}{v['cach'][1:]}."


def _loi_giao(v, b, goi, luc):
    dau = f'{goi}, ' if goi else ''
    if _kin(v, b):
        return f'{dau}{cau(v, b)}. Trong nhóm có người không vào dự án này nên số không ghi ở đây, bấm Mở để làm để xem.\n{CHUA}'
    return f'{dau}{cau(v, b, 400)}, đo lúc {gio(luc)}. {_goi_y(v)}\n{CHUA}'


def dat_trang_thai(d, v, chu, nut=0):
    """Đổi dòng cuối của tin giao và nút ở tin. nut: 1 đủ hai nút, 2 chỉ còn Tôi nhận, 0 không còn nút nào. Trả các phòng có tin vừa đổi. Gọi trong ghi()."""
    from . import trao_doi as T
    phong = []
    for t in rows(d.execute("SELECT id,phong_id,nd,chuyen FROM tc_tin WHERE xoa='' AND id IN(?,?)", (v['tin'], v['tin_rieng']))):
        c = json.loads(t['chuyen'] or '{}')
        if 'ca' not in c:  # tin giao của bản cũ, chưa có dòng tình trạng
            continue
        nd, c['ca'] = t['nd'].rsplit('\n', 1)[0] + '\n' + chu, _nut(v['id'], v['nguoi'], nut)
        sua(d, 'tc_tin', t['id'], {'nd': nd, 'tim': T.bo_dau(T.chu_thuong(nd)), 'chuyen': json.dumps(c, ensure_ascii=False), 'stt': T.stt(d)})
        phong.append(t['phong_id'])
    return phong


def _nut(i, nguoi, nut):
    return {'id': i, 'nguoi': nguoi, 'nut': nut}


# ---------- Một lượt ----------
def _bao_nho(d, doi, pid, v, nd):
    """Tin trong chủ đề của việc: agent gợi ý việc này nói, đã bị mời ra thì Leader nói."""
    return v['tin'] and (PH.noi(d, pid, v['ma'], nd, v['tin']) or PH.noi(d, pid, CA.TRUONG[doi], nd, v['tin']))


def _cu(d, doi, pid, v, n, b, luc):
    """Một việc đang mở, vừa đo được n (cùng khóa). Việc chưa giao cho ai thì chỉ ghi số, không nhắn. Trả True khi có nhắn."""
    do, kin, giao = n.get('luc') or luc, _kin(n, b), v['nguoi'] and v['tin']
    if not n['so']:
        if v['tt'] == 'lam':  # số có lúc rớt về 0 một nhịp: chờ lượt sau đo lại
            sua(d, 'ai_ca', v['id'], {'tt': 'soat', 'luc': luc, 'da': n['da']})
            return False
        sua(d, 'ai_ca', v['id'], {'tt': 'xong', 'luc': luc, 'xong': luc, 'do_luc': do})
        if not giao:
            return False
        nguoi = b.ten[v['nguoi']]
        so = f", số từ {v['so']} về 0" if n.get('dem', True) and not kin else ''
        dat_trang_thai(d, v, (f"{nguoi} nhận lúc {gio(v['nhan'])}. " if v['nhan'] else '') + f'Đã hết kẹt lúc {gio(do)}.')
        return bool(_bao_nho(d, doi, pid, v, f"Đã hết kẹt{so}, đo lúc {gio(do)}. " + (f"{nguoi} đã nhận việc này lúc {gio(v['nhan'])}." if v['nhan'] else 'Chưa có ai bấm nhận việc này.')))
    sua(d, 'ai_ca', v['id'], {'tt': 'lam', 'so': n['so'], 'ten': n['ten'], 'da': n['da'], 'do_luc': do, 'luc': luc})
    if not giao or kin or n['so'] == v['so'] or not n.get('dem', True):
        return False
    it = n['so'] < v['so']
    return bool(_bao_nho(d, doi, pid, v, f"{'Giảm' if it else 'Tăng'} từ {v['so']} {'còn' if it else 'lên'} {n['so']}, đo lúc {gio(do)}: {cau(n, b)}."))


def _bo_nguoi(d, v, n, chon, duoc, b):
    """Người đang giữ không còn làm được, hoặc chưa nhận mà Chủ hệ thống đã đổi người: việc trở lại chưa có người. Trả True khi vừa bỏ."""
    hong = duoc.get((v['nguoi'], n['da'], n['dich'])) is False
    if not v['nguoi'] or not (hong or not v['nhan'] and chon.get(n['da']) != v['nguoi']):
        return False
    dat_trang_thai(d, v, f"{b.ten[v['nguoi']]} không còn phụ trách việc này.")
    sua(d, 'ai_ca', v['id'], {k: '' for k in ('nhan', 'han', 'ly')} | {'nguoi': None})
    return True


def _chon_moi(ds, dang, ban):
    """Việc giao lượt này: gấp trước, rồi việc của vai chưa có chỗ kẹt nào đang giao. dang: số việc đã giao còn mở. ban: các vai của chúng."""
    xep = sorted(ds, key=lambda v: (-v['gap'], v['ma'] in ban))
    return [v for i, v in enumerate(xep) if dang + i < MO + (GAP if v['gap'] > 0 else 0)][:MOI]


def _giao(d, doi, pid, v, cu, ai, b, luc, han):
    """Ghi việc đã giao cho người ai và nhắn. cu: mã dòng ai_ca đang mở mà chưa có người, hoặc None. Trả hàm gửi chuông, gọi SAU ghi()."""
    from . import trao_doi as T, trao_doi_chuong, trao_doi_phong as TP
    do, trong, rieng = v.get('luc') or luc, ai in T.nguoi_trong(pid, d), b._replace(mo=None)
    o = {'phong': pid, 'da': v['da'], 'ma': v['ma'], 'ten': v['ten'], 'so': v['so'], 'tt': 'lam', 'luc': luc, 'do_luc': do, 'nguoi': ai, 'han': han, 'nhan': '', 'ly': '', 'tin_rieng': None}
    if cu:
        sua(d, 'ai_ca', cu, o)
    else:
        cu = chen(d, 'ai_ca', o | {'doi': doi, 'khoa': v['khoa'], 'tu': luc})
    nut, truong = _nut(cu, ai, 1), CHAT.tai_khoan(d, None)[CA.TRUONG[doi]]
    dich = v['dich'].removeprefix('/admin#')  # chỉ mã màn: màn tự sang đúng khu theo vai, nhân viên thường không vào được /admin
    tin = PH.noi(d, pid, CA.TRUONG[doi], _loi_giao(v, b, f'<@{ai}>' if trong else b.ten[ai], do), dich=dich, ca=nut)
    p, t = pid, tin
    if not trong:  # không tự thêm vào nhóm: nhắn riêng để người đó có chỗ bấm Tôi nhận
        p = TP.phong_rieng(d, truong, ai)
        t = T.ghi_tin(d, p, truong, _loi_giao(v, rieng, '', do), chuyen=json.dumps({'duong': dich, 'nut': 'Mở để làm', 'ca': nut}, ensure_ascii=False))[0]
    sua(d, 'ai_ca', cu, {'tin': tin, 'tin_rieng': None if trong else t})
    if trong and not _kin(v, b):
        nhom = nen.one(d.execute('SELECT id,kieu,ten,da FROM tc_phong WHERE id=?', (pid,)))
        return lambda: trao_doi_chuong._bao_nhac({'id': truong, 'ten': ten_ai(CA.TRUONG[doi])}, nhom, tin, [ai], '')
    return lambda: thong_bao.bao('viec_moi', [ai], f'Việc chờ bạn nhận: {cau(v, rieng)}', f'Đo lúc {gio(do)}. {_goi_y(v)}', f'chat-nb?p={p}&tin={t}', 'Mở chat', ten_ai(CA.TRUONG[doi]))


def _dem_chua_nguoi(d, doi, pid, thieu, vuong, b):
    """Một tin mỗi ngày: còn mấy việc chưa có ai phụ trách, ở đâu."""
    from . import nv_ai_nhom as N, trao_doi as T
    n, m = sum(thieu.values()), sum(vuong.values())
    if not n or CHAT.con_lai(d, pid) <= 0 or not CHAT.mot_lan(d, f'ai_chua_nguoi_{doi}', hom_nay()):
        return False
    noi = ', '.join(f"{b.da.get(da, 'Một dự án') if da else 'việc chung'} {k}" for da, k in sorted(thieu.items(), key=lambda r: -r[1]))
    chu = N.chu_du_an(d)
    nd = f'{n} việc chưa có người phụ trách: {noi}.' + (f' Trong đó {m} việc đã chọn người nhưng người đó chưa mở được màn của việc.' if m else '') + (f' <@{chu}> chọn người giúp.' if chu in T.nguoi_trong(pid, d) else ' Chủ hệ thống chọn người.')
    return bool(PH.noi(d, pid, CA.TRUONG[doi], nd, dich='/admin#' + CHON_NGUOI, nut='Chọn người'))


def _han(ids):
    """{người: quá giờ này là chậm}, tính theo ca làm của từng người. Không rõ ca thì tính giờ đồng hồ."""
    from . import viec_phan_hoi
    nay = dt.datetime.now().replace(microsecond=0)
    return {i: (nay + dt.timedelta(minutes=HAN_NHAN)).isoformat() for i in ids} | viec_phan_hoi.tinh_han(ids, nay, HAN_NHAN)


def mot_luot(doi):
    if not PH.nhom(nen.db(), doi):
        return
    ds, luc = CA.do(doi), bay_gio()
    theo, chon = {v['khoa']: v for v in ds}, PT.dang_chon(doi)
    giu = {r[0]: r[1] for r in nen.db().execute(f'SELECT khoa,nguoi FROM ai_ca WHERE doi=? AND {MO_VIEC}', (doi,))}
    duoc = PT.duoc({(ai, v['da'], v['dich']) for v in ds if v['so'] for ai in {giu.get(v['khoa']), chon.get(v['da'])} if ai})
    han, chuong, co, thieu, vuong = _han(set(chon.values())), [], False, {}, {}
    with ghi() as d:
        if not (pid := PH.nhom(d, doi)):
            return
        b, con = boi(d, pid, {*giu.values(), *chon.values()}), {}
        for v in rows(d.execute("SELECT * FROM ai_ca WHERE doi=? AND tt IN('lam','soat') ORDER BY id", (doi,))):
            n = theo.get(v['khoa'])
            if v['nhe']:  # gợi ý chung chung của bản cũ: đóng, không nhắn
                sua(d, 'ai_ca', v['id'], {'tt': 'thoi', 'luc': luc})
            elif v['phong'] != pid or not n and v['tu'] < lui_ngay(BO):  # đội đã đổi nhóm, hoặc lâu không đo được nữa. Thôi theo, không nói là đã hết kẹt
                sua(d, 'ai_ca', v['id'], {'tt': 'thoi', 'luc': luc})
                co = bool(dat_trang_thai(d, v, 'Thôi theo việc này ở đây.')) or co
            elif n:
                if n['so'] and _bo_nguoi(d, v, n, chon, duoc, b):
                    v['nguoi'], co = None, True
                co = _cu(d, doi, pid, v, n, b, luc) or co
                if n['so'] or v['tt'] == 'lam':
                    con[v['khoa']] = v
            else:
                con[v['khoa']] = v
        sap = []
        for v in ds:
            cu, ai = con.get(v['khoa']), chon.get(v['da'])
            if not v['so'] or (cu['nguoi'] if cu else v['gap'] < 0):
                continue
            kq = duoc.get((ai, v['da'], v['dich'])) if ai else False
            if kq:
                sap.append(v)
            elif kq is False:
                thieu[v['da']] = thieu.get(v['da'], 0) + 1
                vuong[v['da']] = vuong.get(v['da'], 0) + bool(ai)
        dang = [v for v in con.values() if v['nguoi']]
        for v in _chon_moi(sap, len(dang), {v['ma'] for v in dang}):
            if CHAT.con_lai(d, pid) > 0 or v['gap'] > 0:
                ai, cu = chon[v['da']], con.get(v['khoa'])
                chuong.append(_giao(d, doi, pid, v, cu and cu['id'], ai, b, luc, han[ai]))
        co = _dem_chua_nguoi(d, doi, pid, thieu, vuong, b) or bool(chuong) or co
        PT.ghi_vuong(d, doi, vuong)
        d.execute("DELETE FROM ai_ca WHERE tt IN('xong','thoi') AND luc<?", (lui_ngay(400),))
        can = {r[0] for r in d.execute("SELECT v.tk_id FROM tc_tv v WHERE v.ra='' AND (v.phong_id=? OR v.phong_id IN(SELECT t.phong_id FROM ai_ca c JOIN tc_tin t ON t.id=c.tin_rieng WHERE c.doi=? AND c.luc=?))", (pid, doi, luc))} if co else ()
    CHAT.danh_thuc(can or [])
    for gui in chuong:
        gui()
    bao_cham(doi)


def nguoi_bao():
    """Ai nhận chuông khi việc chưa ai nhận hoặc bị từ chối: chủ dự án, chưa rõ là ai thì mọi Chủ hệ thống."""
    from . import nv_ai_nhom as N
    chu = N.chu_du_an(nen.db())
    return [chu] if chu else thong_bao.vai('chu')


def bao_cham(doi):
    """Quá HAN_NHAN phút giờ làm chưa ai nhận: báo Chủ hệ thống đúng một lần cho mỗi việc. Chuông có khóa nên máy tắt giữa chừng cũng không báo đôi."""
    d = nen.db()
    ds = rows(d.execute("SELECT * FROM ai_ca WHERE doi=? AND tt='lam' AND nhe=0 AND nguoi IS NOT NULL AND nhan='' AND ly='' AND bao='' AND han<>'' AND han<=? ORDER BY id LIMIT 50", (doi, bay_gio())))
    if not ds:
        return
    b, chu = boi(d, 0, {v['nguoi'] for v in ds})._replace(mo=None), nguoi_bao()
    for v in ds:
        thong_bao.bao('viec_cham', chu, f'Quá {HAN_NHAN // 60} giờ làm việc chưa ai nhận: {cau(v, b)}', f"Đã giao cho {b.ten[v['nguoi']]}, {ten_ai(CA.TRUONG[doi])} (AI) nhắc trong nhóm {PT.TEN[doi]}.", CHON_NGUOI, 'Xem người phụ trách', 'Đội AI', khoa=f"ai-ca:{v['id']}")
    with ghi() as d:
        d.executemany('UPDATE ai_ca SET bao=? WHERE id=?', [(bay_gio(), v['id']) for v in ds])


# ---------- Tình trạng, điểm việc ----------
def tinh_trang(d, doi, pid, ma=''):
    """([câu việc đã nhận], [câu việc chưa ai nhận], số chỗ hết kẹt hôm nay). ma: chỉ những việc agent này gợi ý."""
    them, a = ' AND ma=?' if ma else '', (doi, *([ma] if ma else []))
    ds = rows(d.execute(f'SELECT * FROM ai_ca WHERE doi=? AND {MO_VIEC}{them} ORDER BY id', a))
    b = boi(d, pid, {v['nguoi'] for v in ds})
    nhan = [f"{b.ten[v['nguoi']]}: {cau(v, b, 110)}" for v in ds if v['nguoi'] and v['nhan']]
    chua = [cau(v, b, 110) + (f", giao {b.ten[v['nguoi']]}" if v['nguoi'] else ', chưa có người phụ trách') for v in ds if not (v['nguoi'] and v['nhan'])]
    return nhan, chua, d.execute(f"SELECT COUNT(*) FROM ai_ca WHERE doi=? AND tt='xong' AND nhe=0 AND xong>=?{them}", (doi, hom_nay(), *a[1:])).fetchone()[0]


def ke(nhan, chua, het):
    """Ba phần thành các dòng, phần nào không có thì bỏ."""
    def gon(ds):
        return [f'- {i}' for i in ds[:DONG]] + ([f'- và {len(ds) - DONG} việc nữa'] if len(ds) > DONG else [])
    return ([f'Đã nhận {len(nhan)} việc:', *gon(nhan)] if nhan else []) + ([f'Chưa ai nhận {len(chua)} việc:', *gon(chua)] if chua else []) + ([f'Hôm nay hết kẹt {het} chỗ.'] if het else [])


def diem_viec():
    """Sáng và cuối ngày cho ba đội mới (đội Công nghệ có nv_ai_nhom.dau_ngay, nv_ai_chat.tong_ket); giữa ngày cho cả bốn. Không có chỗ nào kẹt, hôm nay chưa chỗ nào hết kẹt thì không nhắn."""
    from . import nv_ai_nhom as N, trao_doi as T
    luc, nay = bay_gio()[11:16], hom_nay()
    for khoa, tu, den, tua, cac in (('sang', *N.SANG, 'Việc ngày', PH.TEN), ('giua', *GIUA, 'Điểm việc giữa ngày', CA.TRUONG), ('toi', CHAT.TONG_KET, '24:00', 'Tổng kết ngày', PH.TEN)):
        for doi in cac if tu <= luc < den else ():
            if not (pid := PH.nhom(nen.db(), doi)):
                continue
            with ghi() as d:
                dong = ke(*tinh_trang(d, doi, pid))
                if not dong or not CHAT.mot_lan(d, f'ai_{khoa}_{doi}', nay):
                    continue
                PH.noi(d, pid, CA.TRUONG[doi], '\n'.join([f'{tua} {nay[8:10]}/{nay[5:7]}', *dong]))
            T.danh_thuc(T.nguoi_trong(pid))


def vong():
    """Gọi mỗi vòng của nv_ai_chat. Chỉ máy chủ thật của nhà mình tự chạy; máy thử và bài kiểm gọi thẳng từng hàm."""
    if not kd_tu_giao.duoc_chay():
        return
    nay = dt.datetime.now()
    if GIO[0] <= bay_gio()[11:16] < GIO[1] and (not _luot['luc'] or (nay - _luot['luc']).total_seconds() >= NHIP):
        _luot['luc'] = nay
        PH.moi_doi(mot_luot, CA.TRUONG)
    diem_viec()
