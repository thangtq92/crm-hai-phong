"""Kinh doanh Vinalift: người nghỉ thì việc được chuyển hoặc được nhắc chia lại, hạn nộp và hiệu lực báo giá tính đúng, số khách đủ chín không bị cắt. Dữ liệu bịa, kho tạm.
Chạy: python -X utf8 -B du_an/vinalift/kiem/kiem_nghi_han.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_kinh_doanh import Nhom, bi_chan, dung, ng, them_nguoi  # noqa: E402


def nghi_han(t):
    """Người nghỉ thì cơ hội, phiếu, yêu cầu tài liệu, bằng chứng sang người nhận; hạn nộp, hiệu lực báo giá; số khách đủ chín không bị cắt."""
    ok = t.ok
    ch = lambda ten, **k: t.tp.post('dv/kd/ch', abm_id=t.kh2, ten=ten, **k)[1]['id']  # noqa: E731
    di, nhan = them_nguoi(t, 'sapnghi', 'kinh_doanh'), them_nguoi(t, 'nguoinhan', 'kinh_doanh')
    mo, hoan, thua = (ch(f'Cơ hội {n}', lam_id=di.id) for n in ('mở', 'hoãn', 'thua'))
    t.sql('UPDATE vl_ch SET buoc=6 WHERE id=?', hoan)
    t.sql('UPDATE vl_ch SET buoc=5 WHERE id=?', thua)
    k = t.ql.post('dv/abm', ten='Khách bàn giao', lam_id=t.id1)[1]['id']
    g = t.mkt.post('dv/kd/giao', abm_id=k, ten='Cẩu bàn giao', tom_tat='Khách cần cẩu trục cho xưởng', den_id=di.id)[1]['id']
    y = t.tp.post('dv/kd/yc', ch_id=mo, loai='case', nd='Dự án tương tự', lam_id=di.id)[1]['id']
    bc = t.tp.post('dv/kd/bc', loai='chung_chi', ten='Chứng chỉ của người nghỉ', giu_id=di.id)[1]['id']
    giu = lambda: [t.sql(f'SELECT {c} FROM {b} WHERE id=?', i)[0][0] for b, c, i in (('vl_ch', 'lam_id', mo), ('vl_ch', 'lam_id', hoan), ('vl_giao', 'den_id', g), ('vl_yc', 'lam_id', y), ('vl_bc', 'giu_id', bc), ('vl_ch', 'lam_id', thua))]  # noqa: E731
    nghi = lambda m, **k: t.ql.post('nhan_vien/luu', id=m.id, name='Đã nghỉ', username=f'nghi{m.id}', role='kinh_doanh', active=False, **k)  # noqa: E731
    ok('cho nghỉ, chọn người nhận', nghi(di, giao_cho=nhan.id)[0] == 200)
    ok('việc còn dở sang người nhận, cơ hội đã Thua giữ tên cũ', giu() == [nhan.id] * 5 + [di.id], (giu(), di.id, nhan.id))
    viec = lambda m: {(v['loai'], v['nd']) for v in m.get('dv/kd/luong')[1]['viec']}  # noqa: E731
    ok('người nhận thấy phiếu trong việc chờ', ('Nhận bàn giao', 'Cẩu bàn giao') in viec(nhan), viec(nhan))
    t.sql('UPDATE vl_ch SET lam_id=? WHERE id=?', di.id, hoan)
    t.sql('UPDATE vl_ch SET buoc=0 WHERE id=?', hoan)  # dữ liệu cũ: còn đứng tên người đã nghỉ
    ok('cơ hội còn đứng tên người đã nghỉ thì nhắc cấp quản lý chia, người bán không thấy', ('Chia người phụ trách', 'Cơ hội hoãn') in viec(t.tp) and not any(v[0] == 'Chia người phụ trách' for v in viec(t.b2)), viec(t.tp))
    nghi(nhan)
    ok('không chọn người nhận thì để trống', giu()[0] is None and giu()[2] is None and giu()[3] is None, giu())
    ok('và cấp quản lý được nhắc đủ phiếu, cơ hội, tài liệu', {('Chia người nhận', 'Cẩu bàn giao'), ('Chia người phụ trách', 'Cơ hội mở'), ('Chưa ai làm dự án đã làm', 'Dự án tương tự')} <= viec(t.tp), viec(t.tp))

    # Người nhận còn làm việc nhưng vai trò không mở được màn Kinh doanh: việc nằm ở người không thấy, cấp quản lý phải được nhắc
    kin = them_nguoi(t, 'khongmo', 'kinh_doanh')
    t.sql("INSERT INTO vai_tro(id,ten,mo_ta,quyen) SELECT 'kin','Không mở Kinh doanh','',REPLACE(quyen,'\"kinh-doanh\"','\"x\"') FROM vai_tro WHERE id='nv'") if not t.sql("SELECT 1 FROM vai_tro WHERE id='kin'") else None
    t.sql("UPDATE users SET role='kin' WHERE id=?", kin.id)
    ok('người này không mở được màn Kinh doanh', kin.get('dv/kd/luong')[0] == 403, kin.get('dv/kd/luong'))
    for b, c, i in (('vl_giao', 'den_id', g), ('vl_ch', 'lam_id', mo), ('vl_yc', 'lam_id', y), ('vl_bc', 'giu_id', bc)):
        t.sql(f'UPDATE {b} SET {c}=? WHERE id=?', kin.id, i)
    t.sql('UPDATE vl_bc SET tt=0,han=? WHERE id=?', ng(1), bc)
    can = {('Chia người nhận', 'Cẩu bàn giao'), ('Chia người phụ trách', 'Cơ hội mở'), ('Chưa ai làm dự án đã làm', 'Dự án tương tự')}
    ok('người nhận không mở được màn thì cấp quản lý được nhắc chia lại', can <= viec(t.tp) and any(v[0] == 'Chốt bằng chứng' for v in viec(t.tp)), viec(t.tp))
    ok('người bán khác không bị nhắc', not can & viec(t.b2), viec(t.b2))
    ok('lọc Chưa có người ra cơ hội đó', mo in [r['id'] for r in t.tp.get('dv/kd/ch', ai='-', moi_trang=100)[1]['ds']])
    t.sql("UPDATE users SET role='kinh_doanh' WHERE id=?", kin.id)
    ok('được cấp quyền mở màn thì người đó tự thấy, quản lý thôi bị nhắc', not can & viec(t.tp) and ('Nhận bàn giao', 'Cẩu bàn giao') in viec(kin), (viec(t.tp), viec(kin)))

    h = ch('Cơ hội có hạn', lam_id=t.b1.id, han_nop=ng(-5))
    xem = lambda: t.tp.get('dv/kd/ch/mot', id=h)[1]  # noqa: E731
    o_nop = lambda: h in [r['id'] for r in t.tp.get('dv/kd/ch', tt='nop', moi_trang=100)[1]['ds']]  # noqa: E731
    ok('chưa gửi báo giá mà quá hạn nộp: báo đỏ, có trong ô Hạn nộp', o_nop() and any('Quá hạn nộp' in c['t'] for c in xem()['canh']))
    for ban, ngay in ((1, -6), (2, -1)):
        t.sql("INSERT INTO vl_bg(ch_id,ban,gia,tien_te,ngay,tt,gui_ngay,created,updated) VALUES(?,?,1000,'VND',?,3,?,?,?)", h, ban, ng(ngay), ng(ngay), ng(ngay), ng(ngay))
    ok('đã gửi trước hạn rồi gửi thêm bản mới: cảnh báo và ô Hạn nộp cùng thôi báo', not o_nop() and not any('hạn nộp' in c['t'] for c in xem()['canh']), xem()['canh'])
    t.sql('UPDATE vl_bg SET gui_ngay=? WHERE ch_id=? AND ban=1', ng(-4), h)
    ok('mọi bản đều gửi sau hạn thì cả hai cùng báo', o_nop() and any('Quá hạn nộp' in c['t'] for c in xem()['canh']))

    def duyet(hieu_luc):
        i = t.b1.post('dv/kd/bg', ch_id=h, gia='1.000.000', tien_te='VND', ngay=ng(-9), hieu_luc=hieu_luc)[1].get('id')
        ok('lập và duyệt được báo giá', t.tp.post('dv/kd/bg/buoc', id=i, viec='duyet')[0] == 200, i)
        return i
    cu, con = duyet(ng(-2)), duyet(ng(0))
    r = t.b1.post('dv/kd/bg/buoc', id=cu, viec='gui')
    ok('báo giá hết hiệu lực thì không ghi đã gửi, nói rõ cách làm', bi_chan(r, 409) and 'Lập bản mới' in r[1]['loi'] and t.sql('SELECT tt FROM vl_bg WHERE id=?', cu) == [(2,)], r)
    ok('hết hiệu lực đúng hôm nay thì vẫn gửi được', t.b1.post('dv/kd/bg/buoc', id=con, viec='gui')[0] == 200)

    dem = lambda: (int(t.tp.get('dv/kd/luong')[1]['chang'][0]['phu'].split()[0]), t.tp.get('dv/kd/giao')[1])  # noqa: E731
    truoc = dem()[0]
    t.sql("INSERT INTO dv_abm(ma,ten,hang,nhu_cau,tieu_chuan,d_qm,d_dn,d_ct,d_tc,d_ln,gd,gd_ngay,created,updated) WITH RECURSIVE n(i) AS(SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<80) SELECT 'CHIN'||i,'Khách chín '||i,'C','x','x',1,1,1,1,1,1,date('now'),datetime('now'),datetime('now') FROM n")
    t.sql("INSERT INTO dv_abm_nguoi(abm_id,ten,vai,created,updated) SELECT a.id,'Người',value,a.created,a.updated FROM dv_abm a,json_each('[\"kt\",\"da\",\"ms\"]') WHERE ma LIKE 'CHIN%'")
    t.sql("INSERT INTO dv_abm_cham(abm_id,ngay,kenh,nd,phan_hoi,created,updated) SELECT id,date('now'),'gap','x','quan_tam',created,updated FROM dv_abm WHERE ma LIKE 'CHIN%'")
    so, d = dem()
    ok('80 khách đủ chín thì Toàn cảnh đếm đủ 80, danh sách hiện 60 và ghi tổng', so - truoc == 80 and d.get('so_chin') == so and len(d['san_sang']) == 60 and d['so_san'] >= 80, (truoc, so, d.get('so_chin'), len(d['san_sang'])))


if __name__ == '__main__':
    with Nhom('vinalift_nghi_han') as t:
        dung(t)
        nghi_han(t)
    print(f'{t.dat} đạt, {len(t.hong)} hỏng')
    for h in t.hong:
        print('HỎNG', h)
    sys.exit(bool(t.hong))
