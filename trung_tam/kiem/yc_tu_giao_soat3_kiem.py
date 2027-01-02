"""Kiểm các điểm của lần soát thứ ba ở phần tự giao đội: phiên đang làm thì không mở phiên hai, giao tay phải xác nhận, dọn cả khi công tắc tắt, việc chưa rõ kết quả thì để người bấm.
Không gọi mạng. Chạy: python -X utf8 -B trung_tam/kiem/yc_tu_giao_soat3_kiem.py"""
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402
from yc_giao_khung import dung, luc  # noqa: E402

with May(0) as m:
    k_ = dung(m)
    kt, LUOT, so, c, uid, nen, Y, G, Q, T, tot, sach, them, lui, chet, nhip, dong = (k_[t] for t in 'kt LUOT so c uid nen Y G Q T tot sach them lui chet nhip dong'.split())
    from trung_tam import yc_sua
    M = T.PS.M
    tho = lambda: (c.execute("SELECT gia_tri FROM rieng WHERE khoa='yc_phien_mo'").fetchone() or [''])[0]  # noqa: E731

    def bam(ids, **b):
        """Bấm Giao trên màn. -> (mã, kết quả hoặc câu báo)."""
        try:
            return 200, G.lam(types.SimpleNamespace(user={'id': uid, 'ten_dang_nhap': 'quyetthang', 'vai_he_thong': 'chu'}, body={'viec': 'giao', 'ids': ids} | b))
        except Y.Loi as e:
            return e.code, e.msg

    def bo_do(i):
        """Gọi Claude rồi CRM tắt giữa chừng."""
        G._goi = chet
        try:
            G.giao(uid, [i])
        except KeyboardInterrupt:
            pass
        G._giu.clear()
        G._goi = tot

    # ---------- Phiên cũ đang giữ chính câu đó thì không mở phiên hai ----------
    for tieu in ('a: như cũ', 'b: sang chỗ sửa khác'):
        sach(cung=2)
        dong('lc-r')
        them(90201, 'a: một', khoa='so:lc-r')
        c.execute('UPDATE yc_muc SET tra_dau=? WHERE id=90201', (Q.dau(so['lc-r']),))
        T.mot_lan()
        nhip(90201)
        c.execute('DELETE FROM pc_luong')  # phiên còn báo nhưng không nêu luồng nào của việc này
        dong('lc-r', 'Câu khác')
        Q.soat(uid)
        c.execute('UPDATE yc_muc SET hoi=? WHERE id=90201', (tieu,))
        Q.tra(uid, 90201, Q.dau(so['lc-r']), '')
        lui()
        kt(f'đội hỏi lại, trả lời xong mà phiên cũ còn chạy ({tieu}): không mở phiên hai', T.mot_lan() == '' and LUOT == ['YC-90201'], LUOT)
        c.execute("UPDATE pc_phien SET tt='xong'")
        kt(f'phiên cũ xong rồi ({tieu}) thì giao', bool(T.mot_lan()) and len(LUOT) == 2, LUOT)

    # ---------- Giao tay khi phiên cũ còn chạy ----------
    sach(cung=1)
    them(90211, 'a: một')
    them(90212, 'b: khác')
    cu = G.giao(uid, [90211])['phien']
    nhip(90211)
    Y.dat(uid, [90211], 'hang')
    r = bam([90211, 90212])
    kt('giao tay việc có phiên cũ còn chạy: 409, nói đúng mã, kèm link phiên cũ, không gọi', r[0] == 409 and cu in r[1] and 'YC-90211' in r[1] and 'YC-90212' not in r[1] and len(LUOT) == 1, r)
    kt('bị chặn thì không để lại dấu đang giao', G._dau() == {} and not G._giu, (G._dau(), G._giu))
    kt('xác nhận sai kiểu không tính là xác nhận', bam([90211], xac_nhan='1')[0] == 409 and len(LUOT) == 1, LUOT)
    kt('việc khác vẫn giao thẳng được', bam([90212])[0] == 200)
    kt('người bấm xác nhận thì mới mở phiên mới', bam([90211], xac_nhan=True)[0] == 200 and LUOT[-1] == 'YC-90211' and len(LUOT) == 3, LUOT)
    Y.dat(uid, [90211], 'hang')
    c.execute("INSERT OR REPLACE INTO pc_phien(ma,ten,tt,chay,xong,tong,luc,nhan) SELECT replace(value,'https://claude.ai/code/',''),'x','xong',0,1,1,?,? FROM json_each(?)", (luc(), luc(), '["' + '","'.join(p['phien'] for p in M.doc()) + '"]'))
    kt('phiên cũ đã xong thì không hỏi', bam([90211])[0] == 200)

    # ---------- Dọn cả khi công tắc tắt; xóa việc thì bỏ câu ----------
    sach(cung=3)
    T._luu(T.GOC)
    them(90221, 'a: CHUKIN một')
    G.giao(uid, [90221])
    yc_sua.xoa(uid, [90221])
    kt('xóa việc: câu không còn trong danh sách phiên, phiên vẫn giữ chỗ', 'CHUKIN' not in tho() and len(T.phien_mo()) == 1, tho())
    T._luu(T.GOC | {'bat': True, 'boi': uid, 'ngay': 10, 'cung': 3, 'luc': luc(600)})
    them(90222, 'b: hai')
    kt('không còn câu nên không biết phiên đó sửa chỗ nào: chờ', T.mot_lan() == '' and len(LUOT) == 1, LUOT)
    T._luu(T.GOC)
    c.execute("INSERT OR REPLACE INTO pc_phien(ma,ten,tt,chay,xong,tong,luc,nhan) VALUES('session_thu1','x','xong',0,1,1,?,?)", (luc(), luc()))
    kt('công tắc tắt, phiên xong: vẫn dọn, không giao', T.mot_lan() == '' and M.doc() == [] and len(LUOT) == 1, tho())
    M.luu([{'phien': 'https://claude.ai/code/session_cu', 'gui': luc(60 * 24 * 8), 'viec': [{'id': 90222, 'hoi': 'CHUKIN', 'uu': 3}]}])
    T.mot_lan()
    kt('công tắc tắt, phiên im quá bảy ngày: vẫn dọn', M.doc() == [], tho())

    # ---------- Từng gọi mà chưa rõ kết quả ----------
    for ten, rut in {'đưa lại vào hàng': lambda: None, 'sửa chữ': lambda: yc_sua.sua(uid, 90231, 'b: chữ khác', 3), 'bỏ duyệt': lambda: Y.dat(uid, [90231], 'moi')}.items():
        sach(cung=2)
        them(90231, 'a: một')
        bo_do(90231)
        rut()
        Y.dat(uid, [90231], 'hang')
        lui()
        kt(f'chưa rõ kết quả, {ten} rồi duyệt lại: máy không giao lần hai', T.mot_lan() == '' and LUOT == ['YC-90231'], LUOT)
        c.execute("UPDATE rieng SET gia_tri=replace(gia_tri,substr(gia_tri,instr(gia_tri,'\"luc\": \"')+8,19),?) WHERE khoa='yc_giao_dau'", (luc(60 * 24),))
        them(90232, 'c: khác')
        T.mot_lan()
        kt(f'qua một ngày, có việc khác được giao ({ten}): vẫn nhớ, chờ người bấm', LUOT == ['YC-90231', 'YC-90232'] and T.mot_lan() == '' and 'YC-90231' in T.tinh_trang()['tay'], (LUOT, T.tinh_trang()['tay']))

        def hong(*a):
            raise G.LoiGiao('Hết lượt', 'het_luot')
        G._goi = hong
        bam([90231])
        G._goi = tot
        kt(f'người bấm mà Claude từ chối ({ten}): vẫn nhớ lần chưa rõ trước', '90231' in G._dau() and G.treo() == {}, G._dau())
        kt(f'người bấm thì giao được, xong thì thôi nhớ ({ten})', bam([90231])[0] == 200 and G._dau() == {}, G._dau())

    # ---------- Câu đội hỏi và việc cùng nhóm, giao tay tách ra ----------
    HOI, N1, N2, LA = 90241, 90242, 90243, 90244

    def nhom():
        sach(cung=3)
        T._luu(T.GOC)
        them(N1, 'a: việc thường')
        them(N2, 'b: việc thường')
        them(LA, 'c: không liên quan')
        dong('lc-n', duyet=[f'YC-{N1}', f'YC-{N2}'])
        them(HOI, 'd: câu hỏi', 'moi', 'so:lc-n')
        Q.tra(uid, HOI, Q.dau(so['lc-n']), '')
        lui()
    for dau_, sau in ((N1, HOI), (HOI, N1), (N1, N2)):
        nhom()
        cu = bam([dau_])[1]['phien']
        r = bam([sau])
        kt(f'giao YC-{dau_} rồi giao riêng YC-{sau} cùng nhóm: 409, nói mã đang chạy, kèm link', r[0] == 409 and f'YC-{dau_}' in r[1] and cu in r[1] and len(LUOT) == 1, (r, LUOT))
        kt('việc ngoài nhóm không bị hỏi, xác nhận thì giao được', (bam([LA])[0], bam([sau], xac_nhan=True)[0]) == (200, 200), LUOT)
    nhom()
    kt('giao cả nhóm một lần thì không hỏi', bam([HOI, N1, N2])[0] == 200 and len(LUOT) == 1, LUOT)
    nhom()
    bo_do(N1)
    r = bam([HOI])
    kt('việc cùng nhóm đã gọi mà chưa rõ kết quả: cũng hỏi trước', r[0] == 409 and f'YC-{N1}' in r[1] and len(LUOT) == 1, (r, LUOT))
    nen.nha()
    c.close()
