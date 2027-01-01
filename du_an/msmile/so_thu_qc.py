"""Sổ thử nghiệm quảng cáo: mỗi lần lên, nhân, tăng, giảm, tắt, bật một camp là một dòng; người ghi giả thuyết và bài học, máy điền kết quả sau 1, 3, 7 ngày.

Không chép số: dòng lấy từ lệnh đã gửi Facebook (fb_lenh), dấu Đã làm (camp_lenh) và kế hoạch đã lên (camp_ke_hoach); kết quả tính lúc xem bằng đúng hàm của ads.py,
nên luôn khớp các màn quảng cáo. Bảng so_thu_qc chỉ giữ chữ người ghi. Tệp này không gửi lệnh nào và không khuyên gì.

Hai loại ROAS, không trộn:
- roas_sau_hoan: ROAS mọi đơn đã chốt, trừ tỷ lệ hoàn của kỳ. Là số ước tính, có sớm.
- roas_giao: chỉ tính đơn đã giao xong. Chắc nhưng tới chậm, nên mấy ngày đầu luôn thấp (giao_som): không được dựa vào nó để tắt camp.
Chưa có số thì None, không phải 0."""
import json
import re

from crm import core
from crm.core import bay_gio, bo_dau, cong_ngay, hom_nay, one, rows

from . import ads, ads_that, nguon_so

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS so_thu_qc(nguon TEXT NOT NULL, khoa TEXT NOT NULL, viec TEXT NOT NULL, camp TEXT NOT NULL, tk TEXT NOT NULL DEFAULT '', ngay TEXT NOT NULL, luc TEXT NOT NULL, user_id INTEGER,
  gia_thuyet TEXT NOT NULL DEFAULT '', gt_luc TEXT NOT NULL DEFAULT '', bai_hoc TEXT NOT NULL DEFAULT '', bh_luc TEXT NOT NULL DEFAULT '', bh_boi INTEGER, PRIMARY KEY(nguon, khoa));
"""
MOC = (1, 3, 7)     # số ngày trọn sau khi làm
TRUOC = 3           # so với từng này ngày liền trước
GIAO_SOM = 3        # tới mốc này đơn còn đang đi đường, ROAS đơn đã giao chưa dùng để kết luận
VUOT = 1.5          # chi trong ngày quá 150% ngân sách ngày thì báo chuông
VIEC = {'len': 'Lên mới', 'nhan': 'Nhân bản', 'tang': 'Tăng ngân sách', 'giam': 'Giảm ngân sách', 'tat': 'Tắt', 'bat': 'Bật lại'}
LOC = {'': '1', 'gt': "gia_thuyet=''", 'bh': "bai_hoc='' AND tu<>'' AND tu<=:du7"}

_NS = "(SELECT SUM(json_extract(value,'$.{}.daily_budget')) FROM json_each(l.doi))"
_KHOA_LAM = "c.ngay||'|'||c.camp||'|'||c.tk||'|'||c.hanh_dong"
# tu: ngày trọn đầu tiên được tính. Hẹn giờ thì từ ngày hẹn; bản nhân đang tắt thì chờ tới ngày đầu có chi, chưa chi thì trống
_GOC = f"""WITH goc AS (
  SELECT 'lenh' nguon, CAST(l.id AS TEXT) khoa, CASE WHEN l.loai='nhan_ban' THEN CASE WHEN k.kieu='moi' THEN 'len' ELSE 'nhan' END WHEN l.loai<>'ngan_sach' THEN l.loai
      WHEN {_NS.format('moi')}>{_NS.format('cu')} THEN 'tang' ELSE 'giam' END viec, l.ten camp, COALESCE(c.tk,'') tk, CASE WHEN l.loai='nhan_ban' THEN l.moi_id ELSE l.doi_tuong END camp_id,
    substr(COALESCE(NULLIF(l.xong_luc,''),l.luc),1,10) ngay, l.luc, l.user_id, {_NS.format('cu')} ngan_cu, COALESCE({_NS.format('moi')},json_extract(l.tham_so,'$.ngan_sach')) ngan_moi,
    CASE WHEN l.loai<>'nhan_ban' OR json_extract(l.tham_so,'$.chay')='ngay' THEN date(COALESCE(NULLIF(l.xong_luc,''),l.luc),'+1 day') WHEN json_extract(l.tham_so,'$.chay')='hen' THEN json_extract(l.tham_so,'$.ngay')
      ELSE COALESCE(date((SELECT MIN(ngay) FROM fb_qc_ngay WHERE camp_id=l.moi_id AND chi>0),'+1 day'),'') END tu, l.hoan_tac IS NULL con, l.tt='xong' xong
  FROM fb_lenh l LEFT JOIN fb_camp c ON c.id=l.doi_tuong LEFT JOIN camp_ke_hoach k ON k.id=l.ke_hoach WHERE l.cap='camp' AND l.id NOT IN(SELECT hoan_tac FROM fb_lenh WHERE hoan_tac IS NOT NULL)
  UNION ALL SELECT 'lam', {_KHOA_LAM}, c.hanh_dong, c.camp, c.tk, '', c.ngay, c.luc, c.user_id, NULL, NULL, date(c.ngay,'+1 day'), 1, 1 FROM camp_lenh c WHERE c.da_lam=1 AND c.hanh_dong IN('tang','giam','tat')
    AND NOT EXISTS(SELECT 1 FROM fb_lenh l WHERE l.tt='xong' AND l.luc>=c.ngay AND l.luc<date(c.ngay,'+1 day') AND json_extract(l.tham_so,'$.danh_dau[1]')=c.camp AND json_extract(l.tham_so,'$.danh_dau[2]')=c.tk)
  UNION ALL SELECT 'kh', CAST(k.id AS TEXT), CASE k.kieu WHEN 'nb' THEN 'nhan' ELSE 'len' END, k.ten_camp, k.tk, '', substr(k.len_luc,1,10), k.len_luc, k.user_id, NULL, k.ngan_sach,
    MAX(k.ngay,date(k.len_luc,'+1 day')), 1, 1 FROM camp_ke_hoach k WHERE k.tt='da_len' AND k.len_luc<>'' AND NOT EXISTS(SELECT 1 FROM fb_lenh l WHERE l.ke_hoach=k.id AND l.tt='xong')
), het AS (SELECT * FROM goc UNION ALL SELECT s.nguon,s.khoa,s.viec,s.camp,s.tk,'',s.ngay,s.luc,s.user_id,NULL,NULL,date(s.ngay,'+1 day'),0,1 FROM so_thu_qc s
    WHERE s.nguon<>'lenh' AND NOT EXISTS(SELECT 1 FROM goc g WHERE g.nguon=s.nguon AND g.khoa=s.khoa)),
ds AS (SELECT h.*, COALESCE(s.gia_thuyet,'') gia_thuyet, COALESCE(s.gt_luc,'') gt_luc, COALESCE(s.bai_hoc,'') bai_hoc, COALESCE(s.bh_luc,'') bh_luc, s.bh_boi
  FROM het h LEFT JOIN so_thu_qc s ON s.nguon=h.nguon AND s.khoa=h.khoa) """
_HIEN = "xong=1 AND (con=1 OR gia_thuyet<>'' OR bai_hoc<>'')"  # đã hoàn tác, đã bỏ dấu mà chưa ai ghi gì thì thôi


# ---------- Dòng sổ ----------
def mot(db, ma):
    """Một dòng theo mã 'lenh:12'. Việc nhân bản đang chạy cũng tìm thấy, để ghi giả thuyết ngay lúc gửi. Không có thì None."""
    nguon, _, khoa = str(ma or '').partition(':')
    return one(db.execute(_GOC + 'SELECT * FROM ds WHERE nguon=? AND khoa=?', (nguon, khoa)))


def ghi(db, r, d, uid):
    """d: gia_thuyet, bai_hoc, chỉ cột có gửi. Chữ không đổi thì giữ nguyên giờ đã ghi."""
    d = {k: v for k, v in d.items() if v != r[k]}
    if not d:
        return
    if 'gia_thuyet' in d:
        d['gt_luc'] = bay_gio()
    if 'bai_hoc' in d:
        d.update(bh_luc=bay_gio(), bh_boi=uid)
    cot = {**{k: r[k] for k in ('nguon', 'khoa', 'viec', 'camp', 'tk', 'ngay', 'luc', 'user_id')}, **d}
    db.execute(f"INSERT INTO so_thu_qc({','.join(cot)}) VALUES({','.join('?' * len(cot))}) ON CONFLICT(nguon,khoa) DO UPDATE SET {','.join(f'{k}=excluded.{k}' for k in d)}", list(cot.values()))


def danh_sach(db, loc, trang, moi):
    """(các dòng kèm kết quả, tổng số dòng, số dòng từng nhóm lọc)."""
    ts = dict(du7=cong_ngay(ads.ngay_du(db) or '2000-01-01', 1 - MOC[-1]))
    dem = one(db.execute(_GOC + f"SELECT {','.join(f'COALESCE(SUM({v}),0) n{i}' for i, v in enumerate(LOC.values()))} FROM ds WHERE {_HIEN}", ts))
    dem = dict(zip(LOC, dem.values()))
    ds = rows(db.execute(_GOC + f"""SELECT ds.*, COALESCE(u.name,'') nguoi, COALESCE(b.name,'') bh_nguoi FROM ds LEFT JOIN users u ON u.id=ds.user_id LEFT JOIN users b ON b.id=ds.bh_boi
        WHERE {_HIEN} AND {LOC[loc]} ORDER BY luc DESC, nguon, khoa LIMIT :moi OFFSET :bo""", ts | dict(moi=moi, bo=(trang - 1) * moi)))
    return _kem_ket_qua(db, ds), dem[loc], dem


# ---------- Kết quả ----------
def _gon(ten):
    return re.sub(r'\s+', '', bo_dau(ten))


def _tim_camp(db, ds):
    """Gắn vào từng dòng: khoa_so (tên camp, tài khoản) đang dùng ở các bảng số, và tk_id. Camp đổi tên thì theo tên mới. Không thấy trên Facebook thì giữ tên đã ghi."""
    co = rows(db.execute('SELECT id,ten,tk,tk_id FROM fb_camp WHERE id IN(SELECT value FROM json_each(?)) OR tk IN(SELECT value FROM json_each(?))',
                         (json.dumps([r['camp_id'] for r in ds if r['camp_id']]), json.dumps(sorted({r['tk'] for r in ds if not r['camp_id']})))))
    theo_id, theo_ten = {c['id']: c for c in co}, {(_gon(c['ten']), c['tk']): c for c in co}
    for r in ds:
        c = theo_id.get(r['camp_id']) if r['camp_id'] else theo_ten.get((_gon(r['camp']), r['tk']))
        r['khoa_so'], r['tk_id'] = (c['ten'], c['tk']) if c else (r['camp'], r['tk']), c['tk_id'] if c else ''


def _giao(db, ten, tu, den):
    """{(camp, tk, ngày đặt): (tiền, số đơn)} của đơn đã giao xong. Đơn ở bảng cũ không rõ đã giao chưa nên không có ở đây."""
    return {(r[0], r[1], r[2]): (r[3] or 0, r[4]) for r in db.execute(f"""SELECT d.camp,d.tk,d.ngay,SUM(d.doanh_thu),COUNT(*) FROM {nguon_so.DON} d JOIN orders o ON o.id=d.id
        WHERE d.chot=1 AND d.mess=1 AND o.status='Giao thành công' AND d.ngay BETWEEN ? AND ? AND d.camp IN(SELECT value FROM json_each(?)) GROUP BY 1,2,3""", (tu, den, json.dumps(ten)))}


def _ty_le(db, ngay, nd):
    """Tỷ lệ hoàn của kỳ chứa `ngay`, chọn đúng như ads.cham: (của camp, của mã, {camp: mã chi nhiều nhất}, số chung)."""
    k, nay = ads.ky(ngay), hom_nay()
    tu, den = (min(k['tu'], cong_ngay(nd, -6)), max(nd, nay)) if k['tu'] == ads.ky(nd)['tu'] else (k['tu'], k['den'])
    return core.nho(db, 'so_thu_hoan', (k['tu'], nay), lambda: (ads.hoan(db, 'camp', k['tu'], k['den']), ads.hoan(db, 'ma', k['tu'], k['den']),
                                                                ads._chi_nhieu(db, ('camp', 'tk'), 'ma', tu, den), ads.hoan(db, None, k['tu'], k['den']).get('')), 4)


def _mot_moc(so, giao, ty_le, khoa, tu, den, du, don_den):
    """Số của một camp từ tu tới den. Chưa đủ ngày thì co=False và mọi số None."""
    o = dict(tu=tu, den=den, co=den <= du, chi=None, don=None, dt=None, roas=None, hoan=None, roas_sau_hoan=None, hoa_von=None, don_giao=None, roas_giao=None)
    if not o['co']:
        return o
    v = [x for n, x in so.get(khoa, {}).items() if tu <= n <= den]
    o['chi'] = sum(x['chi'] for x in v)
    if den > don_den:  # có tiền chi mà đơn chưa về tới ngày này: chưa nói được là không ra đơn
        return o
    o.update(don=sum(x['don'] for x in v), dt=sum(x['dt'] for x in v))
    rieng, ma, ma_chinh, chung = ty_le(den)
    _, h = ads.chon_hoan(rieng.get(khoa), ma.get(ma_chinh.get(khoa, '')), chung)
    if h:
        o.update(hoan=h['pt'], hoa_von=ads.hoa_von(h['pt']))
    xong = [x for (c, t, n), x in giao.items() if (c, t) == khoa and tu <= n <= den]
    if xong:
        o['don_giao'] = sum(x[1] for x in xong)
    if o['chi']:
        r = o['dt'] / o['chi']
        o.update(roas=round(r, 4), roas_sau_hoan=round(r * (1 - h['pt'] / 100), 4) if h else None, roas_giao=round(sum(x[0] for x in xong) / o['chi'], 4) if xong else None)
    return o


def _kem_ket_qua(db, ds):
    nd = ads.ngay_du(db)
    _tim_camp(db, ds)
    co = [r for r in ds if r['tu']]
    so, giao, du, don_den, khac = {}, {}, {}, '', []
    if nd and co:
        tu, den = min(min(r['tu'], r['ngay']) for r in co), min(nd, cong_ngay(max(r['tu'] for r in co), MOC[-1] - 1))
        tu = cong_ngay(tu, -TRUOC)
        so = core.nho(db, 'so_thu_ngay', (tu, den), lambda: ads.theo_ngay(db, 'camp', tu, den), 3)
        giao, du = _giao(db, sorted({r['khoa_so'][0] for r in co}), tu, den), ads_that.du_tk(db) if nguon_so.CO_POS else {}
        don_den = db.execute(f'SELECT MAX(ngay) FROM {nguon_so.DON}').fetchone()[0] or ''
        khac = rows(db.execute(_GOC + 'SELECT camp_id,camp,tk,ngay,luc FROM ds WHERE xong=1 AND con=1 AND ngay BETWEEN ? AND ?', (tu, cong_ngay(den, 1))))
    nho = {}

    def ty_le(ngay):  # mỗi kỳ hỏi một lần, một trang sổ thường chỉ nằm trong một, hai kỳ
        k = ads.ky(ngay)['tu']
        if k not in nho:
            nho[k] = _ty_le(db, ngay, nd)
        return nho[k]
    for r in ds:
        khoa, toi = r.pop('khoa_so'), min(nd or '', du.get(r.pop('tk_id'), nd or ''))
        mot_moc = lambda a, b: _mot_moc(so, giao, ty_le, khoa, a, b, toi, don_den)  # noqa: E731, B023
        r['moc'] = [dict(n=n, giao_som=n <= GIAO_SOM, **mot_moc(r['tu'], cong_ngay(r['tu'], n - 1))) for n in MOC] if r['tu'] else []
        r['truoc'] = mot_moc(cong_ngay(r['ngay'], -TRUOC), cong_ngay(r['ngay'], -1)) if r['viec'] not in ('len', 'nhan') else None
        r['gt_muon'] = bool(r['gia_thuyet'] and r['tu'] and r['gt_luc'][:10] > r['tu'])  # lúc ghi đã có thể thấy số của mốc đầu
        r['chen'] = sum(k['luc'] > r['luc'] and k['ngay'] <= cong_ngay(r['tu'], MOC[-1] - 1) and (k['camp_id'] == r['camp_id'] if k['camp_id'] and r['camp_id'] else (k['camp'], k['tk']) == (r['camp'], r['tk'])) for k in khac) if r['tu'] else 0
        r.update(ma=f"{r.pop('nguon')}:{r.pop('khoa')}", camp=khoa[0], tk=khoa[1], con=bool(r['con']))
        del r['xong']
    return ds


# ---------- Chi vượt ngân sách ----------
def vuot_ngan_sach(db):
    """Camp đang bật hôm nay đã chi quá 150% ngân sách ngày: [{camp, tk, chi, ngan_sach}]. Chỉ báo, không đổi gì.
    Ngân sách là mức cao nhất trong ngày theo lệnh gửi từ CRM: hạ ngân sách giữa ngày thì tiền đã chi trước đó không phải là vượt. Chưa biết ngân sách (trọn đời, số tạm) thì bỏ qua."""
    nay = hom_nay()
    ds = rows(db.execute("""SELECT c.id, c.ten camp, c.tk, n.chi, CASE WHEN c.ngan_sach>0 THEN c.ngan_sach ELSE COALESCE((SELECT SUM(g.ngan_sach) FROM fb_nhom g WHERE g.camp_id=c.id
          AND (g.bat=1 OR g.id IN(SELECT nhom_id FROM fb_qc_ngay WHERE ngay=:nay AND camp_id=c.id AND chi>0))),0) END ngan_sach
        FROM (SELECT camp_id,SUM(chi) chi FROM fb_qc_ngay WHERE ngay=:nay GROUP BY camp_id) n JOIN fb_camp c ON c.id=n.camp_id WHERE c.bat=1 AND c.mess=1 ORDER BY n.chi DESC""", dict(nay=nay)))
    nghi = {r['id']: r for r in ds if r['ngan_sach'] and r['chi'] > VUOT * r['ngan_sach']}
    lui = {i: r['ngan_sach'] for i, r in nghi.items()}
    for camp, doi in db.execute("""SELECT COALESCE(g.camp_id,l.doi_tuong), l.doi FROM fb_lenh l LEFT JOIN fb_nhom g ON l.cap='nhom' AND g.id=l.doi_tuong
            WHERE l.luc>=? AND l.loai='ngan_sach' AND l.tt='xong' ORDER BY l.id DESC""", (nay,)) if nghi else ():
        if camp in nghi:  # lùi dần từ mức đang đặt về đầu ngày
            lui[camp] += sum(d['cu'].get('daily_budget', 0) - d['moi'].get('daily_budget', 0) for d in json.loads(doi))
            nghi[camp]['ngan_sach'] = max(nghi[camp]['ngan_sach'], lui[camp])
    return [{k: r[k] for k in ('camp', 'tk', 'chi', 'ngan_sach')} for r in nghi.values() if r['chi'] > VUOT * r['ngan_sach']]
