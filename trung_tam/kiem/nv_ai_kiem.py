"""Kiểm nhân sự AI: tài khoản không đăng nhập được, sổ việc, duyệt chéo, nhắn vào nhóm đúng người đúng chủ đề, báo cáo theo kỳ, nhãn AI ở danh sách nhân viên.
Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_kiem.py"""
import datetime as dt
import http.client
import json
import os
import sqlite3
import subprocess
import sys
import time

if os.name != 'nt':  # phần mềm tính giờ Việt Nam
    os.environ['TZ'] = 'Asia/Ho_Chi_Minh'
    time.tzset()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import nv_ai as NV, nv_ai_bc as BC, nv_ai_chat as CHAT, nv_ai_git as G  # noqa: E402

T, B, N = '/tt/api/tc/', '/tt/api/doi-ai/', '/tt/api/phong-claude/nhip'


def luc(phut=0):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


with May(8791) as m:
    kt = m.kt
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q, a, hr, gd = (m.nguoi(t) for t in ('quyetthang', 'a', 'hr', 'gd'))
    HET = {r['ai']: r['id'] for r in c.execute("SELECT id,ai FROM tai_khoan WHERE ai<>''")}
    AI = {k: v for k, v in HET.items() if k in NV.TEN}  # riêng Phòng Công nghệ
    so = lambda s, *t: c.execute(s, t).fetchone()[0]  # noqa: E731

    # ---------- Tài khoản ----------
    kt('đủ 54 nhân sự AI của bốn đội, không mật khẩu, không vai, đang khóa', len(AI) == 13 and len(HET) == 54 == so("SELECT COUNT(*) FROM tai_khoan WHERE ai<>'' AND mk IS NULL AND hoat_dong=0 AND vai_he_thong='thanh_vien'"))
    vao = [m_ for t in ('ai:truong', 'ai:kiem-thu') for p in ('', 'x', m.mk) for m_ in [q.__class__(m.cong).post('/tt/api/vao', {'ten_dang_nhap': t, 'mat_khau': p})[0]]]
    kt('không đăng nhập được bằng tài khoản AI', all(400 <= i < 500 for i in vao), vao)
    ds = q.get('/tt/api/nhan-su')[1]
    kt('màn Tài khoản không liệt kê AI', NV.TEN['truong'] not in json.dumps(ds, ensure_ascii=False) and 'ai:' not in json.dumps(ds))
    sua = [q.post('/tt/api/nhan-su/' + d, {'id': AI['truong'], 'mo': True, 'hoat_dong': True, 'mat_khau_moi': 'Abc12345!', 'ten': 'X', 'mat_khau': m.mk})[0] for d in ('khoa', 'luu', 'dat-lai-mk', 'sua', 'mo')]
    kt('không mở khóa, đặt mật khẩu, sửa được tài khoản AI', 200 not in sua and so("SELECT hoat_dong FROM tai_khoan WHERE id=?", AI['truong']) == 0 and so('SELECT mk IS NULL FROM tai_khoan WHERE id=?', AI['truong']), sua)
    d = hr.get('/tt/api/ns/ho-so?tt=ai')[1]
    kt('màn Nhân viên có nhóm Nhân sự AI, kèm ai duyệt, không lẫn vào số người', len(d['ai']) == 54 == d['so_ai'] and d['ds'] == [] and d['dem']['lam'] == 7 and next(i for i in d['ai'] if i['ma'] == 'lap-trinh-may')['duyet'] == NV.TEN['kiem-thu'], d['dem'])
    kt('danh sách thường không kèm AI, người thường không xem được', hr.get('/tt/api/ns/ho-so')[1]['ai'] == [] and a.get('/tt/api/ns/ho-so?tt=ai')[0] == 403)
    kt('không ai tự duyệt việc của mình, ai cũng có người duyệt trừ Trưởng dự án', set(NV.NGUOI_DUYET) == set(AI) - {'truong'} and all(k != v and v in AI for k, v in NV.NGUOI_DUYET.items()) and NV.nguoi_duyet('lap-trinh-may', 'Sửa quyền xem đơn') == 'bao-mat')

    # ---------- Nhóm ----------
    P = q.post(T + 'nhom', {'ten': 'Nhóm công nghệ', 'nguoi': [2, 5]})[1]['phong']['id']
    P2 = a.post(T + 'nhom', {'ten': 'Nhóm của a', 'nguoi': [1]})[1]['phong']['id']
    tv = lambda p: {r[0] for r in c.execute("SELECT tk_id FROM tc_tv WHERE phong_id=? AND ra=''", (p,))}  # noqa: E731
    kt('chỉ chủ dự án đặt được nhóm', [u.post(B + 'nhom', {'id': P})[0] for u in (a, hr, gd)] == [403] * 3 and [u.get(B + 'bao-cao')[0] for u in (a, hr, gd)] == [403] * 3)
    SAN = {i['ma']: {k: v['so'] for k, v in i['phan'].items()} for i in q.get(B + 'bao-cao?ky=ngay')[1]['nguoi']}  # việc thật trong Sổ của hôm nay, trừ ra khi so
    kt('không chọn được nhóm mình không làm trưởng', q.post(B + 'nhom', {'id': P2})[0] == 403 and q.post(B + 'nhom', {'id': 999})[0] == 403)
    ma, r = q.post(B + 'nhom', {'id': P})
    kt('chọn nhóm là cả 13 AI vào', ma == 200 and r['dang']['id'] == P and tv(P) == {1, 2, 5} | set(AI.values()), r)
    q.post(B + 'nhom', {'id': P})
    kt('chọn lại không thêm hai lần', so("SELECT COUNT(*) FROM tc_tin WHERE phong_id=? AND nd LIKE 'đã vào nhóm%'", P) == 1)
    ng = {i['id']: i for i in a.get(T + 'phong')[1]['nguoi']}
    kt('danh bạ đánh dấu AI, người thì không', ng[AI['truong']]['ai'] == 'truong' and 'ai' not in ng[5])
    kt('không nhắn riêng, không giao việc cho AI được', a.post(T + 'rieng', {'nguoi': AI['truong']})[0] >= 400 and a.post(T + 'viec', {'p': P, 'nd': 'Việc thử', 'ai': [AI['truong']]})[0] >= 400)

    # ---------- Đội báo việc ----------
    khoa = q.post('/tt/api/phong-claude/khoa', {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']

    def bao(luong, phien='p1', cho=True):
        h = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=30)
        h.request('POST', N, json.dumps({'phien': [{'ma': phien, 'ten': 'Phiên thử', 'tt': 'chay', 'luc': luc()}], 'luong': [{'phien': phien, 'tu': i['luc'], **i} for i in luong]}).encode(), {'X-CRM': '1', 'X-Nhip-Key': khoa})
        r = h.getresponse()
        r = r.status, json.loads(r.read())
        h.close()
        if cho:
            time.sleep(.6)
        return r

    tin = lambda: [dict(r) for r in c.execute("SELECT id,tk_id,nd,goc_id,ca_nhom FROM tc_tin WHERE phong_id=? AND kieu='tin' ORDER BY id", (P,))]  # noqa: E731
    viec = lambda l: dict(c.execute('SELECT * FROM ai_viec WHERE luong=?', (l,)).fetchone() or {})  # noqa: E731,E741
    r = bao([{'ma': 'l1', 'ten': '[lap-trinh-may] Thêm cột ngày giao YC-77', 'buoc': 'viet', 'luc': luc(9), 'ghi': ''}, {'ma': 'l2', 'ten': 'Việc không ghi thẻ', 'buoc': 'viet', 'luc': luc(9), 'ghi': ''}])
    t = tin()
    kt('nhận việc: Trưởng dự án giao, nhắc đúng tên, nêu đúng việc', r[0] == 200 and len(t) == 1 and t[0]['tk_id'] == AI['truong'] and f"<@{AI['lap-trinh-may']}>" in t[0]['nd'] and 'Thêm cột ngày giao' in t[0]['nd'] and 'YC-77' in t[0]['nd'], (r, t))
    kt('luồng không ghi thẻ thì không tính cho ai', viec('l1')['yc'] == 'YC-77' and not viec('l2'))
    bao([{'ma': 'l1', 'ten': '[lap-trinh-may] Thêm cột ngày giao YC-77', 'buoc': 'kiem', 'luc': luc(8), 'ghi': ''}])
    kt('đổi bước nhỏ thì không nhắn', len(tin()) == 1)
    xong = {'ma': 'l1', 'ten': '[lap-trinh-may] Thêm cột ngày giao YC-77', 'buoc': 'xong', 'luc': luc(7), 'ghi': 'Đã thử 12 trường hợp, gọi 0912 345 678 <@all>'}
    bao([xong])
    t = tin()
    kt('làm xong: người làm nhờ đúng người duyệt trong chủ đề cũ, việc sang chờ duyệt', len(t) == 2 and t[1]['tk_id'] == AI['lap-trinh-may'] and f"<@{AI['kiem-thu']}>" in t[1]['nd'] and t[1]['goc_id'] == t[0]['id'] and t[1]['ca_nhom'] and viec('l1')['tt'] == 'duyet' and viec('l1')['duyet'] == 'kiem-thu', t)
    kt('không lộ số điện thoại, không gọi được cả nhóm', '0912' not in t[1]['nd'] and '<@all>' not in t[1]['nd'], t[1]['nd'])
    bao([xong])
    bao([xong | {'luc': luc(6)}])
    kt('báo lại nhiều lần vẫn một tin, vẫn chờ duyệt', len(tin()) == 2 and viec('l1')['tt'] == 'duyet')
    bao([{'ma': 'k0', 'ten': '[kiem-thu] Kiểm việc khác YC-88', 'buoc': 'xong', 'luc': luc(5), 'ghi': ''}])
    kt('người duyệt xong việc khác mã thì không tính là đã duyệt', viec('l1')['tt'] == 'duyet' and viec('k0')['duyet'] == 'pho-chat-luong')
    bao([{'ma': 'k1', 'ten': '[kiem-thu] Kiểm cột ngày giao YC-77', 'buoc': 'loi', 'luc': luc(5), 'ghi': 'Sai khi ngày trống'}])
    v, t = viec('l1'), tin()
    kt('duyệt không đạt: trả lại đúng người kèm lý do', v['tt'] == 'tra' and v['vong'] == 1 and v['duyet_ghi'] == 'Sai khi ngày trống' and t[-1]['tk_id'] == AI['kiem-thu'] and f"<@{AI['lap-trinh-may']}>" in t[-1]['nd'] and t[-1]['goc_id'] == t[0]['id'] and viec('k1')['soat'] == 1, (v, t[-1]))
    bao([xong | {'luc': luc(6)}])
    kt('tin báo xong cũ tới muộn không xóa kết quả trả lại', viec('l1')['tt'] == 'tra')
    bao([xong | {'luc': luc(4), 'buoc': 'viet'}])
    bao([xong | {'luc': luc(3)}, {'ma': 'k2', 'ten': '[kiem-thu] Kiểm lại YC-77', 'buoc': 'xong', 'luc': luc(2), 'ghi': 'Đủ 12 trường hợp'}])
    v = viec('l1')
    kt('sửa xong, duyệt lại trong cùng một lần báo: đạt', v['tt'] == 'xong' and v['duyet_luc'] and v['duyet_ghi'] == 'Đủ 12 trường hợp', v)
    n = len(tin())
    bao([{'ma': 'k1', 'ten': '[kiem-thu] Kiểm cột ngày giao YC-77', 'buoc': 'loi', 'luc': luc(5), 'ghi': 'Sai khi ngày trống'}])
    kt('báo lại lượt trả lại cũ không thành vướng', len(tin()) == n and viec('k1')['tt'] == 'xong' and viec('k1')['soat'] == 1)
    bao([{'ma': 's1', 'ten': '[lap-trinh-may] Sửa bảng lương', 'buoc': 'xong', 'luc': luc(4), 'ghi': ''}, {'ma': 's2', 'ten': '[lap-trinh-may] Sửa sổ kho', 'buoc': 'xong', 'luc': luc(4), 'ghi': ''}], 'p9')
    bao([{'ma': 's3', 'ten': '[kiem-thu] Viết bài kiểm màu chữ', 'buoc': 'xong', 'luc': luc(3), 'ghi': ''}, {'ma': 's4', 'ten': '[kiem-thu] Kiểm bảng lương cũ', 'buoc': 'xong', 'tu': luc(9), 'luc': luc(3), 'ghi': ''}, {'ma': 's5', 'ten': '[kiem-thu] Kiểm chung', 'buoc': 'xong', 'luc': luc(2), 'ghi': ''}], 'p9')
    kt('việc khác, lượt bắt đầu trước khi nộp, lượt không nói rõ việc nào thì không tính là duyệt', viec('s1')['tt'] == viec('s2')['tt'] == 'duyet')
    bao([{'ma': 's6', 'ten': '[kiem-thu] Kiểm: Sửa bảng lương', 'buoc': 'xong', 'luc': luc(1), 'ghi': ''}], 'p9')
    kt('gọi đúng tên việc thì chỉ việc đó được duyệt', viec('s1')['tt'] == 'xong' and viec('s2')['tt'] == 'duyet')
    bao([{'ma': 's1', 'ten': '[lap-trinh-may] Việc hoàn toàn mới', 'buoc': 'viet', 'luc': luc(0), 'ghi': ''}], 'p9')
    kt('dùng lại mã luồng không xóa việc đã xong', viec('s1')['ten'] == 'Việc hoàn toàn mới' and so("SELECT COUNT(*) FROM ai_viec WHERE ten='Sửa bảng lương' AND xong<>'' AND duyet_luc<>''") == 1)
    kt('không gắn tài khoản AI vào hồ sơ nhân viên', hr.post('/tt/api/ns/ho-so/luu', {'ten': 'Thử Gắn', 'tai_khoan_id': AI['truong'], 'ngay_vao': '2026-01-01', 'phong_id': 1})[0] == 404)
    n = len(tin())
    bao([{'ma': 'c1', 'ten': '[thiet-ke] Việc từ hôm trước', 'buoc': 'viet', 'luc': luc(300), 'tu': luc(400), 'ghi': ''}])
    kt('việc báo trễ thì ghi sổ mà không nhắn', viec('c1')['tt'] == 'lam' and len(tin()) == n)
    bao([{'ma': 'b1', 'ten': '[bao-mat] Rà quyền xem kho', 'buoc': 'loi', 'luc': luc(1), 'ghi': 'Thiếu dữ liệu thử'}])
    kt('vướng thì gọi người gỡ', f"<@{AI['pho-xay-dung']}>" in tin()[-1]['nd'] and tin()[-1]['tk_id'] == AI['bao-mat'], tin()[-1])
    kt('chuông không tạo cho tài khoản AI', so("SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id IN(SELECT id FROM tai_khoan WHERE ai<>'')") == 0)

    # ---------- Báo cáo ----------
    d = q.get(B + 'bao-cao?ky=ngay')[1]
    ph = {i['ma']: i['phan'] for i in d['nguoi']}
    so_ = lambda a, p: ph[a][p]['so'] - SAN[a][p]  # noqa: E731
    kt('báo cáo ngày: xong, duyệt giúp, chờ duyệt, vướng, lâu không có tin đúng người', ('Thêm cột ngày giao YC-77' in [v['ten'] for v in ph['lap-trinh-may']['xong']['ds']], so_('kiem-thu', 'giup'), so_('kiem-thu', 'duyet'), so_('bao-mat', 'vuong'), so_('thiet-ke', 'im'), so_('thiet-ke', 'lam')) == (True, 3, 4, 1, 1, 0) or luc(9)[:10] != luc()[:10], {k: {p: x['so'] for p, x in v.items()} for k, v in ph.items()})
    kt('đủ năm kỳ, nằm lồng nhau', all((r := q.get(B + f'bao-cao?ky={k}'))[0] == 200 and next(i for i in r[1]['nguoi'] if i['ma'] == 'lap-trinh-may')['phan']['xong']['so'] >= 1 for k in BC.KY))
    kt('khoảng kỳ đúng', [BC.khoang(k, '2026-05-20') for k in BC.KY] == [('2026-05-20',) * 2, ('2026-05-18', '2026-05-24'), ('2026-05-01', '2026-05-31'), ('2026-04-01', '2026-06-30'), ('2026-01-01', '2026-12-31')])
    kt('kỳ lạ, ngày lạ, kỳ chưa tới bị từ chối', [q.get(B + 'bao-cao?' + i)[0] for i in ('ky=x', 'ngay=abc', 'ngay=2099-01-01')] == [400] * 3)
    cu = q.get(B + 'bao-cao?ky=nam&ngay=2025-03-01')[1]
    kt('kỳ trước không lẫn việc kỳ này', cu['nguoi'][0]['phan']['toi']['so'] == 0 and sum(i['phan']['giup']['so'] for i in cu['nguoi']) == 0)

    # ---------- Đọc từ dòng Sổ trên GitHub, không cần khóa ----------
    chay = lambda ma: subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f'import sys; sys.path.insert(0,{GOC!r})\nfrom trung_tam import nv_ai_chat as C\n{ma}'], env={**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an')}, capture_output=True, text=True, encoding='utf-8')  # noqa: E731

    def git(buoc, hon=1, luc_=1, **k):
        n = {'viec/th-thu': {'sha': 'x', 'main': 'y', 'hon': hon, 'luc': luc(luc_) + '+07:00', 'tu': luc(25) + '+07:00', 'doi': G.buoc_so({'hoi': 'Thêm nút in phiếu, khóa quyền', 'duyet': ['YC-501'], 'tien_trinh': buoc} | k)}} if hon is not None else {}
        c.execute("INSERT OR REPLACE INTO rieng VALUES('pl_git',?)", (json.dumps({'nhanh': n, 'loi': '', 'luc': luc()}),))
        r = chay('from trung_tam import nv_ai_git as G; G.nhan(); G.nhan()')
        kt('đọc từ GitHub không lỗi', r.returncode == 0, r.stderr[-600:])
        return tin()

    kv = lambda i, a: dict(c.execute("SELECT * FROM ai_viec WHERE phien='git:viec/th-thu' AND luong=? AND ma=?", (['nhận việc', 'máy chủ', 'kiểm độc lập', 'sửa lại', 'vào main'][i], a)).fetchone() or {})  # noqa: E731
    n = len(tin())
    may, kiem = {'ten': 'Máy chủ', 'luc': '', 'ai': 'lap-trinh-may'}, {'ten': 'Kiểm độc lập', 'luc': '', 'ai': ['kiem-thu', 'la-lung']}
    t = git([{'ten': 'Nhận việc', 'luc': luc(9)[:16]}, may, kiem])
    kt('bước đang làm thành việc, bước chưa tới lượt thì chưa', len(t) == n + 1 and 'Máy chủ (Thêm nút in phiếu, khóa quyền)' in t[-1]['nd'] and 'YC-501' in t[-1]['nd'] and kv(1, 'lap-trinh-may')['tt'] == 'lam' and not kv(2, 'kiem-thu'), t[-1])
    t = git([{'ten': 'Nhận việc', 'luc': luc(9)[:16]}, may | {'luc': luc(3)[:16], 'kq': 'Đủ phép kiểm'}, kiem])
    kt('bước có giờ trước lần đẩy cuối vẫn tính xong, nhờ duyệt', kv(1, 'lap-trinh-may')['tt'] == 'duyet' and kv(2, 'kiem-thu')['tt'] == 'lam', kv(1, 'lap-trinh-may'))
    lai = {'ten': 'Sửa lại', 'luc': '', 'ai': 'lap-trinh-may'}
    git([{'ten': 'Nhận việc', 'luc': luc(9)[:16]}, may | {'luc': luc(3)[:16]}, kiem | {'luc': luc(1)[:16], 'hong': 1, 'kq': 'Thiếu ngày'}, lai])
    kt('người kiểm trả lại, bước sửa lại thay việc cũ', kv(1, 'lap-trinh-may')['tt'] == 'xong' and kv(1, 'lap-trinh-may')['xong'] == '' and kv(1, 'lap-trinh-may')['vong'] == 1 and kv(3, 'lap-trinh-may')['tt'] == 'lam', (kv(1, 'lap-trinh-may'), kv(3, 'lap-trinh-may')))
    git([{'ten': 'Nhận việc', 'luc': luc(9)[:16]}, may | {'luc': luc(3)[:16]}, kiem | {'luc': luc(1)[:16], 'hong': 1}, lai | {'luc': luc(0)[:16]}, {'ten': 'Vào main', 'luc': '', 'ai': 'dua-len'}])
    khong = {'ten': 'Kiểm thêm', 'luc': '', 'ai': 'kiem-thu'}
    git([{'ten': 'Nhận việc', 'luc': luc(9)[:16]}, may | {'luc': luc(3)[:16]}, kiem | {'luc': luc(1)[:16], 'hong': 1}, {'ten': 'Chen giữa', 'luc': luc(1)[:16], 'ai': 'dieu-phoi'}, lai | {'luc': luc(0)[:16]}, khong], tt='vuong', van_de='Thiếu máy')
    kt('chen bước vào giữa không nhân đôi việc, người kiểm đang vướng không phải là trả lại', kv(3, 'lap-trinh-may')['tt'] == 'duyet' and so("SELECT COUNT(*) FROM ai_viec WHERE phien='git:viec/th-thu' AND ma='lap-trinh-may'") == 2, kv(3, 'lap-trinh-may'))
    git([{'ten': 'Nhận việc', 'luc': luc(9)[:16]}, may | {'luc': luc(3)[:16]}, kiem | {'luc': luc(1)[:16], 'hong': 1}, lai | {'luc': luc(0)[:16]}, {'ten': 'Vào main', 'luc': '', 'ai': 'dua-len'}])
    c.execute("UPDATE rieng SET gia_tri=json_set(gia_tri,'$.nhanh.\"viec/th-thu\".hon',0,'$.nhanh.\"viec/th-thu\".la',1) WHERE khoa='pl_git'")
    chay('from trung_tam import nv_ai_git as G; G.nhan()')
    kt('nhánh chưa đọc được thì không chốt nhầm', kv(3, 'lap-trinh-may')['tt'] == 'duyet')
    git([], hon=0, luc_=0)
    v = kv(3, 'lap-trinh-may')
    kt('nhánh vào bản chính thì chốt, không ghi khống là đã duyệt', v['tt'] == 'xong' and v['duyet_luc'] == '' and 'không ghi ai duyệt' in v['duyet_ghi'] and kv(4, 'dua-len')['xong'], v)
    kt('dữ liệu lạ trong dòng Sổ không làm hỏng', [G.buoc_so(i) for i in ({}, {'tien_trinh': 5}, {'tien_trinh': ['x', {'ten': 1, 'ai': 7}]}, {'tien_trinh': [{'ten': 'a', 'ai': {'x': 1}}]})] == [None] * 4 and json.dumps(G.buoc_so({'hoi': '\ud800', 'tien_trinh': [{'ten': '\ud800', 'ai': 'kiem-thu', 'luc': '2026-01-01T00:00:00Z'}]}), ensure_ascii=False).encode() and G._luc('2026-01-01T00:00:00Z') == '2026-01-01T07:00:00')

    # ---------- Tổng kết, chống dồn tin, rời nhóm ----------
    kt('chữ đội báo về được làm sạch', '<' not in CHAT.sach('<<@@all>', 60) and CHAT.sach('a <@5> +84 912.345.678 b' + 'x' * 200, 60).startswith('a @5 [số điện thoại] b') and len(CHAT.sach('x' * 200, 60)) == 60)
    r = [chay("C.TONG_KET='99:99'; C.tong_ket()"), len(tin()), chay("C.TONG_KET='00:00'; C.tong_ket(); C.tong_ket()"), chay("C.TONG_KET='00:00'; C.tong_ket()")]
    t = tin()
    kt('tổng kết cuối ngày: chưa tới giờ thì im, tới giờ thì một tin mỗi ngày do Điều phối gửi', all(i.returncode == 0 for i in (r[0], r[2], r[3])) and len(t) == r[1] + 1 and t[-1]['tk_id'] == AI['dieu-phoi'] and 'Tổng kết ngày' in t[-1]['nd'] and f"<@{AI['pho-chat-luong']}> 4" in t[-1]['nd'], (r[2].stderr[-500:], t[-1]))
    n = len(tin())
    bao([{'ma': f'n{i}', 'ten': f'[lap-trinh-man] Màn số {i}', 'buoc': 'viet', 'luc': luc(1), 'ghi': ''} for i in range(100)], 'p2')
    chinh = so("SELECT COUNT(*) FROM tc_tin WHERE phong_id=? AND kieu='tin' AND (goc_id IS NULL OR ca_nhom=1)", P)
    kt('một ngày không quá số tin đã định ở dòng chính', chinh == CHAT.TRAN and so("SELECT COUNT(*) FROM ai_viec WHERE phien='p2'") == 100, chinh)
    q.post(T + 'nhom/bot', {'id': P, 'nguoi': AI['truong']})
    n = len(tin())
    bao([{'ma': 'r1', 'ten': '[kien-truc] Việc sau khi rời', 'buoc': 'loi', 'luc': luc(), 'ghi': ''}])
    kt('mời Trưởng dự án AI ra thì đội thôi nhắn, sổ vẫn ghi', len(tin()) == n and viec('r1')['tt'] == 'vuong' and q.get(B + 'bao-cao')[1]['nhom']['dang'] is None)
    q.post(B + 'nhom', {'id': P})
    q.post(B + 'nhom', {'id': 0})
    kt('tắt thì cả đội rời nhóm, người ở lại', tv(P) == {1, 2, 5}, tv(P))
    # ---------- Lập nhóm, chào người mới, giao việc đầu ngày ----------
    LAP, CHAO = "import trung_tam.nv_ai_nhom as N, hashlib; N.MOI_CUNG=hashlib.sha256(b'ban moi').hexdigest()[:16]; N.lap_nhom()", "import trung_tam.nv_ai_nhom as N; N.chao_moi()"
    ten_cu = so('SELECT ten FROM tai_khoan WHERE id=2')
    nhom = lambda: [r[0] for r in c.execute("SELECT id FROM tc_phong WHERE kieu='nhom' AND ten='HPG - Phòng Công Nghệ' ORDER BY id")]  # noqa: E731
    quen = lambda: c.execute("DELETE FROM rieng WHERE khoa IN('ai_nhom','ai_mo_nhom','ai_chao')")  # noqa: E731
    chu_de = lambda p: [dict(r) for r in c.execute("SELECT id,tk_id,nd,goc_id FROM tc_tin WHERE phong_id=? AND kieu='tin' ORDER BY id", (p,))]  # noqa: E731
    c.execute("DELETE FROM rieng WHERE khoa='ai_mo_nhom'")
    r = chay(LAP)
    kt('đã tắt nhắn vào nhóm thì máy không tự lập nhóm', r.returncode == 0 and nhom() == [], r.stderr[-500:])
    quen()
    c.execute("UPDATE tai_khoan SET ten='Lê Bạn Mới' WHERE id=2")
    PA = a.post(T + 'nhom', {'ten': 'HPG - Phòng Công Nghệ', 'nguoi': [1]})[1]['phong']['id']
    r = chay(LAP)
    PG = nhom()[-1]
    kt('nhóm trùng tên do người khác lập thì không vào, máy lập nhóm riêng do chủ dự án làm trưởng', r.returncode == 0 and PG != PA and not tv(PA) & set(AI.values()) and [r_[0] for r_ in c.execute('SELECT tk_id FROM tc_tv WHERE phong_id=? AND truong=1', (PG,))] == [1], (r.stderr[-500:], nhom()))
    t = chu_de(PG)
    kt('trong nhóm có chủ dự án, người được mời cùng và 13 AI', tv(PG) == {1, 2} | set(AI.values()), tv(PG))
    kt('Trưởng dự án AI chào đúng hai người, 12 agent tự giới thiệu trong chủ đề', t[0]['tk_id'] == AI['truong'] and '<@1>, <@2>' in t[0]['nd'] and 'Sổ yêu cầu' in t[0]['nd'] and len(t) == 13 and all(i['goc_id'] == t[0]['id'] for i in t[1:]) and len({i['tk_id'] for i in t}) == 13, t[:2])
    chay(LAP), chay(CHAO)
    kt('lập nhóm và chào chỉ một lần', len(chu_de(PG)) == 13 and len(nhom()) == 2)
    q.post(T + 'nhom/them', {'id': PG, 'nguoi': [5]})
    r = chay(CHAO), chay(CHAO)
    t = chu_de(PG)[13:]
    kt('người mới vào nhóm được chào đúng một lần, không chào lại người cũ', len(t) == 1 and '<@5>' in t[0]['nd'], (t, r[0].stderr[-300:]))
    q.post(T + 'nhom/bot', {'id': PG, 'nguoi': 5}), q.post(T + 'nhom/them', {'id': PG, 'nguoi': [5]}), chay(CHAO)
    kt('rời rồi vào lại thì không chào lần nữa', len(chu_de(PG)) == 14)
    q.post(T + 'nhom/bot', {'id': PG, 'nguoi': 2}), q.post(T + 'nhom/bot', {'id': PG, 'nguoi': AI['kien-truc']})
    c.execute("DELETE FROM rieng WHERE khoa IN('ai_mo_nhom','ai_chao')")
    r = chay(LAP)
    kt('nâng từ bản trước đang ở đúng nhóm: có lời chào, không đưa lại người và agent đã bị mời ra', r.returncode == 0 and not tv(PG) & {2, AI['kien-truc']} and 'Chào mừng <@1> và' in ''.join(i['nd'] for i in chu_de(PG)[14:]), (tv(PG), r.stderr[-300:]))
    PK = q.post(T + 'nhom', {'ten': 'Ban giám đốc', 'nguoi': [5]})[1]['phong']['id']
    q.post(B + 'nhom', {'id': PK})
    c.execute("DELETE FROM rieng WHERE khoa='ai_mo_nhom'")
    n = len(chu_de(PK))
    chay(LAP)
    kt('đội đang ở nhóm khác do chủ dự án chọn thì để nguyên', len(chu_de(PK)) == n and 2 not in tv(PK) and len(nhom()) == 2)
    q.post(B + 'nhom', {'id': 0})
    c.execute('UPDATE tc_tv SET truong=1 WHERE phong_id=? AND tk_id=1', (PA,))
    quen()
    c.execute("UPDATE tai_khoan SET ten='Vũ Bạn Mới' WHERE id=5")
    r, n = chay(LAP), len(chu_de(PG))
    kt('có sẵn nhóm chỉ do chủ dự án làm trưởng thì dùng lại, nhóm có người khác cùng làm trưởng thì không vào; hai người trùng tên thì không đoán, nhờ chủ dự án mời', len(nhom()) == 2 and not tv(PA) & set(AI.values()) and any('bấm Thêm người' in i['nd'] for i in chu_de(PG)), r.stderr[-300:])
    c.execute("UPDATE ai_viec SET tt='cho' WHERE id=(SELECT MAX(id) FROM ai_viec WHERE ma='lap-trinh-man' AND tt='lam')")
    q.post(T + 'nhom/bot', {'id': PG, 'nguoi': AI['dieu-phoi']})
    r = chay("import trung_tam.nv_ai_nhom as N; N.SANG=('99:00','99:99'); N.dau_ngay()"), len(chu_de(PG)), chay("import trung_tam.nv_ai_nhom as N; N.SANG=('00:00','99:99'); N.dau_ngay(); N.dau_ngay()")
    t = chu_de(PG)[n:]
    kt('giao việc đầu ngày: ngoài giờ thì im, trong giờ thì một tin, Điều phối đã bị mời ra thì Trưởng dự án gửi, việc đang chờ ghi là đang chờ', r[1] == n and len(t) == 1 and t[0]['tk_id'] == AI['truong'] and f"<@{AI['lap-trinh-man']}> làm tiếp" in t[0]['nd'] and f"<@{AI['lap-trinh-man']}> đang chờ" in t[0]['nd'] and 'việc nữa' in t[0]['nd'], (t, r[2].stderr[-400:]))
    c.execute('UPDATE tai_khoan SET ten=? WHERE id=2', (ten_cu,))
    kt('nhật ký có ghi ai đổi nhóm', so("SELECT COUNT(*) FROM nhat_ky WHERE viec='Đội AI' AND tai_khoan_id=1") >= 3)
    c.close()
