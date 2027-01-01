"""Duyệt xong tự giao đội: CRM tự mở phiên cho việc đã duyệt, khỏi chép lệnh, khỏi bấm Giao. Chủ dự án yêu cầu 31/12/2026.

Mặc định TẮT. Chỉ người giao việc cho Claude bật được, phải nhập mật khẩu, vì mỗi phiên tính vào lượt dùng của gói Claude.
Mỗi phút xem một lần, mỗi lần mở nhiều nhất một phiên, luôn qua yc_giao_doi.giao(). Việc cùng chỗ sửa đi chung một phiên (chỉ mục của pl_nhom.py), chỗ sửa trùng phiên đang chạy thì chờ. Việc chưa rõ chỗ sửa đi một mình một phiên, lúc không có phiên nào chạy.
Không tự giao: việc mới chép lệnh, việc có phiếu ghi tên tài khoản, việc đã có nhánh, việc từng gọi mà chưa rõ kết quả, việc từng giao, kể cả đã đưa lại vào hàng. Chưa đọc được nhánh trên GitHub thì chờ.
Việc CRM tự tạo (kd_tu_giao.py) đi phiên riêng, không chung với việc chủ dự án duyệt: nhánh có việc đó bị chặn gộp tới khi chủ dự án cho lên bản.
Hết lượt, khóa hỏng, chưa rõ phiên đã mở chưa, hoặc hỏng ba lần liền thì tự tắt và báo chuông một lần. Người bật lại thì mới chạy tiếp."""
import datetime as dt
import json
import logging
import re
import threading
import time

from . import kd_tu_giao as KD, lo_trinh as LT, nen, pl_chia as C, pl_dau_vao as V, pl_git, pl_luong as L, pl_nhom as N, thong_bao, yc_bao, yc_duyet as Y, yc_giao_doi as G, yc_phien_song as PS, yc_quyet as Q, yc_tl_ghi
from .len_ban import can_mk
from .nen import Loi, bay_gio, ghi, hom_nay, nhat_ky, route, rows

KHOA = yc_tl_ghi.TU_GIAO  # bảng rieng
NUT_THAY = 'Đã thấy phiên'  # đúng chữ trên nút ở màn
GOC = {'bat': False, 'ngay': 3, 'cung': 1, 'boi': None, 'luc': '', 'dung': None, 'dem': ['', 0], 'hong': 0, 'cho': ''}
TRAN = {'ngay': 10, 'cung': 3}  # số phiên tự mở mỗi ngày, số phiên cùng lúc: đặt cao nhất được bấy nhiêu
NHIP, HOAN = 60, 180  # giây giữa hai lần xem; chờ sau lúc duyệt để gom các việc duyệt liền nhau và kịp bấm Bỏ duyệt
NGHI, HONG = 1800, 3  # giây nghỉ sau một lần tạm hỏng; hỏng liền bấy nhiêu lần thì tắt
XET = 60  # số việc đã duyệt xét mỗi lần, việc gấp trước
_mot, _nghi, _nho = threading.Lock(), [0.0], {}  # mỗi lúc một lượt; nghỉ tới lúc nào (giữ trong bộ nhớ phòng khi không ghi được); lần chia nhóm gần nhất


def doc():
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (KHOA,)).fetchone()
    return GOC | (json.loads(r[0]) if r else {})


def dang_bat():
    """Đang bật và máy này thật sự chạy."""
    return doc()['bat'] and KD.duoc_chay()


def _luu(d):
    nen.db().execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA, json.dumps(d, ensure_ascii=False)))


def _doi(**k):
    """Đổi vài trường khi công tắc còn bật. Người vừa tắt thì thôi. -> có đổi không."""
    with ghi():
        d = doc()
        if d['bat']:
            _luu(d | k)
        return d['bat']


def _da_mo(d):
    """Số phiên đã tự mở hôm nay."""
    return d['dem'][1] if d['dem'][0] == hom_nay() else 0


def _tinh_luot(n):
    """n=1: lấy một lượt của hôm nay, hết lượt hoặc vừa tắt thì False. n=-1: trả lại lượt."""
    with ghi():
        d = doc()
        if n > 0 and (not d['bat'] or _da_mo(d) >= d['ngay']):
            return False
        _luu(d | {'dem': [hom_nay(), max(0, _da_mo(d) + n)]})
    return True


def dung(ly):
    """Tắt và báo chuông đúng một lần: đã tắt rồi thì không báo nữa."""
    _nghi[0] = time.monotonic() + NGHI
    luc = bay_gio()
    if _doi(bat=False, dung={'ly': ly, 'luc': luc}):
        nhat_ky(None, 'Sổ yêu cầu', f'Tự giao đội đã dừng: {ly}')
        thong_bao.bao('he_thong', yc_bao.nguoi_giao(), 'CRM đã dừng tự giao việc cho đội', ly, 'so-yeu-cau?tab=duyet&ngan=hang', 'Xem và bật lại', 'Sổ yêu cầu', khoa=f'tu-giao:{luc}')


def vuong():
    """Vì sao lúc này không mở phiên được, '' là được."""
    t = G.tinh_trang()
    if not t['noi']:
        return 'Chưa có khóa giao việc cho đội. Dán khóa ở Duyệt việc rồi bật lại'
    if not t['doc']:
        return 'Khóa đọc yêu cầu đã hết hạn hoặc chưa có nên đội không đọc được việc. Tạo khóa rồi bật lại'
    return 'Lần gần nhất đội bị từ chối khi đọc việc. Sửa ở màn Kết nối và khóa, bấm Giao thử một việc, đội đọc được rồi hãy bật lại' if t['chan'] else ''


# ---------- Chọn việc ----------
def phien_mo():
    """{(phiên, lúc giao): [{id, hoi, uu}]} các phiên đang giữ chỗ, xem yc_phien_song.py."""
    return PS.tim()[0]


def _san():
    return [int(v['ma'][3:]) for v in L.gan(LT._mo()) if v['noi'] == 'duyet' and v['ngan'] == 'san']


def _co_nguoi():
    """Số các việc đã có nhánh, có phiếu ghi tên tài khoản, làm ở dự án, hoặc từng gọi mà chưa rõ kết quả, kể cả đã đưa lại vào hàng: máy không giao nữa.
    Thiếu việc của dự án thì câu đội hỏi gắn với nó kéo nó vào phiên, cửa giao từ chối, phút sau chọn lại đúng nhóm đó và tự giao đứng."""
    from . import pl_dieu_phoi  # tệp đó đọc lại yc_giao_doi
    return {i for t in pl_git.da_biet()['nhanh'] for i in PS.cac_yc(t)} | {int(i) for i in G._dau()} | set(pl_dieu_phoi.cho_coder()['yc']) | yc_tl_ghi.ids()


def cho_giao(hoan=0):
    """[{id, khoa, hoi, uu, doi}] việc tự giao được, việc gấp trước. hoan: bỏ qua việc vừa duyệt chưa đủ bấy nhiêu giây."""
    hoi, cung, bo = Q.cho(), Q.cung_viec(), _co_nguoi()
    moc = (dt.datetime.now() - dt.timedelta(seconds=hoan)).isoformat(timespec='seconds')
    # từng giao hoặc chép lệnh thì người quyết, kể cả đưa lại vào hàng. Câu của sổ mà đội hỏi lại thì lượt giao trước lần hỏi đó không tính
    ds = rows(nen.db().execute("""SELECT id,khoa,hoi,uu,doi,tra_dau FROM yc_muc WHERE tt='hang' AND phien='' AND doi<=? AND id IN(SELECT value FROM json_each(?))
        AND NOT EXISTS(SELECT 1 FROM yc_ls l WHERE l.khoa=yc_muc.khoa AND l.den='gui' AND NOT (l.nguon='so' AND l.id<(SELECT COALESCE(MAX(x.id),0) FROM yc_ls x WHERE x.khoa=l.khoa AND x.den='moi')))
        ORDER BY uu,doi,id LIMIT ?""", (moc, json.dumps([i for i in _san() if i not in bo]), XET)))
    # yêu cầu mà đội đang hỏi chủ dự án: đi cùng câu trả lời (_kem). Phiên đang cầm việc đó còn chạy thì nó tự đọc câu trả lời; việc đó đã có nhánh, có phiếu thì người quyết giao ai
    ban = {r['id'] for v in phien_mo().values() for r in v} if cung else set()
    return [r for r in ds if (Q.khop(r, hoi) and r['id'] not in ban and not cung[r['khoa']] - {r['id']} & (ban | bo) if r['khoa'].startswith('so:') else not any(r['id'] in v for v in cung.values()))]


def _kem(viec, ids):
    """Các yêu cầu cùng một việc với câu đã trả lời, chưa giao lần nào: đi chung phiên để không thành hai phiên."""
    cung = Q.cung_viec()
    them = {i for v in viec if v['id'] in ids for i in cung.get(v['khoa'], ())} - set(ids) - _co_nguoi()
    return [r['id'] for r in nen.db().execute("SELECT id FROM yc_muc WHERE tt='hang' AND phien='' AND khoa NOT LIKE ? AND id IN(SELECT value FROM json_each(?)) AND NOT EXISTS(SELECT 1 FROM yc_ls l WHERE l.khoa=yc_muc.khoa AND l.den='gui') ORDER BY id", (KD.DAU + '#%', json.dumps(sorted(them))))]


def _xep(cm, viec):
    return C.xep(cm, [{'ma': v['id'], 'hoi': v['hoi'], 'muc': v['uu'], 'co': V.doi(v['hoi'], '')['co']} for v in viec])


def chia(cm, viec, dang=()):
    """(các việc nên giao trước: [số việc], các việc chưa rõ chỗ sửa: [số]). viec đã xếp việc gấp trước. dang: việc ở phiên đang chạy, trùng chỗ sửa hoặc không biết có trùng không thì để sau. Việc đã xóa không còn câu nên không biết phiên đó sửa chỗ nào."""
    dang = list(dang)
    dau = repr([(v['id'], v['hoi'], v['uu']) for v in (*viec, *dang)] + [len(viec)])
    if _nho.get('cm') is not cm or len(_nho) > 8:
        _nho.clear()
        _nho['cm'] = cm
    if dau not in _nho:
        r = _xep(cm, viec)
        mu = any(not v['hoi'] for v in dang)
        ban = {t for lo in _xep(cm, dang)['luot'] for g in lo for t in g['chinh']} if dang and not mu else set()
        nhom = {i: cac for lo in r['luot'] for g in lo if not mu and not ban & set(g['chinh']) for cac in [[i for ds in g['viec'] for i in ds]] for i in cac}
        if not dang:
            nhom |= {i: [i] for i in r['chua_ro']}
        _nho[dau] = (next((nhom[v['id']] for v in viec if v['id'] in nhom), [])[:Y.MOI_LAN], sorted(r['chua_ro']))
    return _nho[dau]


# ---------- Một nhịp ----------
def mot_lan():
    """Xem một lần, mở nhiều nhất một phiên. -> link phiên vừa mở hoặc ''."""
    if not _mot.acquire(blocking=False):
        return ''
    try:
        return _mot_lan()
    finally:
        _mot.release()


def _chon(cm, viec, mo):
    """Nhóm việc giao được ngay, không trùng chỗ sửa với phiên đang mở. Việc CRM tự tạo đi sau và đi riêng. None là phải chờ."""
    dang, tu_tao = [v for ds in mo.values() for v in ds], lambda v: v['khoa'].startswith(KD.DAU + '#')
    return next((i for loai in (False, True) if (ds := [v for v in viec if tu_tao(v) is loai]) and (i := chia(cm, ds, dang)[0])), None)


def _mot_lan():
    if not KD.duoc_chay():
        return ''
    PS.don()  # cả khi công tắc tắt: phiên bấm tay cũng phải được dọn
    d = doc()
    if not d['bat'] or d['cho'] > bay_gio() or time.monotonic() < _nghi[0]:
        return ''
    if d['boi'] not in yc_bao.nguoi_giao():
        return dung('Người bật tự giao không còn quyền giao việc') or ''
    if ly := vuong():
        return dung(ly) or ''
    mo, im = PS.tim()
    PS.bao_im(im, d['luc'])
    if _da_mo(d) >= d['ngay'] or L._phan_ma() is None:  # chưa biết nhánh nào đang làm việc gì thì chờ
        return ''
    if len(mo) >= d['cung'] or not (viec := cho_giao(HOAN)) or not (cm := N.san_sang()):
        return ''
    ids = _chon(cm, viec, mo)
    if not ids or not _tinh_luot(1):  # tính lượt trước khi gọi: đứt giữa chừng thì vẫn đã tính
        return ''
    ids = [*ids, *_kem(viec, ids)][:Y.MOI_LAN]

    def xem_lai():
        if phien_mo() != mo:
            raise Loi('Vừa có phiên khác mở hoặc xong, xem lại từ đầu', 409)
    try:
        phien = G.giao(d['boi'], ids, may=True, xem_lai=xem_lai)['phien']
    except G.LoiGiao as e:
        if e.loai == 'chua_ro':
            dung(e.msg if e.msg.startswith(G.CHUA_GHI) else f"Chưa rõ Claude đã mở phiên cho {', '.join(map(Y.ma, ids))} chưa. Mở claude.ai/code xem. Có phiên mới thì bấm {NUT_THAY} ở Duyệt việc, không có thì tự bấm Giao lại")
            return ''
        hong = d['hong'] + 1
        _tinh_luot(-1)
        if e.loai != 'tam' or hong >= HONG:
            dung(e.msg)
        else:
            _nghi[0] = time.monotonic() + NGHI
            _doi(hong=hong, cho=(dt.datetime.now() + dt.timedelta(seconds=NGHI)).isoformat(timespec='seconds'))
        return ''
    except Loi:  # việc vừa đổi ngăn, hoặc có người vừa bấm Giao: nhịp sau xem lại
        _tinh_luot(-1)
        return ''
    except Exception:
        logging.exception('Tự giao đội bị lỗi')
        dung('CRM gặp lỗi khi mở phiên, chưa chắc phiên đã mở hay chưa. Xem Sổ lỗi và claude.ai/code trước khi bật lại')
        return ''
    if d['hong']:
        _doi(hong=0, cho='')
    return phien


# ---------- Cho màn ----------
def bat(uid, ngay, cung):
    for v, k, ten in ((ngay, 'ngay', 'Số phiên mỗi ngày'), (cung, 'cung', 'Số phiên cùng lúc')):
        if type(v) is not int or not 1 <= v <= TRAN[k]:
            raise Loi(f'{ten} từ 1 tới {TRAN[k]}')
    if ly := vuong():
        raise Loi(ly.replace(' rồi hãy bật lại', '').replace(' rồi bật lại', ' trước'), 409)
    if treo := G.treo():
        raise Loi(f"Chưa rõ đội đã nhận {', '.join(Y.ma(i) for i in sorted(treo)[:5])} chưa. Bấm Đã thấy phiên hoặc Giao lại trước", 409)
    with ghi():
        d = doc()
        _luu(GOC | {'bat': True, 'ngay': ngay, 'cung': cung, 'boi': uid, 'luc': bay_gio(), 'dem': d['dem']})
        nhat_ky(uid, 'Sổ yêu cầu', f'Bật tự giao đội: tối đa {ngay} phiên một ngày, {cung} phiên cùng lúc')
    _nghi[0] = 0.0


def tat(uid):
    with ghi():
        d = doc()
        if d['bat']:
            nhat_ky(uid, 'Sổ yêu cầu', 'Tắt tự giao đội')
        _luu(d | {'bat': False, 'dung': None})


def tinh_trang():
    d, treo, mo = doc(), G.treo(), phien_mo()
    kq = {k: d[k] for k in ('bat', 'ngay', 'cung', 'dung')} | {'tran': TRAN, 'chay': KD.duoc_chay(), 'hom_nay': _da_mo(d), 'dang': len(mo), 'nghi': d['cho'] if d['cho'] > bay_gio() else '', 'treo': [Y.ma(i) for i in sorted(treo)], 'chua_ro': [], 'cho': 0, 'tay': [], 'doi': [], 'doc_ma': True, 'doc_git': L._phan_ma() is not None}
    viec = cho_giao() if d['bat'] else []
    if d['bat'] and len(viec) < XET:
        kq['tay'] = [Y.ma(i) for i in sorted(set(_san()) - {v['id'] for v in viec} - set(treo))]
    if viec:
        cm = N.san_sang()
        ro = chia(cm, viec)[1] if cm else []
        kq |= {'chua_ro': [Y.ma(i) for i in ro], 'cho': len(viec), 'doc_ma': bool(cm)}
        if kq['hom_nay'] < d['ngay'] and (len(mo) >= d['cung'] or cm and not _chon(cm, viec, mo)):
            kq['doi'] = [{'phien': G.CHUNG if p == 'treo' else p, 'luc': luc, 'ma': [Y.ma(v['id']) for v in ds]} for (p, luc), ds in mo.items()]
    if d['dung'] and not treo and NUT_THAY in d['dung']['ly']:  # xử lý xong thì nút đó không còn trên màn
        kq['dung'] = d['dung'] | {'ly': 'Việc chưa rõ lúc đó bạn đã xử lý xong. Bấm Bật lại thì CRM giao tiếp các việc đang chờ'}
    return kq


@route('GET', '/tt/api/so-yeu-cau/tu-giao', vai=('chu',))
def xem(x):
    """-> {bat, chay: máy này có tự chạy không (máy thử, khách thuê thì không), ngay, cung, tran, dung: {ly, luc}|null, hom_nay: đã tự mở mấy phiên, dang: phiên đang chạy, nghi: nghỉ tới lúc nào, treo: [mã chưa rõ kết quả], chua_ro: [mã chưa rõ chỗ sửa], cho: số việc sẽ tự giao, tay: [mã máy không tự giao, chờ người bấm], doi: [{phien, luc, ma: [mã việc]}] các phiên mà việc đang chờ phải đợi xong, trống là không phải đợi, doc_ma, doc_git: đọc được nhánh trên GitHub}."""
    G._quyen(x)
    return tinh_trang()


@route('POST', '/tt/api/so-yeu-cau/tu-giao', vai=('chu',))
def lam(x):
    """{viec:'bat', ngay, cung, mat_khau} hoặc {viec:'tat'} -> như GET. Tắt không hỏi mật khẩu để dừng được ngay."""
    G._quyen(x)
    if x.body.get('viec') == 'bat':
        can_mk(x)
        bat(x.user['id'], x.body.get('ngay'), x.body.get('cung'))
    elif x.body.get('viec') == 'tat':
        tat(x.user['id'])
    else:
        raise Loi('Việc cần làm chưa đúng')
    return tinh_trang()


def _vong():
    while True:
        nen.nghi(NHIP)
        try:
            mot_lan()
        except Exception:
            logging.exception('Tự giao đội bị lỗi')
        finally:
            nen.nha()


def mo_may():
    """Máy chủ vừa mở mà còn việc gọi dở: không biết phiên đã mở chưa nên dừng, báo người giao."""
    if doc()['bat'] and (treo := G.treo()):
        dung(f"Máy chủ vừa mở lại lúc đang giao {', '.join(Y.ma(i) for i in sorted(treo)[:5])}, chưa rõ phiên đã mở chưa. Mở claude.ai/code xem. Có phiên mới thì bấm {NUT_THAY} ở Duyệt việc, không có thì tự bấm Giao lại")


def chay():
    """may_chu.main gọi sau khi mọi phần đã tạo bảng: chỗ này đọc bảng của yc_duyet, phong_claude, pl_git, chuông. Đừng đổi thành khoi_tao, máy cài mới sẽ không mở được."""
    if KD.duoc_chay():  # máy chạy thử, bài kiểm, khách thuê không tự mở phiên
        PS.don()
        mo_may()
        threading.Thread(target=_vong, daemon=True, name='yc-tu-giao').start()
