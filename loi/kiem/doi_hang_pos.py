"""Đổi hàng khi dự án nối POS Cake: mặc định không tạo đơn đổi ở CRM, bật riêng thì đơn đổi đi đúng đường lên đơn, tiền khớp hai bên."""
import datetime as dt
import json
import os
import shutil
import subprocess

from .pos_gia_ghi import GiaGhi, cho, cho_phep, noi_day

# Chạy hộp đổi hàng với khung giả, bấm nút cuối như App.form gửi tới: ô tiền là số, không phải chữ
JS = r"""
const rong = () => '';
const x = { chan: 'Đơn lên ở nơi bán', goc: { status: 'Giao thành công', receiver: '', phone: '', address: '' }, khach: { name: 'Khách' }, dong: [{ id: 1, ma: 'AO', mau_sac: 'Đỏ', size: 'M', so_luong: 1, tra: 0, gia: 300000 }] };
let hop, chep = '', loi = {};
const oDa = [];
Object.assign(globalThis, { html: rong, icon: rong, o: ten => { oDa.push(ten); return ''; }, chon: rong, ddKhach: rong, soMang: rong, oNgay: rong, homNay: rong, congNgay: rong, MS: { oNguoi: rong, oMa: rong, ly_do_doi: [] }, fmt: { tien: n => n + 'đ', so: String },
  $: () => loi, $$: () => [], api: { get: async p => p.endsWith('/doi') ? x : {} },
  App: { co: () => true, taiMeta: async () => {}, meta: { san_pham: [], du_an: {} }, toast: rong, modal: h => { hop = h; }, chep: async s => { chep = s; } } });
eval(require('fs').readFileSync(process.argv[2], 'utf8'));
App.doiHang({ id: 7 }).then(() => hop.luu({ ly_do: 'Không vừa', receiver: 'Hoa', phone: '0900000001', address: '1 Phố Mẫu', pay: 'COD', note: '', thu_them: 200000, ship: 30000 }, {}))
  .catch(e => { loi.textContent = e.message; }).then(() => console.log(JSON.stringify([chep, loi.textContent || '', oDa])));
"""


def kiem(t):
    ok, q, ql, s1 = t.ok, t.sql, t.ql, t.s1
    if 'api_doi_hang' not in (t.kb.get('api') or []) or not cho_phep(t):
        ok('dự án không có đổi hàng hoặc không đẩy đơn: hồ sơ, đơn vẫn mở', s1.get('don')[0] == 200)
        return
    if shutil.which('node'):
        r = subprocess.run(['node', '-', os.path.join(t.du_an, 'web', 'js', 'doi-hang.js')], input=JS, capture_output=True, text=True, encoding='utf-8', timeout=60)
        chep, loi, o_da = json.loads(r.stdout or '["", "", []]')
        ok('hộp đổi hàng có đủ ô nhập, gồm tiền thu thêm và lý do thu thiếu', {'Lý do đổi', 'Thu thêm', 'Lý do thu thiếu', 'Phí giao'} <= set(o_da), o_da)
        ok('nút chép nội dung đơn đổi chép được, có tiền thu thêm và phí giao', 'Thu thêm 200000đ, phí giao 30000đ' in chep and not loi, (loi, r.stderr[-300:]))
    gia = GiaGhi()
    for ma, size, tien in (('BD901', 'M', 400000), ('BD901', 'L', 400000), ('BD902', 'M', 500000)):
        gia.them_bt(ma, 'Đỏ', size, ton=20, gia=tien)
    lay = noi_day(t, gia)
    q('UPDATE san_pham SET gia_duyet=1')
    c = t.khach()
    sdt = q('SELECT phone FROM customers WHERE id=?', c)[0][0]
    mon = lambda ma, size, n=1: {'ma': ma, 'mau_sac': 'Đỏ', 'size': size, 'so_luong': n}  # noqa: E731
    st, r = t.don(c, phone=sdt, dong=[mon('BD901', 'M', 3)])
    ok('lên đơn gốc', st == 200, r)
    goc = r['id']
    xong = lambda i: cho(lambda: q('SELECT tt FROM pos_day WHERE order_id=?', i) == [('xong',)])  # noqa: E731
    ok('đơn gốc sang POS', xong(goc))
    gia.doi(gia.tim(q('SELECT ma_ngoai FROM orders WHERE id=?', goc)[0][0]), status=3)
    lay()
    ok('đơn gốc đã giao', q('SELECT status FROM orders WHERE id=?', goc)[0][0] == 'Giao thành công')
    did = q('SELECT id FROM don_dong WHERE order_id=?', goc)[0][0]
    gui = {'goc_id': goc, 'tra': [{'dong_id': did, 'so_luong': 3}], 'dong': [mon('BD901', 'L', 1), mon('BD902', 'M', 2)], 'thu_them': 200000, 'ship': 30000, 'eta': (dt.date.today() + dt.timedelta(days=3)).isoformat(), 'ly_do': 'Không vừa size', 'ma_gui': 'dh1'}

    def dem():
        return q("SELECT COUNT(*) FROM orders WHERE loai='Đổi'")[0][0], len(gia.lenh('tao'))
    truoc = dem()
    d = s1.get('don/doi', goc_id=goc)[1]
    st, r = s1.post('don/doi', **gui)
    ok('mặc định tắt: xem được món, giá, có nói vì sao chưa tạo được', d.get('chan') and len(d['dong']) == 1 and d['dong'][0]['gia'] == 400000, d)
    ok('mặc định tắt: không tạo đơn, không gửi gì sang POS, không trừ món', st == 400 and dem() == truoc and q('SELECT tra FROM don_dong WHERE id=?', did) == [(0,)], r)
    ok('sale không tự bật được', s1.post('dong-bo/doi', bat=True)[0] == 403 and ql.post('dong-bo/doi', bat='x')[0] == 400)
    ok('quản lý bật riêng cho đơn đổi', ql.post('dong-bo/doi', bat=True)[0] == 200 and ql.get('dong-bo')[1]['doi'] is True and s1.get('don/doi', goc_id=goc)[1]['chan'] == '')
    ql.post('dong-bo/bat', bat=True, kho='kho-b')
    ok('đổi kho không làm mất lựa chọn', ql.get('dong-bo')[1]['doi'] is True)

    st, r = s1.post('don/doi', **gui)
    ok('tạo đơn đổi', st == 200, r)
    if st != 200:
        return
    o = r['id']
    ok('cộng dòng đúng bằng tiền thu thêm', q('SELECT SUM(gia*so_luong), SUM(so_luong) FROM don_dong WHERE order_id=?', o) == [(200000, 3)], q('SELECT ma,so_luong,gia FROM don_dong WHERE order_id=?', o))
    ok('bấm hai lần không sinh đơn đôi', s1.post('don/doi', **gui) == (200, {'id': o}))
    ok('đơn đổi sang POS một lần', xong(o) and dem() == (truoc[0] + 1, truoc[1] + 1), q('SELECT tt,loi FROM pos_day WHERE order_id=?', o))
    p = gia.tim(q('SELECT ma_ngoai FROM orders WHERE id=?', o)[0][0])
    ok('tiền thu hộ ở POS đúng bằng thu thêm cộng phí giao', p['cod'] == 230000 and p['shipping_fee'] == 30000, (p['cod'], p['shipping_fee']))
    lay()
    ok('lấy về lại vẫn là đơn đổi của đơn gốc, tiền giữ nguyên', q('SELECT loai,goc_id,total FROM orders WHERE id=?', o) == [('Đổi', goc, 230000)], q('SELECT loai,goc_id,total FROM orders WHERE id=?', o))
    nk = q("SELECT chi_tiet FROM nhat_ky WHERE viec='Đổi hàng'")[0][0]
    ok('đổi size cùng mã không tính chênh, khác mã tính theo giá đang bán', 'đắt hơn' not in nk, nk)
    # thu thấp hơn tiền chênh: đơn đứng ở CRM, duyệt xong mới sang POS
    goc2 = t.don(c, phone=sdt, them_don=True, dong=[mon('BD901', 'M')])[1]['id']
    ok('đơn gốc thứ hai sang POS', xong(goc2))
    gia.doi(gia.tim(q('SELECT ma_ngoai FROM orders WHERE id=?', goc2)[0][0]), status=3)
    lay()
    did2 = q('SELECT id FROM don_dong WHERE order_id=?', goc2)[0][0]
    thieu = {**gui, 'goc_id': goc2, 'tra': [{'dong_id': did2, 'so_luong': 1}], 'dong': [mon('BD902', 'M')], 'thu_them': 50000, 'ma_gui': 'doi-thieu'}
    truoc2 = len(gia.lenh('tao'))
    st, r = s1.post('don/doi', **thieu, ly_do_thu='Khách quen')
    o2 = r.get('id')
    tt2 = lambda: q('SELECT tt,loi FROM pos_day WHERE order_id=?', o2)  # noqa: E731
    ok('thu thiếu: vòng đẩy dừng lại, nói rõ chờ duyệt', st == 200 and r.get('cho_duyet') and cho(lambda: tt2() and tt2()[0][0] == 'loi') and 'chờ duyệt' in tt2()[0][1] and len(gia.lenh('tao')) == truoc2, (r, tt2()))
    s1.post('dong-bo/gui_lai', ids=[o2])
    ok('bấm gửi lại cũng không lách được', tt2()[0][0] == 'loi' and len(gia.lenh('tao')) == truoc2, tt2())
    p2 = [g['id'] for g in ql.get('giam')[1]['ds'] if g.get('don_id') == o2]
    ok('duyệt xong thì đơn tự sang POS', len(p2) == 1 and ql.post('giam/duyet', id=p2[0], ok=True)[0] == 200 and xong(o2) and len(gia.lenh('tao')) == truoc2 + 1, tt2())
    ok('tắt lại được', ql.post('dong-bo/doi', bat=False)[0] == 200 and s1.get('don/doi', goc_id=goc)[1]['chan'])
    gia.sv.shutdown()
