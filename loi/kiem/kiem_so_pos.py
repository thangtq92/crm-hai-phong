"""Phép kiểm Đồng bộ POS, Kho và giá (kiem_so/pos_kho.py): mỗi phép có ca phải báo và ca không được báo. Dữ liệu bịa trong thư mục tạm.
Chạy riêng: python -X utf8 -B loi/kiem/kiem_so_pos.py [mã dự án ...]"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kiem.kiem_so_tien import D, chinh, goi, luc, ngay  # noqa: E402

CAN_POS = ('khong_sang', 'pos_dung', 'pos_lech_ngay', 'pos_chua_doc', 'gia_khac_pos', 'ton_am', 'thieu_hang', 'hang_nam_lau', 'sp_chua_khop')


def cac_ca(t):
    sp = lambda ma, **d: t.them('san_pham', **{**dict(ma=ma, ten=ma, gia=500000, gia_duyet=1, gia_von=200000), **d})  # noqa: E731

    t.moi()
    sp('KS1', gia_von=300000), sp('KS2', gia_von=None), sp('KS3', gia_von=400000)
    a = t.don(mon=(('KS1', 2, 250000), ('KS3', 1, 390000)))
    t.don(), t.don(mon=(('KS2', 1, 1000),)), t.don(mon=(('KS1', 1, 1000),), created=luc(-60)), t.don(mon=(('KS1', 1, 1000),), status='Hủy đơn'), t.don(mon=(('KS1', 1, 0),))
    b = t.don()
    t.them('don_dong', order_id=b, ma='KS1', so_luong=1, gia=1000, tang=1)
    r = t.xet('ban_duoi_von', D(a))
    t.ok('ban_duoi_von: cộng lỗ cả đơn', t.tien == 2 * 50000 + 10000 and 'KS3' in r[f'don:{a}']['ct'], r)

    t.moi()
    sp('KS1'), sp('KS2', gia_von=None), sp('KS3', gia_von=None, dang_ban=0), sp('KS4', gia_von=0), sp('KS5', gia_duyet=0), sp('KS6', gia_duyet=0, dang_ban=0)
    t.xet('thieu_gia_von', {'ma:KS2', 'ma:KS4'})
    t.xet('gia_chua_duyet', {'ma:KS5'})
    t.ok('giá vốn, giá chỉ người có quyền giá thấy', all(t.ks.SO[m].quyen == ('cd_gia',) for m in ('ban_duoi_von', 'thieu_gia_von', 'gia_chua_duyet', 'gia_khac_pos')))

    if not t.pos:
        for ma in CAN_POS:
            t.chay(ma)
            t.ok(f'{ma}: dự án không nối POS Cake thì nói chưa có nguồn', t.tt == 'chua_nguon', (t.tt, t.loi))
        return

    # ---------- Đồng bộ ----------
    t.moi()
    day = lambda o, viec='tao', tt='loi', l=luc(-1), **d: t.them('pos_day', order_id=o, viec=viec, tt=tt, luc=l, **d)  # noqa: E731, E741
    gan = dt.datetime.now().isoformat(timespec='seconds')
    a, b, c, d, e = t.don(), t.don(), t.don(status='Hủy đơn'), t.don(), t.don()
    day(a, loi='Địa chỉ thiếu phường'), day(b, tt='cho'), day(c, 'huy')
    t.them('pos_di', order_id=d, hang='1', tt='cho_ma', luc=luc(-1)), day(e), t.them('pos_di', order_id=e, hang='1', tt='loi', luc=luc(-1))
    day(t.don(), tt='cho', l=gan), day(t.don(), tt='xong'), day(t.don(status='Giao thành công')), t.don()
    f = t.don(status='Hủy đơn', dp=dict(tt_goc=6))  # hủy lỗi nhưng POS Cake đã hủy rồi
    day(f, 'huy')
    r = t.xet('khong_sang', D(a, b, c, d, e))
    t.ok('khong_sang: nêu lý do, đơn vướng hai chỗ chỉ một dòng', 'phường' in r[f'don:{a}']['ct'] and 'kẹt' in r[f'don:{b}']['ct'] and 'Lệnh hủy' in r[f'don:{c}']['ct'] and 'gửi hãng' in r[f'don:{e}']['ct'], r)
    t.dat('nguon_pancake_day', {'bat': False})
    t.chay('khong_sang')
    t.ok('khong_sang: tắt đẩy đơn thì chưa có nguồn', t.tt == 'chua_nguon', t.tt)
    t.dat('nguon_pancake_day', {'bat': True})

    ch = {'bat': True, 'shop': 'S1', 'moc': dt.datetime.now().timestamp()}
    t.xet('pos_dung', set(), 'vừa đồng bộ xong thì không báo')
    t.dat('nguon_pancake', {**ch, 'moc': ch['moc'] - 86400})
    t.xet('pos_dung', {'pos:dung'})
    t.dat('nguon_pancake', {**ch, 'dung': 'Khóa sai'})
    t.xet('pos_dung', {'pos:khoa'}, 'khóa hỏng')
    t.dat('nguon_pancake', ch)

    t.chay('pos_lech_ngay')
    t.ok('pos_lech_ngay: chưa đối chiếu lần nào thì chưa có nguồn', t.tt == 'chua_nguon', t.tt)
    so = lambda n, p, c: dict(ngay=ngay(n), so_pos=p, tien_pos=p * 100000, so_crm=c, tien_crm=c * 100000)  # noqa: E731
    t.dat('nguon_pancake_doi', dict(luc=luc(0, '02:00:00'), ds=[so(-1, 5, 4), so(-3, 5, 4), so(-4, 5, 5), so(-50, 5, 4)]))
    r = t.xet('pos_lech_ngay', {'ngay:' + ngay(-3)})
    t.ok('pos_lech_ngay: tiền lệch, mở đúng ngày', t.tien == 100000 and f'tu={ngay(-3)}&den={ngay(-3)}' in r['ngay:' + ngay(-3)]['duong'], r)
    # Mỗi đêm chỉ so lại 7 ngày: ngày cũ hơn giữ số lúc còn lệch, hai bên đã khớp cũng không ai sửa lại
    t.dat('nguon_pancake_doi', dict(luc=luc(0, '02:00:00'), ds=[so(-5, 5, 5), so(-7, 5, 4), so(-8, 5, 4), so(-10, 5, 4)]))
    t.xet('pos_lech_ngay', {'ngay:' + ngay(-7)}, 'ngày ngoài đợt vừa so lại thì không báo')
    t.dat('nguon_pancake_doi', dict(luc=luc(-4, '02:00:00'), ds=[so(-10, 5, 4), so(-12, 5, 4)]))
    t.xet('pos_lech_ngay', {'ngay:' + ngay(-10)}, 'lượt so cuối cách mấy ngày thì tính từ lượt đó')

    for i, loi in enumerate(('Thiếu số điện thoại', '', 'Bỏ qua')):
        t.them('nguon_don', nguon='pancake', shop='S1', ma_ngoai=f'N{i}', loi=loi, so=f'{i}')
    t.xet('pos_chua_doc', {'pos:S1:N0'})

    for i, ma in enumerate(('', 'KS1', '-')):
        t.them('sp_ngoai', nguon='pancake', ma_ngoai=f'V{i}', ma=ma, ten=f'Mẫu {i}')
    t.xet('sp_chua_khop', {'sp:V0'})

    # ---------- Giá, tồn ----------
    t.moi()
    for ma, gia, pos, ban in (('KS1', 500000, 550000, 1), ('KS2', 500000, 500000, 1), ('KS3', 500000, 0, 1), ('KS4', 500000, 1, 0)):
        sp(ma, gia=gia)
        t.them('pos_sp', ma=ma, gia=pos, dang_ban=ban)
    t.xet('gia_khac_pos', {'ma:KS1'})

    t.moi()
    t.chay('ton_am')
    t.ok('tồn: chưa lấy số lần nào thì chưa có nguồn', t.tt == 'chua_nguon', t.tt)
    from crm.nguon import pk_kho
    t.dat('nguon_' + pk_kho.TT_LUU, dict(shop='S1', luc=luc(0, '00:00:01')))

    def mau(i, ma, size='', ngung=0, kho='K1', **ton):
        if not t.sql('SELECT 1 FROM pos_bt WHERE id=?', i):
            t.them('pos_bt', id=i, sp=ma, ma=ma + size, ma_sp=ma, ten=ma, mau='Xanh', size=size, ngung=ngung)
            t.them('sp_ngoai', nguon='pancake', ma_ngoai=i, ma=ma, ten=ma)
        t.them('pos_ton', bt=i, kho=kho, **ton)
    for ma in ('KS1', 'KS2', 'KS3', 'KS4'):
        sp(ma, mau_sac='["Xanh"]', size='["M","L"]')
    mau('B0', 'KS1', 'M')
    t.chay('ton_am')
    t.ok('tồn: cửa hàng chưa nhập kho thì chưa có nguồn, không phải hết hàng', t.tt == 'chua_nguon', t.tt)
    mau('B1', 'KS1', 'L', ban=-2, that=3), mau('B1', 'KS1', 'L', kho='K2', ban=5, that=5), mau('B2', 'KS2', 'M', ban=4, that=4), mau('B3', 'KS3', 'M', ngung=1, ban=-9), mau('B4', 'KS4', 'M', that=50, ban=50)
    r = t.xet('ton_am', {'bt:B1'})
    t.ok('ton_am: đúng số âm, không bù kho khác', r['bt:B1']['ct'] == 'Âm 2 cái', r)

    size = lambda s: ('Xanh', s) if set(__import__('crm.du_an').du_an.D['bien_the']) >= {'mau_sac', 'size'} else ('', '')  # noqa: E731
    t.sql('DELETE FROM pos_ton'), t.sql('DELETE FROM pos_bt'), t.sql('DELETE FROM sp_ngoai')
    mau('B1', 'KS1', 'M', ban=0, that=1, ve=2), mau('B2', 'KS2', 'M', ban=2, that=5), mau('B4', 'KS4', 'M', that=50, ban=50)
    co = lambda ma, n, **k: t.don(mon=((ma, n, 500000, *size('M')),), **k)  # noqa: E731
    co('KS1', 1), co('KS1', 2), co('KS2', 5)
    co('KS2', 3, dp=dict(tt_goc=9)), co('KS2', 9, status='Hủy đơn'), co('KS2', 9, status='Đang giao'), co('KS3', 9)  # POS Cake đã trừ kho, đơn không còn chờ, mã không có số tồn
    r = t.xet('thieu_hang', {'thieu:' + '|'.join(('KS1', *size('M')))})
    t.ok('thieu_hang: nêu cần bao nhiêu, có bao nhiêu', '2 đơn cần 3 cái, kho có 1, đang hoàn về 2' in next(iter(r.values()), {}).get('ct', ''), r)

    t.sql('DELETE FROM orders'), t.sql('DELETE FROM don_dong')
    co('KS1', 1, created=luc(-100)), co('KS2', 1, created=luc(-100)), co('KS2', 1), co('KS3', 1, created=luc(-100)), co('KS4', 1, status='Hủy đơn', created=luc(-100))
    r = t.xet('hang_nam_lau', {'ma:KS1'}, 'mã chưa từng bán, đã hết hàng hay vừa có đơn thì không báo')
    t.ok('hang_nam_lau: số ngày', '100 ngày' in r['ma:KS1']['ct'], r)


def kiem(t):
    for ten, dk, them in goi(os.path.abspath(__file__), t.du_an):
        t.ok(ten, dk, them)


if __name__ == '__main__':
    chinh(os.path.abspath(__file__), cac_ca)
