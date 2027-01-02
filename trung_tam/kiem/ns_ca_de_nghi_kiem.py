"""Kiểm G-18: sửa giờ hay phút trễ của ca mình đang làm thì thành đề nghị, Chủ hệ thống duyệt mới áp dụng; Chủ tự sửa thì áp dụng ngay, có nhật ký.
Chạy: python -X utf8 -B trung_tam/kiem/ns_ca_de_nghi_kiem.py"""
import copy
import json
import os
import sqlite3

from ns_chung import May

CD, DN = '/tt/api/ns/cong/cai-dat', '/tt/api/ns/cong/ca-de-nghi'

with May(0) as m:
    kt, nv = m.kt, m.nv
    chu, hr, a, tn = (m.nguoi(t) for t in ('chu', 'hr', 'a', 'tn'))
    db = m.db()
    db.isolation_level = None
    crm = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    ca = lambda i=None: next(c for c in hr.get(CD)[1]['ca'] if c['id'] == i or i is None and c['mac_dinh'])  # noqa: E731
    dem = lambda n: n.get('/tt/api/ns/dem')[1]['don']  # noqa: E731
    cho = lambda n: (n.get(DN)[1] or {}).get('ds', []) if n.get(DN)[0] == 200 else []  # noqa: E731
    xu = lambda n, i, viec='duyet', **k: n.post(DN, {'id': i, 'viec': viec, **k})  # noqa: E731
    nk = lambda: json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False)  # noqa: E731
    goc = ca()

    def luu(n, c, vao=None, **k):
        lich = copy.deepcopy(c['lich'])
        if vao:
            for l in lich.values():
                l['vao'] = vao
        return n.post(CD, {'viec': 'ca', 'id': c['id'], 'ten': c['ten'], 'muon_cho': c['muon_cho'], 'lich': lich, **k})

    # ---------- Nhân sự sửa ca của chính mình ----------
    r = luu(hr, goc, '09:30')
    kt('sửa giờ ca của mình: nhận nhưng báo chờ duyệt', r[0] == 200 and r[1].get('cho_duyet') is True, r)
    kt('giờ cũ vẫn áp dụng', ca()['lich'] == goc['lich'], ca()['lich'])
    kt('phút trễ của ca mình cũng vậy, kèm đổi tên thì tên áp dụng ngay', luu(hr, goc, '09:30', muon_cho=90, ten='Hành chính A')[1].get('cho_duyet') is True and (ca()['muon_cho'], ca()['ten']) == (goc['muon_cho'], 'Hành chính A'), ca())
    ds = cho(chu)
    kt('gửi lại bản khác thì thay bản cũ, chỉ một đề nghị chờ', len(ds) == 1 and [k['ten'] for k in ds[0]['khac']][-1] == 'Trễ cho phép' and ds[0]['boi'] == 'Người hr' and ds[0]['duyet_duoc'], ds)
    luu(hr, ca(), '09:30', muon_cho=90)
    kt('gửi lại đúng bản đang chờ: không tạo thêm', len(cho(chu)) == 1 and db.execute('SELECT COUNT(*) FROM ca_de_nghi').fetchone()[0] == 2 if ds else False)
    kt('số việc chờ của Chủ có tính đề nghị, của người gửi thì không', (dem(chu), dem(hr)) == (1, 0), (dem(chu), dem(hr)))
    tin = [t for t in chu.get('/tt/api/tb')[1]['ds'] if 'giờ ca' in t['tieu']]
    kt('Chủ có chuông dẫn tới nơi duyệt', tin and tin[0]['duong'] == 'don-tu?tab=duyet', tin)
    i = ds[0]['id'] if ds else 0
    kt('người gửi không tự duyệt, không tự từ chối; người khác không xem được', [xu(hr, i)[0], xu(hr, i, 'tu_choi', ly_do='x')[0], a.get(DN)[0], xu(a, i)[0], xu(tn, i)[0]] == [403] * 5 and ca()['lich'] == goc['lich'])
    kt('việc lạ, mã lạ bị chặn', [xu(chu, i, 'xoa')[0], xu(chu, 999)[0], xu(chu, 'x')[0]] == [400, 404, 400])
    kt('từ chối phải có lý do', xu(chu, i, 'tu_choi')[0] == 400)
    kt('từ chối: giờ cũ giữ nguyên, người gửi có chuông kèm lý do', xu(chu, i, 'tu_choi', ly_do='Ca này chưa đổi')[0] == 200 and ca()['lich'] == goc['lich'] and 'Ca này chưa đổi' in str(hr.get('/tt/api/tb')[1]))
    kt('đã xử lý thì không duyệt lại được', xu(chu, i)[0] == 409)

    # ---------- Duyệt ----------
    don = db.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,so_ngay,trang_thai,tao) VALUES(?,'khong_luong','2026-12-28','2026-12-28','',1,'duyet','x')", (nv['a'],)).lastrowid
    c = ca()
    lich = copy.deepcopy(c['lich'])
    lich['1']['cong'] = .5
    hr.post(CD, {'viec': 'ca', 'id': c['id'], 'ten': c['ten'], 'muon_cho': 30, 'lich': lich})
    so = lambda: db.execute('SELECT so_ngay FROM don WHERE id=?', (don,)).fetchone()[0]  # noqa: E731
    kt('chờ duyệt thì đơn nghỉ chưa tính lại', so() == 1)
    i = (cho(chu) or [{'id': 0}])[0]['id']
    kt('Chủ duyệt thì áp dụng, đơn nghỉ tính lại theo ca mới', xu(chu, i)[0] == 200 and ca()['muon_cho'] == 30 and ca()['lich']['1']['cong'] == .5 and so() == .5, (ca(), so()))
    kt('hết việc chờ', dem(chu) == 0 and not [t for t in chu.get('/tt/api/tb')[1]['ds'] if 'giờ ca' in t['tieu'] and not t['doc']])
    kt('nhật ký có người đề nghị và người duyệt', 'Đề nghị đổi giờ ca' in nk() and 'Duyệt đổi giờ ca' in nk())
    luu(hr, ca(), '10:00')
    i = (cho(chu) or [{'id': 0}])[0]['id']
    kt('Chủ sửa ca trong lúc chờ', luu(chu, ca(), '08:00')[0] == 200 and ca()['lich']['1']['vao'] == '08:00')
    kt('đề nghị cũ không đè lên giờ Chủ vừa đặt', xu(chu, i)[0] == 409 and ca()['lich']['1']['vao'] == '08:00' and (cho(chu) or [{}])[0].get('lech') is True)
    kt('chỉ người gửi rút được', xu(chu, i, 'rut')[0] == 403 and xu(hr, i, 'rut')[0] == 200 and not cho(chu))

    # ---------- Không chặn nhầm ----------
    k = hr.post(CD, {'viec': 'ca', 'ten': 'Ca chiều', 'muon_cho': 5, 'lich': goc['lich'], 'nv': [nv['a']]})
    kt('thêm ca mới cho người khác: áp dụng ngay', k[0] == 200 and not k[1].get('cho_duyet') and nv['a'] in ca(k[1]['id'])['nv'], k)
    chieu = ca(k[1]['id'])
    kt('sửa giờ ca mình không làm: áp dụng ngay', not luu(hr, chieu, '09:00')[1].get('cho_duyet') and ca(chieu['id'])['lich']['1']['vao'] == '09:00')
    kt('lưu ca của mình mà không đổi giờ: không tạo đề nghị', not luu(hr, ca(), ten='Hành chính')[1].get('cho_duyet') and ca()['ten'] == 'Hành chính' and not cho(chu))
    db.execute('UPDATE nhan_vien SET ca_id=? WHERE id=?', (chieu['id'], nv['hr']))
    kt('chuyển sang ca khác thì ca đó thành ca của mình', luu(hr, ca(chieu['id']), '10:30')[1].get('cho_duyet') is True and not luu(hr, ca(), '08:15')[1].get('cho_duyet'))
    db.execute('UPDATE nhan_vien SET ca_id=NULL')
    kt('xóa ca thì đề nghị của ca đó hết hiệu lực', hr.post(CD, {'viec': 'xoa_ca', 'id': chieu['id']})[0] == 200 and not cho(chu) and dem(chu) == 0)

    # ---------- Chủ hệ thống tự sửa ----------
    r = luu(chu, ca(), '08:45')
    kt('Chủ tự sửa ca mình: áp dụng ngay, nhật ký ghi tự duyệt vì không còn ai khác', r[0] == 200 and not r[1].get('cho_duyet') and ca()['lich']['1']['vao'] == '08:45' and 'tự duyệt vì không còn ai khác' in nk(), r)
    crm.execute("UPDATE tai_khoan SET vai_he_thong='chu' WHERE id=3")
    n1 = nk().count('tự duyệt vì không còn ai khác')
    kt('còn Chủ khác: vẫn áp dụng ngay nhưng không ghi là không còn ai', luu(chu, ca(), '08:50')[0] == 200 and ca()['lich']['1']['vao'] == '08:50' and nk().count('tự duyệt vì không còn ai khác') == n1 and nk().count('Chủ hệ thống tự duyệt') == n1 + 1, nk()[:600])
    crm.execute('UPDATE tai_khoan SET hoat_dong=0 WHERE id=3')
    kt('Chủ kia đã khóa thì không tính là người duyệt khác', luu(chu, ca(), '08:55')[0] == 200 and nk().count('tự duyệt vì không còn ai khác') == n1 + 1)
