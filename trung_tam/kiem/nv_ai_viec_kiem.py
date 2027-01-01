"""Kiểm việc giao cho nhân sự AI Marketing, Media, Quảng cáo chạy ở dự án (E1.1 tới E1.5): hỏi đủ ô, duyệt thì đúng một lượt đúng người, không lọt sang đội phần mềm, thiếu quyền thì không mở, đạt thì sang Đã xong.
Việc duyệt từ trước và bấm mở ở nv_ai_viec_cu_kiem.py; đứt mạng, khôi phục bản sao lưu ở nv_ai_viec_dut_kiem.py. Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_viec_kiem.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402
from nv_ai_viec_khung import DA, dung  # noqa: E402

from trung_tam import lo_trinh, nen, nv_ai_ca as CA, nv_ai_nghe as NG, phong_claude, yc_duyet as Y, yc_giao_doi as GD, yc_sua, yc_tro_ly as V, yc_tu_giao as TG, yc_tu_xa as TX  # noqa: E402

with May(0) as m:
    k_ = dung(m)
    kt, c, gia, so, tt, noi, chu_de, moc, duyet, DU, Q, A, B, C, ket = (k_[t] for t in 'kt c gia so tt noi chu_de moc duyet DU Q A B C ket'.split())

    # ---------- Hỏi ô trước khi ghi ----------
    n = so('SELECT COUNT(*) FROM yc_muc')
    g, r, y = noi(Q, 'Viết bài giới thiệu phần mềm kho')
    kt('thiếu hai ô: hỏi đúng tên ô, chưa ghi gì', 'Chủ đề bài' in r and 'Kênh đăng' in r and 'Ghi chú' not in r and y is None and so('SELECT COUNT(*) FROM yc_muc') == n, r)
    NG.nghe(g)
    kt('đọc lại tin: không hỏi hai lần', len(chu_de(g)) == 1)
    _, r, y = noi(Q, 'kenh dang: Facebook', g)
    kt('bổ sung một ô, viết không dấu: còn hỏi ô còn lại', 'Chủ đề bài' in r and '- Kênh' not in r and y is None, r)
    _, r, y = noi(Q, 'quản lý kho', g)
    kt('còn một ô, trả lời thẳng: ghi thành yêu cầu, nói rõ dự án', y and f'YC-{y}' in r and 'dự án Công ty nhà' in r, r)
    kt('yêu cầu có đủ lời giao và các ô', all(s in so('SELECT hoi FROM yc_muc WHERE id=?', y) for s in ('Viết bài giới thiệu', 'kenh dang: Facebook', 'Chủ đề bài: quản lý kho')))
    g2, r, _ = noi(Q, 'Viết bài khác về sản xuất')
    _, r, _ = noi(Q, 'bỏ', g2)
    kt('bảo bỏ thì bỏ, không ghi', 'bỏ việc này' in r, r)
    _, r, y2 = noi(Q, 'Viết bài thứ ba về nhân sự', g2)
    kt('sau khi bỏ: lời cũ không dính vào việc mới', y2 is None and 'Chủ đề bài' in r, r)

    # ---------- E1.4: chưa duyệt, thiếu quyền ----------
    V.mot_luot()
    kt('E1.4 chưa duyệt: không có lượt', not gia.luot)
    _, r, yb = noi(B, DU)
    kt('E1.4 người giao thiếu quyền ở dự án: nói rõ, không ghi, không mở', yb is None and 'chưa có quyền' in r and not gia.luot, r)

    # ---------- E1.1, E1.2 ----------
    duyet(y)
    gia.che = 'dut'  # dự án đã mở lượt rồi mới đứt mạng
    t = moc()
    V.mot_luot()
    kt('E1.2 đứt mạng sau khi dự án ghi: chưa coi là đã mở, chưa báo ồn', len(gia.luot) == 1 and tt(y) == 'hang' and not chu_de(g, t))
    V.mot_luot()
    kt('hẹn giờ thử lại, không gọi dồn', tt(y) == 'hang')
    c.execute("UPDATE yc_tro_ly SET thu_luc=''")
    V.mot_luot()
    V.mot_luot()
    b = gia.luot[f'yc-{y}']['b']
    kt('E1.1 đúng một lượt, đúng vai, đúng người đứng tên, đủ ô', len(gia.luot) == 1 and (b['skill'], b['nguoi_id'], b['o'], b['chuoi']) == ('mkt-website', 501, {'chu_de': 'quản lý kho', 'kenh': 'Facebook'}, False), b)
    kt('đề bài không kèm dòng CRM tự thêm', b['de'] == 'Viết bài giới thiệu phần mềm kho', b['de'])
    r = chu_de(g, t)
    kt('E1.1 chủ đề có đúng một tin báo kèm link dự án', len(r) == 1 and 'đã mở ở dự án Công ty nhà' in r[0][0] and f'/{DA}/#tro-ly-cm?id=70' in r[0][1], r)
    kt('yêu cầu sang Đã giao, có dấu trong lịch sử', tt(y) == 'gui' and so("SELECT COUNT(*) FROM yc_ls WHERE den='gui' AND khoa=(SELECT khoa FROM yc_muc WHERE id=?)", y) == 1)
    duyet(y, 'tam')
    duyet(y)
    V.mot_luot()
    kt('E1.2 duyệt lại việc đã mở: vẫn một lượt, về Đã giao', len(gia.luot) == 1 and tt(y) == 'gui')
    try:
        yc_sua.sua(Q, y, 'Câu khác hẳn', 3)
        kt('việc đã mở thì không sửa đề ở đây', False)
    except nen.Loi as e:
        kt('việc đã mở thì không sửa đề ở đây', 'dự án' in e.msg and tt(y) == 'gui', e.msg)
    NG.theo_doi()
    kt('không báo chồng tin "đội đã nhận"', not [x for x in chu_de(g, t) if 'đội' in x[0]], chu_de(g, t))

    # ---------- E1.3: không lọt sang đội phần mềm ----------
    cn = yc_sua.them(Q, 'Sửa nút lưu ở màn đơn', 1, 'hang', tieu='Sửa nút lưu', loai='sua')['id']
    _, r, yh = noi(A, DU + '\nGhi chú: gấp')
    duyet(yh)
    c.execute('UPDATE yc_muc SET uu=1 WHERE id=?', (yh,))
    xa = {r['id'] for r in TX._dang_lam()}
    kt('E1.3 đường đọc của đội: có việc đội phần mềm, không có việc của dự án', cn in xa and not {y, yh} & xa, xa)
    for ten, f in (('Giao cho đội', lambda: GD._viec([cn, yh])), ('chép lệnh', lambda: Y.gui({'id': Q, 'ten': 'x'}, [yh]))):
        try:
            f()
            kt(f'E1.3 {ten}: chặn', False)
        except nen.Loi as e:
            kt(f'E1.3 {ten}: chặn, nói rõ', f'YC-{yh}' in e.msg and f'YC-{cn}' not in e.msg, e.msg)
    lo = {v['ma'] for v in lo_trinh._mo()}
    kt('E1.3 hàng chờ tự giao: chỉ có việc đội phần mềm', f'YC-{cn}' in lo and not {f'YC-{y}', f'YC-{yh}'} & lo, lo)
    kt('E1.3 tự giao không chọn', yh not in {r['id'] for r in TG.cho_giao()})
    kt('việc Gấp, việc trực của đội phần mềm không đếm', phong_claude.viec_gap() & {f'YC-{yh}', f'YC-{cn}'} == {f'YC-{cn}'} and next(v for v in CA._cn() if v['khoa'] == 'yc:hang')['so'] == 1)
    d = Y.danh_sach('hang', 1, 20)
    kt('màn Duyệt việc: dòng có chỗ làm, việc khác không', {r['id']: r['tl'] and r['tl']['da'] for r in d['ds']} == {cn: None, yh: 'Công ty nhà'}, d['ds'])
    kt('ngăn Đã giao: không mời chép lệnh lại', y not in Y.danh_sach('gui', 1, 20)['chep'])
    from trung_tam import pl_ban_do_so as BD
    kt('bản đồ 5D có đường Trung tâm sang dự án', {(r['tu'], r['den'], r['muc']) for r in BD.giao_da()[1]} == {('tt', f'da:{DA}', 'tot')}, BD.giao_da())
    V.mot_luot()
    kt('nhân viên giao: lượt đứng tên chính họ', gia.luot[f'yc-{yh}']['b']['nguoi_id'] == 502)

    # ---------- Chọn dự án, người đứng tên, Leader ----------
    g3, r, y3 = noi(A, 'Viết bài cho xưởng gỗ về tủ bếp\nChủ đề bài: tủ bếp\nKênh đăng: web')
    duyet(y3)
    V.mot_luot()
    kt('gọi tên dự án mình có hồ sơ thì chạy ở đó', 'Xưởng Gỗ' in r and [x[0] for x in gia.goi_ds if x[1] == 'POST'][-1] == 'xuong-go')
    _, r, y4 = noi(Q, 'Viết bài cho xưởng gỗ về cửa\nChủ đề bài: cửa\nKênh đăng: web')
    kt('không có hồ sơ ở dự án gọi tên: về dự án nhà, nói rõ', 'Công ty nhà' in r, r)
    _, r, y5 = noi(C, 'Lên kế hoạch tháng này cho phần mềm kho\nChủ đề bài: kho\nKênh đăng: web', agent='mkt-truong')
    duyet(y5)
    V.mot_luot()
    b = gia.luot[f'yc-{y5}']['b']
    kt('người giao chưa có hồ sơ: người duyệt đứng tên; nhắc Leader thì chạy chuỗi', (b['nguoi_id'], b['chuoi'], b['skill']) == (501, True, 'mkt-truong'), b)
    c.execute('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=?', (Q,))
    g6, _, y6 = noi(C, DU)
    duyet(y6)
    V.mot_luot()
    V.mot_luot()
    kt('cả hai chưa có hồ sơ: không mở, nói rõ đúng một lần', f'yc-{y6}' not in gia.luot and sum('chưa có hồ sơ' in x[0] for x in chu_de(g6)) == 1, chu_de(g6))
    c.execute('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=?', (Q,))
    c.execute("UPDATE yc_tro_ly SET thu_luc=''")
    V.mot_luot()
    kt('thêm hồ sơ xong: tự mở, không phải duyệt lại', f'yc-{y6}' in gia.luot and tt(y6) == 'gui')

    # ---------- Dự án bản cũ, tắt, thiếu vai, mất quyền giữa chừng ----------
    for che, cau in (('cu', 'bản cũ'), ('thieu-vai', 'chưa có vai'), ('tat', 'đang tắt')):
        gia.che = che
        gx, r, yx = noi(Q, DU)
        kt(f'dự án {che}: vẫn ghi yêu cầu, nói trước vướng gì', yx and cau in r, r)
        duyet(yx)
        for _ in range(4):
            V.mot_luot()
            c.execute("UPDATE yc_tro_ly SET thu_luc=''")
        kt(f'dự án {che}: không mở, báo lý do đúng một lần', f'yc-{yx}' not in gia.luot and tt(yx) == 'hang' and sum(cau in x[0] and 'chưa mở được' in x[0] for x in chu_de(gx)) == 1, chu_de(gx))
        gia.che = ''
        c.execute("UPDATE yc_tro_ly SET thu_luc=''")
        V.mot_luot()
        kt(f'dự án {che} sửa xong: tự mở một lượt', f'yc-{yx}' in gia.luot and tt(yx) == 'gui')
    _, _, y7 = noi(A, DU)
    gia.quyen = {501}
    duyet(y7)
    V.mot_luot()
    kt('E1.4 mất quyền trước lúc mở: không mượn quyền người duyệt', f'yc-{y7}' not in gia.luot and tt(y7) == 'hang')
    gia.quyen = {501, 502}
    _, _, y8 = noi(Q, DU)
    yc_sua.sua(Q, y8, 'Viết bài\nKênh đăng: web', 3)
    duyet(y8)
    V.mot_luot()
    kt('người duyệt sửa mất ô bắt buộc: không mở, nêu tên ô', f'yc-{y8}' not in gia.luot and 'Chủ đề bài' in so('SELECT ly FROM yc_tro_ly WHERE khoa=(SELECT khoa FROM yc_muc WHERE id=?)', y8))

    # ---------- E1.5: theo dõi, xong ----------
    k = f'yc-{y}'
    t = moc()
    for s in ({'tt': 'cho_duyet', 'buoc': 'Viết bài'}, {'tt': 'loi', 'ly': 'AI báo bận'}, {'tt': 'lạ'}, {'tt': 'dat', 'duong': 'https://la.vn'}):
        gia.tt[k] = s
        V.mot_luot()
        V.mot_luot()
    r = [x for x in chu_de(g, t)]
    kt('E1.5 mỗi mốc một tin: chờ duyệt, vướng, xong; lý do chỉ xem ở dự án', len(r) == 3 and 'chờ duyệt' in r[0][0] and 'xem lý do' in r[1][0] and 'AI báo bận' not in r[1][0] and 'đã xong' in r[2][0], r)
    kt('đường dẫn lạ dự án trả về không được đưa vào tin', all('la.vn' not in x[1] for x in r))
    kt('E1.5 yêu cầu sang Đã xong', y in Y._da_xong() and y in {x['id'] for x in Y.danh_sach('xong', 1, 20)['ds']})
    NG.theo_doi()
    V.mot_luot()
    kt('E1.5 xong rồi không nhắc thêm', len(chu_de(g, t)) == 3 and so("SELECT tt FROM ai_ca WHERE khoa=?", f'yc:{y}') == 'xong')
    gia.goi_ds.clear()
    V.hoi()
    kt('việc đã xong không hỏi lại; hỏi gộp theo dự án', len(gia.goi_ds) == 2 and all(k not in x[3]['ma_gui'].split(',') for x in gia.goi_ds), gia.goi_ds)

    # ---------- Loại, xóa, việc cũ ----------
    duyet(yh, 'loai')
    t = moc()
    gia.tt[f'yc-{yh}'] = {'tt': 'dat'}
    V.mot_luot()
    NG.theo_doi()
    kt('loại việc đang chạy: thôi theo dõi, nhắc hủy lượt ở dự án', so('SELECT COUNT(*) FROM tc_tin WHERE id>? AND nd LIKE ?', t, f'YC-{yh} không làm nữa%hủy lượt.') == 1 and yh not in Y._da_xong())
    _, _, y9 = noi(Q, DU)
    yc_sua.xoa(Q, [y9])
    _, _, y10 = noi(Q, DU)
    kt('xóa việc của dự án: số YC không dùng lại', y10 != y9)
    ket()
