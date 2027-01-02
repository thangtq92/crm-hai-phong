"""Điều khoản đang hiệu lực và cam kết từng kỳ của hợp đồng. Lớp tính của dv_hd.py (ghi) và dv_hd_doc.py (đọc). API ở api_dv_hd.py.

Mỗi kỳ có ba con số khác nhau, không gộp làm một: cam (cam kết), giao (đã giao), nhan (bên kia đã nghiệm thu). Chưa ghi thì để None, không coi là 0.
Khối lượng cam kết lấy từ điều khoản (sl). Tháng nào chốt khác hợp đồng thì ghi riêng ở dv_dk_ky.cam, kèm ghi chú chốt ở đâu; cam=0 là kỳ đó thỏa thuận không làm.
Bên kia không trả lời thì vẫn là chờ nghiệm thu, không tự coi là đã nhận.
Điều khoản của phụ lục có thay_id thì thay điều khoản cũ kể từ khi phụ lục có hiệu lực. Phụ lục có hiệu lực giữa kỳ thì kỳ đang dở vẫn theo bản cũ, kỳ sau mới theo bản mới."""
import datetime as dt

from . import dich_vu, dv_ht as H, dv_mkt as M
from .core import Loi, bay_gio, chuoi, cong_ngay, doc_int, hom_nay, rows

LOAI = {'hd': 'Hợp đồng', 'pl': 'Phụ lục', 'bm': 'Thỏa thuận bảo mật', 'bb': 'Biên bản'}
TT = ['Nháp', 'Hiệu lực', 'Tạm dừng', 'Hết hạn, thanh lý']
NHAP, HIEU_LUC, DUNG, HET = range(4)
NHOM = {'pham_vi': 'Phạm vi công việc', 'nghiem_thu': 'Nghiệm thu', 'thanh_toan': 'Thanh toán', 'kpi': 'Chỉ số cam kết', 'duyet': 'Duyệt, phản hồi', 'bao_mat': 'Bảo mật', 'tai_san': 'Tài khoản, tài sản', 'cham_dut': 'Chấm dứt, gia hạn', 'khac': 'Khác'}
BEN = {'hp': 'Bên mình', 'khach': dich_vu.TEN_KHACH, 'hai': 'Cả hai bên'}
TOI_DA_KY = 60  # số kỳ gần nhất được xét, theo tuần thì hơn một năm
CHO_NT = 7      # quá chừng này ngày làm việc mà bên kia chưa trả lời nghiệm thu thì nhắc. Ngưỡng tự đặt, hợp đồng ghi khác thì theo hợp đồng
SAP = {'': 30, 'tuan': 2, 'thang': 7, 'quy': 14, 'nam': 30}  # còn chừng này ngày tới hạn hoặc cuối kỳ mà chưa đủ thì là sắp tới hạn. Ngưỡng tự đặt
SO_COT = {'': 1, 'tuan': 6, 'thang': 6, 'quy': 5, 'nam': 4}  # số kỳ hiện cùng lúc ở bảng


def _d(s):
    return dt.date.fromisoformat(s)


def ngay_lam(a, b):
    """Số ngày thứ Hai tới thứ Sáu sau ngày a, tính tới hết ngày b."""
    n = (_d(b) - _d(a)).days
    return sum((_d(a) + dt.timedelta(i)).weekday() < 5 for i in range(1, min(n, 400) + 1))


def cam_ket(d):
    """Điều khoản phải làm và kiểm được: lặp theo kỳ, có khối lượng, hoặc có hạn. Còn lại chỉ là quy định để đọc."""
    return bool(d['chu_ky'] or d['sl'] is not None or d['han'])


def thieu_nguoi(d):
    return bool(d['ben'] != 'khach' and not d['lam_id'] or d['ben'] != 'hp' and not d['dt_id'])


def phu_luc_theo(db, h, tt):
    """Phụ lục phải chuyển cùng khi hợp đồng gốc rời Hiệu lực sang tt: phụ lục không sống lâu hơn gốc. Biên bản, thỏa thuận bảo mật có hiệu lực riêng nên giữ nguyên."""
    if h['loai'] != 'hd' or tt == HIEU_LUC:
        return []
    return rows(db.execute("SELECT * FROM dv_hd WHERE cha_id=? AND bo=0 AND loai='pl' AND (tt=? OR tt=? AND ?<>?) ORDER BY id", (h['id'], HIEU_LUC, DUNG, tt, DUNG)))


def lac_goc(h):
    """Phụ lục còn ghi hiệu lực, tạm dừng trong khi gốc đã thanh lý hoặc còn nháp: gia hạn riêng nó không có nghĩa."""
    return h['loai'] == 'pl' and h['tt'] in (HIEU_LUC, DUNG) and h.get('cha_tt') in (NHAP, HET)


def nap(db):
    """Mọi điều khoản của hợp đồng đã qua bước nháp. bd, kt: ngày bắt đầu, ngày hết; hl: đang hiệu lực; thay_boi, thay_tu: bản mới đã thay nó và từ ngày nào."""
    nay = hom_nay()
    ds = rows(db.execute("""SELECT d.id,d.hd_id,d.so,d.ten,d.nd,d.nhom,d.ben,d.lam_id,d.dt_id,t.ten dt_ten,d.chu_ky,d.han,d.sl,d.don_vi,d.thay_id,d.chia,d.updated,h.loai hd_loai,h.so hd_so,h.ten hd_ten,h.tt hd_tt,
        COALESCE(h.cha_id,h.id) goc_id,COALESCE(NULLIF(h.tu,''),NULLIF(h.ky,''),substr(h.created,1,10)) bd,COALESCE(NULLIF(h.den,''),c.den,'') kt,c.tt cha_tt
        FROM dv_dk d JOIN dv_hd h ON h.id=d.hd_id AND h.bo=0 AND h.tt>0 LEFT JOIN dv_hd c ON c.id=h.cha_id AND c.bo=0 LEFT JOIN dv_dt t ON t.id=d.dt_id
        WHERE d.bo=0 ORDER BY goc_id,h.cha_id IS NOT NULL,h.id,d.thu_tu,d.id"""))
    theo = {d['id']: d for d in ds}
    for d in ds:
        d['thay_boi'], d['thay_tu'] = None, ''
    for d in ds:
        if d['thay_id'] in theo and d['bd'] <= nay:
            theo[d['thay_id']].update(thay_boi=d['id'], thay_tu=d['bd'])
    for d in ds:
        d['chay'] = d['hd_tt'] == HIEU_LUC and d['bd'] <= nay and (d['hd_loai'] != 'pl' or d['cha_tt'] == HIEU_LUC)
        d['hl'] = d['chay'] and not d['thay_boi']
    return ds, theo


def so_da_ghi(db, ids=None):
    """{(mã điều khoản, kỳ): dòng đã ghi}. ids: chỉ lấy của các điều khoản này."""
    dk = f"WHERE k.dk_id IN({','.join('?' * len(ids))})" if ids is not None else ''
    return {(r['dk_id'], r['ky']): r for r in rows(db.execute(f'SELECT k.dk_id,k.ky,k.cam,k.giao,k.nhan,k.bang,k.ghi_chu,k.boi,k.dt_id,t.ten dt_ten,k.luc,k.nhan_luc FROM dv_dk_ky k LEFT JOIN dv_dt t ON t.id=k.dt_id {dk}', ids or ()))}


def chuoi_ban(d, theo, khac=False):
    """Các bản của một điều khoản, mới nhất đứng đầu. Bản cũ có chu kỳ khác thì dừng, vì không so từng kỳ với nhau được; khac=True thì lấy hết."""
    ra, co = [d], {d['id']}
    while (c := theo.get(ra[-1]['thay_id'])) and c['id'] not in co and (khac or c['chu_ky'] == d['chu_ky']):
        ra.append(c)
        co.add(c['id'])
    return ra


def la_dau(d, theo):
    """Bản đứng đầu một đoạn cùng chu kỳ: chưa bị thay, hoặc bản thay nó tính theo chu kỳ khác."""
    return not d['thay_boi'] or theo[d['thay_boi']]['chu_ky'] != d['chu_ky']


def khoang(d, ky):
    return (d['bd'], d['han'] or d['kt']) if ky == 'mot' else H.khoang(ky)


def ban_cua(ch, ky):
    """Bản áp dụng cho một kỳ, None khi kỳ nằm ngoài thời hạn hợp đồng."""
    if ky == 'mot':
        return ch[0]
    (a, b), dau = H.khoang(ky), ch[0]
    if dau['kt'] and a > dau['kt'] or dau['thay_tu'] and a >= dau['thay_tu']:
        return None
    return next((d for d in ch if d['bd'] <= a), ch[-1] if ch[-1]['bd'] <= b else None)


def cac_ky(loai, tu, den):
    """Mã các kỳ từ ngày tu tới ngày den, cũ trước mới sau, tối đa TOI_DA_KY kỳ gần nhất."""
    if not loai:
        return ['mot']
    ra = []
    while den >= tu and len(ra) < TOI_DA_KY:
        ra.append(H.ma_ky(loai, den))
        den = cong_ngay(H.khoang(ra[-1])[0], -1)
    return ra[::-1]


def gon(n):
    return f'{n:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.', '.,'))


def o_ky(d, ky, r, nay):
    """Một ô của bảng kỳ. tt: toi (chưa tới) | dang | du | khong (kỳ này không cam kết) | chua_ghi | thieu | cho_nt | xong. muc: la|cam|do|xam. dung, tg: % khối lượng đã giao, % thời gian đã qua."""
    a, b = khoang(d, ky)
    cam = r['cam'] if r and r['cam'] is not None else d['sl']
    giao, nhan = (r['giao'], r['nhan']) if r else (None, None)
    k = dict(ky=ky, dk_id=r['dk_id'] if r else d['id'], a=a, b=b, sl=d['sl'], cam=cam, rieng=bool(r and r['cam'] is not None), giao=giao, nhan=nhan, bang=r['bang'] if r else '', ghi_chu=r['ghi_chu'] if r else '', dt_id=r['dt_id'] if r else None,
             dt_ten=r['dt_ten'] if r else None, luc=r['luc'] if r else '', nhan_luc=r['nhan_luc'] if r else '', vuot=round(giao - cam, 2) if cam is not None and giao is not None and giao > cam else 0, dung=None, tg=None, sap=False, lau=False)
    du = giao is not None and (giao >= cam if cam is not None else giao > 0)

    def ra(tt, muc, chu):
        return k | dict(tt=tt, muc=muc, chu=chu)
    if cam and giao is not None:
        k['dung'] = round(giao / cam * 100)
    if b and a <= b:
        k['tg'] = max(0, min(100, round(((_d(nay) - _d(a)).days + 1) / ((_d(b) - _d(a)).days + 1) * 100)))
    if a > nay:
        return ra('toi', 'xam', 'Chưa tới')
    if cam == 0 and not giao:
        return ra('khong', 'xam', 'Không cam kết')
    nt = 'mình xác nhận' if d['ben'] == 'khach' else 'nghiệm thu'
    if b and b < nay:
        if giao is None:
            return ra('chua_ghi', 'do', 'Chưa ghi')
        if not du:
            return ra('thieu', 'do', f'Thiếu {gon(cam - giao)}' if cam is not None else 'Chưa làm')
        can = giao if cam is None else cam
        if nhan is None:
            k['lau'] = ngay_lam(max(b, k['luc'][:10]), nay) > CHO_NT
            return ra('cho_nt', 'cam', f'Chờ {nt}')
        if nhan < can:
            return ra('cho_nt', 'cam', f'Còn {gon(can - nhan)} chưa {nt}')
        return ra('xong', 'la', 'Đã xác nhận' if d['ben'] == 'khach' else 'Đã nghiệm thu')
    if du:
        return ra('du', 'la', 'Đủ' if nhan is None else 'Đã xác nhận' if d['ben'] == 'khach' else 'Đã nghiệm thu')
    k['sap'] = bool(b) and (_d(b) - _d(nay)).days <= SAP[d['chu_ky']]
    if giao is None:
        return ra('dang', 'cam' if k['sap'] else 'xam', 'Chưa ghi')
    can = int(cam * k['tg'] / 100) if cam and k['tg'] is not None else 0  # tới hôm nay phải có ít nhất chừng này; đầu kỳ là 0 nên không báo chậm oan
    return ra('dang', M.muc_do(giao / can) if giao < can else 'cam' if k['sap'] else 'la', f'Còn {gon(cam - giao)}' if cam is not None else 'Chưa làm')


def lay_o(ch, ky, ghi, nay):
    """Ô của một kỳ. Số đã ghi ở bản nào trong chuỗi thì vẫn lấy ra, để thêm phụ lục lùi ngày không làm mất số cũ."""
    v = ban_cua(ch, ky)
    if not v:
        return None
    r = ghi.get((v['id'], ky)) or next((ghi[d['id'], ky] for d in ch if (d['id'], ky) in ghi), None)
    return o_ky(v, ky, r, nay)


def tinh(d, theo, ghi, nay):
    """Thêm vào điều khoản: o_nay (kỳ này), qua (các kỳ đã qua), số kỳ chua_ghi, thieu, cho_nt, lau (chờ nghiệm thu quá lâu), vuot, và sap."""
    d.update(o_nay=None, qua=[], chua_ghi=0, thieu=0, cho_nt=0, vuot=0, lau=0, sap=False)
    if not cam_ket(d):
        return d
    ch = chuoi_ban(d, theo)
    for ky in cac_ky(d['chu_ky'], ch[-1]['bd'], nay):
        o = lay_o(ch, ky, ghi, nay)
        if not o:
            continue
        d['vuot'] += o['vuot'] > 0
        if ky == 'mot' or o['b'] >= nay:
            d['o_nay'], d['sap'] = o, o['sap']
        if o['b'] and o['b'] < nay:
            d['qua'].append(o)
            d['lau'] += o['lau']
            if o['tt'] in ('chua_ghi', 'thieu', 'cho_nt'):
                d[o['tt']] += 1
    return d


def tat(db, ngung=False):
    """(điều khoản đang hiệu lực đã tính từng kỳ, tra theo mã, số đã ghi). ngung=True: thêm bản đã bị thay bằng bản khác chu kỳ, để kỳ cũ còn thiếu không biến mất."""
    (ds, theo), ghi, nay = nap(db), so_da_ghi(db), hom_nay()
    return [tinh(d, theo, ghi, nay) for d in ds if d['hl'] or ngung and d['chay'] and la_dau(d, theo) and cam_ket(d)], theo, ghi


# ---------- Ghi số từng kỳ ----------
THIEU_BANG = 'Nghiệm thu cần bằng chứng: chọn người phía khách kèm link, hoặc ghi ai xác nhận, ở đâu'


def _tim(theo, ghi, id_, ky):
    d, ky = theo.get(doc_int(id_, 'Mã điều khoản')), chuoi(ky, 10)
    if not d:
        raise Loi('Không có điều khoản này, hoặc hợp đồng còn là bản nháp', 404)
    while not la_dau(d, theo):
        d = theo[d['thay_boi']]
    if not cam_ket(d):
        raise Loi('Điều khoản này không có khối lượng, chu kỳ hay hạn nên không ghi theo kỳ')
    if (ky == 'mot') != (d['chu_ky'] == '') or ky != 'mot' and H.ma_ky(d['chu_ky'], H.khoang(ky)[0]) != ky:
        raise Loi('Kỳ không khớp với chu kỳ của điều khoản')
    o = lay_o(chuoi_ban(d, theo), ky, ghi, hom_nay())
    if not o:
        raise Loi('Kỳ này nằm ngoài thời hạn của hợp đồng')
    return d, o


def tim(db, id_, ky):
    """(bản đứng đầu, ô của kỳ). Gửi mã bản cũ cũng được, tự tìm bản đứng đầu."""
    return _tim(nap(db)[1], so_da_ghi(db), id_, ky)


def duoc_ghi(x, d):
    """Người sửa được hợp đồng, hoặc người giữ điều khoản phía mình."""
    return x.co('hd_sua') or x.co('ghi') and d['lam_id'] == x.user['id']


def _kiem(x, d, o, b, dt_id, bang, ghi_chu):
    """Đọc và kiểm số của một ô, trả các cột sẽ ghi. Không gọi dữ liệu để ghi nhiều ô một lần vẫn nhanh."""
    if not duoc_ghi(x, d):
        raise Loi('Chỉ người giữ điều khoản hoặc người sửa hợp đồng ghi được', 403)
    if 'luc' in b and chuoi(b['luc'], 30) != o['luc']:
        raise Loi('Kỳ này vừa được người khác ghi. Mở lại để xem số mới', 409)
    giao, nhan, cam = M.so_thuc(b.get('giao'), 'Đã giao'), M.so_thuc(b.get('nhan'), 'Đã nghiệm thu'), o['cam'] if o['rieng'] else None
    if 'cam' in b and x.co('hd_sua'):
        cam = M.so_thuc(b['cam'], 'Khối lượng chốt cho kỳ này')
        cam = None if cam == o['sl'] else cam
    if cam is not None and o['sl'] is not None and len(ghi_chu) < 5:
        raise Loi('Khối lượng kỳ này khác hợp đồng. Ghi rõ hai bên chốt ở đâu, ngày nào')
    if o['tt'] == 'toi' and giao is not None:
        raise Loi('Kỳ này chưa tới, chỉ chốt khối lượng được')
    if nhan is not None and (giao is None or nhan > giao):
        raise Loi('Số nghiệm thu không được nhiều hơn số đã giao')
    if nhan is not None and d['ben'] != 'khach' and not (dt_id and bang or len(ghi_chu) >= 5):
        raise Loi(THIEU_BANG)
    return dict(cam=cam, giao=giao, nhan=nhan, bang=bang, ghi_chu=ghi_chu, dt_id=dt_id)


def _luu(x, ds):
    """ds: [(điều khoản, ô, các cột)]. Ô đã có thì ghi đè, xóa hết số thì bỏ ô."""
    luc, uid = bay_gio(), x.user['id']
    bo = [(o['dk_id'], o['ky']) for _, o, m in ds if not any(v not in (None, '') for v in m.values())]
    x.db.executemany('DELETE FROM dv_dk_ky WHERE dk_id=? AND ky=?', bo)
    x.db.executemany('INSERT OR REPLACE INTO dv_dk_ky(dk_id,ky,cam,giao,nhan,bang,ghi_chu,dt_id,boi,luc,nhan_luc) VALUES(?,?,?,?,?,?,?,?,?,?,?)', [
        (o['dk_id'], o['ky'], *(m[c] for c in ('cam', 'giao', 'nhan', 'bang', 'ghi_chu', 'dt_id')), uid, luc, '' if m['nhan'] is None else o['nhan_luc'] if m['nhan'] == o['nhan'] and o['nhan_luc'] else luc) for _, o, m in ds if (o['dk_id'], o['ky']) not in bo])
    x.db.executemany("INSERT INTO dv_nk(loai,doi_id,user_id,viec,nd,luc) VALUES('dk',?,?,?,?,?)", [
        (d['id'], uid, f"Ghi {H.ten_ky(o['ky'])[:1].lower()}{H.ten_ky(o['ky'])[1:]}", ', '.join(f'{t} {gon(m[c])}' for t, c in (('chốt', 'cam'), ('đã giao', 'giao'), ('nghiệm thu', 'nhan')) if m[c] is not None) or 'Không còn số nào', luc) for d, o, m in ds])


def luu_ky(x, b):
    """{id, ky, cam, giao, nhan, dt_id, bang, ghi_chu, luc}: luc là lần ghi trước mà màn đang hiện, khác thì báo có người vừa sửa."""
    d, o = tim(x.db, b.get('id'), b.get('ky'))
    m = _kiem(x, d, o, b, H.doc_dt(x.db, b.get('dt_id'), 'Người xác nhận phía khách', o['dt_id']), dich_vu.doc_link(b.get('bang'), 'Link bằng chứng'), chuoi(b.get('ghi_chu'), 1000))
    if not o['luc'] and not any(v not in (None, '') for v in m.values()):
        raise Loi('Chưa nhập gì để lưu')
    _luu(x, [(d, o, m)])
    return d['id']


def luu_ca_ky(x, b):
    """{ky, ds: [{id, giao, nhan, luc}], dt_id, bang, ghi_chu}: ghi nhiều cam kết của một kỳ, chung một báo cáo đã ký. Ô không đổi số thì bỏ qua. Một ô sai thì không ghi ô nào.
    Nghiệm thu đổi thì phải có bằng chứng của lần này, ghi chú cũ (thường là chỗ hai bên chốt lại khối lượng) được giữ, không tính là bằng chứng."""
    ds, theo, ghi = b.get('ds'), nap(x.db)[1], so_da_ghi(x.db)
    if not isinstance(ds, list) or not 0 < len(ds) <= 100 or not all(isinstance(r, dict) for r in ds):
        raise Loi('Mỗi lần ghi từ 1 tới 100 cam kết')
    dt_id, bang, ghi_chu, ra = H.doc_dt(x.db, b.get('dt_id'), 'Người xác nhận phía khách'), dich_vu.doc_link(b.get('bang'), 'Link bằng chứng'), chuoi(b.get('ghi_chu'), 1000), {}
    for r in ds:
        d, o = _tim(theo, ghi, r.get('id'), b.get('ky'))
        try:
            giao, nhan = M.so_thuc(r.get('giao'), 'Đã giao'), M.so_thuc(r.get('nhan'), 'Đã nghiệm thu')
            if (giao, nhan) == (o['giao'], o['nhan']):
                continue
            if nhan is not None and nhan != o['nhan'] and d['ben'] != 'khach' and not (dt_id and bang or len(ghi_chu) >= 5):
                raise Loi(THIEU_BANG)
            chu = '\n'.join(dict.fromkeys(c for c in (o['ghi_chu'], ghi_chu) if c))[:1000]
            ra[d['id']] = (d, o, _kiem(x, d, o, {k: r[k] for k in ('giao', 'nhan', 'luc') if k in r}, dt_id or o['dt_id'], bang or o['bang'], chu))
        except Loi as e:
            raise Loi(f"{d['ten']}: {e.msg[:1].lower()}{e.msg[1:]}", e.code) from None
    if not ra:
        raise Loi('Chưa đổi số nào để lưu')
    _luu(x, list(ra.values()))
    return len(ra)
