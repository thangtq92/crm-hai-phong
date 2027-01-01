"""Dự án lấy POS Cake làm gốc: đơn lên trước giờ nối vẫn là doanh số thật của ngày đó, mọi báo cáo phải có và khớp nhau, nhưng không sinh việc chăm."""
import json
import os
import subprocess
import sys

from .pancake import Gia, don_gia, mon, noi
from .pos_ban import ng

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def kiem(t):
    ok, ql, gia, N = t.ok, t.ql, Gia(), 60 * 24
    # mon goi x2 = 200.000 - 10.000 + 30.000 = 220.000
    trong = dict(items=[], total_price=0, total_discount=0, shipping_fee=0, cod=0)
    don_gia(gia, '0912000001', 3, tao=-3 * N)
    don_gia(gia, '0912000001', 3, tao=-2 * N)          # khách mua lại
    don_gia(gia, '0912000002', 2, tao=-2 * N)          # đang giao
    don_gia(gia, '0912000003', 6, tao=-2 * N)          # hủy thật
    don_gia(gia, '0912000004', 5, tao=-2 * N)          # hoàn
    for i in range(3):
        don_gia(gia, f'091200001{i}', 6, tao=-2 * N, **trong)  # chỉ để lại số
    don_gia(gia, '0912000005', 3, tao=-20 * N)         # ngoài kỳ xem
    # Đơn nạp từ tệp trước khi nối, không có ở POS Cake: vẫn không tính
    c = t.khach(phone='0912000099')
    t.sql('UPDATE customers SET trong_kho=1, created=? WHERE id=?', ng(-60) + 'T00:00:00', c)
    t.sql("INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,closed_at,cu) VALUES(?,900000,900000,'A','0912000099','x','COD',?,'Giao thành công',?,?,?,1)",
          c, ng(-2), ng(-2) + 'T00:00:00', ng(-2), ng(-2))
    viec = t.sql('SELECT COUNT(*) FROM tasks')[0][0]
    lay = noi(t, gia)
    ky = dict(tu=ng(-6), den=ng(0))
    lay_ = lambda duong, **k: ql.get(duong, **{**ky, **k})[1]

    h = lay_('dashboard')
    a = h['nay']['tong']
    ok('Dashboard: doanh số đơn trước lúc nối', (a['doanh_thu'], a['so_don'], a['da_giao'], a['doanh_thu_mua_lai']) == (660000, 3, 440000, 220000), a)
    theo = {r['ngay']: r['doanh_thu'] for r in h['nay']['theo_ngay']}
    ok('đúng ngày lên đơn', (theo[ng(-3)], theo[ng(-2)], theo[ng(0)]) == (220000, 440000, 0), theo)
    ok('để lại số không phải đơn hủy', (a['hoan_huy'], a['hoan_trong_ky']) == (2, 2), a)
    ok('khách mới và khách chốt tính cả người để lại số', (a['data_moi'], a['chot']) == (7, 2), a)
    ok('đường nhỏ của tiền đã giao cộng lại bằng tổng, báo dự án theo POS Cake', sum(h['nay']['tia']['da_giao']) == a['da_giao'] and h['pos_goc'] is True)
    ok('POS Cake không ghi đã thu tiền: không báo cả loạt đơn cũ là chưa thu', h['can']['chua_thu'] == 0, h['can'])
    ok('đơn cũ không sinh việc, khách vẫn ở kho chưa giao ai', t.sql('SELECT COUNT(*) FROM tasks')[0][0] == viec and h['can']['chua_giao'] == 0, h['can'])

    b = lay_('bao_cao', so_sanh=1)
    ok('Báo cáo tổng quan cùng số', b['tong'] == a)
    d = lay_('bao_cao/doanh_so')['tong']['nay']
    ok('Báo cáo Doanh số cùng số', (d['doanh_thu'], d['so_don'], d['da_giao'], d['hoan_huy']) == (660000, 3, 440000, 2), d)
    k = lay_('bao_cao/khach_hang')
    ok('Báo cáo Khách hàng cùng số', (k['nay']['moi'], k['nay']['chot'], k['nay']['mua_lai']) == (7, 2, 1) and sum(n for g in k['trang_thai'] for _, n in g['ds']) == 8, k['nay'])
    x = lay_('pos/ban')
    ok('Nguồn bán cùng số, không còn công tắc đơn cũ', (x['tong']['tien'], x['tong']['so_don'], x['tong']['huy'], x['tong']['hoan'], x['don_cu']) == (660000, 3, 1, 1, 1), (x['tong'], x['don_cu']))
    m = ql.get('dashboard', tu=ng(-2), den=ng(-2))[1]
    ok('xem một ngày: theo giờ cộng lại bằng tổng', sum(m['mot']['gio']['nay']) == m['nay']['tong']['doanh_thu'] == 440000, m['nay']['tong']['doanh_thu'])

    # Số nộp Trung tâm: chạy đúng dự án thử vì điều kiện chốt lúc mở máy
    ma = ("import sys,json; sys.path.insert(0, sys.argv[1]); from crm import core, du_an; from crm.nguon import pancake; "
          "print(json.dumps(du_an.luat().so_ngay(core.db(), sys.argv[2], sys.argv[3])['ngay']))")
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma, ROOT, ky['tu'], ky['den']], capture_output=True, text=True, encoding='utf-8',
                       env={**os.environ, 'CRM_DU_AN': os.path.join(t.tmp.name, 'du_an', t.kb['ma']), 'CRM_DB': t.db_path, 'PYTHONUTF8': '1'})
    s = json.loads(r.stdout or '{}').values()
    ok('số nộp Trung tâm cùng số', {i: sum(n[i] for n in s) for i in ('doanh_so', 'don_moi', 'khach_moi', 'don_hoan')} == dict(doanh_so=660000, don_moi=3, khach_moi=7, don_hoan=2), r.stdout[-300:] + r.stderr[-300:])

    # Đơn mới sau lúc nối cộng tiếp vào cùng chỗ
    don_gia(gia, '0912000006', 1, [mon('xa', 1, 500000)])
    lay()
    ok('đơn sau lúc nối cộng thêm, có việc chăm', lay_('dashboard')['nay']['tong']['doanh_thu'] == 660000 + 520000 and t.sql('SELECT COUNT(*) FROM tasks')[0][0] > viec)

    # Khách vừa để lại số, chưa lên món, ghi chuyển khoản: chưa có gì để thu
    don_gia(gia, '0912000007', 0, **trong)
    lay()
    t.sql("UPDATE orders SET pay='Chuyển khoản' WHERE phone='0912000007'")
    so = (ql.get('don', loc='chua_thu')[1]['tong'], ql.get('don')[1]['chua_thu'], lay_('dashboard')['can']['chua_thu'], lay_('bao_cao/doanh_so')['no']['so'])
    nhap = t.sql("SELECT COUNT(*) FROM orders WHERE phone='0912000007' AND hang='' AND cu=0 AND paid_at='' AND status='Chờ giao'")[0][0]
    ok('đơn chưa thu: bỏ lượt để lại số, Dashboard và Doanh số bằng danh sách đơn', nhap == 1 and so == (0, 0, 0, 0), (nhap, so))
