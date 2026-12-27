"""Luật riêng của Msmile: số gộp của khách, đơn đổi hàng, số nộp Trung tâm ghép bảng Doanh số cũ với đơn trong CRM."""
import json

from crm.core import cong_ngay, ngay_vn, one, rows, sua
from crm.doanh_so import CON_HIEU_LUC, nhap
from crm.luat import Luat as Chung

from . import gop, hang, mon_so, van_don_pos  # noqa: F401  mon_so tự khai vào san_so

# Ngày có trong bảng Doanh số cũ thì lấy bảng đó, ngày khác lấy đơn trong CRM: đơn tạo ở đây và đơn từ POS Cake, trừ hủy, hoàn. Không cộng hai nguồn
TU_DON = f"""(o.cu=0 OR EXISTS(SELECT 1 FROM nguon_don n WHERE n.order_id=o.id)) AND o.{CON_HIEU_LUC} AND NOT {nhap()} AND substr(o.created,1,10) NOT IN(SELECT ngay FROM ds_dong)"""
NGUON = f"""(SELECT ngay,sale,page,ma,chot,doi,so_luong,doanh_thu,camp,mess FROM ds_dong UNION ALL
  SELECT substr(o.created,1,10),COALESCE(u.name,''),o.page,COALESCE((SELECT ma FROM don_dong WHERE order_id=o.id ORDER BY id LIMIT 1),''),
    o.loai<>'Đổi',o.loai='Đổi',o.so_luong,o.total,COALESCE((SELECT quang_cao FROM don_pos WHERE order_id=o.id),''),1 FROM orders o LEFT JOIN users u ON u.id=o.user_id
  WHERE {TU_DON})"""


class Luat(Chung):
    def kiem_ho_so(self, db, c, moi):
        if moi.get('ma_quan_tam'):  # 'bd522, 531' -> 'BD522, BD531'; chữ khác thì giữ nguyên
            moi['ma_quan_tam'] = ', '.join(hang.ds_ma(moi['ma_quan_tam'])) or moi['ma_quan_tam']
        return moi

    def chuan_bien_the(self, loai, v, co):
        return (hang.chuan_size(v) if loai == 'size' else hang.chuan_mau(v)) or super().chuan_bien_the(loai, v, co)

    def ma_tu_ngoai(self, ds_ma, ten):
        return hang.ma_ngoai(ds_ma, ten)

    def tach_ngoai(self, ten):
        """'BD525XAL+BD530XAL-15%+LKM' -> hai món. Chỉ nhận khi có mã BD viết rõ, món nào cũng ra mã."""
        ds = hang.doc_noi_dung(ten) if hang.co_ma_bd(ten) else []
        return ds if all(d['ma'] for d in ds) else []

    def don_ngoai(self, db, oid, n, page):
        o = one(db.execute('SELECT id,customer_id,page,loai FROM orders WHERE id=?', (oid,)))
        if page and o['page'] in ('', 'Chưa rõ'):
            o['page'] = hang.chuan_page(page)
            sua(db, 'orders', oid, {'page': o['page']})
        van_don_pos.ghi(db, o, n)

    def ten_camp(self, db, ds_ma):
        return dict(db.execute("SELECT qc_id, camp FROM ds_dong WHERE camp<>'' AND qc_id IN(SELECT value FROM json_each(?)) ORDER BY ngay, id", (json.dumps(ds_ma),)).fetchall())

    HANG_KHACH = gop.HANG_KHACH

    def khach_cu(self, db, dk, ts):
        """Msmile giữ sẵn số gộp của từng khách, gồm cả đơn cũ và danh sách VIP không có trong bảng đơn."""
        from crm import khach_cu

        from .api_khai_thac import COT_CHAM, _cham  # nạp muộn: tệp này cần các API lõi đã sẵn sàng
        nay = khach_cu.ngay_nay()
        return [c | dict(diem=_cham(c, nay)) for c in rows(db.execute(f'SELECT {COT_CHAM},c.sale_cu FROM customers c WHERE {dk}', ts))]

    def sau_don(self, db, cid):
        from . import api_doi_hang  # nạp muộn: tệp này cần các API lõi đã sẵn sàng
        api_doi_hang.dong_bo(db, cid)
        db.execute("""UPDATE van_don SET tinh_hoan=0, tt=CASE tt WHEN 'Giao TC' THEN 'Hoàn đổi' WHEN 'Hoàn bom' THEN 'Hoàn đổi' ELSE tt END WHERE tu_hang=0 AND tinh_hoan=1
            AND ma_vd IN(SELECT ma_vd FROM orders WHERE customer_id=? AND loai='Đổi' AND ma_vd<>'')""", (cid,))  # biết là đơn đổi sau khi đã có vận đơn
        gop.tinh_lai(db, cid)
        self._dien_ho_so(db, cid)

    @staticmethod
    def _dien_ho_so(db, cid):
        """Size, màu thích, Page còn trống thì lấy theo đơn mới nhất."""
        c = one(db.execute('SELECT size,mau_thich,page FROM customers WHERE id=?', (cid,)))
        o = one(db.execute("SELECT id,page FROM orders WHERE customer_id=? AND status NOT IN('Hủy đơn','Hoàn hàng') ORDER BY id DESC LIMIT 1", (cid,)))
        if not o or (c['size'] and c['mau_thich'] not in ('', '[]') and c['page']):
            return
        d = db.execute('SELECT mau_sac,size FROM don_dong WHERE order_id=? ORDER BY id', (o['id'],)).fetchall()
        moi = {}
        if not c['size']:
            moi['size'] = next((r['size'] for r in d if r['size'] in hang.SIZE), '')
        if c['mau_thich'] in ('', '[]'):
            moi['mau_thich'] = json.dumps(hang.khoa_mau(r['mau_sac'] for r in d))
        if not c['page']:
            moi['page'] = o['page']
        if any(v not in ('', '[]') for v in moi.values()):
            sua(db, 'customers', cid, moi)
        if c['page'] and not o['page']:
            sua(db, 'orders', o['id'], {'page': c['page']})

    def bao_tin(self, db, moc, ng):
        from . import bao_tin  # muộn để khỏi vòng
        return bao_tin.tin(db, moc, ng)

    def so_ngay(self, db, tu, den):
        """Ngày có dòng trong bảng Doanh số cũ thì số đơn và doanh số lấy từ bảng đó, ngày khác lấy đơn trong CRM (gồm đơn POS Cake). Không cộng hai nguồn."""
        kq = super().so_ngay(db, tu, den)
        for r in db.execute(f"""SELECT ngay, SUM(chot) don, SUM(CASE WHEN chot=1 OR doi=1 THEN doanh_thu ELSE 0 END) tien FROM {NGUON}
                WHERE ngay BETWEEN ? AND ? GROUP BY ngay""", (tu, den)):
            kq['ngay'][r['ngay']].update(don_moi=r['don'] or 0, doanh_so=r['tien'] or 0)
        cuoi = db.execute('SELECT MAX(ngay) FROM ds_dong').fetchone()[0]
        if cuoi:
            kq['ghi_chu']['doanh_so'] = (f'Đến {ngay_vn(cuoi)}: lấy từ bảng Doanh số cũ, chưa trừ hoàn. Từ {ngay_vn(cong_ngay(cuoi, 1))}: '
                                         'đơn trong CRM, gồm phí giao, trừ đơn hủy và hoàn')
            if tu <= cuoi:
                kq['tu_nguon'] = 'Bảng Doanh số cũ' if den <= cuoi else 'Bảng Doanh số cũ và CRM'
        return kq

    def ban_theo_nguoi(self, db, tu, den):
        from . import toan_canh  # nạp muộn: tệp này cần các API lõi đã sẵn sàng
        return toan_canh.ban_theo_nguoi(db, tu, den)

    def ads_theo_nguoi(self, db, tu, den):
        from . import toan_canh
        return toan_canh.ads_theo_nguoi(db, tu, den)

    def quang_cao(self, db, tu, den):
        from . import toan_canh
        return toan_canh.quang_cao(db, tu, den)
