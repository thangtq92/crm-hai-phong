"""Các bước luật mà dự án được phép thay. Dự án viết du_an/<ma>/luat.py: `class Luat(crm.luat.Luat)`, chỉ ghi hàm cần đổi.

Không thêm hàm ở đây nếu mới có một dự án cần: để ở phần riêng của dự án đó.
"""
from . import du_an, rules
from .core import bo_dau, cong_ngay, hom_nay, ngay_vn, rows
from .doanh_so import DON, HONG, KHACH, TINH

CAMP_THAT = 'camp_id NOT IN(SELECT id FROM mkt_camp WHERE mau=1)'


def bo_mau(db, cot='o.customer_id'):
    """Điều kiện SQL bỏ phần của khách mẫu, cot: cột giữ mã khách. Số nộp Trung tâm luôn kèm điều kiện này; kho không có khách mẫu thì là '1', câu tính y như không lọc."""
    return f'{cot} NOT IN(SELECT id FROM customers WHERE mau=1)' if db.execute('SELECT 1 FROM customers WHERE mau=1 LIMIT 1').fetchone() else '1'


def chi_mau(db):
    """Dự án mới chỉ có khách mẫu, chưa có khách thật nào: mọi số bán hàng là chưa có, không phải 0."""
    return bool(db.execute('SELECT EXISTS(SELECT 1 FROM customers WHERE mau=1) AND NOT EXISTS(SELECT 1 FROM customers WHERE mau=0)').fetchone()[0])


class Luat:
    def tam_dung_ban(self, c):
        """Khách chưa được tư vấn mua. None, hoặc {ly_do, viec, sau (ngày), bat, tat}: lý do chặn chốt đơn, việc hỏi lại,
        và hai câu ghi lịch sử lúc bắt đầu, lúc hết."""
        return None

    def chan_ban(self, db, c):
        """Lý do thêm khiến chưa được chốt đơn."""
        return []

    def kiem_ho_so(self, db, c, moi):
        """Kiểm, chỉnh các ô riêng trước khi lưu. c = khách hiện có hoặc None, moi = {cột: giá trị}. Trả dict sẽ lưu."""
        return moi

    def chuan_bien_the(self, loai, v, co):
        """Màu, size chép từ nơi bán khác về cùng một cách viết. loai = mau_sac | size, co = các giá trị đã khai của sản phẩm."""
        v = ' '.join(str(v or '').split())
        cu = next((c for c in co if bo_dau(c) == bo_dau(v)), None)
        return cu or (v.upper() if loai == 'size' else v[:1].upper() + v[1:].lower())

    def ma_tu_ngoai(self, ds_ma, ten):
        """Mã sản phẩm của CRM suy từ mã và tên bên nơi bán khác, '' = không rõ. ds_ma = các mã của món (sản phẩm, mẫu, mã vạch)."""
        return ''

    def tach_ngoai(self, ten):
        """Người bán gõ tay nhiều mã vào một dòng ở nơi bán khác: trả [{ma, mau_sac, size, so_luong}], [] nếu dự án không có kiểu viết này."""
        return []

    def don_ngoai(self, db, oid, n, page):
        """Đơn oid vừa được ghi theo nơi bán khác. n = đơn gọn (crm/nguon/pancake.py doc_don), page = tên Page. Để dự án chép thêm vào bảng riêng."""

    def ten_camp(self, db, ds_ma):
        """{mã quảng cáo: tên chiến dịch} theo dữ liệu quảng cáo riêng của dự án."""
        return {}

    def page_so(self, db):
        """{tên Page: số} khi dự án đã tự đánh số Page. None = để lõi cấp số (page_so.py)."""
        return None

    HANG_KHACH = []  # các hạng khách của dự án, hạng cao trước; rỗng = không chia hạng

    def khach_cu(self, db, dk, ts):
        """Khách cũ theo điều kiện dk (bảng c), kèm số gộp như khach_cu._tu_don. None = để lõi tính từ đơn hàng."""
        return None

    def sau_don(self, db, cid):
        """Sau mọi thay đổi đơn hàng của một khách."""

    def mau(self, db, nguoi):
        """Nạp dữ liệu mẫu, trả số khách (dự án Dịch vụ: số hạng mục) đã tạo. nguoi = người đang bấm. Mặc định là bộ mẫu chung, dựng theo khai báo của dự án."""
        if du_an.DV:
            from . import mau_dich_vu as m  # nặng, chỉ nạp khi bấm tạo
        else:
            from . import mau_bo as m
        return m.tao(db, nguoi)

    def bao_tin(self, db, moc, ng):
        """Tin riêng của dự án cho chuông thông báo, cùng dạng với bao_tin.tat_ca: {moc, tin, su_kien, nhan}. ng: bao_tin.Nguoi."""
        return {}

    def goi_cuu_luc(self):
        """Dự án có màn riêng ghi kết quả gọi cứu đơn: trả biểu thức SQL ra lúc gọi gần nhất, o là orders. Rỗng là không có."""
        return ''

    def so_ngay(self, db, tu, den, ca_mau=False):
        """Số nộp Trung tâm, xem GIAO-KEO.md mục 5. Không gồm khách mẫu; ca_mau: gồm cả mẫu, chỉ cho màn trong dự án. chi_mau: chưa có khách thật nên các số 0 nghĩa là chưa có. Cùng cách tính với màn Báo cáo: đếm đơn chỉ đếm loại Bán, tiền gồm cả tiền thu thêm của đơn đổi."""
        ky = (tu, cong_ngay(den, 1))
        t, viec = ('1', '1') if ca_mau else (bo_mau(db), bo_mau(db, 'customer_id'))
        ngay, d = {}, tu
        while d <= den:
            ngay[d] = dict.fromkeys(('khach_moi', 'don_moi', 'doanh_so', 'tien_giao', 'tien_thu', 'don_hoan', 'tien_hoan', 'lien_he'), 0)
            d = cong_ngay(d, 1)

        def nap(lenh, *khoa):
            for r in db.execute(lenh, ky):
                ngay[r[0]].update({k: r[i] or 0 for i, k in enumerate(khoa, 1)})
        nap(f"SELECT substr(c.created,1,10), COUNT(*) FROM customers c WHERE {KHACH} AND {t.replace('o.customer_id', 'c.id')} AND c.created>=? AND c.created<? GROUP BY 1", 'khach_moi')
        nap(f"""SELECT substr(created,1,10), SUM(loai='Bán'), SUM(total) FROM orders o WHERE {DON} AND {t}
            AND created>=? AND created<? GROUP BY 1""", 'don_moi', 'doanh_so')
        nap(f"""SELECT substr(closed_at,1,10), SUM(total) FROM orders o WHERE {TINH} AND {t} AND status='Giao thành công' AND closed_at>=? AND closed_at<?
            GROUP BY 1""", 'tien_giao')
        # Số đơn hủy, hoàn: trong các đơn lên ngày đó, cùng luật với Tổng quan (doanh_so.hong_lo, YC-205). Tiền: hủy, hoàn xảy ra trong ngày
        nap(f"SELECT substr(created,1,10), SUM(loai='Bán') FROM orders o WHERE {HONG} AND {t} AND created>=? AND created<? GROUP BY 1", 'don_hoan')
        nap(f"SELECT substr(closed_at,1,10), SUM(total) FROM orders o WHERE {HONG} AND {t} AND closed_at>=? AND closed_at<? GROUP BY 1", 'tien_hoan')
        nap(f"SELECT substr(paid_at,1,10), SUM(total) FROM orders o WHERE {TINH} AND {t} AND paid_at>=? AND paid_at<? GROUP BY 1", 'tien_thu')
        nap(f"SELECT substr(created,1,10), COUNT(*) FROM activities WHERE type='lien_he' AND {viec} AND created>=? AND created<? GROUP BY 1", 'lien_he')

        def mot(lenh, *a):
            return db.execute(lenh, a).fetchone()[0]
        that, trong = '1' if ca_mau else 'mau=0', not ca_mau and chi_mau(db)
        return {'ngay': ngay, 'nay': {} if trong else {
            'khach_tong': mot(f'SELECT COUNT(*) FROM customers c WHERE {KHACH} AND {that}'), 'khach_kho': mot(f'SELECT COUNT(*) FROM customers c WHERE NOT {KHACH} AND {that}'),
            'qua_han': mot(f"SELECT COUNT(*) FROM tasks WHERE status='cho' AND due<? AND NOT ({rules.MOC_GOP}) AND {viec}", *[hom_nay()] * 3),
            'su_co_mo': mot(f"SELECT COUNT(*) FROM incidents WHERE status='Đang xử lý' AND {viec}"),
            'chua_giao_ai': mot(f'SELECT COUNT(*) FROM customers WHERE owner_id IS NULL AND trong_kho=0 AND {that}')},
            'chi_mau': trong,
            'ghi_chu': {'doanh_so': 'Đơn tạo trong ngày, gồm phí giao, trừ đơn hủy và hoàn'}, 'tu_nguon': 'CRM'}

    def ban_theo_nguoi(self, db, tu, den):
        """Bán hàng trong kỳ chia theo người bán, cho Tổng quan 360: [{id, ten, don, tien, lai}]. Cộng lại phải bằng so_ngay cùng kỳ, cũng không gồm khách mẫu.
        id = users.id hoặc None; ten chỉ cần khi không có id; cả hai trống = chưa rõ người bán. lai = đơn của khách đã từng mua."""
        from .toan_canh import khach_cu  # muộn để khỏi vòng
        return rows(db.execute(f"""SELECT o.user_id id, '' ten, SUM(o.loai='Bán') don, SUM(o.total) tien, SUM({khach_cu(db)}) lai
            FROM orders o WHERE {DON} AND {bo_mau(db)} AND o.created>=? AND o.created<? GROUP BY 1""", (tu, cong_ngay(den, 1))))

    def ads_theo_nguoi(self, db, tu, den):
        """Quảng cáo trong kỳ chia theo người làm chiến dịch, cho bảng Vinh danh: [[mã người hoặc None, tên, chi, doanh thu, đơn]]."""
        if not db.execute(f'SELECT 1 FROM mkt_chi WHERE {CAMP_THAT} AND ngay BETWEEN ? AND ? LIMIT 1', (tu, den)).fetchone():
            return []
        from . import mkt_quang_cao
        ai, kq = {r[0]: r[1] for r in db.execute('SELECT id,nguoi FROM mkt_camp')}, {}
        for c in mkt_quang_cao.tinh(db, tu, den, ca_mau=False)['camp']:
            if ai.get(c['id']) and c['chi']:
                g = kq.setdefault(ai[c['id']], [ai[c['id']], '', 0, 0, 0])
                g[2], g[3], g[4] = g[2] + c['chi'], g[3] + c['doanh_thu'], g[4] + c['don']
        return list(kq.values())

    def ky_so(self, tu, den):
        """(từ, đến) của kỳ trước để so, khi tu là ngày đầu kỳ riêng của dự án. None = so theo tháng hoặc lùi đúng số ngày."""
        return None

    dashboard_quan_tri = False  # Dashboard có thêm phần Quản trị (quan_tri.py): sale, quảng cáo, hoa hồng, đơn nợ

    def doanh_so_chot(self, db, tu, den):
        """{ngày: {tien, don, hoan_tien, hoan_don}}: doanh số chốt giữ cả đơn sau đó bị hoàn, chỉ bỏ đơn hủy, cho dự án tính hoa hồng bằng tỷ lệ hoàn riêng. None = Dashboard dùng doanh thu đã trừ hoàn như mọi màn."""
        return None

    def ads_quan_tri(self, db, tu, den, truoc):
        """Quảng cáo và hoa hồng ước tính cho phần Quản trị, dạng trả về xem du_an/msmile/toan_canh.py. Không có thì None."""
        return None

    quyen_ads_ma = ('mkt-quang-cao',)  # ai thấy phần quảng cáo ở trang một sản phẩm, giống màn quảng cáo gốc
    man_ads_ma = 'mkt-quang-cao'

    def ads_ma(self, db, ma, tu, den):
        """Quảng cáo của một sản phẩm trong kỳ: {chi, dt, don, camp[]}; không có số thì None. Ở đây: cộng các camp khai sản phẩm này, số từng camp y như màn Quảng cáo."""
        from . import mkt_quang_cao
        cua = {r[0] for r in db.execute("SELECT id FROM mkt_camp WHERE json_extract(o,'$.san_pham')=?", (ma,))}
        ds = [c for c in mkt_quang_cao.tinh(db, tu, den)['camp'] if c['id'] in cua] if cua else []
        return dict(chi=sum(c['chi'] for c in ds), dt=sum(c['doanh_thu'] for c in ds), don=sum(c['don'] for c in ds),
                    camp=[dict(ten=c['ten'], chi=c['chi'], dt=c['doanh_thu'], don=c['don'], roas=c['roas']) for c in ds[:20]]) if ds else None

    def ads_viec(self, db):
        """Việc của các camp đang chạy hôm nay, cho Phòng Quảng cáo ở Trung tâm: {chay, da_lam, nhom:{cat, tang, canh, giu, cho}, hoan_cao, cho_duyet, cho_ngay (ngày của kế hoạch đang chờ), ngay_du, cu}, chỉ số đếm.
        Dự án không có luật tăng, tắt từng camp thì None."""
        return None

    def ngay_chi(self, db, tu, den):
        """Các ngày đã nhập đủ chi phí quảng cáo trong kỳ. Đơn vẫn về ở ngày chưa nhập chi phí, nên ROAS của kỳ thiếu ngày sẽ đẹp hơn thật.
        Camp chưa tạm dừng mà 14 ngày trước đó có chi, hoặc camp có chi cả trước lẫn sau, thì ngày ở giữa phải có dòng chi (kể cả 0đ) mới tính là đủ."""
        camp, chay = {}, {r[0] for r in db.execute("SELECT id FROM mkt_camp WHERE trang_thai NOT IN('Tạm dừng','Đã kết thúc')")}
        for r in db.execute(f'SELECT camp_id,ngay,chi FROM mkt_chi WHERE {CAMP_THAT} AND ngay BETWEEN ? AND ?', (cong_ngay(tu, -14), den)):
            camp.setdefault(r[0], {})[r[1]] = r[2]
        thieu, co = set(), {n for ds in camp.values() for n, chi in ds.items() if chi > 0 and n >= tu}
        for i, ds in camp.items():
            cac = sorted(n for n, chi in ds.items() if chi > 0)
            for n in co - set(ds):
                truoc = next((t for t in reversed(cac) if t < n), '')
                if truoc >= cong_ngay(n, -14) and (i in chay or cac[-1] > n):
                    thieu.add(n)
        return co - thieu

    def quang_cao(self, db, tu, den):
        """Quảng cáo trong kỳ, cho Tổng quan 360: {ads: None hoặc {chi, dt, don, tin, roas, hoa_von}, hoa_hong: None hoặc số tiền, nguon: chữ ngắn}. Chưa có số thì None."""
        luc = db.execute(f'SELECT MAX(luc) FROM mkt_chi WHERE {CAMP_THAT} AND ngay BETWEEN ? AND ?', (tu, den)).fetchone()[0]
        if luc is None:
            return dict(ads=None, hoa_hong=None, nguon='')
        from . import mkt_quang_cao
        t = mkt_quang_cao.tinh(db, tu, den, ca_mau=False)['tong']
        return dict(ads=dict(chi=t['chi'], dt=t['doanh_thu'], don=t['don'], tin=None, roas=t['roas'], hoa_von=t['hoa_von']), hoa_hong=None,
                    nguon='Chi phí nhập ở màn Quảng cáo' + (f', cập nhật {luc[11:16]} {ngay_vn(luc)}' if luc else ''))
