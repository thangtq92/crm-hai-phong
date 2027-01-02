"""Khách chỉ thấy đúng bản mà người chia đã xem: chia hợp đồng, điều khoản, hồ sơ phải kèm dấu bản đang mở; hồ sơ đang chia ai sửa cũng về nội bộ; bản tuần cũ có chữ của tháng chưa duyệt thì phải xác nhận. Dữ liệu ở đây là dựng để thử."""
import json

from kiem.dich_vu import ng, sua_khai
from kiem.dv_duyet_luat import _chia, _dung_hd, _sua, _tin


def kiem(t):
    for phan in (_tuan_nhap_cu, _dau_ban, _ho_so):
        phan(t)


def _tuan_nhap_cu(t):
    """Bản tuần soạn từ trước luật mới, trong đó đã có chữ của bản tháng chưa duyệt."""
    ok, ql = t.ok, t.ql
    from crm import core, dv_bct as R
    tu = core.cong_ngay(R._tuan(ng(0)), -70)
    thang, luc = R.thang_cua(tu), core.bay_gio()
    nd = json.dumps({f'xong_{tu}': 'Chữ tháng soạn dở', f'bai_{tu}': 'Bài tháng soạn dở'}, ensure_ascii=False)
    t.sql('INSERT INTO dv_bct(tuan,nd,lay_ngay,tt,tay,created,updated) VALUES(?,?,?,0,?,?,?)', thang, nd, ng(0), '[]', luc, luc)
    ql.post('dv/bct/soan', ngay=tu)
    bc = lambda: ql.get('dv/bct', ngay=tu)[1]['bc']  # noqa: E731
    dat = lambda **k: t.sql('UPDATE dv_bct SET nd=? WHERE tuan=?', json.dumps(bc()['nd'] | k, ensure_ascii=False), tu)  # noqa: E731
    buoc = lambda viec, **k: ql.post('dv/bct/buoc', id=bc()['id'], so=bc()['so'], viec=viec, **k)  # noqa: E731
    dat(xong='Chữ tháng soạn dở', bai='Bài tháng soạn dở')
    c = str(bc()['canh'])
    ok('bản tuần cũ đang có chữ của bản tháng chưa duyệt: nhắc đúng hai mục', 'chưa duyệt' in c and 'Đã xong trong tuần' in c and 'Bài đã đăng' in c, c)
    dat(bai='')
    c = str(bc()['canh'])
    ok('một mục có chữ, một mục trống: nhắc riêng từng mục', 'Đã xong trong tuần' in c and 'Bài đã đăng' not in c and 'không tự điền' in c, c)
    dat(bai='Bài tháng soạn dở')
    buoc('gui')
    r = buoc('duyet')
    ok('chưa xác nhận thì không duyệt được', r[0] == 409 and 'chưa duyệt' in r[1]['loi'] and bc()['tt'] == 1, r)
    ok('xác nhận rồi thì duyệt được, lịch sử giữ lời nhắc', buoc('duyet', da_xem=True)[0] == 200 and bc()['tt'] == 2 and 'chưa duyệt' in str(ql.get('dv/bct', ngay=tu)[1]['lich_su'][0]))
    t.sql('UPDATE dv_bct SET tt=0 WHERE tuan=?', tu)
    dat(xong=R.TRONG['xong'], bai=R.TRONG['bai'])
    ok('mục chỉ có câu báo chưa có gì thì không nhắc', 'đang có chữ' not in str(bc()['canh']), bc()['canh'])
    dat(xong='Chữ tháng soạn dở', bai='Bài tháng soạn dở')
    t.sql('UPDATE dv_bct SET tt=2 WHERE tuan=?', thang)
    ok('bản tháng đã duyệt thì hết nhắc', 'báo cáo tháng' not in str(bc()['canh']).lower(), bc()['canh'])


def _dau_ban(t):
    """Người chia mở mục, người khác sửa xen giữa, rồi mới bấm chia."""
    ok, ql = t.ok, t.ql
    t.sql("UPDATE users SET role='cmo' WHERE id=?", t.id1)
    hd, dk, _ = _dung_hd(t, 'Xen giữa')
    lay = lambda loai, i: ql.get(f'dv/{loai}/mot', id=i)[1]  # noqa: E731
    for loai, i, doi in (('hd', hd, dict(ten='Xen giữa, tên mới')), ('dk', dk, dict(nd='Chưa ai đọc'))):
        _chia(ql, loai, i, False)
        cu = lay(loai, i).get('dau_ban')
        _sua(t.s1, loai, i, **doi)
        r = _chia(ql, loai, i, dau_ban=cu)
        ok(f'{loai}: có người sửa sau lúc mở thì 409, khách chưa thấy', r[0] == 409 and lay(loai, i)['chia'] == 0, r)
        for sai in (None, '', str(lay(loai, i).get('dau_ban')), True, [1], 10**30):
            r = _chia(ql, loai, i, dau_ban=sai)
            ok(f'{loai}: dấu bản thiếu hoặc sai kiểu {str(sai)[:12]!r} thì không chia', r[0] == 409 and lay(loai, i)['chia'] == 0, r)
        r = _chia(ql, loai, i)
        ok(f'{loai}: tải lại rồi bấm thì chia được', r[0] == 200 and lay(loai, i)['chia'] == 1, r)
        ok(f'{loai}: gỡ chia không cần dấu bản', ql.post('dv/hd/chia', loai=loai, id=i, chia=False)[0] == 200 and lay(loai, i)['chia'] == 0)
        d = lay(loai, i).get('dau_ban')
        t.s1.post(f'dv/{loai}/loi', id=i, nd='Ghi chú trong nhà')
        ok(f'{loai}: có thêm ghi chú trao đổi thì dấu bản không đổi', d == lay(loai, i).get('dau_ban') and _chia(ql, loai, i, dau_ban=d)[0] == 200)
    _chia(ql, 'hd', hd, False)
    cu = lay('hd', hd).get('dau_ban')
    _sua(ql, 'hd', hd, tien=7_000_000)
    ok('giá trị đổi trong cùng một giây cũng bị bắt', _chia(ql, 'hd', hd, dau_ban=cu)[0] == 409)
    ok('người không xem được tiền cũng nhận dấu bản, dấu không chứa số tiền', isinstance(t.s1.get('dv/hd/mot', id=hd)[1].get('dau_ban'), int) and 'tien' not in t.s1.get('dv/hd/mot', id=hd)[1])


def _ho_so(t):
    """Hồ sơ đang chia: ai sửa cũng về nội bộ, chia lại kèm số bản, chuông nói đúng việc phải làm."""
    ok, ql, A = t.ok, t.ql, t.id1
    t.sql("UPDATE users SET role='cmo',active=1 WHERE id=?", A)
    t.sql("UPDATE users SET role='dieu_phoi',active=1 WHERE id=?", t.id2)
    phan = lambda: ql.get('dv/mc/mot', id='quy_trinh')[1]  # noqa: E731
    chot = lambda m: m.post('dv/mc/chot', id='quy_trinh', pb=phan()['pb'], nguon='Họp thử')  # noqa: E731
    dong = lambda: next((v for v in _tin(t)[0] if 'quy_trinh' in v['duong']), {})  # noqa: E731
    ql.post('dv/mc', id='quy_trinh', nd='Bản một')
    chot(t.s1)
    _chia(ql, 'mc', 'quy_trinh')
    ql.post('dv/mc', id='quy_trinh', nd='Bản một', nguon=phan()['nguon'], giu_id=A, pb=1)
    ok('chỉ đổi người giữ thì vẫn chia', phan()['chia'] == 1 and phan()['tt'] == 2, phan())
    r = ql.post('dv/mc', id='quy_trinh', nd='Bản hai', nguon='Họp thử', pb=1, ly_do='Khách đổi cách bán')
    ok('người có quyền chia tự sửa cũng về nội bộ, lịch sử ghi rõ', r[0] == 200 and phan()['chia'] == 0 and 'tự về nội bộ' in str(phan()['lich_su'][:2]), (r, phan()['chia']))
    v = dong()
    ok('chưa chốt: chuông nói cần chốt trước, dùng đúng chữ trên nút', 'chốt' in v.get('tieu', '') and 'bấm Chốt' in v['nd'] and 'Cho khách thấy' in v['nd'] and 'Cho khách xem' not in v['nd'], v)
    chot(t.s1)
    w = dong()
    ok('chốt rồi: chuông đổi sang chờ chia lại và báo lại một lần, vẫn một dòng', 'chia lại' in w.get('tieu', '') and 'Chốt' not in w['nd'] and 'Cho khách thấy' in w['nd'] and w['khoa'] == v.get('khoa') and w['ids'] != v.get('ids'), w)
    ok('chốt lại thì khách chưa tự thấy, phải có người chia', phan()['tt'] == 2 and phan()['chia'] == 0, phan()['chia'])
    cu = phan()['pb']
    t.s1.post('dv/mc', id='quy_trinh', nd='Bản ba chưa ai đọc', nguon='Họp thử', pb=cu, ly_do='Khách đổi cách bán')
    for sai in (cu, None, '', str(phan()['pb']), True):
        r = _chia(ql, 'mc', 'quy_trinh', pb=sai)
        ok(f'hồ sơ: số bản cũ, thiếu hoặc sai kiểu {sai!r} thì 409, khách chưa thấy', r[0] == 409 and phan()['chia'] == 0, r)
    ok('hồ sơ: tải lại rồi bấm thì chia được, gỡ thì không cần số bản', _chia(ql, 'mc', 'quy_trinh')[0] == 200 and phan()['chia'] == 1 and ql.post('dv/hs/chia', loai='mc', id='quy_trinh', chia=0)[0] == 200 and phan()['chia'] == 0)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
