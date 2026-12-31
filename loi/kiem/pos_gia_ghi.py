"""POS Cake giả nhận cả lệnh ghi: tạo, sửa đơn, đi đơn. Chỉ nghe trên máy này. Khuôn theo tài liệu API; chỗ tài liệu không nói thì có nút chỉnh.

Dùng: gia = GiaGhi(); gia.them_bt('AO', 'Đỏ', 'M'); lay = noi_day(t, gia); gia.tu_choi = 'Lý do'; gia.lenh('tao') đếm lệnh ghi.
Nút ghi được đặt True (luôn luôn), một số (từng ấy lần nữa) hoặc {'tao': 1, 'sua': True, 'sap': 2} để chọn loại lệnh.
"""
import copy
import http.client
import json
import os
import re
import threading
import time
from urllib.parse import parse_qsl, urlsplit

from .pancake import G, Gia, KHOA, cho_luot, du_an_thu, mo_may, utc

HANG = [{'id': 3, 'name': 'Viettel Post', 'country_code': '84', 'accounts': [{'id': 31, 'name': 'VTP kho chính'}, {'id': 32, 'name': 'VTP kho phụ'}]},
        {'id': 15, 'name': 'J&T Express', 'country_code': '84', 'accounts': [{'id': 11, 'name': 'J&T chính'}]},
        {'id': 1, 'name': 'Giao hàng tiết kiệm', 'country_code': '84', 'accounts': []}]
CO_GUI = {'is_send_to_vtp': 3, 'is_send_to_jnt': 15}  # ô kích hoạt gửi hãng trong lệnh sửa đơn
DA_GUI = (2, 4, 3, 16, 15)  # hàng đã rời kho


def _so(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def _khong_dau(s):
    from crm.core import bo_dau
    return bo_dau(str(s or ''))


class GiaGhi(Gia):
    def __init__(self):
        super().__init__()
        self.nhat_ky = []          # mọi lệnh ghi: {loai: tao|sua|sap|khac, duong, than, kq: mã HTTP hoặc 'mat', id}
        self.mat_tra_loi = 0       # nhận và ghi thật, rồi cắt mạng không trả lời
        self.loi_500 = 0           # trả 500, không ghi gì
        self.loi_500_nhan = 0      # ghi thật rồi mới trả 500
        self.tu_choi = ''          # lời từ chối (chữ, hoặc {'tao': 'lời'}), không ghi gì
        self.khong_quyen_ghi = False  # khóa chỉ đọc được
        self.items_gop = False     # PUT items: False thay cả danh sách, True thêm vào danh sách cũ
        self.cham = self.cham_truoc = 0  # giây: chậm trả lời sau khi đã ghi; chậm trước khi ghi
        self.tre_tim = 0           # giây đơn vừa tạo chưa hiện khi tìm bằng search
        self.tre_ds = 0            # giây đơn vừa tạo chưa hiện trong danh sách thường
        self.tim_custom = False    # tài liệu không nói search có dò custom_id, nên mặc định là không
        self.boc_data = False      # đơn trả về nằm trong {data: ...}; tài liệu ghi là để trần
        self.hang = copy.deepcopy(HANG)
        self.combo = []            # [(id biến thể, số lượng, tiền bớt)]: POS Cake tự áp cho lệnh tạo khi đủ món
        self.giam_web_mat = False  # lệnh sửa qua API làm mất giảm giá cả đơn đặt trên web
        self.sau_sua = None        # hàm(đơn), chạy đúng một lần ngay sau lệnh sửa kế tiếp: có người sửa ở POS Cake đúng lúc CRM đang gửi
        self.phi_ve_0 = True       # lệnh sửa không kèm phí giao thì phí về 0
        self.viet_lai_dc = None    # hàm viết lại địa chỉ vừa nhận, như POS Cake làm khi đọc ra phường, tỉnh
        self.ma_vd_tre = 0         # số lần đọc đơn sau khi đi đơn mới thấy mã vận đơn
        self.hang_tu_choi = ''     # lý do hãng từ chối, chỉ hiện ở carrier_push_log
        self.hang_loi_ngay = False  # lời từ chối của hãng về ngay trong extra_error của lệnh gửi
        self.tt_sau_sap = None     # trạng thái POS tự chuyển sau khi đi đơn, nếu có
        self.kho = [{'id': 'kho-a', 'name': 'Kho Chính'}, {'id': 'kho-b', 'name': 'Kho Phụ'}]
        self.them['/warehouses'] = self.kho
        self.khoa_ds = threading.RLock()
        self._luc, self._sap, self._tru = {}, {}, set()  # id -> lúc tạo; id -> việc đi đơn; id đơn đã trừ kho
        gia = self

        class H(self.sv.RequestHandlerClass):
            def _ghi(self):
                u = urlsplit(self.path)
                n = _so(self.headers.get('Content-Length'))
                tho = self.rfile.read(n) if n > 0 else b''
                kq = gia.nhan_ghi(self.command, u.path, dict(parse_qsl(u.query)), tho)
                if kq is None:  # mất phản hồi
                    self.close_connection = True
                    self.connection.close()
                    return
                ma, d = kq
                than = json.dumps(d).encode()
                try:
                    self.send_response(ma)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Content-Length', str(len(than)))
                    self.end_headers()
                    self.wfile.write(than)
                except OSError:  # CRM đã hết kiên nhẫn hoặc đã tắt
                    pass

            do_POST = do_PUT = do_DELETE = do_PATCH = _ghi
        self.sv.RequestHandlerClass = H

    # ---------- Tiện cho bài kiểm ----------
    def them_bt(self, sp, mau='', size='', gia=250000, ton=10, ma='', khac=None, kho='kho-a', **k):
        """Thêm một loại hàng. khac = [(tên thuộc tính, giá trị)] cho thuộc tính CRM không theo dõi."""
        ma = ma or '-'.join(x for x in (sp, mau, size, *(v for _, v in khac or [])) if x)
        v = {'id': 'v-' + ma, 'product_id': 'p-' + sp, 'display_id': ma, 'retail_price': gia, 'fields': [{'name': n, 'value': g} for n, g in (('Màu', mau), ('Size', size), *(khac or [])) if g],
             'product': {'name': 'Áo ' + sp, 'display_id': sp}, 'variations_warehouses': [{'warehouse_id': kho, 'remain_quantity': ton, 'actual_remain_quantity': ton}], **k}
        self.bien_the.append(v)
        return v

    def ton(self, bt, kho='kho-a'):
        v = next(v for v in self.bien_the if v['id'] == bt)
        return next((w['remain_quantity'] for w in v['variations_warehouses'] if w['warehouse_id'] == kho), None)

    def lenh(self, *loai):
        """Các lệnh ghi đã nhận theo loại."""
        return [n for n in list(self.nhat_ky) if not loai or n['loai'] in loai]

    def tim(self, ma):
        """Đơn theo id, hoặc None."""
        return next((o for o in self.don if str(o['id']) == str(ma)), None)

    def cua(self, sdt):
        """Mọi đơn của một số điện thoại."""
        return [o for o in self.don if o.get('bill_phone_number') == sdt]

    def doi(self, o, **k):
        """Có người sửa đơn ở POS Cake. Đổi status thì kho, lịch sử đổi theo."""
        with self.khoa_ds:
            tt = k.pop('status', None)
            o.update(k)
            if tt is not None:
                self._dat_tt(o, tt)
            o['updated_at'] = utc()

    def them_mon(self, o, ma, sl=1, gia=0, tang=False, **k):
        """Có người thêm món vào đơn ở POS Cake, tiền tính lại theo. k: ô khác đổi cùng lúc."""
        moi = {'variation_id': ma, 'product_id': ma, 'quantity': sl, 'returned_count': 0, 'is_bonus_product': tang, 'variation_info': {'name': 'Món thêm', 'display_id': ma, 'retail_price': gia, 'fields': None}}
        with self.khoa_ds:
            self.doi(o, items=[*o['items'], moi], total_price=o['total_price'] + (0 if tang else gia * sl), **k)
            self._tinh_tien(o)

    # ---------- Đọc ----------
    def tra(self, p, q):
        if q.get('api_key') != KHOA:
            return super().tra(p, q)
        if p.endswith('/partners'):
            return 200, {'success': True, 'data': self.hang}, {}
        m = re.fullmatch(r'/shops/77/orders/([^/]+)(/carrier_push_log)?', p)
        if m:
            with self.khoa_ds:
                o = next((o for o in self.don if str(o.get('system_id')) == m[1]), None) if m[2] else self.tim(m[1])  # nhật ký hãng chỉ nhận số nội bộ
                if not o:
                    return 404, {'success': False, 'message': 'Order not found'}, {}
                if m[2]:
                    return 200, self._nhat_ky_hang(o), {}
                self._ra_ma(o)
                return 200, self._goi_don(o), {}
        if p.endswith('/orders'):
            return self._danh_sach(q)
        return super().tra(p, q)

    def _danh_sach(self, q):
        """Như lớp gốc, thêm tìm chữ và trễ. Không có khoảng ngày thì tính là mọi ngày."""
        q, tim = {'startDateTime': '0', 'option_sort': 'inserted_at_desc', **q}, q.get('search')
        with self.khoa_ds:
            tre, nay, giu = self.tre_tim if tim else self.tre_ds, time.monotonic(), self.don
            ds = [o for o in giu if o['id'] not in self._luc or nay - self._luc[o['id']] >= tre]
            if tim:
                chu, so = _khong_dau(tim), re.sub(r'\D', '', tim)
                duoi = so[2:] if so.startswith('84') else so.lstrip('0')
                ds = [o for o in ds if chu in _khong_dau(o.get('bill_full_name')) or chu in _khong_dau(o.get('note')) or chu == str(o['id'])
                      or (len(duoi) >= 6 and duoi in re.sub(r'\D', '', o.get('bill_phone_number') or '')) or (self.tim_custom and tim == o.get('custom_id'))]
            if q['startDateTime'] != '0' and q.get('updateStatus', 'inserted_at') == 'inserted_at':
                tu = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(int(q['startDateTime'])))
                ds, q = [o for o in ds if o['inserted_at'] >= tu], {**q, 'startDateTime': '0'}
            self.don = copy.deepcopy(ds)
            try:
                return super().tra('/shops/77/orders', q)
            finally:
                self.don = giu

    def _goi_don(self, o):
        return {'success': True, 'data': copy.deepcopy(o)} if self.boc_data else copy.deepcopy(o)

    # ---------- Ghi ----------
    def _nut(self, ten, loai):
        """Nút có áp dụng cho lệnh này không; nút đặt bằng số thì bớt một."""
        v = getattr(self, ten)
        g = v.get(loai) if isinstance(v, dict) else v
        if g and type(g) is int:
            if isinstance(v, dict):
                v[loai] -= 1
            else:
                setattr(self, ten, g - 1)
        return g

    def nhan_ghi(self, pt, p, q, tho):
        """(mã HTTP, thân), hoặc None nếu cắt mạng."""
        m = re.fullmatch(r'/shops/77/orders(?:/([^/]+))?', p)
        loai = 'sap' if pt == 'POST' and m and m[1] == 'arrange_shipment' else 'tao' if pt == 'POST' and m and not m[1] else 'sua' if pt == 'PUT' and m and m[1] else 'khac'
        try:
            than = json.loads(tho)
        except ValueError:
            than = None
        if loai == 'sap':  # lệnh này chỉ dành cho đơn sàn
            loai = 'khac'
        elif loai == 'sua' and isinstance(than, dict) and any(than.get(k) for k in CO_GUI):
            loai = 'sap'
        nk = {'loai': loai, 'pt': pt, 'duong': p, 'than': copy.deepcopy(than), 'kq': None, 'id': None}
        with self.khoa_ds:
            self.goi.append((time.monotonic(), pt, q))
            self.nhat_ky.append(nk)
            loi = self._chan(loai, q, than)
        if self.cham_truoc and not loi:
            time.sleep(self.cham_truoc)
        with self.khoa_ds:
            if loi:
                kq = loi
            else:
                kq = {'tao': lambda: self._tao(than), 'sua': lambda: self._sua(m[1], than), 'sap': lambda: self._sap_don(m[1], than)}[loai]()
                if kq[0] == 200:
                    nk['id'] = str(kq[1].get('data', kq[1])['id'])
            mat = kq[0] == 200 and self._nut('mat_tra_loi', loai)
            if not mat and kq[0] == 200 and self._nut('loi_500_nhan', loai):
                kq = 500, {'success': False, 'message': 'Internal server error'}
            nk['kq'] = 'mat' if mat else kq[0]
        if self.cham:
            time.sleep(self.cham)
        return None if mat else kq

    def _chan(self, loai, q, than):
        if q.get('api_key') != KHOA:
            return 403, {'success': False, 'message': 'Invalid api_key', 'error_code': 105}
        if self.khong_quyen_ghi:
            return 403, {'success': False, 'message': 'You do not have permission to perform this action', 'permission': 'ql_donhang'}
        if loai == 'khac':
            return 404, {'success': False, 'message': 'Not found'}
        if not isinstance(than, dict):
            return 400, {'success': False, 'message': 'Invalid JSON body'}
        if self._nut('loi_500', loai):
            return 500, {'success': False, 'message': 'Internal server error'}
        loi = self.tu_choi.get(loai) if isinstance(self.tu_choi, dict) else self.tu_choi
        return (422, {'success': False, 'message': loi, 'error_code': 422}) if loi else None

    def _mon(self, i):
        """(dòng hàng như POS lưu, lời lỗi). Thiếu retail_price thì giá dòng là 0: tài liệu dặn phải gửi mới đúng giá."""
        v = next((v for v in self.bien_the if isinstance(i, dict) and v['id'] == i.get('variation_id')), None)
        if not v or v.get('is_removed'):
            return None, 'Variation not found'
        if type(i.get('quantity')) is not int or i['quantity'] <= 0:
            return None, 'Quantity is invalid'
        sp = v.get('product') or {}
        tin = i.get('variation_info') if isinstance(i.get('variation_info'), dict) else {}
        return {**i, 'product_id': v.get('product_id'), 'returned_count': 0, 'is_bonus_product': bool(i.get('is_bonus_product')),
                'variation_info': {'name': sp.get('name'), 'display_id': v.get('display_id'), 'product_display_id': sp.get('display_id'), 'fields': v.get('fields'), **tin, 'retail_price': _so(tin.get('retail_price'))}}, ''

    def _dat(self, o, than):
        """Ghi các ô gửi lên vào đơn o. Trả lời lỗi nếu có. Ô không gửi thì giữ nguyên."""
        if 'items' in than:
            mon = [self._mon(i) for i in than['items'] or []]
            loi = next((x for _, x in mon if x), '' if mon else 'Items is required')
            if loi:
                return loi
            o['items'] = [*((o.get('items') or []) if self.items_gop else []), *(i for i, _ in mon)]
        for k in ('bill_full_name', 'bill_phone_number', 'note', 'note_print', 'custom_id', 'shipping_fee', 'surcharge', 'is_free_shipping', 'cod', 'cash', 'prepaid', 'transfer_money', 'page_id', 'shop_partner_id', 'tags'):
            if k in than:
                o[k] = than[k]
        if isinstance(than.get('shipping_address'), dict):
            dc = {k: v for k, v in than['shipping_address'].items() if v is not None}
            if 'address' in dc and 'full_address' not in dc:
                dc['full_address'] = dc['address']
            if self.viet_lai_dc and 'address' in dc:
                dc['address'] = dc['full_address'] = self.viet_lai_dc(dc['address'])
            o['shipping_address'] = {**(o.get('shipping_address') or {}), **dc}
        if isinstance(than.get('partner'), dict):
            o['partner'] = {'partner_id': None, 'extend_code': None, **(o.get('partner') or {}), **than['partner']}
            o['partner']['partner_name'] = next((h['name'] for h in self.hang if h['id'] == o['partner']['partner_id']), None)
        if 'warehouse_id' in than:
            k = next((k for k in self.kho if k['id'] == than['warehouse_id']), None)
            if not k and than['warehouse_id'] is not None:
                return 'Warehouse not found'
            o['warehouse_id'], o['warehouse_info'] = than['warehouse_id'], {'name': k['name']} if k else None
        if 'assigning_seller_id' in than:
            o['assigning_seller'] = next(({'id': u['user']['id'], 'name': u['user']['name']} for u in self.nguoi if u['user']['id'] == than['assigning_seller_id']), None)
        if than.get('activated_combo_products') == [] and o.get('activated_combo_products'):
            o['activated_combo_products'], o['total_discount'] = [], 0
        o['total_price'] = sum(_so(i.get('quantity')) * _so((i.get('variation_info') or {}).get('retail_price')) for i in o.get('items') or [] if not i.get('is_bonus_product'))
        if 'status' in than:
            self._dat_tt(o, _so(than['status']))
        o['updated_at'] = utc()
        return ''

    @staticmethod
    def giam(o):
        """Tổng giảm giá của đơn: giảm cả đơn cộng giảm theo món."""
        return _so(o.get('total_discount')) + sum(_so(i.get('discount_each_product')) * _so(i.get('quantity')) for i in o.get('items') or [])

    def _tinh_tien(self, o):
        """Như POS Cake thật: tiền thu tự tính, total_discount và cod gửi lên không có tác dụng, giảm giá theo món thì có. prepaid = cash + transfer_money."""
        for i in o.get('items') or []:
            i['total_discount'] = _so(i.get('discount_each_product')) * _so(i.get('quantity'))
        o['cod'] = max(o['total_price'] - _so(o.get('total_discount')) - sum(i['total_discount'] for i in o.get('items') or []) + (0 if o.get('is_free_shipping') else _so(o.get('shipping_fee'))) + _so(o.get('surcharge'))
                       - max(_so(o.get('prepaid')), _so(o.get('cash')) + _so(o.get('transfer_money'))), 0)

    def _dat_tt(self, o, tt):
        if tt == o['status']:
            return
        o['status'] = tt
        o['status_history'] = [*(o.get('status_history') or []), {'status': tt, 'updated_at': utc()}]
        if tt in DA_GUI and o['id'] not in self._tru:
            self._tru.add(o['id'])
            self._doi_kho(o, -1)
        elif tt not in DA_GUI and o['id'] in self._tru:
            self._tru.discard(o['id'])
            self._doi_kho(o, 1)

    def _doi_kho(self, o, dau):
        for i in o.get('items') or []:
            v = next((v for v in self.bien_the if v['id'] == i.get('variation_id')), None)
            ds = (v.get('variations_warehouses') or []) if v else []
            w = next((w for w in ds if w['warehouse_id'] == o.get('warehouse_id')), ds[0] if ds else None)
            for k in ('remain_quantity', 'actual_remain_quantity') if w else ():
                w[k] = _so(w.get(k)) + dau * _so(i.get('quantity'))

    def _tao(self, than):
        so = max([1000, *(int(o['id']) for o in self.don)]) + 1
        o = {'id': so, 'system_id': 500000 + so, 'status': 0, 'inserted_at': utc(), 'updated_at': utc(), 'bill_full_name': '', 'bill_phone_number': '', 'shipping_address': {}, 'items': [], 'total_price': 0,
             'total_discount': 0, 'shipping_fee': 0, 'cod': 0, 'cash': 0, 'prepaid': 0, 'transfer_money': 0, 'partner': None, 'assigning_seller': None, 'status_history': [], 'note': '', 'custom_id': None, 'warehouse_id': None}
        loi = self._dat(o, {'items': [], **than})
        if loi:
            return 422, {'success': False, 'message': loi, 'error_code': 422}
        o['items'] = [i for i in o['items'] if not i.get('is_bonus_product')]  # lệnh tạo bỏ mất quà tặng
        for bt, sl, bot in self.combo:
            if sum(i['quantity'] for i in o['items'] if i['variation_id'] == bt) >= sl:
                o['activated_combo_products'], o['total_discount'] = [{'combo_product_id': 1, 'quantity_combo_activated': 1}], bot
        o['prepaid'] = _so(o['transfer_money']) + _so(o['cash'])
        self._tinh_tien(o)
        self._luc[so] = time.monotonic()
        self.don.append(o)
        return 200, self._goi_don(o)

    def _sua(self, ma, than):
        o = self.tim(ma)
        if not o:
            return 404, {'success': False, 'message': 'Order not found'}
        ban = copy.deepcopy(o)
        if self.phi_ve_0 and set(than) != {'status'} and 'shipping_fee' not in than and _so(o.get('shipping_fee')):  # đúng như POS Cake thật: lệnh sửa thiếu phí giao thì phí về 0
            than = {**than, 'shipping_fee': 0}
        loi = self._dat(ban, than)
        if loi:
            return 422, {'success': False, 'message': loi, 'error_code': 422}
        if self.giam_web_mat and not ban.get('activated_combo_products'):
            ban['total_discount'] = 0
        if _so(ban.get('prepaid')) != _so(ban.get('cash')) + _so(ban.get('transfer_money')) and 'transfer_money' in than:  # cọc đặt thẳng vào prepaid là tiền mặt
            ban['cash'] = max(_so(o.get('prepaid')) - _so(o.get('transfer_money')), 0)
        if {'transfer_money', 'cash'} & set(than):
            ban['prepaid'] = _so(ban.get('cash')) + _so(ban.get('transfer_money'))
        self._tinh_tien(ban)
        o.update(ban)
        kq = self._goi_don(o)
        if self.sau_sua:
            f, self.sau_sua = self.sau_sua, None
            f(o)
        return 200, kq

    # ---------- Đi đơn ----------
    def _sap_don(self, ma, than):
        kq = self._sua(ma, than)
        if kq[0] != 200:
            return kq
        o = self.tim(ma)
        vc = o.get('partner') or {}
        if not any(than.get(k) and vc.get('partner_id') == h for k, h in CO_GUI.items()):
            return 422, {'success': False, 'message': 'Order has no shipping partner', 'error_code': 422}
        s = self._sap.setdefault(o['id'], {'lan': 0, 'doc': 0, 'loi': '', 'luc': ''})
        s.update(lan=s['lan'] + 1, doc=0, loi=self.hang_tu_choi, luc=utc())  # gọi lần nữa là một vận đơn nữa: bài kiểm soi qua so_van_don
        if self.tt_sau_sap is not None and not s['loi']:
            self._dat_tt(o, self.tt_sau_sap)
        o['updated_at'] = utc()
        return 200, {**copy.deepcopy(o), **({'extra_error': {'message': self.hang_tu_choi}} if self.hang_loi_ngay and s['loi'] else {})}

    def so_van_don(self, ma):
        return self._sap.get(int(ma), {}).get('lan', 0)

    def _ra_ma(self, o):
        """Hãng trả mã sau ma_vd_tre lần đọc đơn."""
        s = self._sap.get(o['id'])
        if s and not s['loi'] and not (o.get('partner') or {}).get('extend_code') and not (o.get('partner') or {}).get('order_number_vtp'):
            s['doc'] += 1
            if s['doc'] > self.ma_vd_tre:
                o['partner'] = {**(o.get('partner') or {}), 'extend_code': f"VD{o['id']}-{s['lan']}", **({'extend_code': f"PKE{o['system_id']}", 'order_number_vtp': f"VTP{o['id']}-{s['lan']}"} if o['partner'].get('partner_id') == 3 else {}), 'partner_status': 'request_received'}
                o['updated_at'] = utc()

    def _nhat_ky_hang(self, o):
        s, vc = self._sap.get(o['id']), o.get('partner') or {}
        loi = s and s['loi']
        return {'success': True, 'data': {
            'order': {'order_id': str(o['system_id']), 'display_id': o['id'], 'custom_id': o.get('custom_id'), 'status': o['status'], 'inserted_at': o['inserted_at'], 'updated_at': o['updated_at']},
            'shipping': {'partner_id': vc.get('partner_id'), 'partner_name': vc.get('partner_name'), 'extend_code': vc.get('extend_code')} if vc else None,
            'last_response': {'partner_id': vc.get('partner_id'), 'at': s['luc'], 'superseded': False, 'raw': '%{"code" => ' + ('400' if loi else '200') + ', "message" => "' + (loi or 'OK') + '"}', 'truncated': False, 'status_code': 400 if loi else 200} if s else None,
            'request_sent': None, 'service_info': None, 'push_events': [], 'coverage': ['last_attempt_only']}}


# ---------- Mở CRM nối với POS giả ----------
def cho_phep(t):
    """Dự án đang kiểm có khai được đẩy đơn sang POS Cake không."""
    return ((t.kb.get('ket_noi') or {}).get('pancake') or {}).get('day') is True


def du_an_day(t, day=True, that=False):
    """Bản chép dự án đang kiểm, nối cửa hàng thử, cho phép đẩy đơn. that: giữ nguyên các khai báo POS Cake của dự án, chỉ thay cửa hàng."""
    d = du_an_thu(t)
    tep = os.path.join(d, 'du_an.json')
    with open(tep, encoding='utf-8') as f:
        kb = json.load(f)
    if that:
        kb['ket_noi']['pancake'] = {**t.kb['ket_noi']['pancake'], 'shop': '77'}
    kb['ket_noi']['pancake']['day'] = day
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(kb, f)
    return d


def noi_day(t, gia, day=True, kho='kho-a', ngay=30, that=False):
    """Mở máy, nối, lấy lượt đầu, bật chiều đẩy (day=False thì chỉ nối). Trả lay(quet=False) để kéo thêm một lượt. t.thu_da: thư mục dự án thử, để mở lại máy."""
    t.thu_da = du_an_day(t, that=that)
    mo_may(t, gia.goc, t.thu_da)
    cu = lambda: t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]
    t.ql.post(G + '/khoa', khoa=KHOA)
    n = cu()
    st, d = t.ql.post(G + '/bat', shop='77', ngay=ngay)
    t.ok('bật kết nối', st == 200, d)
    r = cho_luot(t, n)
    t.ok('lượt đầu xong', r[5] == '', r)
    if day:
        st, d = t.ql.post('dong-bo/bat', bat=True, kho=kho)
        t.ok('bật chiều đẩy', st == 200, d)

    def lay(quet=False):
        n = cu()
        t.ql.post(G + '/ngay', doi_chieu=quet)
        return cho_luot(t, n)
    return lay


def cho(dk, giay=15):
    """Chờ tới khi dk() đúng, trả kết quả cuối cùng của nó."""
    het = time.monotonic() + giay
    while True:
        kq = dk()
        if kq or time.monotonic() > het:
            return kq
        time.sleep(.1)


def kiem(t):
    """Kiểm chính POS giả, để bài kiểm khác tin được nó."""
    ok, gia = t.ok, GiaGhi()

    def goi(pt, p, than=None, khoa=KHOA, **q):
        c = http.client.HTTPConnection('127.0.0.1', gia.sv.server_port, timeout=10)
        try:
            c.request(pt, '/shops/77' + p + '?' + '&'.join(f'{k}={v}' for k, v in {**q, 'api_key': khoa}.items()), json.dumps(than) if than is not None else None)
            r = c.getresponse()
            return r.status, json.loads(r.read())
        except (OSError, http.client.HTTPException):
            return 0, {}
        finally:
            c.close()
    gia.them_bt('AO', 'Đỏ', 'M')
    ok('chỉ nghe trên máy này', gia.sv.server_address[0] == '127.0.0.1')
    don = {'bill_full_name': 'Hoa', 'bill_phone_number': '0901234567', 'custom_id': 'C1', 'warehouse_id': 'kho-a', 'shipping_address': {'address': '1 Phố Mẫu', 'full_name': 'Hoa'},
           'items': [{'variation_id': 'v-AO-Đỏ-M', 'quantity': 2, 'variation_info': {'retail_price': 250000}}], 'shipping_fee': 30000}
    st, o = goi('POST', '/orders', don)
    ok('tạo đơn: trả đơn để trần, tính tiền, chưa trừ kho', st == 200 and (o['total_price'], o['cod'], o['status'], o['custom_id']) == (500000, 530000, 0, 'C1') and gia.ton('v-AO-Đỏ-M') == 10, o)
    so = o['id']
    ok('đọc một đơn, đơn không có', goi('GET', f'/orders/{so}')[1]['id'] == so and goi('GET', '/orders/9')[0] == 404 and goi('GET', '/orders/C1')[0] == 404)
    ok('tìm theo số, tên, không theo custom_id', [goi('GET', '/orders', search=s)[1]['total_entries'] for s in ('0901234567', '84901234567', 'hoa', 'C1', '0999999999')] == [1, 1, 1, 0, 0])
    gia.tre_tim = 60
    ok('tìm trễ, danh sách thường vẫn thấy', goi('GET', '/orders', search='0901234567')[1]['data'] == [] and goi('GET', '/orders')[1]['total_entries'] == 1)
    gia.tre_tim, gia.tre_ds = 0, 60
    ok('danh sách trễ', goi('GET', '/orders')[1]['data'] == [])
    gia.tre_ds, gia.mat_tra_loi = 0, 1
    ok('mất phản hồi mà đơn vẫn vào, đúng một lần', goi('POST', '/orders', don)[0] == 0 and len(gia.don) == 2 and goi('POST', '/orders', don)[0] == 200 and [n['kq'] for n in gia.lenh('tao')] == [200, 'mat', 200])
    gia.loi_500 = {'tao': 1}
    ok('lỗi 500 không ghi, chỉ loại lệnh đã chọn', goi('PUT', f'/orders/{so}', {'note': 'a'})[0] == 200 and goi('POST', '/orders', don)[0] == 500 and len(gia.don) == 3)
    gia.tu_choi = 'Địa chỉ sai'
    ok('từ chối đúng khuôn', goi('POST', '/orders', don) == (422, {'success': False, 'message': 'Địa chỉ sai', 'error_code': 422}))
    gia.tu_choi, gia.khong_quyen_ghi = '', True
    ok('khóa chỉ đọc', goi('PUT', f'/orders/{so}', {})[0] == 403 and goi('GET', '/orders')[0] == 200 and goi('POST', '/orders', don, khoa='sai')[1]['error_code'] == 105)
    gia.khong_quyen_ghi = False
    ok('hàng lạ, kho lạ', goi('POST', '/orders', {**don, 'items': [{'variation_id': 'x', 'quantity': 1}]})[0] == 422 and goi('PUT', f'/orders/{so}', {'warehouse_id': 'x'})[0] == 422 and len(gia.don) == 3)
    o = goi('PUT', f'/orders/{so}', {'shipping_address': {'address': '2 Phố Mới'}, 'partner': {'partner_id': 15}})[1]
    ok('sửa từng phần, ô không gửi giữ nguyên', (o['shipping_address']['full_name'], o['shipping_address']['full_address'], o['partner']['partner_name'], o['bill_full_name']) == ('Hoa', '2 Phố Mới', 'J&T Express', 'Hoa'), o)
    goi('PUT', f'/orders/{so}', {'items': don['items']})
    thay = len(gia.tim(so)['items'])
    gia.items_gop = True
    goi('PUT', f'/orders/{so}', {'items': don['items']})
    ok('món thay hoặc gộp theo nút', (thay, len(gia.tim(so)['items'])) == (1, 2))
    goi('PUT', f'/orders/{so}', {'status': 2})
    goi('PUT', f'/orders/{so}', {'status': 3})
    ok('sang đã gửi thì trừ kho đúng một lần', gia.ton('v-AO-Đỏ-M') == 6, gia.ton('v-AO-Đỏ-M'))
    goi('PUT', f'/orders/{so}', {'status': 5})
    ok('hoàn về thì cộng lại', gia.ton('v-AO-Đỏ-M') == 10)
    thieu = {'id': 5000, 'system_id': 505000, 'status': 0, 'inserted_at': utc(), 'updated_at': utc(), 'items': [{'variation_id': 'v-AO-Đỏ-M', 'quantity': 1, 'variation_info': {'retail_price': 7}}]}
    gia.don.append(thieu)
    st, o = goi('PUT', '/orders/5000', {'note': 'a', 'shipping_address': {'address': 'b'}, 'partner': {'partner_id': 1}, 'status': 2})
    ok('đơn mẫu thiếu ô không bắt buộc vẫn sửa, tìm được', st == 200 and o['total_price'] == 7 and gia.ton('v-AO-Đỏ-M') == 9 and goi('GET', '/orders', search='hoa')[0] == 200, o)
    gia.don.remove(thieu)
    gia.ma_vd_tre, ma = 1, lambda: goi('GET', f'/orders/{so}')[1]['partner'].get('extend_code')
    ok('đi đơn: mã về trễ', goi('PUT', f'/orders/{so}', {'is_send_to_jnt': True})[0] == 200 and [bool(ma()), bool(ma())] == [False, True] and gia.so_van_don(so) == 1)
    gia.hang_tu_choi, kia = 'Ward invalid', gia.don[1]['id']
    ok('chưa chọn hãng thì không đi được', goi('PUT', f'/orders/{kia}', {'is_send_to_vtp': True})[0] == 422)
    goi('PUT', f'/orders/{kia}', {'partner': {'partner_id': 3}, 'shop_partner_id': 31})
    goi('PUT', f'/orders/{kia}', {'is_send_to_vtp': True})
    d = goi('GET', f"/orders/{gia.tim(kia)['system_id']}/carrier_push_log")[1]['data']['last_response']
    ok('hãng từ chối: lý do ở nhật ký hãng, đơn không có mã', d['status_code'] == 400 and 'Ward invalid' in d['raw'] and not goi('GET', f'/orders/{kia}')[1]['partner']['extend_code'], d)
    ok('danh sách hãng và tài khoản', [(h['id'], len(h['accounts'])) for h in goi('GET', '/partners')[1]['data']] == [(3, 2), (15, 1), (1, 0)])
    gia.sv.shutdown()
