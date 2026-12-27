"""Phép kiểm riêng của Msmile cho màn Kiểm tra dữ liệu: tiền quảng cáo và tiền thu hộ. Khung ở loi/crm/kiem_so.

Không có luật mới về quảng cáo: lúc nào tắt, lúc nào để ý là của api_camp.lenh và api_camp.canh_bao. Tệp này chỉ gom số đưa vào."""
from datetime import datetime

from crm.core import bay_gio, cong_ngay, hom_nay, ngay_vn, rows, tien
from crm.doanh_so import CON_HIEU_LUC
from crm.kiem_so import TOI_DA, ChuaNguon, phep
from crm.nguon import cau_hinh

from . import ads_that
from .api_camp import SO_CU, So, canh_bao, lenh


# ---------- Quảng cáo tiêu tiền không ra đơn ----------
def _camp_that(db):
    """Chiến dịch đang bật theo Facebook và đơn POS Cake; None nếu chưa có số hoặc số đã cũ."""
    du, dau = ads_that.ngay_du(db), ads_that.co_id(db)
    if not du or du < cong_ngay(hom_nay(), -SO_CU) or dau > du:
        return None
    # ngày có chi mà đơn chưa về thì chưa nói được là chi không ra đơn, như So.co_don_den
    don_den = db.execute("SELECT MAX(substr(o.created,1,10)) FROM orders o JOIN don_pos p ON p.order_id=o.id WHERE p.quang_cao<>''").fetchone()[0]
    den = min(du, don_den)
    tu3 = max(cong_ngay(den, -2), dau)
    don = {(r['camp'], r['tk']): r for r in rows(db.execute(f"SELECT camp,tk,COUNT(*) don,SUM(ngay>=?) don3 FROM {ads_that.DON} WHERE chot AND camp<>'' AND ngay>=? GROUP BY camp,tk", (tu3, dau)))}
    ds = rows(db.execute("""SELECT c.ten camp,c.tk,MAX(c.ma) ma,SUM(n.chi) chi_tu_dau,SUM(CASE WHEN n.ngay>=? THEN n.chi ELSE 0 END) chi3 FROM fb_qc_ngay n JOIN fb_camp c ON c.id=n.camp_id
        WHERE c.mess=1 AND n.ngay BETWEEN ? AND ? GROUP BY c.ten,c.tk HAVING MAX(c.bat)=1""", (tu3, dau, den)))
    for r in ds:
        d = don.get((r['camp'], r['tk']), {})
        r.update(don_tu_dau=d.get('don', 0), don3=d.get('don3', 0))
    return ds


def _camp_sheet(db):
    s = So(db)
    return s.dang_chay() if s.co and not s.cu else None


@phep('ads_khong_ra_don', 'Quảng cáo đang tiêu tiền mà không ra đơn', 'qc', 'nguy', man='dao-ads', duong='#dao-ads', quyen=('ms_ads',),
      vi_sao='Chiến dịch vẫn chạy và vẫn trừ tiền nhưng chưa có đơn nào về.', cach_sua='Mở Tăng, tắt, lên camp để xem lệnh. Có đơn mà thiếu mã quảng cáo thì xem phép Đơn không ghép được chiến dịch trước khi tắt.')
def ads_khong_ra_don(db, ng):
    ds = _camp_that(db)
    ds = _camp_sheet(db) if ds is None else ds
    if ds is None:
        raise ChuaNguon('Chưa có số quảng cáo của mấy ngày gần đây')
    kq = []
    for r in ds:
        # chỉ hỏi phần "chi mà chưa có đơn" của hai luật; hoàn, ROAS, hạng đã có màn ra lệnh lo
        g = dict(chi_tu_dau=r['chi_tu_dau'], don_tu_dau=r['don_tu_dau'], chi3=r['chi3'], don3=r['don3'], hoan=None, mau_nho=True, lo_2_ngay=False, bien=None, hang='', roas3=None, hoa_von=None)
        l = lenh(g)
        tat, canh = l['hanh_dong'] == 'tat', canh_bao(g)
        if tat or canh:
            chi = r['chi3'] if r['don_tu_dau'] else r['chi_tu_dau']
            kq.append(dict(khoa=f"camp:{r['tk']}:{r['camp']}", ten=r['camp'], ct=f"{l['ly_do'] if tat else canh[0]}. Tài khoản {r['tk'] or 'chưa rõ'}", tien=chi, dau=f"{l['hanh_dong']}:{chi // 250_000}"))
    return sorted(kq, key=lambda r: -r['tien'])


# ---------- Số quảng cáo đứng, thiếu ngày, không ghép được ----------
@phep('ads_so_dung', 'Số quảng cáo đứng hoặc thiếu ngày', 'qc', 'canh', man='ads-pos', duong='#ads-pos', quyen=('ms_ads',), nguong={'gio': 24, 'ngay': 28},
      vi_sao='Tiền chi thiếu thì ROAS cao giả, dễ tăng tiền nhầm chỗ.', cach_sua='Mở Ads từ POS, Facebook, mục Nguồn số liệu, bấm lấy lại số hoặc nối lại khóa.')
def ads_so_dung(db, ng):
    ch, cuoi = cau_hinh(db, 'ads_that'), db.execute('SELECT MAX(ngay) FROM fb_qc_ngay').fetchone()[0]
    if not cuoi and not ch.get('kiem_luc') and not ch.get('luc'):
        raise ChuaNguon('Chưa nối Facebook')
    kq, luc = [], ads_that.nap_luc(db)
    if ch.get('dung'):
        kq.append(dict(khoa='khoa', ten='Khóa đọc quảng cáo đang hỏng', ct='CRM đã ngừng tự lấy số, chờ người nối lại'))
    gio = (datetime.now() - datetime.fromisoformat(luc)).total_seconds() / 3600 if luc else None
    if gio is None or gio > ng['gio']:
        kq.append(dict(khoa='dung', ten='Lâu chưa lấy được số mới', ct=f'Lần lấy đủ cuối: {luc[11:16]} {ngay_vn(luc[:10])}' if luc else 'Chưa lần nào lấy đủ'))
    if ch.get('loi'):  # như màn Nguồn số liệu: danh sách tài khoản hỏng chỉ còn đúng khi lần lấy cuối có lỗi
        kq += [dict(khoa=f"tk:{h['id']}", ten=f"Tài khoản {h['tk']}", ct='Lần lấy số cuối không đọc được tài khoản này') for h in ch.get('hong', [])]
    # Tính tới ngày cuối đủ số. Lần lấy đứng thì dòng "Lâu chưa lấy" đã nói, không kể thêm từng ngày sau đó
    den, tu = min((luc or bay_gio())[:10], hom_nay()), cong_ngay(hom_nay(), -ng['ngay'])
    dau = max(tu, db.execute('SELECT MIN(ngay) FROM fb_qc_ngay').fetchone()[0] or den)
    co, n = {r[0] for r in db.execute('SELECT DISTINCT ngay FROM fb_qc_ngay WHERE ngay>=?', (tu,))}, dau
    while n < den:
        if n not in co:
            kq.append(dict(khoa=f'ngay:{n}', ten=f'Ngày {ngay_vn(n)}', ct='Không có dòng chi nào của mọi tài khoản'))
        n = cong_ngay(n, 1)
    return kq


@phep('don_khong_ghep_camp', 'Đơn có mã quảng cáo mà không thấy chiến dịch', 'qc', 'canh', man='ads-pos', duong='#ads-pos', quyen=('ms_ads',), nguong={'ngay': 28},
      vi_sao='Đơn này không được tính cho chiến dịch nào, nên có chiến dịch bị coi là không ra đơn.', cach_sua='Thường do thiếu một tài khoản quảng cáo. Mở Nguồn số liệu, chọn thêm tài khoản rồi lấy lại số.')
def don_khong_ghep_camp(db, ng):
    du, dau = ads_that.ngay_du(db), ads_that.co_id(db)
    if not du or dau > du:
        raise ChuaNguon('Chưa có số Facebook để ghép')
    ds = rows(db.execute(f"SELECT qc_id,COUNT(*) don,SUM(doanh_thu) dt,MAX(ngay) cuoi FROM {ads_that.DON} WHERE chot AND qc_id<>'' AND camp='' AND ngay BETWEEN ? AND ? GROUP BY qc_id ORDER BY dt DESC,qc_id",
                         (max(dau, cong_ngay(du, 1 - ng['ngay'])), du)))
    return [dict(khoa=f"qc:{r['qc_id']}", ten=f"Quảng cáo {r['qc_id']}", ct=f"{r['don']} đơn, đơn cuối {ngay_vn(r['cuoi'])}", tien=r['dt']) for r in ds[:TOI_DA]], len(ds), sum(r['dt'] for r in ds)


# ---------- Tiền thu hộ ----------
@phep('cod_hang_khac_don', 'Tiền thu hộ của hãng khác tiền phải thu trên đơn', 'tien', 'goi_y', man='don', duong='#don', quyen=('don', 'ms_hoan'), nguong={'ngay': 60, 'lech': 1000},
      vi_sao='Hãng thu ít hơn thì thiếu tiền về, thu nhiều hơn thì khách trả thừa.', cach_sua='Mở đơn, so với phiếu của hãng. Đơn đã sửa giá sau khi gửi thì báo hãng sửa tiền thu hộ.')
def cod_hang_khac_don(db, ng):
    """Chỉ xét dòng nạp từ tệp của hãng (tu_hang=1): dòng do POS Cake sinh ra thì tiền chép từ chính đơn, so với nhau là vô nghĩa.
    Bỏ đơn đổi, đơn trả một phần, đơn chuyển khoản, và mã vận đơn dùng chung cho nhiều đơn."""
    if not db.execute('SELECT 1 FROM van_don WHERE tu_hang=1 LIMIT 1').fetchone():
        raise ChuaNguon('Chưa nạp tệp vận đơn của hãng')
    ds = rows(db.execute(f"""SELECT o.id,o.user_id,v.ngay,v.cod,o.total-MAX(COALESCE(p.da_tra,0),0) phai_thu FROM van_don v
          JOIN (SELECT ma_vd,MIN(id) id FROM orders WHERE ma_vd<>'' GROUP BY ma_vd HAVING COUNT(*)=1) m ON m.ma_vd=v.ma_vd JOIN orders o ON o.id=m.id LEFT JOIN don_pos p ON p.order_id=o.id
        WHERE v.tu_hang=1 AND v.ngay>=? AND v.mot_phan='' AND o.pay='COD' AND o.loai='Bán' AND o.{CON_HIEU_LUC} AND COALESCE(p.tt_goc,0)<>15
          AND NOT EXISTS(SELECT 1 FROM don_dong d WHERE d.order_id=o.id AND d.tra>0) AND ABS(v.cod-(o.total-MAX(COALESCE(p.da_tra,0),0)))>?
        ORDER BY ABS(v.cod-(o.total-MAX(COALESCE(p.da_tra,0),0))) DESC,o.id""", (cong_ngay(hom_nay(), -ng['ngay']), ng['lech'])))
    return ([dict(khoa=f"don:{r['id']}", ten=f"Đơn #{r['id']}", ct=f"Hãng ghi {tien(r['cod'])}, đơn còn phải thu {tien(r['phai_thu'])}, gửi ngày {ngay_vn(r['ngay'][:10])}", tien=abs(r['cod'] - r['phai_thu']),
                  chu=r['user_id'], duong=f"#don?q={r['id']}&ky=het") for r in ds[:TOI_DA]], len(ds), sum(abs(r['cod'] - r['phai_thu']) for r in ds))
