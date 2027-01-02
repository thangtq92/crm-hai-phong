"""Phép đối chiếu cùng một con số ở hai nơi, khai như kiem_so_phep.py, chạy ở kiem_so.py. Chỉ đọc và báo chỗ lệch, không sửa số.

khop_gom: dự án đang bật mà Trung tâm quá TRE phút chưa gom được số. khop_ngay: bảng so_ngay của Trung tâm so với hỏi lại dự án, SO_NGAY ngày tới hết hôm qua.
khop_du_bao: dự báo tháng nhỏ hơn số đã bán. khop_hom_nay: số hôm nay ở Tổng quan (đã gom) so với số dự án trả thẳng cho Tổng quan 360.
Mỗi dòng có thêm 'ngay' để kiem_so_viec.py xếp lệch cùng ngày về chung một gốc. Dự án không hỏi được thì vào phần lỗi, không tính là khớp."""
import datetime as dt
import json
import time
from types import SimpleNamespace

from . import du_an, gom, nen, phan_luong
from . import toan_canh as tc
from .kiem_so_phep import ChuaNguon, _dang_bat, _vn, dong, phep
from .nen import bay_gio, hom_nay, rows

TRE, SO_NGAY, CHO = 15, 90, 20  # phút; ngày; giây chờ mỗi dự án
GOC = 'khop_gom'
TEN = {'khach_moi': 'Khách mới', 'don_moi': 'Đơn mới', 'doanh_so': 'Doanh số', 'tien_giao': 'Tiền đơn đã giao', 'tien_thu': 'Tiền đã thu', 'don_hoan': 'Đơn hoàn, hủy', 'tien_hoan': 'Tiền hoàn, hủy', 'lien_he': 'Lần liên hệ'}
TIEN = ('doanh_so', 'tien_giao', 'tien_thu', 'tien_hoan')
HAI_NOI = (('don_moi', 'don'), ('doanh_so', 'tien'))  # (tên trong bảng đã gom, tên trong Tổng quan 360)
_MO = time.monotonic()  # lúc Trung tâm mở


def _bat():
    """Dự án đang bật kèm luc: lượt gom gần nhất, '' là chưa gom lần nào; khoa: các chỉ số dự án có nộp."""
    ds = _dang_bat()
    if not ds:
        raise ChuaNguon('Chưa có dự án nào đang bật')
    so = {r['du_an_id']: r for r in rows(nen.db().execute('SELECT du_an_id,luc,khoa FROM so_nay'))}
    return [d | {'luc': (so.get(d['id']) or {}).get('luc') or '', 'khoa': json.loads((so.get(d['id']) or {}).get('khoa') or '[]')} for d in ds]


def _tre(luc):
    return luc < (dt.datetime.fromisoformat(bay_gio()) - dt.timedelta(minutes=TRE)).isoformat(timespec='seconds')


def _chu(k, v):
    return 'chưa có số' if v is None else f'{round(v):,}'.replace(',', '.') + ('đ' if k in TIEN else '')


def _lech(k, a, b):
    """'' nếu hai số bằng nhau. a None là nơi đó chưa có số."""
    lech = (a or 0) - b
    return '' if abs(lech) < 1 else f"Lệch {_chu(k, abs(lech))}, Trung tâm {'nhiều' if lech > 0 else 'ít'} hơn"


def _bang(tu, den):
    """{(id dự án, ngày, chỉ số): số} đã gom ở Trung tâm. Ngày không có dòng nghĩa là 0, nếu lượt gom đã chạm tới ngày đó."""
    return {(r[0], r[1], r[2]): r[3] for r in nen.db().execute('SELECT du_an_id,ngay,khoa,gia_tri FROM so_ngay WHERE ngay BETWEEN ? AND ?', (tu, den))}


@phep(GOC, f'Dự án quá {TRE} phút chưa gom số về Trung tâm', 'khop', 'nguy', duong='#du-an', vi_sao='Tổng quan, tin sáng, mục tiêu đều lấy số đã gom. Dự án chưa gom thì các số đó thiếu phần của nó.',
      cach_sua='Xem dự án có đang chạy không. Đang chạy mà vẫn không gom thì xem Sổ lỗi.')
def chua_gom():
    ds, loi = [], {}
    for d in _bat():
        if not _tre(d['luc']):
            continue
        if time.monotonic() - _MO < TRE * 60 or du_an.nghi_theo_lenh(d['ma']):
            loi[d['ma']] = 'Vừa mở lại, chờ lượt gom'
            continue
        luc = d['luc']
        ds.append(dong(f"gom:{d['ma']}", f"{d['ten']} chưa gom số" + (f' từ {luc[11:16]} ngày {_vn(luc)}' if luc else ' lần nào'),
                       f"Lượt gom gần nhất ở Trung tâm: {f'{luc[11:16]} ngày {_vn(luc)}' if luc else 'chưa có'}. Dự án đang bật nên phải có lượt mới trong {TRE} phút", da=d['ma'], ngay=luc[:10], luc=luc))
    return ds, loi


@phep('khop_ngay', f'Số từng ngày ở Trung tâm khác số trong dự án, {SO_NGAY} ngày', 'khop', 'canh', duong='#tong-quan', vi_sao='Cùng một ngày mà Tổng quan và màn trong dự án ra hai số.',
      cach_sua='Ngày trong 45 ngày gần đây tự lấy lại vài phút một lần, ngày cũ hơn lấy lại sau 2 giờ sáng. Qua lượt đó vẫn lệch là lỗi của phần gom số.')
def tung_ngay():
    den = gom._cong(hom_nay(), -1)
    tu = gom._cong(den, 1 - SO_NGAY)
    hoi = phan_luong.hoi([d['ma'] for d in _bat()], lambda ma: du_an.goi(ma, 'GET', f'/noi-bo/so-ngay?tu={tu}&den={den}', cho=CHO), CHO, 'Số liệu')
    ds, loi, bang = [], {}, _bang(tu, den)  # đọc sau khi hỏi: hai số cách nhau ít nhất
    ngay = [gom._cong(den, -i) for i in range(SO_NGAY)]
    for d in _bat():
        kq = hoi.get(d['ma'], phan_luong.HONG)
        if isinstance(kq, str) or not isinstance(kq, dict) or not isinstance(kq.get('ngay') or {}, dict):
            loi[d['ma']] = kq if isinstance(kq, str) else 'Dự án trả số chưa đúng dạng'
            continue
        if not d['luc']:
            loi[d['ma']] = 'Trung tâm chưa gom lần nào'
            continue
        cua = {} if kq.get('chi_mau') else kq.get('ngay') or {}  # cùng luật với gom._lay: dự án mới có mỗi khách mẫu thì chưa có số
        for n in ngay:
            o = cua.get(n) if isinstance(cua.get(n), dict) else {}
            for k in gom.KHOA:
                b = o.get(k) if isinstance(o.get(k), (int, float)) else 0
                a = bang.get((d['id'], n, k), 0) if gom.co_phan(d['luc'], n) else None
                if chu := _lech(k, a, b):
                    ds.append(dong(f"{d['ma']}:{n}:{k}", f"{TEN[k]} ngày {_vn(n)}, {d['ten']}", f'Trung tâm đã gom: {_chu(k, a)}. Hỏi lại dự án: {_chu(k, b)}. {chu}', da=d['ma'], ngay=n))
    return ds, loi


@phep('khop_du_bao', 'Dự báo tháng nhỏ hơn số đã bán', 'khop', 'canh', duong='#tong-quan', vi_sao='Cả tháng không thể ít hơn phần đã bán, nên phép dự báo đang thiếu số.', cach_sua='Xem dự án đó đã gom đủ số chưa. Đủ rồi mà vẫn lệch là lỗi của phép dự báo.')
def du_bao():
    ds = [d | {'tat': False, 'ky': d['khoa']} for d in _bat() if d['loai'] != 'dich_vu']
    dat = tc._dat()
    t, nay, ten = tc._thang(SimpleNamespace(db=nen.db()), ds, lambda ma: tc.DAT0 | dat.get(ma, {})), hom_nay(), {d['ma']: d for d in ds}
    if not t['theo']:
        raise ChuaNguon('Chưa dự án nào nộp doanh số')

    def so(khoa, ten_, da, bao):
        return dong(f'{khoa}:{nay[:7]}', f'Dự báo tháng {nay[5:7]}/{nay[:4]}, {ten_}', f"Tổng quan, Dự báo cả tháng: {_chu('doanh_so', bao)}. Tổng quan, Từ đầu tháng: {_chu('doanh_so', da)}. Dự báo thiếu {_chu('doanh_so', da - bao)}", da=khoa, ngay=nay)
    co = [r for r in t['theo'] if r['du_bao'] is not None and r['da'] is not None]
    kq = [so(r['ma'], ten[r['ma']]['ten'], r['da'], r['du_bao']) for r in co if r['du_bao'] < r['da']]
    if t['du_bao'] is not None and t['da_bat'] is not None and t['du_bao'] < t['da_bat']:
        kq.append(so('tt', 'mọi dự án', t['da_bat'], t['du_bao']))
    return kq, {d['ma']: 'Chưa gom đủ số hôm nay' for d in ds if not gom.du_toi(d['luc'], nay) and (not d['luc'] or 'doanh_so' in d['khoa'])}


def _lam_moi(ds):
    """Gom tươi như lúc có người mở Tổng quan, để hai số so với nhau cách nhau vài giây. Trả các mã chưa có số mới."""
    dau, con = bay_gio(), {d['ma'] for d in ds}
    for _ in range(2):  # lượt đang chạy dở có thể bắt đầu từ trước
        het = time.monotonic() + CHO
        for t in [gom.lay(ma) for ma in con]:
            t.join(max(0, het - time.monotonic()))
        con = {d['ma'] for d in _bat() if d['ma'] in con and d['luc'] < dau}
        if not con:
            break
    return con


@phep('khop_hom_nay', 'Số hôm nay ở hai nơi khác nhau', 'khop', 'canh', duong='#tong-quan', vi_sao='Ô số và phần chi tiết của Tổng quan lấy từ hai đường, lẽ ra phải bằng nhau.', cach_sua='Dự án chưa gom đúng giờ thì xử lý chuyện đó trước. Không phải vậy là lỗi của phần tính số.')
def hom_nay_hai_noi():
    con, nay, loi, lech = [d for d in _bat() if 'doanh_so' in d['khoa'] or 'don_moi' in d['khoa']], hom_nay(), {}, {}
    if not con:
        raise ChuaNguon('Chưa dự án nào nộp đơn, doanh số')
    for _ in range(2):  # lệch thì lấy lại một lần nữa: có thể vừa lên đơn giữa hai lần hỏi
        cu = _lam_moi([d for d in con if not _tre(d['luc'])])  # dự án đã trễ thì để nguyên, chỗ lệch nằm dưới gốc chưa gom
        hoi = phan_luong.hoi([d['ma'] for d in con if d['ma'] not in cu], lambda ma: tc._lay(ma, nay, nay), tc.CHO, 'Số liệu')
        bang, luc, lai = _bang(nay, nay), {d['ma']: d['luc'] for d in _bat()}, []
        for d in con:
            kq = hoi.get(d['ma'], 'Chưa lấy được số mới để so')
            lech.pop(d['ma'], None)
            loi.pop(d['ma'], None)
            if isinstance(kq, str):
                loi[d['ma']] = kq
                continue
            ds = []
            for k, k2 in HAI_NOI:
                b = kq['nay'].get(k2)
                a = bang.get((d['id'], nay, k), 0) if gom.co_phan(luc.get(d['ma'], ''), nay) else None
                if k in d['khoa'] and isinstance(b, (int, float)) and (chu := _lech(k, a, b)):
                    ds.append(dong(f"{d['ma']}:{nay}:{k}", f"{TEN[k]} hôm nay {_vn(nay)}, {d['ten']}", f'Tổng quan, số đã gom: {_chu(k, a)}. Tổng quan 360, hỏi thẳng dự án: {_chu(k, b)}. {chu}', da=d['ma'], ngay=nay))
            if ds:
                lech[d['ma']] = ds
                lai.append(d)
        con = [d for d in lai if not _tre(d['luc'])]
        if not con:
            break
    return [r for ds in lech.values() for r in ds], loi
