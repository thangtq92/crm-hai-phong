"""Bản đồ bộ não: nạp, che thông tin nhạy cảm, đánh dấu mục mới, ai xem được gì, nút Cập nhật từ Claude. Dữ liệu trong bài đều là bịa."""
import json
import os
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ns_chung as C  # noqa: E402

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def ban(ma, ten='Bản đồ mẫu', tt='c', them=()):
    muc = [{'id': 'a1', 'tt': tt, 'ten': 'Mục một', 'mo': 'Chốt 12/12/2026, ngân sách 25 triệu, gọi 0912 345 678, máy 10.1.2.3', 'noi': ['b1', 'khong-co', 'a1'], 'link': 'https://claude.ai/artifact/abc#x'},
           {'id': 'a2', 'tt': 't', 'ten': 'Mục hai', 'mo': 'Còn trống', 'noi': [], 'link': 'javascript:alert(1)'}, *them]
    return {'ma': ma, 'ten': ten, 'ban': '1-a', 'link': 'https://claude.ai/artifact/abc', 'chan': '', 'quyet': [{'hoi': 'Chọn gì?', 'cham': 'Trễ', 'khuyen': 'Làm A', 'han': '31/12', 'muc': 'a1'}],
            'vung': [{'id': 'v1', 'ten': 'Vùng một', 'mo': 'Mô tả', 'x': .2, 'y': .3, 'muc': muc}, {'id': 'v2', 'ten': 'Vùng hai', 'mo': '', 'x': .7, 'y': .6, 'muc': [{'id': 'b1', 'tt': 'd', 'ten': 'Mục ba', 'mo': 'Đề xuất', 'noi': [], 'link': ''}]}]}


with C.May(8799) as m:
    mt = {**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an'), 'PYTHONUTF8': '1'}
    chu, gd, a = m.nguoi('chu'), m.nguoi('gd'), m.nguoi('a')

    def lenh(*ds):
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-m', 'trung_tam.bo_nao', *ds], cwd=GOC, env=mt, capture_output=True, text=True, encoding='utf-8')
        return r.returncode, (r.stdout.strip().splitlines() or [r.stderr[-300:]])[-1]

    def nap(goi):
        t = os.path.join(m.tam, 'goi.json')
        with open(t, 'w', encoding='utf-8') as f:
            json.dump(goi, f, ensure_ascii=False)
        return lenh('nap', t)

    ma, kq = chu.get('/tt/api/bo-nao')
    m.kt('chưa nạp thì danh sách rỗng, không lỗi', ma == 200 and kq['ds'] == [] and not kq['cho'], kq)
    ma, kq = nap({'ban': [ban('cong-ty', 'Cả công ty'), ban('mau', 'Dự án mẫu')]})
    m.kt('nạp hai bản đồ', ma == 0, kq)
    ma, d = chu.get('/tt/api/bo-nao/xem?ma=cong-ty')
    muc = {x['id']: x for v in d.get('vung', []) for x in v['muc']}
    m.kt('số tiền, số điện thoại, địa chỉ máy bị che', all(t in muc['a1']['mo'] for t in ('[số tiền]', '[số điện thoại]', '[địa chỉ máy]')) and '25 triệu' not in json.dumps(d, ensure_ascii=False), muc['a1'])
    m.kt('link không phải https bị bỏ, link đúng được giữ', muc['a2']['link'] == '' and muc['a1']['link'].startswith('https://claude.ai/'), muc)
    m.kt('nối tới mã không có hoặc chính nó thì bỏ', muc['a1']['noi'] == ['b1'], muc['a1'])
    m.kt('lấy đúng ngày trong mô tả, ngày chưa tới thì không lấy', muc['a1']['ngay'] == '2026-12-12' and muc['a2']['ngay'] == '', muc['a1'])
    m.kt('lần nạp đầu không coi mục nào là mới', not any('them_luc' in x for x in muc.values()))

    # Cập nhật: đổi trạng thái, thêm mục
    ma, kq = nap({'ban': [ban('cong-ty', 'Cả công ty', 'd', [{'id': 'a9', 'tt': 'c', 'ten': 'Mục mới', 'mo': '', 'noi': [], 'link': ''}])]})
    d = chu.get('/tt/api/bo-nao/xem?ma=cong-ty')[1]
    muc = {x['id']: x for v in d['vung'] for x in v['muc']}
    m.kt('đếm đúng thêm 1, đổi 1', json.loads(kq)[0] == {'ma': 'cong-ty', 'them': 1, 'doi': 1, 'bot': 0}, kq)
    m.kt('đánh dấu mục mới và mục đổi trạng thái', 'them_luc' in muc['a9'] and muc['a1']['tt_cu'] == 'c' and 'doi_luc' not in muc['a2'], muc)
    m.kt('lịch sử có hai lần', len(d['lan']) == 2, d['lan'])

    # Gói hỏng: không ghi gì
    hong = [{'ban': [ban('cong-ty'), {**ban('mau'), 'vung': 'x'}]}, {'ban': 'x'}, [], {'ban': [ban('../x')]}, {'ban': [ban('mau'), ban('mau')]}, {'ban': [ban('mau', tt='z')]}, {'ban': [{**ban('mau'), 'ten': 5}]}]
    m.kt('gói hỏng đều bị từ chối bằng lời dễ hiểu', all(nap(h)[0] == 1 for h in hong), [nap(h) for h in hong])
    m.kt('gói hỏng không đụng bản đang có', chu.get('/tt/api/bo-nao/xem?ma=cong-ty')[1]['ten'] == 'Cả công ty')

    # Ai xem được gì
    m.kt('nhân viên không vào được', a.get('/tt/api/bo-nao')[0] == 403 and a.get('/tt/api/bo-nao/xem?ma=mau')[0] == 403 and a.post('/tt/api/bo-nao/cap-nhat')[0] == 403)
    m.kt('giám đốc chưa ở dự án nào thì không thấy gì', gd.get('/tt/api/bo-nao')[1]['ds'] == [] and gd.get('/tt/api/bo-nao/xem?ma=mau')[0] == 404)
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
    uid = c.execute("SELECT id FROM tai_khoan WHERE ten_dang_nhap='gd'").fetchone()[0]
    c.execute("INSERT INTO du_an(ma,ten) VALUES('mau','Dự án mẫu')")
    c.execute("INSERT INTO thanh_vien(tai_khoan_id,du_an_id,mo) VALUES(?,(SELECT id FROM du_an WHERE ma='mau'),1)", (uid,))
    c.commit()
    c.close()
    ma, kq = gd.get('/tt/api/bo-nao')
    m.kt('giám đốc chỉ thấy dự án mình ở, không thấy bản của công ty', [x['ma'] for x in kq['ds']] == ['mau'] and gd.get('/tt/api/bo-nao/xem?ma=cong-ty')[0] == 404, kq)
    m.kt('giám đốc không nhận link trang gốc', gd.get('/tt/api/bo-nao/xem?ma=mau')[1]['link'] == '')

    # Nút Cập nhật từ Claude
    m.gio('2026-12-22T09:00:00')
    kq = chu.post('/tt/api/bo-nao/cap-nhat')[1]
    m.gio('2026-12-22T09:05:00')
    kq2 = gd.post('/tt/api/bo-nao/cap-nhat')[1]
    m.kt('bấm cập nhật thì ghi yêu cầu, người sau bấm không ghi chồng', kq['cho'] and kq2['yc_luc'] == kq['yc_luc'], (kq, kq2))
    m.kt('lệnh xem báo có yêu cầu đang chờ và phiên bản đang giữ', json.loads(lenh('xem')[1])['cho'] and json.loads(lenh('xem')[1])['ban']['mau'] == '1-a', lenh('xem'))
    m.gio('2026-12-22T09:10:00')
    nap({'ban': []})
    m.kt('Claude xem xong mà không có gì mới thì hết chờ', not chu.get('/tt/api/bo-nao')[1]['cho'], chu.get('/tt/api/bo-nao')[1])
