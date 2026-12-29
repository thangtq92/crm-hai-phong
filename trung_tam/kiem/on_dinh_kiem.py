"""Kiểm Báo cáo ổn định: chỉ đúng nguyên nhân trên số dựng sẵn, không đoán khi thiếu số, đúng người xem, cảnh báo sớm nổ đúng lúc, giao việc vào ngăn chờ duyệt.
Chạy: python -X utf8 -B trung_tam/kiem/on_dinh_kiem.py"""
import datetime as dt
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
A = '/tt/api/on-dinh'
NAY = dt.datetime.now().replace(second=0, microsecond=0)
g = lambda n: (NAY - dt.timedelta(hours=n)).strftime('%Y-%m-%dT%H')  # noqa: E731
p = lambda n: (NAY - dt.timedelta(minutes=n)).isoformat(timespec='seconds')  # noqa: E731
with May(0) as m:
    kt = m.kt
    from trung_tam import giam_sat, on_dinh_goc as G, on_dinh_pa as PA, soi_tien_trinh  # noqa: E402
    kt('loại cảnh báo nào cũng có phương án riêng', not [k for k in giam_sat.NGUONG if PA.CUNG.get(k, k) not in PA.PA], [k for k in giam_sat.NGUONG if PA.CUNG.get(k, k) not in PA.PA])
    kt('phương án đủ việc làm ngay, làm hết hẳn, điều không nên làm', all(v['a'] and v['b'] and v['dung'].startswith('Đừng') and v['som'] and v['goc'] for v in map(PA.cua, PA.PA)))
    kt('loại lạ vẫn có phương án chung', PA.cua('chua-co')['ten'] == PA.cua('loi')['ten'])
    q = m.nguoi('chu')
    r = q.get(A)
    kt('máy mới chưa có số vẫn mở được, không bịa vụ việc', r[0] == 200 and not [v for v in r[1]['vu'] if v['loai'] != 'su_co'] and len(r[1]['kich']) == len(PA.PA) and len(r[1]['san']) == 6, str(r)[:400])
    kt('vai khác không xem được, chưa đăng nhập 401', [m.nguoi(t).get(A)[0] for t in ('gd', 'hr', 'a')] == [403] * 3 and type(q)(m.cong).get(A)[0] == 401)
    for t in ('css/on-dinh.css',):
        kt(f'phần tải khi mở tới: {t}', q.get('/tt/' + t)[0] == 200)
    os.makedirs(os.path.join(m.tam, 'trung-tam'), exist_ok=True)
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'suc-khoe.db'), isolation_level=None, timeout=20)
    c.row_factory = sqlite3.Row
    o = json.dumps([0] * 10)
    c.execute('BEGIN')
    c.execute('DELETE FROM duong')
    for h in range(6, 60):  # ngày thường: 40 lượt một giờ
        c.execute('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', (g(h), 'trung-tam', 'GET /api/so-loi', 40, 4000, 200, 0, o))
        c.execute('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', (g(h), 'trung-tam', 'GET /api/deu', 900, 9000, 90, 0, o))
    c.execute('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', (g(3), 'trung-tam', 'GET /api/so-loi', 6000, 5400000, 9500, 7, o))
    c.execute('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', (g(3), 'trung-tam', 'GET /api/deu', 950, 9500, 90, 0, o))
    c.execute('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', (g(3), 'trung-tam', 'GET Tệp giao diện, ảnh', 90000, 9e9, 90, 0, o))
    tu, den = g(3) + ':10:00', g(3) + ':50:00'
    c.execute("INSERT INTO canh_bao(khoa,muc,tieu,ct,mo,cuoi,dong) VALUES('cpu','nguy','CPU máy chủ đang dùng 97%','Mọi màn có thể mở chậm.',?,?,?)", (tu, den, den))
    c.execute("INSERT INTO canh_bao(khoa,muc,tieu,ct,mo,cuoi,dong) VALUES('sao-msmile','canh','Sao lưu chưa chạy','',?,?,'')", (p(5), p(1)))
    c.execute("INSERT INTO sap VALUES(?,?,'Không trả lời')", (g(30) + ':00:00', g(30) + ':04:00'))
    c.execute('DELETE FROM may')
    for n in range(14, 0, -1):
        c.execute('INSERT INTO may VALUES(?,?,?,?,?,?)', (p(n * 1440), 20, 50, 82 - n, 0, '{}'))
    c.execute('INSERT INTO may VALUES(?,?,?,?,?,?)', (g(3) + ':20', 97, 93, 82, 60, json.dumps({'nhan': 2, 'rieng': {'trung-tam': 300, 'msmile': 900}})))
    c.execute('COMMIT')
    with open(os.path.join(m.tam, 'trung-tam', 'lich-su-golive.md'), 'w', encoding='utf-8') as f:
        l = dt.datetime.fromisoformat(tu) - dt.timedelta(minutes=12)
        f.write(f"| **9.1** | {l:%d/%m/%Y %H:%M} | Bản thử | x |\n\n## 9.1, {l:%d/%m/%Y %H:%M}\n**Cập nhật**\n- Thử\n")
    kho = dict(ten={'trung-tam': 'Trung tâm'}, d=None, do={}, nguong={k: v[2:4] for k, v in giam_sat.NGUONG.items()}, nhan=2, nang=[dict(ma='trung-tam', db=1, media=2, sao=5 * 2**30, log=3)], ban=[(l, '9.1', 'Bản thử')])
    s = sqlite3.connect(':memory:')
    s.row_factory = sqlite3.Row
    s.execute('CREATE TABLE su_co(id,loai,noi,dau_tien,lan)')
    a, b = G.gio(tu), G.gio(den)
    goc = G.tim(c, s, kho, 'cpu', a, b)
    nang = next((r for r in goc if r.get('duong') == 'GET /api/so-loi' and 'chiếm' in r['chu']), {})
    kt('chỉ đúng đường nặng nhất, gọi vọt so với ngày thường thì nói chắc', nang.get('chac') == 'ro' and '150 lần' in nang['chu'], goc)
    kt('bản lên ngay trước đó thì chỉ nghi ngờ', any('Bản 9.1' in r['chu'] and r['chac'] == 'ngo' for r in goc), goc)
    kt('tệp giao diện không bị coi là thủ phạm', not any('Tệp giao diện' in r['chu'] for r in goc))
    kt('lên bản đã lâu thì không đổ cho bản đó', not any('Bản 9.1' in r['chu'] for r in G.tim(c, s, kho, 'cpu', a + dt.timedelta(hours=20), b + dt.timedelta(hours=20))))
    kt('đường nhẹ, vẫn như ngày thường thì không bị đổ lỗi', not any('chiếm' in r['chu'] for r in G.tim(c, s, kho | {'ban': []}, 'sap', a - dt.timedelta(hours=27), b - dt.timedelta(hours=27))))
    kt('bản lên sau khi đã có chuyện thì không bị nghi', not any('Bản' in r['chu'] for r in G.tim(c, s, kho | {'ban': [(a + dt.timedelta(minutes=4), '9.2', '')]}, 'cpu', a, b)))
    kt('giờ không có số thì để trống, không đoán', G.tim(c, s, kho | {'ban': []}, 'cpu', a - dt.timedelta(days=60), b - dt.timedelta(days=60)) == [])
    kt('yếu tố nặng thêm lấy từ số cùng lúc', len(G.them_nang(c, kho, 'cpu', a, b)) >= 4 and not G.them_nang(c, kho, 'ssl', a, b), G.them_nang(c, kho, 'cpu', a, b))
    kt('ổ đầy thì chỉ nơi nặng nhất', 'bản sao lưu' in G.tim(c, s, kho, 'dia', a, b)[0]['chu'])
    ld = G.goi_don(c, NAY)
    kt('gọi dồn: bắt đường vọt, bỏ đường vốn đông đều', [r['duong'] for r in ld] == ['GET /api/so-loi'] and ld[0]['thuong'] == 40, ld)
    kt('dự báo ổ đĩa theo đà tăng', 5 <= (G.day_o(c, 90) or 0) <= 10, G.day_o(c, 90))
    import time
    time.sleep(21)  # qua thời gian nhớ kết quả
    r = q.get(A)[1]
    k = {v['khoa']: v for v in r['vu']}
    kt('màn: vụ đang diễn ra đứng trước, vụ đã hết đứng sau', not r['vu'][0]['den'] and k['cpu']['den'] and k['cpu']['goc'] and k['cpu']['nang'], [(v['khoa'], v['den']) for v in r['vu']])
    kt('màn: lần web dừng thành một vụ', any(x.startswith('sap-') for x in k), list(k))
    kt('màn: cảnh báo sớm có gọi dồn, ổ đĩa, lượt chờ sát trần', {'lap', 'dia', 'cpu'} <= {x['loai'] for x in r['som']}, [(x['loai'], x['tieu']) for x in r['som']])
    kt('màn: phương án của loại đang xảy ra đứng đầu', r['kich'][0]['k'] == 'sao' and r['kich'][0]['tt'] == 'dang', [(x['k'], x['tt']) for x in r['kich'][:4]])
    kt('không gửi tên người dùng, khóa hay đường dẫn máy chủ', not any(x in json.dumps(r, ensure_ascii=False) for x in ('ten_dang_nhap', '/var/', '/opt/', m.tam)))
    c.close()
