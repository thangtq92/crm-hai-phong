"""Kết quả gọi Đã xác nhận ở CRM và bước Đã xác nhận ở POS Cake đi cùng nhau, thử với POS Cake giả (nguon/pk_xn.py).
Giữ nguyên khai báo POS Cake của dự án đang kiểm. Mặc định tắt; bật rồi thì không gửi trùng, không vọng lại, không đè người vừa ghi."""
import time

from .pancake import don_gia, mon
from .pos_di import Ban, cung_luc
from .pos_gia_ghi import GiaGhi, cho, cho_phep, noi_day

XN = 'da_xac_nhan'


def kiem(t):
    ok, ql, s1, q = t.ok, t.ql, t.s1, t.sql
    if not cho_phep(t):
        ok('dự án không khai: không bật được', ql.post('dong-bo/xac_nhan', bat=True)[0] in (400, 403, 404))
        return
    gia = GiaGhi()
    gia.them_bt('AO', 'Đỏ', 'M', ton=100)
    lay, b = noi_day(t, gia, that=True), Ban(t, gia)
    q("UPDATE san_pham SET gia=100000, gia_duyet=1 WHERE ma='AO'")
    goi = lambda oid, tt=XN, m=s1: m.post('don/goi', id=oid, tt=tt, ghi='')
    kq = lambda oid: (q('SELECT goi_tt FROM don_xl WHERE order_id=?', oid) or [('chua',)])[0][0]
    lan = lambda oid: [r[0] for r in q('SELECT tt FROM don_goi WHERE order_id=? ORDER BY id', oid)]
    xn = lambda oid: (q('SELECT tt,loi FROM pos_xn WHERE order_id=?', oid) or [('', '')])[0]
    doi_tt = lambda oid: [n for n in gia.lenh('sua') if n['duong'].endswith(f"/{b.pos(oid)['id']}") and 'status' in n['than']]
    toi = lambda oid, tt=1: cho(lambda: b.pos(oid)['status'] == tt and xn(oid)[0] == 'xong')
    nk = lambda oid, chu: q('SELECT COUNT(*) FROM activities WHERE content LIKE ?', f'Đơn #{oid}:%{chu}%')[0][0]

    def pos_ve(tt=0, **k):
        """Đơn lên thẳng ở POS Cake rồi về CRM."""
        o = don_gia(gia, f'09450{len(gia.don):05d}', tt, [mon('AO-Đỏ-M', gia=200000, is_bonus_product=False)], **k)
        lay()
        return o, b.theo_pos(o)

    def mac_dinh_tat():
        ok('mặc định tắt', ql.get('dong-bo')[1]['xn'] is False)
        o = b.len()
        ok('đang tắt: ghi kết quả gọi như cũ', goi(o)[0] == 200 and kq(o) == XN)
        p, c = pos_ve()
        gia.doi(p, status=1)
        lay()
        ok('đang tắt: hai bên không đụng nhau', not cho(lambda: doi_tt(o), 1) and b.pos(o)['status'] == 0 and kq(c) == 'chua' and not q('SELECT 1 FROM pos_xn'))
        ok('sale không tự bật, giá trị lạ thì từ chối', s1.post('dong-bo/xac_nhan', bat=True)[0] == 403 and ql.post('dong-bo/xac_nhan', bat='x')[0] == 400)
        ok('quản lý bật', ql.post('dong-bo/xac_nhan', bat=True)[0] == 200 and ql.get('dong-bo')[1]['xn'] is True)
        ql.post('dong-bo/bat', bat=True, kho='kho-b'), ql.post('dong-bo/bat', bat=True, kho='kho-a')
        ok('đổi kho không làm mất lựa chọn', ql.get('dong-bo')[1]['xn'] is True)
        lay(True)
        ok('bật rồi đơn cũ vẫn đứng yên ở cả hai bên', b.pos(o)['status'] == 0 and kq(c) == 'chua')

    def crm_sang():
        o = b.len()
        truoc = {k: b.pos(o)[k] for k in ('cod', 'shipping_fee', 'total_price')}
        r = cung_luc(*[lambda: goi(o)] * 3)
        ok('bấm ba lần cùng lúc: đều nhận', all(st == 200 for st, _ in r), r)
        ok('POS Cake sang Đã xác nhận, đúng một lệnh', toi(o) and len(doi_tt(o)) == 1, (xn(o), len(doi_tt(o))))
        ok('tiền, phí giao ở POS Cake giữ nguyên', truoc == {k: b.pos(o)[k] for k in truoc}, b.pos(o))
        n = lan(o)
        lay(True)
        goi(o)
        ok('không vọng về thành kết quả gọi mới, bấm nữa không gửi thêm', not cho(lambda: len(doi_tt(o)) > 1, 1.5) and lan(o) == [*n, XN] and len(n) == 3, lan(o))
        ok('lịch sử đơn ghi việc đã chuyển ở POS Cake', nk(o, 'sang Đã xác nhận ở POS Cake') == 1)
        goi(o, 'chua')
        gia.doi(b.pos(o), note='Sửa sau')
        lay()
        ok('bỏ kết quả ở CRM: POS Cake không bị kéo lùi, lượt lấy về không đè lại', kq(o) == 'chua' and b.crm(o, 'note') == 'Sửa sau' and b.pos(o)['status'] == 1 and len(doi_tt(o)) == 1, (kq(o), b.pos(o)['status']))

    def cho_don_sang():
        gia.cham_truoc = 1
        o = b.len(cho_sang=False)
        goi(o)
        ok('xác nhận khi đơn chưa kịp sang: tạo một đơn rồi mới đổi bước', cho(lambda: b.pos(o)) and toi(o) and len(gia.cua(b.pos(o)['bill_phone_number'])) == 1, (b.day(o), xn(o)))

    def pos_sang():
        p, c = pos_ve()
        goi(c, 'khong_nghe', ql)
        time.sleep(1.1)
        n = len(gia.lenh())
        gia.doi(p, status=1)
        lay()
        ok('POS Cake xác nhận thì CRM theo, dòng gọi cũ còn nguyên', kq(c) == XN and lan(c) == ['khong_nghe', XN], lan(c))
        ds = ql.get('don/goi', id=c)[1]['ds']
        ok('lịch sử nói rõ là theo POS Cake, không ghi tên ai', (ds[0]['boi'], ds[0]['ghi']) == ('', 'POS Cake báo đã xác nhận') and nk(c, '(theo POS Cake)') >= 1, ds)
        ok('không gửi ngược lại POS Cake', not cho(lambda: len(gia.lenh()) > n, 1.5))
        p, c = pos_ve(1)
        ok('đơn mới lên thẳng bước Đã xác nhận: CRM nhận luôn', kq(c) == XN)
        p, c = pos_ve()
        gia.doi(p, status=11)
        lay()
        ok('bước Chờ hàng không tính là đã hỏi khách', kq(c) == 'chua')

    def nguoi_vua_ghi():
        p, c = pos_ve()
        gia.doi(p, status=1)
        goi(c, 'khach_huy', ql)
        lay()
        ok('người ghi sau lúc POS Cake đổi: giữ của người', kq(c) == 'khach_huy' and lan(c) == ['khach_huy'], lan(c))

    def da_di_tiep():
        p, c = pos_ve()
        gia.doi(p, status=9)  # CRM chưa kịp biết
        goi(c, XN, ql)
        ok('POS Cake đã đi tiếp thì CRM không kéo lùi', cho(lambda: q('SELECT tt_goc FROM don_pos WHERE order_id=?', c)[0][0] == 9 and xn(c)[0] in ('', 'xong')) and p['status'] == 9 and not doi_tt(c) and lan(c) == [XN], (xn(c), p['status'], lan(c)))
        p, c = pos_ve()
        gia.doi(p, status=6)
        goi(c, XN, ql)
        ok('đơn đã hủy ở POS Cake: không làm sống lại, nói rõ', cho(lambda: xn(c)[0] == 'loi') and 'hủy' in xn(c)[1] and p['status'] == 6, xn(c))

    def mat_mang():
        o = b.len()
        gia.mat_tra_loi = {'sua': 1}
        goi(o)
        ok('mất trả lời: hẹn làm lại', cho(lambda: xn(o)[0] == 'cho' and xn(o)[1]), xn(o))
        goi(o)
        ok('làm lại thì đọc trước, không gửi lần hai', toi(o) and len(doi_tt(o)) == 1 and lan(o) == [XN, XN], (len(doi_tt(o)), lan(o)))

    def bi_tu_choi():
        o = b.len()
        gia.tu_choi = {'sua': 'Đơn đang khóa'}
        goi(o)
        d = lambda: next(d for d in ql.get('don')[1]['ds'] if d['id'] == o)
        ok('POS Cake từ chối: hiện lý do ngay ở đơn, kết quả gọi vẫn giữ', cho(lambda: xn(o)[0] == 'loi') and 'Đơn đang khóa' in d()['xn']['loi'] and kq(o) == XN, xn(o))
        gia.tu_choi = ''
        ok('bấm lại thì sang', goi(o)[0] == 200 and toi(o) and 'xn' not in d(), xn(o))
        gia.tu_choi, o = {'sua': 'Đơn đang khóa'}, b.len()
        goi(o), cho(lambda: xn(o)[0] == 'loi')
        ok('đổi ý khi chưa sang được thì bỏ việc báo', goi(o, 'khong_nghe')[0] == 200 and xn(o) == ('', ''))

    def giu_tien():
        p, c = pos_ve()  # đơn có giảm giá cả đơn đặt trên web POS Cake
        gia.giam_web_mat, cod = True, p['cod']
        goi(c, XN, ql)
        ok('POS Cake tự bỏ giảm giá thì CRM trả lại đúng tiền', cho(lambda: xn(c)[0] in ('xong', 'loi')) and p['status'] == 1 and p['cod'] == cod and xn(c)[0] == 'xong', (xn(c), p['cod'], cod))

    def khong_giu_khoa():
        o = b.len()
        gia.cham_truoc = 3
        goi(o)
        cho(lambda: xn(o)[0] == 'dang')
        dau = time.monotonic()
        st = s1.post('don/goi', id=b.len(cho_sang=False), tt='khong_nghe', ghi='')[0]
        ok('POS Cake trả lời chậm: người khác vẫn ghi được', st == 200 and time.monotonic() - dau < 2.5, time.monotonic() - dau)
        ok('xong sau khi POS Cake trả lời', toi(o), xn(o))

    def de_hoan():
        q("INSERT OR REPLACE INTO settings(key,value) VALUES('chan_hoan_bat','true')")
        p, c = pos_ve(shipping_address={})
        gia.doi(p, status=1)
        lay()
        ok('đơn dễ hoàn đang giữ: POS Cake xác nhận không thay cho cuộc gọi', kq(c) == 'chua' and nk(c, 'vẫn phải gọi khách') == 1, kq(c))
        q("DELETE FROM settings WHERE key='chan_hoan_bat'")

    def tat_lai():
        o = b.len()
        ok('tắt lại', ql.post('dong-bo/xac_nhan', bat=False)[0] == 200 and not q("SELECT 1 FROM pos_xn WHERE tt<>'dang'"))
        goi(o)
        ok('tắt rồi thì thôi báo', not cho(lambda: doi_tt(o), 1.5))
        ql.post('dong-bo/bat', bat=False)
        ok('chiều đẩy đang tắt thì không bật được, nói vì sao', ql.post('dong-bo/xac_nhan', bat=True)[0] == 400)
    b.chay(mac_dinh_tat, crm_sang, cho_don_sang, pos_sang, nguoi_vua_ghi, da_di_tiep, mat_mang, bi_tu_choi, giu_tien, khong_giu_khoa, de_hoan, tat_lai)
    gia.sv.shutdown()
