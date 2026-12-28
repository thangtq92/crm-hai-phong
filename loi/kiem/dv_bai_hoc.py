"""Bài học từ sự cố: đủ bốn ô, bài chưa duyệt kín với người ngoài, duyệt hai lần chỉ ra một mục kho, tới ngày thì hỏi lại đúng người, đếm số bài đã đổi được quy trình."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from kiem.dich_vu import ng, sua_khai

LOI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = dict(xay_ra='Bài đăng sai ngày sự kiện ZXCV', anh_huong='Khách phải đính chính', de_lot='Không có bước so ngày với kế hoạch', doi_gi='Thêm bước so ngày trước khi gửi duyệt')


def kiem(t):
    ok, ql, a, b, la = t.ok, t.ql, t.s1, t.s2, t.la
    A, B = t.id1, t.id2
    QL = ql.get('me')[1]['user']['id']
    P = 'dv/tri/bh'

    def ko(ten, kq, ma):
        ok(ten, kq[0] == ma and kq[1].get('loi'), kq)

    def tin():
        """Tiến trình riêng, như dv_diem_mu: quyền Dịch vụ chỉ nạp khi khai đúng loại dự án."""
        ra = subprocess.run([sys.executable, '-X', 'utf8', '-c', 'import json,sys; from crm import core, dv_noi_bo; print(json.dumps(dv_noi_bo.tin(core._noi(sys.argv[1]))))', t.db_path], cwd=LOI, env={**os.environ, 'CRM_DU_AN': t.du_an}, capture_output=True, text=True, encoding='utf-8')
        ok('chuông chạy được', bool(ra.stdout), ra.stderr[-400:])
        d = [x for x in json.loads(ra.stdout or '{"tin":[]}')['tin'] if x['loai'] == 'dv_bh']
        ok('chuông không lộ nội dung bài', 'ZXCV' not in json.dumps(d))
        return {(x['khoa'], u): x['ids'] for x in d for u in x['ai']}

    mot = lambda m, i: m.get(P + '/mot', id=i)[1]  # noqa: E731
    duyet = lambda i, m=ql, **k: m.post(P + '/duyet', **(dict(id=i, updated=mot(m, i).get('updated'), doi_id=B) | k))  # noqa: E731
    kho = lambda m=ql: m.get('dv/tri', loai='bh')[1]  # noqa: E731

    # ---------- Viết ----------
    for k in O:
        ko(f'thiếu ô {k} thì không nhận', a.post(P, **{**O, k: ' '}), 400)
    r1, r2 = (a.post(P, **O, ma_gui='bh-1')[1] for _ in range(2))
    i = r1['id']
    ok('gửi lại cùng mã không sinh bài thứ hai', r1 == r2 and a.get(P)[1]['tong'] == 1, (r1, r2))
    ok('không có ô nào cho tên người gây lỗi', set(O) == {c[1] for c in t.sql('PRAGMA table_info(dv_bh)') if c[2] == 'TEXT' and c[3] and c[4] is None} - {'created', 'updated'}, t.sql('PRAGMA table_info(dv_bh)'))

    # ---------- Bài chưa duyệt: chỉ người viết và người duyệt ----------
    ok('người viết và người duyệt thấy', mot(a, i)['xay_ra'] == O['xay_ra'] and mot(ql, i)['xay_ra'] == O['xay_ra'] and ql.get(P)[1]['so']['cho'] == 1)
    d = b.get(P)[1]
    ok('người khác không thấy bài, cả ở số đếm và ô tìm', d['tong'] == 0 and d['so']['cho'] == 0 and b.get(P, q='ZXCV')[1]['tong'] == 0 and b.get(P + '/mot', id=i)[0] == 404, d)
    ok('kho và nhật ký chung chưa có bài', kho(b)['tong'] == 0 and 'ZXCV' not in json.dumps(ql.get('nhat_ky')[1]))
    ko('người khác không sửa được', b.post(P, id=i, **O), 404)
    ko('người khác không bỏ được', b.post(P + '/bo', id=i), 404)
    ko('người khác không trả lời được', b.post(P + '/tra-loi', id=i, doi=True, nd='đã đổi xong'), 404)
    for v, k in (('duyet', dict(doi_id=B)), ('tra', dict(nd='sửa lại đi')), ('giao', dict(doi_id=B))):
        ko(f'người viết không có quyền kho thì không {v} được', a.post(f'{P}/{v}', id=i, **k), 403)
    ok('chưa đăng nhập bị chặn', la.get(P)[0] == 401 and la.post(P, **O)[0] == 401)
    ko('người duyệt không sửa chữ của người viết', ql.post(P, id=i, **O), 403)
    ko('không đi đường tắt vào kho', ql.post('dv/tri', loai='bh', ten='Lách'), 400)

    # ---------- Trả lại, sửa, nhắc tên người ----------
    ko('trả lại phải ghi cần sửa gì', ql.post(P + '/tra', id=i, nd=''), 400)
    ok('trả lại', ql.post(P + '/tra', id=i, nd='Ghi rõ ảnh hưởng hơn')[0] == 200 and mot(a, i)['tra'] == 'Ghi rõ ảnh hưởng hơn')
    ok('chuông báo người viết sửa', set(tin()) == {('dv_bh_sua', A)})
    ko('đang chờ sửa thì chưa duyệt được', duyet(i), 403)
    t.sql("UPDATE users SET name='Trần Thử Nghiệm' WHERE id=?", B)
    r = a.post(P, id=i, updated=mot(a, i)['updated'], **{**O, 'anh_huong': 'Khách nhắc trần thử nghiệm hai lần'})[1]
    ok('lỡ ghi tên người thì nhắc cả người viết và người duyệt', r['co_ten'] == ['Trần Thử Nghiệm'] == mot(ql, i)['co_ten'], r)
    t.sql("UPDATE dv_bh SET updated='2020-01-01T00:00:00' WHERE id=?", i)
    ok('bỏ tên ra thì thôi nhắc', a.post(P, id=i, **O)[1]['co_ten'] == [] and mot(ql, i)['tra'] == '')
    ok('chuông báo người duyệt', set(tin()) == {('dv_bh_cho', QL)})

    # ---------- Duyệt ----------
    ko('chưa chọn người nhận thì chưa duyệt', duyet(i, doi_id=''), 400)
    ko('duyệt trên bản cũ thì phải đọc lại', duyet(i, updated='2020-01-01T00:00:00'), 409)
    moi = mot(ql, i)['updated']
    with ThreadPoolExecutor(6) as ex:
        kq = list(ex.map(lambda _: ql.post(P + '/duyet', id=i, updated=moi, doi_id=B), range(6)))
    ok('duyệt nhiều lần cùng lúc chỉ ra một mục kho', all(k[0] == 200 for k in kq) and len({k[1]['tri_id'] for k in kq}) == 1 and kho()['tong'] == 1 and t.sql("SELECT COUNT(*) FROM dv_tri WHERE loai='bh'")[0][0] == 1, kq)
    ok('duyệt lại lần nữa vẫn một mục', duyet(i)[1] == kq[0][1] and kho()['tong'] == 1)
    ok('hỏi lại sau đúng 30 ngày', kq[0][1]['hoi_ngay'] == ng(30))
    m = kho(b)['ds'][0]
    ok('cả đội đọc được trong kho, đủ bốn ô', all(v in m['nd'] for v in O.values()) and mot(b, i)['doi_gi'] == O['doi_gi'], m)
    ok('người ngoài không thấy lịch sử, người viết', not {'lich_su', 'viet_id', 'tra'} & set(mot(b, i)))
    ko('duyệt rồi thì người viết không sửa được', a.post(P, id=i, **O), 403)
    ko('mục kho của bài học không sửa ở đường khác', ql.post('dv/tri', id=m['id'], ten='x'), 400)
    ok('chưa tới ngày thì chuông im', tin() == {})
    ko('chưa tới ngày thì chưa trả lời chưa', b.post(P + '/tra-loi', id=i, doi=False), 403)

    # ---------- Hỏi lại ----------
    toi = lambda: t.sql('UPDATE dv_bh SET hoi_ngay=? WHERE id=?', ng(0), i)  # noqa: E731
    toi()
    t1 = tin()
    ok('tới ngày thì hỏi đúng người nhận', set(t1) == {('dv_bh_hoi', B)} and b.get(P, loc='hoi')[1]['tong'] == 1 and a.get(P)[1]['so']['hoi'] == 0, t1)
    ko('người khác không trả lời thay', a.post(P + '/tra-loi', id=i, doi=True, nd='đã đổi xong'), 403)
    ko('người duyệt cũng không trả lời thay', ql.post(P + '/tra-loi', id=i, doi=True, nd='đã đổi xong'), 403)
    ko('không chọn đã hay chưa thì không nhận', b.post(P + '/tra-loi', id=i, nd='x'), 400)
    ok('trả lời chưa thì hẹn hỏi lại', b.post(P + '/tra-loi', id=i, doi=False, nd='')[1]['hoi_ngay'] == ng(14) and tin() == {} and ql.get(P)[1]['so'] == dict(cho=0, duyet=1, chua=1, da=0, hoi=0), ql.get(P)[1]['so'])
    toi()
    ok('kỳ sau hỏi lại, mã tin khác để chuông reo lại', tin().get(('dv_bh_hoi', B)) not in (None, t1['dv_bh_hoi', B]))
    t.sql('UPDATE users SET active=0 WHERE id=?', B)
    ok('người nhận đã nghỉ thì báo người duyệt chọn người khác', set(tin()) == {('dv_bh_giao', QL)})
    ko('không giao cho người đã nghỉ', ql.post(P + '/giao', id=i, doi_id=B), 400)
    ok('giao người khác', ql.post(P + '/giao', id=i, doi_id=A)[0] == 200 and set(tin()) == {('dv_bh_hoi', A)})
    t.sql('UPDATE users SET active=1 WHERE id=?', B)
    ko('đã đổi thì phải ghi đổi thế nào', a.post(P + '/tra-loi', id=i, doi=True, nd=''), 400)
    ok('đã đổi thì đếm vào số bài đổi được quy trình', a.post(P + '/tra-loi', id=i, doi=True, nd='Đã thêm bước so ngày')[0] == 200 and b.get(P)[1]['so'] == dict(cho=0, duyet=1, chua=0, da=1, hoi=0) and tin() == {})
    ko('trả lời xong thì thôi', a.post(P + '/tra-loi', id=i, doi=True, nd='Đã thêm bước so ngày'), 400)

    # ---------- Tự duyệt, bỏ, người nghỉ ----------
    j = ql.post(P, **O)[1]['id']
    ok('không còn ai khác duyệt thì người viết được duyệt', 'duyet' in mot(ql, j)['nut'])
    t.sql("UPDATE users SET role='pho_ql' WHERE id=?", A)
    ko('còn người duyệt khác thì không tự duyệt', duyet(j), 403)
    ok('chuông báo người duyệt khác, không báo người viết', set(tin()) == {('dv_bh_cho', A)})
    ok('người duyệt khác duyệt được', duyet(j, a)[0] == 200)
    ok('bỏ khỏi kho thì thôi hiện, thôi đếm', ql.post('dv/tri/bo', id=mot(ql, j) and t.sql('SELECT tri_id FROM dv_bh WHERE id=?', j)[0][0])[0] == 200 and ql.get(P + '/mot', id=j)[0] == 404 and ql.get(P)[1]['so']['duyet'] == 1)
    k = b.post(P, **O)[1]['id']
    ok('người viết bỏ được bài chưa duyệt', b.post(P + '/bo', id=k)[0] == 200 and ql.get(P + '/mot', id=k)[0] == 404)
    n = b.post(P, **O)[1]['id']
    duyet(n, ql)
    ql.post('nhan_vien/luu', id=B, active=False, giao_cho=A)
    ok('người nhận nghỉ thì việc đổi chuyển cho người thay', t.sql('SELECT doi_id FROM dv_bh WHERE id=?', n)[0][0] == A, t.sql('SELECT doi_id FROM dv_bh WHERE id=?', n))
    ko('lọc lạ bị chặn', ql.get(P, loc='x'), 400)


kiem.dich_vu = kiem.chep = True
kiem.sua_khai = sua_khai
kiem.vai = 'nv'
