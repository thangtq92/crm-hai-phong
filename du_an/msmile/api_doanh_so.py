"""Doanh số từng ngày. Ngày có trong bảng Doanh số cũ thì lấy bảng đó, ngày khác lấy đơn trong CRM: đơn tạo ở đây và đơn từ POS Cake (trừ hủy, hoàn), không cộng hai nguồn. Đơn POS Cake có mã quảng cáo là doanh thu quảng cáo. Bảng cũ (ds_dong: đơn đã chốt, cộng tiền thu thêm của đơn đổi như báo cáo hàng ngày trong Sheet; số đơn chỉ đếm đơn chốt) và chi quảng cáo (ads_ngay)."""
import datetime as dt

from crm.core import Loi, cong_ngay, doc_ngay, hom_nay, route, rows
from crm.doanh_so import CON_HIEU_LUC, nhap

from . import ads

NGUON = f"""(SELECT ngay,sale,page,ma,chot,doi,so_luong,doanh_thu,camp,mess FROM ds_dong UNION ALL
  SELECT substr(o.created,1,10),COALESCE(u.name,''),o.page,COALESCE((SELECT ma FROM don_dong WHERE order_id=o.id ORDER BY id LIMIT 1),''),
    o.loai<>'Đổi',o.loai='Đổi',o.so_luong,o.total,COALESCE((SELECT quang_cao FROM don_pos WHERE order_id=o.id),''),1 FROM orders o LEFT JOIN users u ON u.id=o.user_id
  WHERE (o.cu=0 OR EXISTS(SELECT 1 FROM nguon_don n WHERE n.order_id=o.id)) AND o.{CON_HIEU_LUC} AND NOT {nhap()} AND substr(o.created,1,10) NOT IN(SELECT ngay FROM ds_dong))"""


def so_ngay(tu, den):
    return (dt.date.fromisoformat(den) - dt.date.fromisoformat(tu)).days


def _ngay(db, tu, den):
    """{ngày: {don, bo, dt, dt_qc, dt_khac, chi, roas}} đủ mọi ngày trong khoảng. Chi và doanh thu quảng cáo không gồm Shopee, như màn Kinh doanh."""
    ra, d = {}, tu
    while d <= den:
        ra[d] = dict(ngay=d, don=0, bo=0, dt=0, dt_qc=0, dt_doi=0, chi=0, roas=None)
        d = cong_ngay(d, 1)
    for r in db.execute(f"""SELECT ngay,SUM(chot) don,SUM(chot*so_luong) bo,SUM(doanh_thu) dt,TOTAL(CASE WHEN chot=1 AND camp<>'' AND mess=1 THEN doanh_thu END) qc,
                           TOTAL(CASE WHEN chot=0 THEN doanh_thu END) doi FROM {NGUON} WHERE (chot=1 OR doi=1) AND ngay BETWEEN ? AND ? GROUP BY ngay""", (tu, den)):
        ra[r['ngay']] |= dict(don=r['don'], bo=r['bo'] or 0, dt=r['dt'] or 0, dt_qc=int(r['qc']), dt_doi=int(r['doi']))
    for r in db.execute('SELECT ngay,SUM(chi) chi FROM ads_ngay WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY ngay', (tu, den)):
        ra[r['ngay']]['chi'] = r['chi'] or 0
    for o in ra.values():
        o['dt_khac'] = o['dt'] - o['dt_qc'] - o['dt_doi']
        o['roas'] = round(o['dt_qc'] / o['chi'], 2) if o['chi'] else None
    return ra


def _cong(ds):
    ra = {k: sum(o[k] for o in ds) for k in ('don', 'bo', 'dt', 'dt_qc', 'dt_khac', 'dt_doi', 'chi')}
    return ra | {'roas': round(ra['dt_qc'] / ra['chi'], 2) if ra['chi'] else None}


@route('GET', '/api/doanh_so/ngay', quyen='ms_doanh_so')
def doanh_so_ngay(x):
    """Số của khoảng tu..den (hoặc một ngày `ngay`; bỏ trống là hôm nay). theo_ngay: khoảng một ngày thì trả cả kỳ chứa ngày đó để thấy trước sau.
    truoc = số ngày bằng nhau liền trước. moi_nhat = ngày gần nhất có đơn chốt; chi_den = ngày gần nhất có số chi quảng cáo."""
    db, nay = x.db, hom_nay()
    moi = db.execute(f'SELECT MAX(ngay) FROM {NGUON} WHERE chot=1').fetchone()[0]
    cu = db.execute('SELECT MAX(ngay) FROM ds_dong').fetchone()[0] or ''
    if not moi:
        return {'co_du_lieu': False}
    den = doc_ngay(x.q.get('den') or x.q.get('ngay'), 'Đến ngày', bat_buoc=False) or nay
    tu = doc_ngay(x.q.get('tu') or x.q.get('ngay'), 'Từ ngày', bat_buoc=False) or den
    if tu > den:
        raise Loi('Từ ngày phải trước hoặc bằng đến ngày')
    dai = so_ngay(tu, den) + 1
    if dai > 366:
        raise Loi('Chọn tối đa 366 ngày')
    ky, mot = ads.ky(den), dai == 1
    dau = ky['tu'] if mot else tu
    cuoi = min(ky['den'], max(den, min(moi, nay))) if mot else den
    ds = _ngay(db, min(dau, cong_ngay(tu, -max(dai, 7))), cuoi)
    lay = lambda a, b: [o for d, o in ds.items() if a <= d <= b]  # noqa: E731

    def nhom(cot):
        return rows(db.execute(f"""SELECT CASE WHEN TRIM({cot})='' THEN 'Chưa rõ' ELSE TRIM({cot}) END ten,SUM(chot) don,SUM(chot*so_luong) bo,SUM(doanh_thu) dt
                                   FROM {NGUON} WHERE (chot=1 OR doi=1 AND doanh_thu>0) AND ngay BETWEEN ? AND ? GROUP BY 1 ORDER BY dt DESC""", (tu, den)))
    nap = db.execute("SELECT MAX(luc) FROM nap_ads WHERE bang='ds'").fetchone()[0]
    return {'co_du_lieu': True, 'tu': tu, 'den': den, 'moi_nhat': moi, 'nap_luc': nap, 'cu_den': cu, 'chi_den': db.execute('SELECT MAX(ngay) FROM ads_ngay').fetchone()[0] or '',
            'du': den < (nap[:10] if nap and den <= cu else nay), 'tu_crm': tu > cu, 'ky': ky if mot else None,
            'chon': _cong(lay(tu, den)), 'truoc': _cong(lay(cong_ngay(tu, -dai), cong_ngay(tu, -1))),
            'tb7': {k: round(sum(o[k] for o in lay(cong_ngay(tu, -7), cong_ngay(tu, -1))) / 7) for k in ('don', 'bo', 'dt', 'chi')} if mot else None,
            'theo_sale': nhom('sale'), 'theo_page': nhom('page'), 'theo_ma': nhom('ma'), 'theo_ngay': lay(dau, cuoi)[::-1], 'tong': _cong(lay(dau, cuoi))}
