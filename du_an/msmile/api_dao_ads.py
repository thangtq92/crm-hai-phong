"""Thẻ Tra cứu camp của màn "Tăng, tắt, lên camp": số từng chiến dịch theo từng ngày. Tổng, từng dòng camp lấy thẳng từ Phân tích Ads nên hai màn luôn cùng một số.
Chỉ tính quảng cáo tin nhắn (mess=1), đơn đã chốt. Không trả tên, số khách.
Lời khuyên cho camp đang bật lấy ở api_camp.viec, cùng một luật với thẻ Quyết định, không tự suy từ ROAS ở đây."""
from collections import defaultdict
from datetime import date

from crm.core import Loi, cong_ngay, hom_nay, route

from . import ads, ads_cay, anh_qc, api_camp, fb_kho, fb_lenh, nguon_so  # noqa: F401  ads_cay, fb_kho, fb_lenh: các đường dẫn /api/fb/...
from . import api_mau_qc, api_so_thu_qc  # noqa: F401  thẻ Mẫu và theo dõi: /api/mau/..., /api/camp/theo_khuyen
from . import api_phan_tich as pt
from .api_ads import _khoang, _nap_luc

TOI_DA = 200  # số ngày nhiều nhất một lần xem


def _tung_ngay(db, tu, den):
    """{(camp, tk): {ngày: [chi, doanh thu, đơn, phần giữ lại sau hoàn x 10.000]}}, cùng điều kiện với api_phan_tich.tinh."""
    ra = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))
    phan = pt.muc_hoan.phan(db)
    for r in db.execute(f'SELECT camp,tk,ngay,SUM(chi) FROM {nguon_so.ADS} WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY camp,tk,ngay', (tu, den)):
        ra[(r[0], r[1])][r[2]][0] = r[3] or 0
    for r in db.execute(f"""SELECT camp,tk,ngay,SUM(doanh_thu),COUNT(*) FROM {nguon_so.DON}
                           WHERE chot=1 AND mess=1 AND camp<>'' AND ngay BETWEEN ? AND ? GROUP BY camp,tk,ngay""", (tu, den)):
        ra[(r[0], r[1])][r[2]][1:] = [r[3] or 0, r[4], (r[3] or 0) * phan(r[2])]
    for r in db.execute(f"SELECT camp,tk,ngay,SUM(doanh_thu) FROM {nguon_so.HOAN} WHERE chot=1 AND mess=1 AND camp<>'' AND ngay BETWEEN ? AND ? GROUP BY camp,tk,ngay", (tu, den)):
        ra[(r[0], r[1])][r[2]][3] += (r[3] or 0) * phan(r[2])
    return ra


@route('GET', '/api/ads/dao', quyen='ms_ads')
def dao(x):
    """Bỏ trống ngày là 7 ngày gần nhất đủ số. ky=3, 30, thang, ky_nay, ky_truoc cũng dừng ở ngày cuối đủ số, để ngày còn thiếu số không làm lệch ROAS."""
    db, nd = x.db, ads.ngay_du(x.db)
    if not nd:
        return {'co_du_lieu': False, 'ngay_du': None, 'nap_luc': _nap_luc(db)}
    ky, dau_thang = x.q.get('ky'), hom_nay()[:8] + '01'
    if ky == '30':
        tu, den = cong_ngay(nd, -29), nd
    elif ky == '3':
        tu, den = ads.khoang(db, '3ngay')
    elif ky in ('nay', 'qua'):  # ngày lịch, có thể chưa đủ số: chỉ để theo dõi
        tu = den = cong_ngay(hom_nay(), -1 if ky == 'qua' else 0)
    elif ky == 'thang':
        tu, den = dau_thang, nd if nd >= dau_thang else hom_nay()
    elif ky in ('ky_nay', 'ky_truoc'):
        k = ads.ky(hom_nay())
        k = k if ky == 'ky_nay' else ads.ky(cong_ngay(k['tu'], -1))
        tu, den = k['tu'], min(k['den'], nd if nd >= k['tu'] else hom_nay())
    else:
        tu, den = _khoang(x.q) if x.q.get('tu') or x.q.get('den') else ads.khoang(db, '7ngay')
    dai = (date.fromisoformat(den) - date.fromisoformat(tu)).days + 1
    if dai > TOI_DA:
        raise Loi(f'Chọn tối đa {TOI_DA} ngày để xem lại từng ngày')
    ngay = [cong_ngay(tu, i) for i in range(dai)]
    t, tung = pt.tinh(db, tu, den, pt._loc({}), 'camp'), _tung_ngay(db, tu, den)
    s = api_camp.So(db)
    khuyen = {(r['camp'], r['tk']): dict(hanh_dong=r['hanh_dong'], pt=r['pt']) | {k: v for k, v in api_camp.viec(r).items() if k in ('nhom', 'noi')} for r in s.dang_chay()}
    camp = []
    for d in t['ds']:
        if not (d['chi'] or d['dt'] or d['don'] or d['dt_hoan']):
            continue  # camp gắn sao mà khoảng này không có số
        o = tung.get((d['camp'], d['tk']), {})
        chi, dt, don, giu = zip(*(o.get(n, (0, 0, 0, 0)) for n in ngay))
        camp.append(dict({k: d[k] for k in ('ten', 'tk', 'ma', 'page', 'bat', 'tuoi', 'ngan_sach', 'tin_nhan')}, loai=ads.loai_camp(d['ten']), chi=chi, dt=dt, don=don, giu=giu, khuyen=khuyen.get((d['camp'], d['tk']))))
    camp.sort(key=lambda c: (-sum(c['chi']), -sum(c['dt']), c['ten']))
    return dict(co_du_lieu=True, ngay_du=nd, nap_luc=_nap_luc(db), tu=tu, den=den, thieu_id=tu < ads.NGAY_CO_ID, ngay=ngay, hoa_von=round(pt.hoa_von(pt.con_lai(db, den)), 4), hoan=t['hoan'], hoan_ky=t['hoan_ky'], chung=t['chung'],
                nguong=t['nguong'], camp=camp, tong={k: t['tong'][k] for k in ('chi', 'dt', 'don', 'roas', 'hoa_hong')}, khac=t['khac'], sai_id=t['sai_id'], ten_goi=t['ten_goi'], anh_qc=anh_qc.cua_ma(db))


@route('GET', '/api/camp/tong_quan', quyen='ms_camp')
def tong_quan(x):
    """Dải số đầu thẻ Quyết định: tổng của một mốc, cùng cách tính và cùng nguồn với Phân tích Ads. ky: nay, qua, ba, bay."""
    db, k = x.db, x.q.get('ky') or 'nay'
    nay, qua = hom_nay(), cong_ngay(hom_nay(), -1)
    if k not in ('nay', 'qua', 'ba', 'bay'):
        raise Loi('Khoảng ngày chưa đúng')
    if not ads.ngay_du(db):
        return {'co': False}
    tu, den = {'nay': (nay, nay), 'qua': (qua, qua)}.get(k) or ads.khoang(db, '3ngay' if k == 'ba' else '7ngay')
    if tu > (db.execute(f'SELECT MAX(ngay) FROM {nguon_so.ADS}').fetchone()[0] or ''):
        return {'co': False, 'tu': tu, 'den': den}
    t = pt.tinh(db, tu, den, pt._loc({}), 'camp')
    co_don = (db.execute(f'SELECT MAX(ngay) FROM {nguon_so.DON}').fetchone()[0] or '') >= tu  # có chi mà chưa nạp đơn thì chưa thể nói lỗ hay lãng phí
    return dict(co=True, co_don=co_don, tu=tu, den=den, dt_tong=t['dt_tong'], don_tong=t['don_tong'], hoa_von=t['hoa_von'], hoan=t['hoan'], hoan_ky=t['hoan_ky'], chung=t['chung'], lang_phi={k: t['lang_phi'][k] for k in ('chi', 'camp', 'pt')},
                tong={k: t['tong'][k] for k in ('chi', 'dt', 'don', 'roas', 'chi_don', 'tb_don', 'ty_le', 'hoa_hong', 'danh_gia')})
