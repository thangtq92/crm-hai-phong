"""Nghe người trong nhóm chat của đội AI: nhắc tên một agent, hoặc trả lời tin của agent, thì agent trả lời ngay trong chủ đề.

Ý của tin đọc ở nv_ai_y.py. Ba kiểu không gọi AI: hỏi tình hình thì đáp theo sổ việc; giao việc thì ghi vào ngăn Chờ duyệt của Sổ yêu cầu, có mã YC, rồi báo lại khi được duyệt, đội nhận, xong; chào hỏi ngắn thì nói cách giao việc.
Câu hỏi khác có nhắc tên một agent: đã bật trò chuyện thì giao nv_ai_noi.py hỏi AI ở luồng riêng; đang tắt, hết mức tiền, quá lượt thì nói rõ. Không lúc nào thành việc. Câu chưa rõ là hỏi hay giao thì trả lời như câu hỏi, kèm một dòng cách giao việc.
Nhắc @Tất cả thì Leader của đội đáp, không ghi thành việc. Tin trong nhóm không bao giờ tự được duyệt, kể cả tin của chủ dự án: hai cổng duyệt vẫn bấm ở màn riêng."""
import logging
import queue
import re
import threading

from . import goi_thue, nen, nv_ai_ca as CA, nv_ai_chat as CHAT, nv_ai_diem as DV, nv_ai_noi as NOI, nv_ai_phong as PH, nv_ai_y as Y_, so_yeu_cau as S, yc_duyet as Y, yc_nv, yc_sua, yc_tl_ghi, yc_tro_ly as TL
from .nen import Loi, bay_gio, chen, ghi, one, rows, sua

NGAN = 14  # chữ: ngắn hơn thì chưa phải một việc
_THOI = re.compile(r'^(cam on|ok|oke|okie|da|vang|tot|hay|duoc roi|chuan|tuyet)\b')
_BO = re.compile(r'^(thoi|bo|huy|khong (can|lam))\b')
_hang, _khoa, _tho = queue.SimpleQueue(), threading.Lock(), None
KHONG_GIU = 'Lúc này trong sổ tôi không giữ việc nào.'
CACH_GIAO = {k: f'Muốn giao việc thì nhắc tên tôi kèm việc cần làm, ví dụ: {v}.' for k, v in {'cn': 'Sửa giúp tôi nút Lưu ở màn đơn hàng', 'mkt': 'Viết giúp tôi bài về quản lý kho', 'media': 'Dựng giúp tôi video giới thiệu kho', 'qc': 'Lập giúp tôi kế hoạch quảng cáo tháng này'}.items()}
CHAN = {'moi': 0, 'tam': 0, 'hang': 1, 'gui': 2, 'xong': 3, 'loai': 9, 'xoa': 9}


def _hoi(chu):
    """Tin nhắn cả nhóm mà là hỏi tình hình, hoặc câu hỏi ngắn: Leader đáp theo sổ."""
    return Y_.y_dinh(chu) == 'tinh_hinh' or len(chu) < Y_.HOI_NGAN and chu.endswith('?') and Y_.y_dinh(chu) == 'hoi'


def _dap_hoi(d, doi, ma, ly, nhac):
    """Câu hỏi mà AI không trả lời: nói vì sao, kể việc đang giữ nếu có, rồi chỉ cách giao việc. Không bao giờ ghi thành việc."""
    th = _tinh_hinh(d, doi, ma)
    ly = ly or ('Trò chuyện bằng AI đang tắt nên tôi chưa trả lời được câu hỏi này.' if not NOI.K.san() else '' if nhac else 'Muốn hỏi thì nhắc tên tôi kèm câu hỏi.')
    return '\n'.join(i for i in (ly, '' if th == KHONG_GIU else th, CACH_GIAO[doi]) if i)


def _goi(d, t):
    """Mã agent được gọi: người đầu tiên được nhắc tên, không có thì agent viết tin được trả lời kèm trích dẫn. None: không gọi ai."""
    from . import trao_doi as T
    ai = {i: m for m, i in CHAT.tai_khoan(d, None).items()}
    nhac = [int(i) for i in T.NHAC.findall(t['nd']) if i != 'all']
    if m := next((ai[i] for i in nhac if i in ai), None):
        return m
    r = t['trich_id'] and not nhac and d.execute('SELECT tk_id FROM tc_tin WHERE id=?', (t['trich_id'],)).fetchone()
    return ai.get(r[0]) if r else None


def _tinh_hinh(d, doi, ma):
    """Câu trả lời theo sổ việc. Leader thì kể cả đội. Chỗ kẹt là việc của người phụ trách: chia đã nhận, chưa ai nhận, hết kẹt; agent chỉ nói mình đã báo."""
    pid, truong = PH.nhom(d, doi), ma == CA.TRUONG[doi]
    nhan, chua, het = DV.tinh_trang(d, doi, pid, '' if truong else ma)
    moc = nen.lui_ngay(14)
    if truong:
        ds = [f"{r['ten']} ({'chờ soát' if r['tt'] == 'duyet' else 'đang vướng' if r['tt'] == 'vuong' else 'đang làm'})" for r in rows(d.execute("SELECT ten,tt FROM ai_viec WHERE tt IN('lam','duyet','vuong','tra') AND luc>=? ORDER BY id DESC LIMIT 5", (moc,)))] if doi == 'cn' else []
        dau = [f'Chỗ đang kẹt: {len(nhan)} việc đã có người nhận, {len(chua)} việc chưa ai nhận. Hôm nay hết kẹt {het} chỗ.'] + DV.ke(nhan, chua, 0) + (['Việc nhân sự AI đang làm:'] if ds else [])
    else:
        ds = [r['ten'] for r in rows(d.execute("SELECT ten FROM ai_ca WHERE ma=? AND doi='yc' AND tt='lam' ORDER BY id LIMIT 6", (ma,)))]
        ds += [r['ten'] for r in rows(d.execute("SELECT ten FROM ai_viec WHERE ma=? AND tt IN('lam','duyet','vuong','tra') AND luc>=? ORDER BY id DESC LIMIT 5", (ma, moc)))]
        bao = DV.ke(nhan, chua, het)
        dau = (['Chỗ kẹt tôi đã báo cho người phụ trách.', *bao] if bao else []) + ([f'Tôi đang giữ {len(ds)} việc:'] if ds else [])
    return '\n'.join([*dau, *('- ' + CHAT.sach(i, 160) for i in ds)]) or KHONG_GIU


def _ghi_so(u, t, chu, nhom, ma, dau='tay'):
    """Ghi vào ngăn Chờ duyệt. Trả {id, ma} hoặc ném Loi với câu cho người đọc."""
    if len(chu) > 1700:
        raise Loi('Lời giao dài quá 1.700 chữ. Viết gọn lại, phần chi tiết để ở dự án')
    dong = chu.split('\n')[0]
    tieu = dong if len(dong) <= 110 else dong[:109].rstrip() + '…'
    from .nv_ai import VAI
    ten = f"{CA.VAI[ma]['nguoi'] if ma in CA.VAI else CHAT.ten_agent(ma)} ({VAI.get(ma, ma)})"
    mo = (chu + '\n' if chu != tieu else '') + f'Giao trong nhóm chat {nhom}, cho {ten}.' + (' Tin có ảnh, xem trong nhóm.' if t['anh'] else '')
    o = yc_nv.kiem({'tieu': tieu, 'mo': mo, 'loai': 'khac', 'uu': 3})
    return yc_sua.them(u['id'], o['hoi'], 3, 'moi', dau, o['tieu'], 'khac') if S.duoc_xem(u) else yc_nv.gui(u, o, yc_nv.CHAT)


def _chu(nd):
    from . import trao_doi as T
    return '\n'.join(' '.join(i.split()) for i in T.NHAC.sub(' ', nd).strip().split('\n')).strip(' ,:.-')


def sau(tid):
    """Đọc ở luồng riêng, đúng thứ tự: người gửi không phải chờ, và chuông của mọi người (trao_doi_bao.lam_sau) không phải chờ phần này."""
    global _tho
    with _khoa:
        if not _tho:
            _tho = threading.Thread(target=_chay, daemon=True, name='ai-nghe')
            _tho.start()
    _hang.put(tid)


def _chay():
    while True:
        tid = _hang.get()
        try:
            nghe(tid)
        except Exception:
            logging.exception('Đội AI: chưa đọc được tin nhắc tên')
        finally:
            nen.nha()


def nghe(tid):
    """Một tin vừa gửi. Gọi ở luồng riêng sau khi người gửi đã nhận trả lời."""
    from . import trao_doi as T
    d = nen.db()
    t = one(d.execute("SELECT t.*,EXISTS(SELECT 1 FROM tc_anh a WHERE a.tin_id=t.id) anh FROM tc_tin t WHERE t.id=? AND t.kieu='tin' AND t.xoa='' AND t.chuyen=''", (tid,)))
    u = t and one(d.execute("SELECT * FROM tai_khoan WHERE id=? AND ai='' AND hoat_dong=1", (t['tk_id'],)))
    if goi_thue.LA_KHACH or not u or not (doi := PH.doi_cua(d, t['phong_id'])):
        return
    ma, ca = _goi(d, t), 'all' in T.NHAC.findall(t['nd'])
    if not ma and not ca:
        return
    ca, ma = not ma, ma or CA.TRUONG[doi]
    if CHAT.tai_khoan(d, None).get(ma) not in T.nguoi_trong(t['phong_id'], d):  # người được gọi đã bị mời ra
        return
    chu = _chu(t['nd'])
    goc, khoa, yc, dich, nut = t['goc_id'] or tid, f'nghe:{tid}', None, '', ''
    nhac = {int(i) for i in T.NHAC.findall(t['nd']) if i != 'all'}
    if d.execute('SELECT 1 FROM tc_tin WHERE goc_id=? AND khoa IN(?,?,?,?)', (goc, khoa, *(f'{k}:{tid}' for k in ('hoi', 'ghi', 'bo')))).fetchone():  # đã trả lời tin này
        return
    cu = [] if ca or ma not in CA.VAI else [_chu(i['nd']) for i in TL.dang_hoi(d, goc, ma) if i['tk_id'] == u['id']]  # lời giao còn thiếu ô, đang chờ người giao bổ sung
    y = None if ca else Y_.y_dinh(chu)
    la_hoi = not ca and not cu and (y == 'hoi' or y == 'chua_ro' and nhac and len(chu) >= NGAN)
    if ca and not _hoi(chu) and len(chu) >= NGAN:
        if not S.duoc_xem(u):  # người nhắn cả nhóm chuyện của người, đội không chen vào
            return
        nd = 'Cả đội đã thấy tin. Nếu đây là việc cần làm thì nhắc tên một người trong đội kèm việc, để có mã và có người chịu trách nhiệm.'
    elif cu and len(chu) < Y_.HOI_NGAN and _BO.search(T.bo_dau(chu)):
        nd, khoa = 'Tôi bỏ việc này, chưa ghi gì vào sổ.', f'bo:{tid}'
    elif (m := _THOI.search(T.bo_dau(chu))) and len(chu) < Y_.HOI_NGAN and (y in (None, 'chua_ro') or m[0] == 'cam on'):  # cảm ơn, đồng ý: không phải việc
        return
    elif y == 'tinh_hinh' or ca and _hoi(chu):
        nd = _tinh_hinh(d, doi, ma)
    elif la_hoi:
        if nhac and NOI.nhan(d, t, u, doi, ma, chu, goc, CACH_GIAO[doi] if y == 'chua_ro' else ''):
            return
        nd = _dap_hoi(d, doi, ma, NOI.cau_ly() if nhac else NOI.vi_sao(), nhac)
    elif not cu and len(chu) < NGAN:
        nd = f"Chào <@{u['id']}>. {_tinh_hinh(d, doi, ma)}\nMuốn giao việc thì nhắc tên tôi kèm việc cần làm, càng rõ càng tốt. Muốn biết tình hình thì hỏi tôi tới đâu rồi."
    elif not ca and not cu and not nhac:  # chỉ trả lời tin của agent: chưa chắc là giao việc
        nd = 'Nếu đây là việc cần làm thì nhắc tên tôi kèm việc, tôi ghi vào Sổ yêu cầu ngay.'
    else:
        try:
            o_da = TL.xem_truoc(u['id'], ma, cu, chu) if ma in CA.VAI else None
            if o_da and o_da['hoi']:
                nd, khoa = o_da['hoi'], f'hoi:{tid}'
            else:
                nhom = one(d.execute('SELECT ten FROM tc_phong WHERE id=?', (t['phong_id'],)))['ten']
                with ghi() as d:
                    yc = _ghi_so(u, t, o_da['chu'] if o_da else chu, nhom, ma, yc_tl_ghi.DAU if o_da else 'tay')
                    if o_da:
                        TL.ghi_noi(d, yc['id'], ma, o_da['da'], u['id'], t['phong_id'], goc)
                nhan = f"tôi mở việc ở dự án {TL.ten_da(o_da['da'])}" if o_da and o_da['da'] else 'tôi mở việc ở dự án' if o_da else 'đội nhận'
                nd = f"Tôi đã ghi việc này thành {yc['ma']}, đang chờ duyệt. {'Bạn bấm duyệt' if S.duoc_xem(u) else 'Người giao việc duyệt xong'} là {nhan}. Có gì mới tôi báo ngay trong chủ đề này." + (f" Lưu ý: {o_da['ly']}." if o_da and o_da['ly'] else '')
                dich, nut = ('/admin#so-yeu-cau?tab=duyet', 'Mở để duyệt') if S.duoc_xem(u) else ('', '')
                khoa = f'ghi:{tid}' if o_da else khoa
        except Loi as e:
            nd = f'Tôi chưa ghi được việc này. {e.msg}.'
    with ghi() as d:
        r = PH.noi(d, t['phong_id'], ma, nd, goc, dich, nut)
        if r:
            d.execute('UPDATE tc_tin SET khoa=? WHERE id=?', (khoa, r))
        if yc:
            chen(d, 'ai_ca', {'doi': 'yc', 'phong': t['phong_id'], 'khoa': f"yc:{yc['id']}", 'ma': ma, 'ten': CHAT.sach(chu, 200), 'tu': bay_gio(), 'luc': bay_gio(), 'tin': goc})
    CHAT.danh_thuc(T.nguoi_trong(t['phong_id']))


def theo_doi():
    """Việc đã giao trong nhóm sang bước mới ở Sổ yêu cầu thì agent báo lại trong đúng chủ đề."""
    from . import trao_doi as T
    ds = rows(nen.db().execute("SELECT * FROM ai_ca WHERE doi='yc' AND tt='lam' ORDER BY id LIMIT 200"))
    if not ds:
        return
    da, o_da, can = Y._da_xong(), yc_tl_ghi.ids(), set()
    cu = yc_tl_ghi.cho_bam()
    with ghi() as d:
        for v in ds:
            i = int(v['khoa'][3:])
            r = d.execute('SELECT tt FROM yc_muc WHERE id=?', (i,)).fetchone()
            c = CHAN.get(r[0], 0) if r else 9
            c = 3 if c in (1, 2) and i in da else c
            if c == v['so']:
                continue
            sua(d, 'ai_ca', v['id'], {'so': c, 'luc': bay_gio(), **({'tt': 'xong' if c == 3 else 'thoi', 'xong': bay_gio() if c == 3 else ''} if c in (3, 9) else {})})
            if i in o_da and c in (2, 3):  # yc_tro_ly báo các mốc ở dự án
                continue
            nd = {0: 'quay lại chờ duyệt', 1: 'đã được duyệt, chờ người duyệt bấm Mở ở dự án' if i in cu else 'đã được duyệt, tôi đang mở việc ở dự án' if i in o_da else 'đã được duyệt, đang chờ đội nhận', 2: 'đội đã nhận và bắt đầu làm', 3: 'đã xong, mở lên xem thử giúp nhé', 9: 'không làm nữa, tôi khép việc' + ('. Đã mở ở dự án thì vào đó hủy lượt' if i in o_da else '')}[c]
            if PH.noi(d, v['phong'], v['ma'], f'{Y.ma(i)} {nd}.', v['tin']):
                can.add(v['phong'])
    for p in can:
        T.danh_thuc(T.nguoi_trong(p))
