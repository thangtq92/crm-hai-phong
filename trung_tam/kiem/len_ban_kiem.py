"""Kiểm phần duyệt đưa bản mới lên: ai được thấy, ai được duyệt, mã phải đúng bản đang thấy, mật khẩu, không gửi trùng.
Chạy: python -X utf8 -B trung_tam/kiem/len_ban_kiem.py"""
import datetime as dt
import json
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_t = tempfile.TemporaryDirectory(prefix='len-ban-')
TT = os.path.join(_t.name, 'tinh-trang.json')
yc = os.path.join(_t.name, 'len-ban')
os.environ.update(HP_LEN_TT=TT, HP_LEN_YC=yc)  # phải đặt trước khi mở máy thử
from ns_chung import GOC, May  # noqa: E402

D, A, B, C = '/tt/api/len-ban', 'a' * 40, 'b' * 40, 'c' * 40


def may_ghi(**k):
    d = {'dang': A, 'truoc': C, 'moi': {'ma': B, 'so': '9.1', 'tom': 'Thử', 'ghi': '**Cập nhật**\n- x', 'sua': ['x'], 'bo': 60, 'phep': 9000, 'kiem_luc': '', 'bi_mat': 'x'}, **k}
    with open(TT, 'w', encoding='utf-8') as f:
        json.dump(d, f)


with May(8743) as m:
    kt = m.kt
    chu = m.nguoi('chu')
    kt('nhân viên, giám đốc, nhân sự không gọi được', [(m.nguoi(t).get(D)[0], m.nguoi(t).post(D, {})[0]) for t in ('a', 'gd', 'hr')] == [(403, 403)] * 3)
    may_ghi()
    kt('Chủ hệ thống khác không thấy gì, không duyệt được', chu.get(D)[1] == {'duoc': False} and chu.post(D, dict(viec='len', ma=B, cu=A, mat_khau=m.mk))[0] == 403, chu.get(D))
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    c.commit()
    q = m.nguoi('quyetthang')
    su = os.path.join(m.tam, 'trung-tam', 'lich-su-golive.md')
    may_ghi(moi={'ma': B, 'so': '9.2', 'tom': 'lọc nhiều dự án; kèm 9.1 việc cũ', 'bo': 1, 'phep': 1, 'sua': [], 'ghi': '**Cập nhật**\n- Ô lọc tích được nhiều dự án cùng lúc: có logo trước tên. [màn: don; dự án: tat-ca]\n- Việc cũ đã lên.\n\n**Đã sửa lỗi**\n- Không có\n\n**Lỗi phát hiện, chưa sửa**\n- Hộp A: còn lỗi một.\n- Hộp A: còn lỗi hai.\n\n**Nguy cơ còn lại**\n- Lưu ý cũ'})
    kt('lịch sử chưa có dòng nào của bản chờ: mọi dòng đều là mới, không hỏng màn', (g := q.get(D)[1]['moi']['gon']) and len(g['moi']) == 2 and g['cu'] == [], g)
    with open(su, 'w', encoding='utf-8') as f:
        f.write('## 9.1, 01/01/2027 08:00\n\n**Cập nhật**\n- việc cũ  đã lên [màn: don; dự án: tat-ca]\n\n**Nguy cơ còn lại**\n- Lưu ý cũ.\n\n## 9.0, 31/12/2026 08:00\n\n**Cập nhật**\n- x\n')
    g = q.get(D)[1]['moi']['gon']
    kt('hộp duyệt: biết đang chạy bản nào, tên bản bỏ đoạn kể các bản gộp', (g['tu'], g['tom']) == ('9.1', 'Lọc nhiều dự án'), g)
    kt('chỉ nêu dòng mới so với bản đã lên, tách tên và chi tiết, ghi nơi dùng; dòng cũ gom riêng', g['moi'] == [{'ten': 'Ô lọc tích được nhiều dự án cùng lúc', 'ct': 'Có logo trước tên.', 'noi': ['Mọi dự án'], 'hinh': 'don', 'mo': [], 'sau': False}] and g['sua'] == [] and g['nguy'] == [] and len(g['cu']) == 2, g)
    kt('hai lỗi cùng chỗ không trùng tên', len({d['ten'] for d in g['ton']}) == 2, g['ton'])
    os.remove(su)
    os.remove(TT)
    kt('máy chủ chưa cài: nói rõ, không duyệt được', q.get(D)[1] == {'duoc': True, 'co': False} and q.post(D, dict(viec='len', ma=B, cu=A, mat_khau=m.mk))[0] == 409, q.get(D))
    may_ghi()
    r = q.get(D)[1]
    kt('thấy bản chờ duyệt, không lộ trường lạ', r['moi']['so'] == '9.1' and 'bi_mat' not in r['moi'] and not r['lam']['dang'], r)
    gui = lambda **k: q.post(D, {**dict(viec='len', ma=B, cu=A, mat_khau=m.mk), **k})
    sai = [gui(ma=C), gui(cu=B), gui(viec='quay'), gui(viec='xoa'), gui(ma=None), gui(ma=[B]), gui(mat_khau='sai-mat-khau'), gui(mat_khau='')]
    kt('mã khác bản đang thấy, việc lạ, sai mật khẩu: từ chối, không ghi yêu cầu', all(s[0] in (400, 409) for s in sai) and not (os.path.isdir(yc) and os.listdir(yc)), [s[:2] for s in sai])
    r = gui()
    ds = os.listdir(yc) if os.path.isdir(yc) else []
    y = json.load(open(os.path.join(yc, ds[0]), encoding='utf-8')) if len(ds) == 1 else {}
    kt('duyệt đúng: một tệp yêu cầu, không có mật khẩu trong đó', r[0] == 200 and {k: y.get(k) for k in ('viec', 'ma', 'cu')} == {'viec': 'len', 'ma': B, 'cu': A} and set(y) == {'yc', 'viec', 'ma', 'cu'}, (r, ds, y))
    kt('bấm lần nữa khi máy chủ chưa nhận: từ chối', gui()[0] == 409 and len(os.listdir(yc)) == 1 and q.get(D)[1]['lam']['dang'])
    for f in ds:
        os.remove(os.path.join(yc, f))
    doi = lambda **k: q.post(D, {'viec': 'tu', 'mat_khau': m.mk, **k})
    may_ghi(tu=True, moi={'ma': B, 'so': '9.1', 'tom': 'Thử', 'ghi': '', 'sua': [], 'bo': 1, 'phep': 1, 'hoi': 'lương'})
    r = q.get(D)[1]
    kt('thấy đang bật tự đưa lên, thấy lý do phải hỏi', r['tu'] is True and r['moi']['hoi'] == 'lương', r)
    kt('bật tự đưa lên: sai mật khẩu, sai kiểu, người khác thì từ chối', [doi(bat=True, mat_khau='sai')[0], doi()[0], doi(bat=1)[0], m.nguoi('a').post(D, {'viec': 'tu', 'bat': True, 'mat_khau': m.mk})[0]] == [400, 400, 400, 403] and not os.listdir(yc))
    kt('bật đúng thì ghi yêu cầu, không kèm mật khẩu', doi(bat=False)[0] == 200 and [{k: v for k, v in json.load(open(os.path.join(yc, f), encoding='utf-8')).items() if k != 'yc'} for f in os.listdir(yc)] == [{'viec': 'tu', 'bat': False, 'het': False}])
    for f in os.listdir(yc):
        os.remove(os.path.join(yc, f))
    kt('máy chủ chưa cài mức tự lên tất cả: từ chối, màn biết là chưa có', doi(bat=True, het=True)[0] == 409 and not os.listdir(yc) and r['tu_het'] is None)
    may_ghi(tu=True, tu_het=False)
    kt('bật mức tất cả: ghi yêu cầu có het', doi(bat=True, het=True)[0] == 200 and q.get(D)[1]['tu_het'] is False and [json.load(open(os.path.join(yc, f), encoding='utf-8')).get('het') for f in os.listdir(yc)] == [True])
    for f in os.listdir(yc):
        os.remove(os.path.join(yc, f))
    may_ghi(chay='dang', viec='len', bat_dau=dt.datetime.now().isoformat())
    kt('máy chủ đang đổi bản: không nhận thêm', gui()[0] == 409 and q.get(D)[1]['lam']['dang'])
    may_ghi(chay='dang', viec='len', bat_dau='2026-01-01T00:00:00')
    kt('đứt ngang từ lâu thì không khóa nút mãi', not q.get(D)[1]['lam']['dang'])
    may_ghi(chay='hong', ket='Không lên được', moi=None)
    kt('lần trước hỏng: màn nhận được lý do', q.get(D)[1]['lam']['ket'] == 'Không lên được')
    # ---------- Kiểm tra bản mới ngay ----------
    gio = lambda giay=0: (dt.datetime.now() + dt.timedelta(seconds=giay)).isoformat(timespec='seconds')  # noqa: E731
    kiem = lambda n=q: n.post(D, {'viec': 'xem'})  # noqa: E731
    may_ghi(luc=gio(-60), dang_kiem=3)
    kt('kiểm bản mới: người khác không bấm được', (kiem(m.nguoi('a'))[0], kiem(m.nguoi('hr'))[0]) == (403, 403) and not os.listdir(yc) and q.get(D)[1]['kiem_ngay'] == '')
    r = kiem()
    kt('bấm một lần, không cần mật khẩu: máy chủ nhận đúng một yêu cầu, màn không báo nhầm là đang đổi bản', r[0] == 200 and os.listdir(yc) == ['xem.json'] and json.load(open(os.path.join(yc, 'xem.json'), encoding='utf-8'))['viec'] == 'xem' and (q.get(D)[1]['kiem_ngay'], q.get(D)[1]['lam']['dang']) == ('dang', False), r)
    kt('bấm dồn: từ chối, không thêm yêu cầu', [kiem()[0] for _ in range(3)] == [409] * 3 and len(os.listdir(yc)) == 1)
    os.remove(os.path.join(yc, 'xem.json'))
    kt('máy chủ nhận rồi nhưng chưa soi xong thì vẫn là đang kiểm', q.get(D)[1]['kiem_ngay'] == 'dang')
    may_ghi(luc=gio(1), xem_luc=gio(1), dang_kiem=0, moi=None)
    r = q.get(D)[1]
    kt('soi xong: báo xong, có giờ kiểm', r['kiem_ngay'] == 'xong' and r['xem_luc'] and r['moi'] is None, r)
    r = kiem()
    kt('vừa kiểm xong mà bấm tiếp: bắt chờ, nói rõ mấy giây', r[0] == 429 and 'giây' in r[1]['loi'] and not os.listdir(yc), r)
    may_ghi(chay='dang', viec='len', bat_dau=dt.datetime.now().isoformat())
    kt('đang đổi bản thì không kiểm chen vào', kiem()[0] == 409 and not os.listdir(yc))
    may_ghi(chay='hong', ket='Không lên được', moi=None)
    kt('quay lại: đúng bản đang cất thì nhận', gui(viec='quay', ma=B)[0] == 409 and gui(viec='quay', ma=C)[0] == 200)
    # ---------- Báo tin ----------
    sys.path.insert(0, GOC)
    from trung_tam import golive as G, len_ban as L  # noqa: E402
    L.nen.DB_PATH, L.nen.DU_LIEU = os.path.join(m.tam, 'trung-tam', 'crm.db'), m.tam
    ls = os.path.join(_t.name, 'ls.md')
    with open(ls, 'w', encoding='utf-8') as f:
        f.write('| Phiên bản | Lên lúc | Nội dung | Gói |\n|---|---|---|---|\n| **9.2 (đang chạy)** | 29/12/2026 02:00 | Tóm tắt thử | gx |\n\n## 9.2, 29/12/2026 02:00\n\n**Cập nhật**\n- Thêm nút thử\n')
    G.tep_nguon = lambda: ls
    tin = lambda k: c.execute('SELECT tieu,nd,tai_khoan_id FROM tb_tin WHERE khoa=?', (k,)).fetchall()
    nay, minh = dt.datetime.now().isoformat(), c.execute("SELECT id FROM tai_khoan WHERE ten_dang_nhap='quyetthang'").fetchone()[0]
    may_ghi(moi=None, viec='len', chay='xong', bat_dau=nay)
    L.soi()
    L.soi()
    r = tin('golive-9.2')
    kt('lên xong: nhắn quản lý một lần, có tóm tắt và việc mới', r and len({x[2] for x in r}) == len(r) and minh in {x[2] for x in r} and 'Tóm tắt thử' in r[0][1] and 'nút thử' in r[0][1], r)
    may_ghi(moi=None, viec='len', chay='hong', ket='Máy đã về bản cũ', bat_dau=nay)
    L.soi()
    kt('lên hỏng: chỉ nhắn người duyệt, kèm lý do', [(x[1], x[2]) for x in tin(f'len-hong:{nay}')] == [('Máy đã về bản cũ', minh)], tin(f'len-hong:{nay}'))
    may_ghi(tu=True)
    L.soi()
    kt('bản sắp tự lên thì không bắt duyệt', not tin('cho-duyet:' + B[:12]))
    may_ghi(tu=True, moi={'ma': B, 'so': '9.3', 'tom': 'Thử', 'hoi': 'lương'})
    L.soi()
    kt('bản đụng lương: nhắn người duyệt, nói lý do', [(x[0], x[2]) for x in tin('cho-duyet:' + B[:12])] == [('Bản 9.3 chờ bạn duyệt', minh)] and 'lương' in tin('cho-duyet:' + B[:12])[0][1])
    may_ghi(moi=None, viec='len', chay='xong', bat_dau='2026-01-01T00:00:00')
    c.execute("DELETE FROM tb_tin WHERE khoa='golive-9.2'")
    c.commit()
    L.soi()
    kt('bản lên từ lâu thì không nhắn lại', not tin('golive-9.2'))
    kt('có ghi nhật ký người duyệt', [r[0] for r in c.execute("SELECT viec FROM nhat_ky WHERE viec IN('Duyệt đưa bản mới lên','Quay lại bản trước') ORDER BY id")] == ['Duyệt đưa bản mới lên', 'Quay lại bản trước'])
    c.close()
