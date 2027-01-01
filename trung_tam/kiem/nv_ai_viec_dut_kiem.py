"""Kiểm việc giao nhân sự AI khi có trục trặc: chữ dự án trả về phải lọc, đứt mạng hay đổi ý giữa lúc mở không ra hai lượt, khôi phục bản sao lưu không tự chạy lại việc cũ.
Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_viec_dut_kiem.py"""
import contextlib
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402
from nv_ai_viec_khung import DA, dung  # noqa: E402

from trung_tam import du_an, nen, yc_duyet as Y, yc_sua, yc_tl_ghi as TL, yc_tro_ly as V  # noqa: E402

with May(0) as m:
    k_ = dung(m)
    kt, c, gia, so, tt, noi, chu_de, moc, duyet, DU, Q, ket = (k_[t] for t in 'kt c gia so tt noi chu_de moc duyet DU Q ket'.split())

    # ---------- Chữ dự án trả về ----------
    KHOA = 'sk-ant-' + 'abcdefgh12345678'
    BAN = f'<@all> gọi 0912345678, thư a.b@gmail.com, khóa {KHOA}'
    gl, _, yl = noi(Q, DU)
    duyet(yl)
    V.mot_luot()
    t = moc()
    for s in ({'tt': 'loi', 'ly': BAN}, {'tt': 'cho_duyet', 'buoc': BAN}, {'tt': 'dung', 'ly': {'x': 1}}):
        gia.tt[f'yc-{yl}'] = s
        V.hoi()
    o_cu, gia.o = gia.o, [{'ma': 'la', 'ten': 'Ô lạ ' + BAN, 'bat_buoc': True}]
    gh, _, _ = noi(Q, 'Viết bài mới về nhân sự')
    gia.o, goi_cu = o_cu, du_an.goi

    def goi_loi(*a, **k):
        raise nen.Loi(BAN, 400)
    du_an.goi = goi_loi
    ge, _, ye = noi(Q, DU)
    duyet(ye)
    V.mot_luot()
    du_an.goi = goi_cu
    chu = repr(chu_de(gl, t) + chu_de(gh) + chu_de(ge)) + repr([tuple(r) for r in c.execute('SELECT * FROM yc_tro_ly')])
    kt('lý do, tên bước, tên ô, câu lỗi của dự án: bỏ mã nhắc tên, che số, email, khóa', len(chu_de(gl, t)) == 3 and 'Ô lạ' in chu and not [x for x in ('<@all>', '0912345678', 'a.b@gmail', KHOA) if x in chu], chu[:600])

    # ---------- Đứt mạng, đổi ý giữa lúc mở ----------
    gd, _, y11 = noi(Q, DU)
    duyet(y11)
    gia.che = 'dut'
    V.mot_luot()
    try:
        yc_sua.sua(Q, y11, DU + '\nGhi chú: thêm', 3)
        kt('đã gửi mà chưa rõ kết quả: khóa sửa đề', False)
    except nen.Loi as e:
        kt('đã gửi mà chưa rõ kết quả: khóa sửa đề, nói cách gỡ', 'Chưa rõ dự án đã nhận chưa' in e.msg and 'xóa rồi tạo việc mới' in e.msg, e.msg)
    c.execute("UPDATE yc_tro_ly SET thu_luc=''")
    gia.goi_ds.clear()
    V.mo()
    kt('thử lại: hỏi dự án trước, đã có thì không gửi nữa', [x[1] for x in gia.goi_ds if f'yc-{y11}' in str(x[3])] == ['GET'] and tt(y11) == 'gui', gia.goi_ds)
    gd, _, y12 = noi(Q, DU)
    duyet(y12)
    gia.che = 'dut'
    V.mot_luot()
    duyet(y12, 'tam')
    V.mot_luot()
    V.mot_luot()
    bao = lambda i: so("SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id=1 AND tieu LIKE ?", f'YC-{i} vẫn đang chạy%')  # noqa: E731
    kt('đứt mạng rồi bỏ duyệt: báo người duyệt vào hủy đúng một lần', sum('đúng lúc bị bỏ duyệt' in x[0] for x in chu_de(gd)) == 1 and bao(y12) == 1 and tt(y12) == 'tam', chu_de(gd))
    ga, _, y14 = noi(Q, DU)
    duyet(y14)
    goi_cu = du_an.goi

    def rut(ma, mt, duong, body=None, cho=10):
        if mt == 'POST':
            duyet(y14, 'loai')
        return goi_cu(ma, mt, duong, body, cho)
    du_an.goi = rut
    V.mot_luot()
    du_an.goi = goi_cu
    kt('bị loại đúng lúc đang mở: vẫn ở Loại trừ, báo người duyệt vào hủy', tt(y14) == 'loai' and bao(y14) == 1 and 'đúng lúc bị bỏ duyệt' in chu_de(ga)[-1][0], chu_de(ga))
    _, _, y13 = noi(Q, DU)
    duyet(y13)
    gia.che = 'tat'
    c.execute("UPDATE yc_tro_ly SET da_gui='x',da=? WHERE khoa=(SELECT khoa FROM yc_muc WHERE id=?)", (DA, y13))
    duyet(y13, 'moi')
    V.mot_luot()
    gia.che = ''
    V.mot_luot()
    yc_sua.sua(Q, y13, DU + '\nGhi chú: thêm', 3)
    kt('dự án xác nhận chưa mở: mở khóa sửa đề, không báo hủy', bao(y13) == 0 and f'yc-{y13}' not in gia.luot)
    gk, _, y15 = noi(Q, DU)
    duyet(y15)
    gia.che = 'dut'
    V.mot_luot()
    gia.che = 'tat'
    for _ in range(5):
        c.execute("UPDATE yc_tro_ly SET thu_luc=''")
        V.mot_luot()
    kt('đứt mạng rồi dự án tắt lâu: báo một lần là chưa rõ, kèm cách gỡ', sum('Chưa rõ dự án đã nhận chưa' in x[0] for x in chu_de(gk)) == 1, chu_de(gk))
    gia.che = ''
    c.execute("UPDATE yc_tro_ly SET thu_luc=''")
    V.mot_luot()

    # ---------- Khôi phục bản sao lưu ----------
    _, _, y16 = noi(Q, DU)
    duyet(y16)
    _, _, y17 = noi(Q, DU)
    duyet(y17)
    c.execute('UPDATE yc_tro_ly SET bam=1 WHERE khoa=(SELECT khoa FROM yc_muc WHERE id=?)', (y17,))
    sao = os.path.join(m.tam, 'sao.db')
    with contextlib.closing(sqlite3.connect(sao)) as b:
        c.backup(b)
    V.mot_luot()
    kt('trước khi khôi phục: hai việc đã mở', {f'yc-{y16}', f'yc-{y17}'} <= set(gia.luot))
    lay_moc = lambda: so("SELECT gia_tri FROM rieng WHERE khoa='yc_tro_ly_moc'")  # noqa: E731
    with contextlib.closing(sqlite3.connect(sao)) as b:
        b.backup(c)
    cu_moc = lay_moc()
    gia.goi_ds.clear()
    Y.khoi_tao()
    V.mot_luot()
    kt('khôi phục bản cũ rồi mở máy: mốc dời về lúc này, việc duyệt từ trước và việc đã bấm đều không tự chạy lại', lay_moc() > cu_moc and not [x for x in gia.goi_ds if x[1] == 'POST'] and {y16, y17} <= TL.cho_bam(), (cu_moc, lay_moc(), TL.cho_bam()))
    moi_moc = lay_moc()
    time.sleep(1.1)
    Y.khoi_tao()
    V.mot_luot()
    Y.khoi_tao()
    kt('mở máy lại sau khi khôi phục: mốc giữ nguyên', lay_moc() == moi_moc)
    duyet(y16)
    V.mot_luot()
    kt('sau khôi phục, duyệt lại thì chạy', tt(y16) == 'gui' and tt(y17) == 'hang')
    os.remove(os.path.join(m.tam, 'trung-tam', 'yc-tro-ly-dau.json')) if os.path.exists(os.path.join(m.tam, 'trung-tam', 'yc-tro-ly-dau.json')) else None
    Y.khoi_tao()
    kt('chép dữ liệu sang máy khác, không có dấu: cũng coi là vừa khôi phục', lay_moc() > moi_moc)
    _, r, yn = noi(Q, 'x' * 1800)
    kt('lời giao quá dài: nói rõ, không cắt lén', yn is None and ('quá' in r or 'ô' in r), r)
    ket()
