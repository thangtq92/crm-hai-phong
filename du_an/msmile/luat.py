"""Luật riêng của Msmile: số gộp của khách, đơn đổi hàng, số nộp Trung tâm ghép bảng Doanh số cũ với đơn trong CRM."""
import json

from crm.core import cong_ngay, ngay_vn, one, sua
from crm.luat import Luat as Chung

from . import gop, hang, van_don_pos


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

    def so_ngay(self, db, tu, den):
        """Ngày có dòng trong bảng Doanh số cũ thì số đơn và doanh số lấy từ bảng đó, ngày khác lấy đơn trong CRM (gồm đơn POS Cake). Không cộng hai nguồn."""
        from .api_doanh_so import NGUON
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
