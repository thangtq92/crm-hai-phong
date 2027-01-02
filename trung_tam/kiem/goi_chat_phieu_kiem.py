"""Gói có Chat mà chưa có Mục tiêu và giao việc: việc giao trong chat có phiếu chi tiết thì người nhận vẫn mở, nhận, gửi kết quả, người giao vẫn duyệt được.
Phần còn lại của Mục tiêu và giao việc vẫn bị chặn. Mở Trung tâm thật ở chế độ công ty thuê, trong thư mục tạm. Chạy: python3 -X utf8 -B trung_tam/kiem/goi_chat_phieu_kiem.py"""
import datetime as dt
import json
import os
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [GOC, os.path.dirname(os.path.abspath(__file__))]
_f, GOI = tempfile.mkstemp(suffix='.json')
os.close(_f)
os.environ.update(HP_KHACH='thu', HP_GOI=GOI)
from ns_chung import May  # noqa: E402

V = '/tt/api/viec'


def dat_goi(tinh_nang, ngay=30):
    with open(GOI + '.m', 'w', encoding='utf-8') as f:
        json.dump({'ma': 'thu', 'ten': 'Công ty Thử', 'so_nguoi': 50, 'so_du_an': 9, 'tinh_nang': tinh_nang, 'het_han': (dt.date.today() + dt.timedelta(days=ngay)).isoformat()}, f)
    os.replace(GOI + '.m', GOI)


def giao(ng, p, ai, ten):
    """Giao việc có chi tiết trong nhóm, trả mã phiếu của người nhận."""
    han = (dt.datetime.now() + dt.timedelta(days=2)).strftime('%Y-%m-%dT%H:%M')
    ma, r = ng.post('/tt/api/tc/viec', {'p': p, 'nd': ten, 'ai': [ai], 'han': han, 'chi_tiet': {'xong_khi': 'Có ảnh kệ hàng', 'mo_ta': 'Chụp đủ ba kệ'}})
    assert ma == 200, (ma, r)
    return r['tin']


def chay(m, kt):
    chu, a, b = m.nguoi('chu'), m.nguoi('a'), m.nguoi('b')
    tk = {t: n.get('/tt/api/toi')[1]['user']['id'] for t, n in (('a', a), ('b', b))}
    ma, r = chu.post('/tt/api/tc/nhom', {'ten': 'Nhóm thử', 'nguoi': [tk['a']]})
    kt('mở được nhóm chat ở gói Cơ bản', ma == 200, (ma, r))
    p = r.get('p') or r.get('id') or r['phong']['id']
    giao(chu, p, tk['a'], 'Xếp lại kệ hàng')
    ma, gon = a.get(V + '/gon?cua=toi')
    kt('người nhận thấy phiếu trong danh sách việc của Chat', ma == 200 and gon['tong'] == 1, (ma, gon))
    i = gon['ds'][0]['id']
    ma, r = a.get(f'{V}/mot?id={i}')
    kt('người nhận mở được phiếu, đọc được thế nào là xong', ma == 200 and r['viec']['xong_khi'] == 'Có ảnh kệ hàng', (ma, r))
    r = chu.get(f'{V}/mot?id={i}')[1]
    kt('phiếu không bày nút mà gói chặn: Sửa, Thêm việc con, Chia sẻ', 'sua' not in r['viec']['lam'] and not r['them_con'] and not r['chia_duoc'], (r['viec']['lam'], r['them_con'], r['chia_duoc']))
    buoc = [n.post(V + '/buoc', {'id': i, 'viec': v, 'ly_do': l})[0] for n, v, l in ((a, 'nhan', ''), (a, 'xong', 'Đã xếp xong ba kệ'), (chu, 'duyet', ''))]
    kt('nhận, gửi kết quả, duyệt đều chạy', buoc == [200] * 3 and chu.get(f'{V}/mot?id={i}')[1]['viec']['tt'] == 3, buoc)
    kt('viết lời trong phiếu được', a.post(V + '/loi', {'id': i, 'nd': 'Cảm ơn anh'})[0] == 200)
    kt('người ngoài việc không mở được phiếu', b.get(f'{V}/mot?id={i}')[0] in (403, 404), b.get(f'{V}/mot?id={i}'))
    ngoai = [chu.get(V + d)[0] for d in ('', '/toi', '/giao', '/bang', '/tong', '/mau', '/ngay', '/phan-hoi')] + [chu.get('/tt/api/muc-tieu')[0], chu.post(V, {'ten': 'Đặt ngoài chat'})[0]]
    kt('bảng việc, mục tiêu, đặt việc ngoài chat vẫn bị chặn theo gói', ngoai == [403] * 10, ngoai)
    kt('đường gần giống vẫn bị chặn', [chu.get(V + d)[0] for d in ('/motx?id=1', '/mot/?id=1', '/gon/x')] == [403] * 3)
    kt('menu vẫn không có màn Mục tiêu và việc', 'muc-tieu' not in chu.get('/tt/api/toi')[1]['user']['quyen'])
    giao(chu, p, tk['a'], 'Kiểm kho cuối tuần')
    i2 = next(v['id'] for v in a.get(V + '/gon?cua=toi')[1]['ds'] if v['id'] != i)
    dat_goi(['bao-cao', 'chat'], -2)
    kt('hết hạn: xem phiếu được, bấm nhận bị chặn', (a.get(f'{V}/mot?id={i2}')[0], a.post(V + '/buoc', {'id': i2, 'viec': 'nhan'})[0]) == (200, 403))
    dat_goi(['bao-cao'])
    kt('gói không có Chat thì phiếu cũng bị chặn', a.get(f'{V}/mot?id={i2}')[0] == 403)
    dat_goi(['chat', 'muc-tieu'])
    kt('mua thêm Mục tiêu và giao việc thì bảng việc mở lại', chu.get(V)[0] == 200)
    r = chu.get(f'{V}/mot?id={i2}')[1]
    kt('gói có đủ thì nút Sửa, Chia sẻ có lại', 'sua' in r['viec']['lam'] and r['chia_duoc'], (r['viec']['lam'], r['chia_duoc']))


if __name__ == '__main__':
    dat_goi(['bao-cao', 'chat'])
    with May(8747) as m_:
        chay(m_, m_.kt)
    os.remove(GOI)
