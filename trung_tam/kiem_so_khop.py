"""Phép đối chiếu cùng một con số ở hai nơi, khai như kiem_so_phep.py, chạy ở kiem_so.py. Chỉ đọc và báo chỗ lệch, không sửa số.

khop_gom: dự án đang bật mà quá TRE phút Trung tâm chưa lấy được số. khop_tron: lượt lấy trọn quá HAN_CHO giờ chưa chạy xong, lúc đó khop_gom cũng không được coi là đạt. khop_ngay: bảng so_ngay của Trung tâm so với hỏi lại dự án, SO_NGAY ngày tới hết hôm qua, đủ tám chỉ số.
khop_hom_nay: số hôm nay đã lấy về so với số dự án trả thẳng cho Tổng quan 360, chỉ hai chỉ số ở HAI_NOI.
Mỗi phép trả (dòng lệch, {mã dự án: vì sao chưa so được}, {mã dự án: [ngày đã so lại và mọi chỉ số bằng nhau]}). Chỉ phần thứ ba mới là bằng chứng đã khớp; không thấy dòng lệch thì chưa phải.
Ngày còn lệch ở lượt trước, hoặc đang nằm trong việc chưa khớp, thì lượt sau so lại đúng ngày đó, kể cả đã sang ngày mới hay quá SO_NGAY ngày (_treo).
Dòng của ngày nằm ngoài GAN ngày có thêm 'toan': lúc bắt đầu lượt lấy trọn gần nhất, để biết số cũ đã được lấy lại chưa. Chờ lượt đó tối đa HAN_CHO giờ.
Phép nhận chi: chỉ hỏi các mã dự án này (lượt hai, kiem_so_hai.py). Bỏ trống là mọi dự án đang bật."""
import json
import time

from . import du_an, gom, nen, phan_luong
from . import toan_canh as tc
from .kiem_so_phep import ChuaNguon, _dang_bat, _vn, dong, phep
from .kiem_so_nho import CHO_DB, GAN, GOC, HAN_CHO, QUA_XA, TRON, TRON_HAN, XA, _qua, treo as _treo, tron_han
from .nen import bay_gio, hom_nay, rows

TRE, SO_NGAY, CHO = 15, 90, 20  # phút; ngày; giây chờ mỗi dự án
GOP = 30  # ngày: các ngày hỏi lại cách nhau tới chừng này thì hỏi chung một câu
TEN = {'khach_moi': 'Khách mới', 'don_moi': 'Đơn mới', 'doanh_so': 'Doanh số', 'tien_giao': 'Tiền đơn đã giao', 'tien_thu': 'Tiền đã thu', 'don_hoan': 'Đơn hoàn, hủy', 'tien_hoan': 'Tiền hoàn, hủy', 'lien_he': 'Lần liên hệ'}
TIEN = ('doanh_so', 'tien_giao', 'tien_thu', 'tien_hoan')
HAI_NOI = (('don_moi', 'don'), ('doanh_so', 'tien'))  # (tên trong bảng đã gom, tên trong Tổng quan 360)
_MO = time.monotonic()  # lúc Trung tâm mở


def _bat(chi=None):
    """Dự án đang bật (chi: chỉ các mã này) kèm luc: lượt lấy số gần nhất, '' là chưa lần nào; toan: lượt lấy trọn gần nhất; khoa: các chỉ số dự án có nộp."""
    ds = [d for d in _dang_bat() if chi is None or d['ma'] in chi]
    if not ds:
        raise ChuaNguon('Chưa có dự án nào đang bật')
    so = {r['du_an_id']: r for r in rows(nen.db().execute('SELECT du_an_id,luc,khoa,toan_bo FROM so_nay'))}
    return [d | {'luc': (so.get(d['id']) or {}).get('luc') or '', 'toan': (so.get(d['id']) or {}).get('toan_bo') or '', 'khoa': json.loads((so.get(d['id']) or {}).get('khoa') or '[]')} for d in ds]


def _tre(luc):
    return _qua(luc, TRE)


def _chu(k, v):
    return 'chưa có số' if v is None else f'{round(v):,}'.replace(',', '.') + ('đ' if k in TIEN else '')


def _lech(k, a, b):
    """'' nếu hai số bằng nhau. a None là nơi đó chưa có số."""
    lech = (a or 0) - b
    return '' if abs(lech) < 1 else f"Lệch {_chu(k, abs(lech))}, Trung tâm {'nhiều' if lech > 0 else 'ít'} hơn"


def _bang(tu, den):
    """{(id dự án, ngày, chỉ số): số} đã lấy về Trung tâm. Ngày không có dòng nghĩa là 0, nếu lượt lấy số đã chạm tới ngày đó."""
    return {(r[0], r[1], r[2]): r[3] for r in nen.db().execute('SELECT du_an_id,ngay,khoa,gia_tri FROM so_ngay WHERE ngay BETWEEN ? AND ?', (tu, den))}


def pham_vi():
    """Cho màn ghi rõ đang so những gì, để không ai hiểu nhầm là mọi con số."""
    return {'nay': [TEN[k] for k, _ in HAI_NOI], 'cu': [TEN[k] for k in gom.KHOA], 'so_ngay': SO_NGAY, 'cho': CHO_DB}


def _lam_moi(ds):
    """Lấy số tươi như lúc có người mở Tổng quan, để hai số so với nhau cách nhau vài giây. Trả các mã chưa có số mới."""
    dau, con = bay_gio(), {d['ma'] for d in ds}
    for _ in range(2):  # lượt đang chạy dở có thể bắt đầu từ trước
        het = time.monotonic() + CHO
        for t in [gom.lay(ma) for ma in con]:
            t.join(max(0, het - time.monotonic()))
        con = {d['ma'] for d in _bat() if d['ma'] in con and d['luc'] < dau}
        if not con:
            break
    return con


def _dong_lech(d, n, k, ten, ct):
    return dong(f"{d['ma']}:{n}:{k}", f"{TEN[k]} {ten}, {d['ten']}", ct, da=d['ma'], ngay=n, **({'toan': d['toan']} if n < gom._cong(hom_nay(), -GAN) else {}))


@phep(GOC, f'Quá {TRE} phút chưa lấy được số từ dự án', 'khop', 'nguy', duong='#du-an', vi_sao='Tổng quan, tin sáng, mục tiêu đều dùng số Trung tâm lấy từ dự án. Dự án chưa lấy được thì các số đó thiếu phần của nó.',
      cach_sua='Xem dự án có đang chạy không. Đang chạy mà vẫn không lấy được số thì xem Sổ lỗi.')
def chua_gom(chi=None):
    ds, loi, bang = [], {}, {}
    for d in _bat(chi):
        if not _tre(d['luc']):
            bang[d['ma']] = ['']
            if tron_han(d['toan']):  # vẫn lấy được số gần đây nhưng số cũ thì không: phép này chưa được coi là đạt
                loi[d['ma']] = TRON_HAN
            continue
        if time.monotonic() - _MO < TRE * 60 or du_an.nghi_theo_lenh(d['ma']):
            loi[d['ma']] = 'Vừa mở lại, chờ lượt lấy số'
            continue
        luc = d['luc']
        ds.append(dong(f"gom:{d['ma']}", f"Chưa lấy được số từ {d['ten']}" + (f' kể từ {luc[11:16]} ngày {_vn(luc)}' if luc else ' lần nào'),
                       f"Lượt lấy số gần nhất: {f'{luc[11:16]} ngày {_vn(luc)}' if luc else 'chưa có'}. Dự án đang bật nên phải có lượt mới trong {TRE} phút", da=d['ma'], ngay=luc[:10], luc=luc))
    return ds, loi, bang


@phep(TRON, f'Quá {HAN_CHO} giờ chưa lấy trọn được số từ dự án', 'khop', 'nguy', duong='#tong-quan', vi_sao=f'Số cũ hơn {GAN + 1} ngày chỉ được lấy lại ở lượt lấy trọn sau 2 giờ sáng. Lượt đó không xong thì đơn cũ bị hoàn, bị sửa không về tới Trung tâm.',
      cach_sua='Xem Sổ lỗi lúc 2 giờ sáng để biết lượt lấy số hỏng ở đâu. Sửa xong thì mở lại dự án hoặc chờ lượt đêm sau.')
def chua_tron(chi=None):
    ds, loi, bang = [], {}, {}
    for d in _bat(chi):
        ma, luc = d['ma'], d['toan']
        if not tron_han(luc):
            bang[ma] = ['']
        elif _tre(d['luc']):
            loi[ma] = 'Trung tâm chưa lấy được số từ dự án'  # đã có khop_gom báo, không thêm gốc thứ hai
        elif time.monotonic() - _MO < TRE * 60 or du_an.nghi_theo_lenh(ma):
            loi[ma] = 'Vừa mở lại, chờ lượt lấy trọn'
        else:
            khi = f'{luc[11:16]} ngày {_vn(luc)}' if luc else ''
            ds.append(dong(f'tron:{ma}', f"Lượt lấy trọn số của {d['ten']} chưa chạy xong" + (f' kể từ {khi}' if luc else ' lần nào'),
                           f"Lượt lấy trọn gần nhất: {khi or 'chưa có'}. Mỗi đêm phải có một lượt, chờ tối đa {HAN_CHO} giờ", da=ma, ngay=luc[:10], luc=luc) | {'moi': not luc})
    return ds, loi, bang


def _quang(ds):
    """[[từ, đến]] từ các ngày xếp mới trước cũ sau: gần nhau thì gộp một quãng, để một ngày cũ không kéo theo cả năm."""
    ra = []
    for n in ds:
        if ra and gom._cong(n, GOP) >= ra[-1][0]:
            ra[-1][0] = n
        else:
            ra.append([n, n])
    return ra


def _hoi_ngay(ma, ds):
    """Số từng ngày dự án trả, mọi quãng cộng lại trong CHO giây. Một quãng hỏng là cả dự án chưa so được."""
    het, ra = time.monotonic() + CHO, {'ngay': {}}
    for tu, den in _quang(ds):
        con = het - time.monotonic()
        if con < 1:
            raise nen.Loi(phan_luong.CHAM, 504)
        kq = du_an.goi(ma, 'GET', f'/noi-bo/so-ngay?tu={tu}&den={den}', cho=con)
        if not isinstance(kq, dict) or not isinstance(kq.get('ngay') or {}, dict):
            raise nen.Loi('Dự án trả số chưa đúng dạng', 502)
        ra['ngay'].update(kq.get('ngay') or {})
        ra['chi_mau'] = kq.get('chi_mau')
    return ra


def _mot_ngay(d, n, so, bang):
    """(các dòng lệch, đã so được đủ tám chỉ số chưa) của một ngày. so: {chỉ số: số} dự án vừa trả."""
    ds, du, co = [], True, gom.co_phan(d['luc'], n)
    for k in gom.KHOA:
        b = so.get(k, 0)
        if not isinstance(b, (int, float)):
            du = False
            continue
        a = bang.get((d['id'], n, k), 0) if co else None
        if chu := _lech(k, a, b):
            ds.append(_dong_lech(d, n, k, f'ngày {_vn(n)}', f'Trung tâm đã lấy về: {_chu(k, a)}. Hỏi lại dự án: {_chu(k, b)}. {chu}'))
    return ds, du and co


@phep('khop_ngay', f'Số từng ngày ở Trung tâm khác số trong dự án, {SO_NGAY} ngày', 'khop', 'canh', duong='#tong-quan', vi_sao='Cùng một ngày mà Tổng quan và màn trong dự án ra hai số.',
      cach_sua=f'Ngày trong {GAN + 1} ngày gần đây tự lấy lại vài phút một lần, ngày cũ hơn lấy lại sau 2 giờ sáng. Qua lượt đó vẫn lệch là lỗi của phần lấy số từ dự án.')
def tung_ngay(chi=None):
    den, moc, treo = gom._cong(hom_nay(), -1), gom._cong(hom_nay(), -GAN), _treo('khop_ngay')
    thuong, xa = {gom._cong(den, -i) for i in range(SO_NGAY)}, gom._cong(hom_nay(), -XA)
    con, lech, loi, bang = _bat(chi), {}, {}, {}
    ngay = {d['ma']: sorted((n for n in thuong | treo.get(d['ma'], set()) if xa <= n <= den), reverse=True) for d in con}
    for lan in range(2):  # lệch ở ngày gần đây thì lấy số tươi rồi so lại: có thể vừa có đơn giữa hai lượt lấy số
        hoi = phan_luong.hoi([d['ma'] for d in con], lambda ma: _hoi_ngay(ma, ngay[ma]), CHO, 'Số liệu')
        moi = {d['ma']: d for d in _bat()}  # đọc lúc lấy số trước khi đọc bảng: bảng chỉ có thể mới hơn
        so, lai = _bang(min((ngay[d['ma']][-1] for d in con), default=den), den), []
        for d in con:
            ma, kq, d = d['ma'], hoi.get(d['ma'], phan_luong.HONG), moi.get(d['ma'], d)
            for o in (lech, loi, bang):
                o.pop(ma, None)
            if isinstance(kq, str):
                loi[ma] = kq
                continue
            if not d['luc']:
                loi[ma] = 'Trung tâm chưa lấy số lần nào'
                continue
            cua = dict.fromkeys(ngay[ma], {}) if kq.get('chi_mau') else kq['ngay']  # cùng luật với gom._lay: dự án mới có mỗi khách mẫu thì chưa có số
            lech[ma], bang[ma] = [], []
            for n in ngay[ma]:
                ds, du = _mot_ngay(d, n, cua.get(n) if isinstance(cua.get(n), dict) else {}, so)
                lech[ma] += ds
                if not du or not isinstance(cua.get(n), dict):
                    loi[ma] = 'Có ngày chưa đủ số để so'
                elif not ds:
                    bang[ma].append(n)
            if not lan and not _tre(d['luc']) and any(r['ngay'] >= moc for r in lech[ma]):  # dự án đã trễ thì để nguyên, chỗ lệch nằm dưới gốc chưa lấy được số
                lai.append(d)
        if not lai:
            break
        cu = _lam_moi(lai)
        for ma in cu:
            lech[ma], loi[ma] = [r for r in lech[ma] if r['ngay'] < moc], 'Chưa lấy được số mới để so'
        con = [d for d in lai if d['ma'] not in cu]
        if not con:
            break
    _ghi_xa(loi, treo, ngay, xa)
    return [r for ma in ngay for r in lech.get(ma, [])], loi, bang


def _ghi_xa(loi, treo, cac_ma, xa):
    """Còn ngày lệch nằm trong việc mà đã quá xa: nói là chưa so được, không im lặng."""
    for ma in cac_ma:
        if any(n < xa for n in treo.get(ma, ())):
            loi.setdefault(ma, QUA_XA)


def _hai_noi(d, n, kq, bang, luc):
    """(các dòng lệch, đã so được đủ các chỉ số dự án có nộp chưa) giữa bảng đã lấy về và Tổng quan 360 của ngày n."""
    ds, du, co, nay = [], True, gom.co_phan(luc, n), n == hom_nay()
    for k, k2 in HAI_NOI:
        if k not in d['khoa']:
            continue
        b, a = kq['nay'].get(k2), bang.get((d['id'], n, k), 0) if co else None
        if not isinstance(b, (int, float)):
            du = False
        elif chu := _lech(k, a, b):
            ds.append(_dong_lech(d, n, k, f"{'hôm nay' if nay else 'ngày'} {_vn(n)}", f'Tổng quan, số đã lấy về: {_chu(k, a)}. Tổng quan 360, hỏi thẳng dự án: {_chu(k, b)}. {chu}'))
    return ds, du and co


def _hoi_cu(ma, ngay):
    """{ngày: số Tổng quan 360 hoặc câu báo lỗi} của các ngày đã qua, hỏi lần lượt trong CHO giây."""
    ra, het = {}, time.monotonic() + CHO - tc.CHO
    for n in ngay:
        try:
            ra[n] = tc._lay(ma, n, n) if time.monotonic() < het else phan_luong.CHAM
        except nen.Loi as e:
            ra[n] = e.msg
    return ra


@phep('khop_hom_nay', 'Số trong ngày ở Tổng quan khác số hỏi thẳng dự án', 'khop', 'canh', duong='#tong-quan', vi_sao='Ô số và phần chi tiết của Tổng quan lấy từ hai đường, lẽ ra phải bằng nhau.', cach_sua='Dự án chưa lấy được số đúng giờ thì xử lý chuyện đó trước. Không phải vậy là lỗi của phần tính số.')
def hom_nay_hai_noi(chi=None):
    con, nay, loi, lech, bang = [d for d in _bat(chi) if 'doanh_so' in d['khoa'] or 'don_moi' in d['khoa']], hom_nay(), {}, {}, {}
    if not con:
        raise ChuaNguon('Chưa dự án nào nộp đơn, doanh số')
    treo, xa = _treo('khop_hom_nay'), gom._cong(nay, -XA)
    cu = {d['ma']: sorted((n for n in treo.get(d['ma'], ()) if xa <= n < nay), reverse=True) for d in con}
    tre = {d['ma']: d for d in con if cu[d['ma']]}
    for _ in range(2):  # lệch thì lấy lại một lần nữa: có thể vừa lên đơn giữa hai lần hỏi
        hong = _lam_moi([d for d in con if not _tre(d['luc'])])  # dự án đã trễ thì để nguyên, chỗ lệch nằm dưới gốc chưa lấy được số
        hoi = phan_luong.hoi([d['ma'] for d in con if d['ma'] not in hong], lambda ma: tc._lay(ma, nay, nay), tc.CHO, 'Số liệu')
        luc, so, lai = {d['ma']: d['luc'] for d in _bat()}, _bang(nay, nay), []
        for d in con:
            ma, kq = d['ma'], hoi.get(d['ma'], 'Chưa lấy được số mới để so')
            for o in (lech, loi, bang):
                o.pop(ma, None)
            if isinstance(kq, str):
                loi[ma] = kq
                continue
            ds, du = _hai_noi(d, nay, kq, so, luc.get(ma, ''))
            if ds:
                lech[ma] = ds
                lai.append(d)
            elif du:
                bang[ma] = [nay]
            else:
                loi[ma] = 'Chưa đủ số của hôm nay để so'
        con = [d for d in lai if not _tre(d['luc'])]
        if not con:
            break
    if tre:  # lệch của ngày đã qua: so lại đúng ngày đó, không coi sang ngày mới là hết lệch
        hoi, moi = phan_luong.hoi(list(tre), lambda ma: _hoi_cu(ma, cu[ma]), CHO, 'Số liệu'), {d['ma']: d for d in _bat()}
        so = _bang(min(n for ma in tre for n in cu[ma]), gom._cong(nay, -1))
        for ma, d in tre.items():
            kq, d = hoi.get(ma, phan_luong.HONG), moi.get(ma, d)
            for n in cu[ma]:
                o = kq if isinstance(kq, str) else kq[n]
                ds, du = ([], False) if isinstance(o, str) else _hai_noi(d, n, o, so, d['luc'])
                lech.setdefault(ma, []).extend(ds)
                if ds:
                    continue
                if du:
                    bang.setdefault(ma, []).append(n)
                else:
                    loi.setdefault(ma, o if isinstance(o, str) else f'Chưa đủ số ngày {_vn(n)} để so')
    _ghi_xa(loi, treo, cu, xa)
    return [r for ds in lech.values() for r in ds], loi, bang
