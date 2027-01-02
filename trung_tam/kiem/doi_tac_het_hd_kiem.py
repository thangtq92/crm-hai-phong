"""Đối tác giới thiệu đã chấm dứt hợp đồng: khoản thu tới ngày chấm dứt vẫn duyệt, trả; khoản sau đó không tính. Hai đối tác trùng tên không lẫn tiền.
Chạy: python -X utf8 -B trung_tam/kiem/doi_tac_het_hd_kiem.py. Mọi thứ trong thư mục tạm, tên và số tiền đều bịa."""
import datetime as dt
import io
import os
import re
import secrets
import sqlite3
import sys
import zipfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GOC, 'trung_tam', 'kiem'))
sys.path.insert(0, GOC)
from ns_chung import May  # noqa: E402

U = '/tt/api/gioi-thieu'
ngay = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()  # noqa: E731

with May(0) as m:
    kt, chu = m.kt, m.nguoi('chu')

    def sql(s, *a):
        c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=20)
        try:
            kq = c.execute(s, a).fetchall()
            c.commit()
            return kq
        finally:
            c.close()

    def ghi(d, **b):
        return chu.post(U + d, b)

    def lay(d='', **q):
        return chu.get(U + d + '?' + '&'.join(f'{k}={v}' for k, v in q.items()))[1]

    def doi_tac(ten, so, **k):
        return ghi('/luu', **{'ten': ten, 'so_hd': so, 'ngay_ky': ngay(-300), 'tt_hd': 'hieu_luc', **k})[1].get('id')

    def khach(p, ten):
        return ghi('/khach/luu', dt_id=p, ten=ten, ngay=ngay(-200))[1]['id']

    def thu(k, loai, n, tien, ct):
        r = ghi('/khoan/ghi', khach_id=k, loai=loai, ngay=ngay(n), truoc_vat=tien, vat=0, so_ct=ct, ma_gui=secrets.token_hex(8))
        return r[1].get('id') or r

    def hoan(i, n, tien, ct):
        r = ghi('/khoan/hoan', id=i, ngay=ngay(n), truoc_vat=tien, vat=0, so_ct=ct, ghi_chu='Khách đổi ý', ma_gui=secrets.token_hex(8))
        return r[1].get('id') or r

    buoc = lambda viec, *ids, **k: ghi('/khoan/buoc', ids=list(ids), viec=viec, **k)  # noqa: E731
    khoan = lambda i: next(k for k in lay('/khoan')['ds'] if k['id'] == i)  # noqa: E731
    loi = lambda r: r[1].get('loi', '') if isinstance(r[1], dict) else ''  # noqa: E731

    # ---------- Chấm dứt ngày -10: khoản ngày -15 vẫn trả, khoản ngày -5 không tính ----------
    A = doi_tac('Đối tác A', 'CTV-01')
    KA = khach(A, 'Khách A')
    cu, dung_ngay, sau = thu(KA, 'moi', -15, 10_000_000, 'PT1'), thu(KA, 'gia_han', -10, 2_000_000, 'PT2'), thu(KA, 'gia_han', -5, 4_000_000, 'PT3')
    tien = {i: khoan(i)['thuc_nhan'] for i in (cu, dung_ngay, sau)}
    hs = {'id': A, 'ten': 'Đối tác A', 'so_hd': 'CTV-01', 'ngay_ky': ngay(-300)}
    kt('chấm dứt phải có ngày, không trước ngày ký, không ở tương lai', [ghi('/luu', **hs, tt_hd='cham_dut', **k)[0] for k in ({}, {'ngay_het': ngay(-301)}, {'ngay_het': ngay(1)}, {'ngay_het': '20/01'}, {'ngay_het': [1]})] == [400] * 5)
    kt('ghi ngày chấm dứt', ghi('/luu', **hs, tt_hd='cham_dut', ngay_het=ngay(-10))[0] == 200 and lay()['ds'][0].get('ngay_het') == ngay(-10), lay()['ds'])
    r = buoc('duyet', cu, dung_ngay)
    kt('đã chấm dứt: khoản thu trước và đúng ngày chấm dứt vẫn duyệt được', r[0] == 200, r)
    r = buoc('duyet', sau)
    kt('khoản thu sau ngày chấm dứt không duyệt được, nói rõ vì sao', r[0] == 409 and 'không tính' in loi(r), r)
    r = buoc('tra', cu, ngay=ngay(0))
    kt('khoản cũ vẫn trả được', r[0] == 200 and khoan(cu)['tt'] == 'tra', r)
    kt('không đổi số tiền của khoản nào', {i: khoan(i)['thuc_nhan'] for i in tien} == tien)
    k = khoan(sau)
    kt('khoản sau ngày chấm dứt hiện Không tính', k['ten_tt'] == 'Không tính' and k['tt'] == 'cho', k)
    t = lay('/khoan')['so']
    kt('còn lại chưa trả không gồm khoản không tính', (t['con_lai'], t.get('khong_tinh')) == (tien[dung_ngay], tien[sau]), t)
    p = lay()['ds'][0]
    kt('danh sách đối tác ra cùng số còn lại', p['con_lai'] == tien[dung_ngay], p)
    r = thu(KA, 'gia_han', -3, 1_000_000, 'PT4')
    kt('không ghi thêm khoản sau ngày chấm dứt', isinstance(r, tuple) and r[0] == 409, r)
    kt('ghi bù khoản thu trước ngày chấm dứt thì được', isinstance(bu := thu(KA, 'gia_han', -12, 1_000_000, 'PT5'), int), bu)
    h = hoan(cu, -1, 10_000_000, 'PC1')
    kt('khách lấy lại tiền của khoản cũ sau ngày chấm dứt: vẫn ghi hoàn, vẫn duyệt để trừ', isinstance(h, int) and khoan(h)['ten_tt'] != 'Không tính' and buoc('duyet', h)[0] == 200, h)
    x = lay('/xem', dt=A, viec='tong')
    kt('đối tác thấy cùng số và ngày chấm dứt', x['so']['con_lai'] == lay('/khoan', dt=A)['so']['con_lai'] and x['hd'].get('ngay_het') == ngay(-10), x)
    th = ngay(-5)[:7]
    for gom in ('', '&gom=1'):
        r = chu.get(U + f'/excel?thang={th}&theo=thu{gom}')
        kt('tệp Excel ghi rõ khoản không tính' + (', bảng gộp' if gom else ''), r[0] == 200 and any('Không tính' in zipfile.ZipFile(io.BytesIO(r[1])).read(t).decode() for t in zipfile.ZipFile(io.BytesIO(r[1])).namelist() if t.endswith('.xml')), r[0])

    # Bảng gộp cho kế toán: cộng cột Thực nhận là ra số phải trả, không phải tự trừ khoản Không tính
    def gop(thang, **q):
        r = chu.get(U + f'/excel?thang={thang}&gom=1' + ''.join(f'&{k}={v}' for k, v in q.items()))
        d = [[a or b_ for a, b_ in re.findall(r'<v>([^<]*)</v>|<t [^>]*>([^<]*)</t>', x)] for x in re.findall('<row>(.*?)</row>', zipfile.ZipFile(io.BytesIO(r[1])).read('xl/worksheets/sheet1.xml').decode())]
        return d[0], {x[1]: dict(zip(d[0], x)) for x in d[1:]}
    dau, ds_gop = gop(th)
    tinh = [k for k in lay('/khoan', dt=A, thang=th)['ds'] if not k['khong_tinh']]
    a_ = ds_gop['CTV-01']
    kt('bảng gộp: số khoản, doanh số, hoa hồng, thuế, thực nhận chỉ gồm khoản được tính', [int(a_[c]) for c in dau[3:8]] == [len(tinh), *(sum(k[c] for k in tinh) for c in ('truoc_vat', 'hoa_hong', 'thue', 'thuc_nhan'))], a_)
    kt('bảng gộp: Hoa hồng trừ Thuế bằng Thực nhận, khoản Không tính ở cột riêng cuối bảng', int(a_['Hoa hồng']) - int(a_['Thuế khấu trừ']) == int(a_['Thực nhận']) and dau[-1].startswith('Không tính') and int(a_[dau[-1]]) == tien[sau], (dau, a_))

    # ---------- Hồ sơ chấm dứt từ bản trước chưa có ngày; các tình trạng khác giữ như cũ ----------
    B = doi_tac('Đối tác B', 'CTV-02')
    b1 = thu(khach(B, 'Khách B'), 'moi', -20, 5_000_000, 'PT6')
    sql("UPDATE gt_dt SET tt_hd='cham_dut' WHERE id=?", B)
    r = buoc('duyet', b1)
    kt('chấm dứt mà chưa ghi ngày thì nhắc điền ngày, không tự đoán', r[0] == 409 and 'ngày' in loi(r), r)
    for tt in ('chua', 'tam_dung'):
        sql('UPDATE gt_dt SET tt_hd=? WHERE id=?', tt, B)
        kt(f'hợp đồng {tt} vẫn chưa duyệt được', buoc('duyet', b1)[0] == 409)
    ghi('/luu', id=B, ten='Đối tác B', so_hd='CTV-02', ngay_ky=ngay(-300), tt_hd='hieu_luc', ngay_het=ngay(-50))
    kt('mở lại hợp đồng thì bỏ ngày chấm dứt, duyệt như thường', buoc('duyet', b1)[0] == 200 and not next(p for p in lay()['ds'] if p['id'] == B).get('ngay_het'))
    kt('người không phải Chủ hệ thống không duyệt được', m.nguoi('a').post(U + '/khoan/buoc', {'ids': [cu], 'viec': 'duyet'})[0] == 403)

    # ---------- Bỏ ghi đã trả của khoản sẽ thành Không tính ----------
    F = doi_tac('Đối tác F', 'CTV-06')
    KF = khach(F, 'Khách F')
    f1, f2 = thu(KF, 'moi', -20, 3_000_000, 'PT31'), thu(KF, 'gia_han', -5, 2_000_000, 'PT32')
    fh = hoan(f2, -4, 500_000, 'PC31')
    buoc('duyet', f1, f2, fh)
    kt('trả trước khi ghi chấm dứt', buoc('tra', f1, f2, fh, ngay=ngay(0))[0] == 200)
    ghi('/luu', id=F, ten='Đối tác F', so_hd='CTV-06', ngay_ky=ngay(-300), tt_hd='cham_dut', ngay_het=ngay(-10))
    giu = lambda: [khoan(i)['tt'] for i in (f1, f2, fh)]  # noqa: E731
    kt('khoản thu trước ngày chấm dứt: bỏ ghi đã trả như thường, không hỏi', buoc('bo_tra', f1)[0] == 200 and buoc('tra', f1, ngay=ngay(0))[0] == 200)
    r = buoc('bo_tra', f1, f2)
    vn = lambda *i: f"{sum(khoan(j)['thuc_nhan'] for j in i):,}đ".replace(',', '.')  # noqa: E731
    kt('câu báo nêu khoản, số tiền và hậu quả, không kể khoản vẫn được tính', all(c in loi(r) for c in (f'số {f2} ', 'Không tính', vn(f2), 'không ghi đã trả lại được')) and f'số {f1}' not in loi(r), loi(r))
    kt('bỏ riêng khoản hoàn khi khoản gốc còn Đã trả thì không hỏi', buoc('bo_tra', fh)[0] == 200 and khoan(fh)['ten_tt'] == 'Đã duyệt', khoan(fh))
    q = buoc('bo_tra', f2)
    kt('khoản hoàn chờ trừ cũng thành Không tính theo khoản gốc: câu báo nêu cả hai', q[0] == 409 and f'{f2}, {fh}' in loi(q) and vn(f2, fh) in loi(q), q)
    sql("UPDATE gt_khoan SET tt='tra',tra_ngay=? WHERE id=?", ngay(0), fh)
    kt('xác nhận chung chung, hoặc câu của lượt khác thì vẫn chặn', [buoc('bo_tra', f2, chac=c)[0] for c in (True, 'có', [f2], loi(r) + ' ')] == [409] * 4 and giu() == ['tra'] * 3, giu())
    r = buoc('bo_tra', f1, f2, fh, chac=loi(buoc('bo_tra', f1, f2, fh)))
    kt('gửi lại đúng câu vừa đọc thì làm, nhật ký ghi khoản thành Không tính', r[0] == 200 and khoan(f2)['ten_tt'] == 'Không tính' and sql("SELECT chi_tiet FROM nhat_ky ORDER BY id DESC LIMIT 1")[0][0].endswith(f'Thành Không tính: {f2}, {fh}'), r)
    kt('đúng như đã báo: không ghi đã trả lại được', buoc('tra', f2, fh, ngay=ngay(0))[0] == 409)

    # ---------- Trùng tên ----------
    C, D = doi_tac('Đối tác Trùng', 'CTV-03'), doi_tac('Đối tác Trùng', 'CTV-04')
    c1, d1 = thu(khach(C, 'Khách C'), 'moi', -20, 1_000_000, 'PT7'), thu(khach(D, 'Khách D'), 'moi', -20, 9_000_000, 'PT8')
    buoc('duyet', c1)
    buoc('tra', c1, ngay=ngay(0))
    am = hoan(c1, -1, 1_000_000, 'PC2')
    buoc('duyet', am, d1)
    r = buoc('tra', am, d1, ngay=ngay(0))
    kt('hai đối tác trùng tên: khoản âm của người này không được bù bằng tiền người kia', r[0] == 409 and 'CTV-03' in loi(r), r)
    kt('trả riêng người có tiền dương thì được', buoc('tra', d1, ngay=ngay(0))[0] == 200)
    ten = [p['ten'] for p in lay('/chon')['dt']]
    kt('ô chọn đối tác: trùng tên thì kèm số hợp đồng, không trùng thì giữ nguyên', sum('CTV-03' in t or 'CTV-04' in t for t in ten) == 2 and 'Đối tác A' in ten and len(set(ten)) == len(ten), ten)

    # ---------- Người ghi, người duyệt không tự ghi đã trả khi còn người khác ----------
    def hai(viec, *ids, ai=chu):
        return ai.post(U + '/khoan/buoc', {'ids': list(ids), 'viec': viec, **({'ngay': ngay(0)} if viec == 'tra' else {})})
    nk = lambda: sql("SELECT chi_tiet FROM nhat_ky ORDER BY id DESC LIMIT 1")[0][0]  # noqa: E731
    E = doi_tac('Đối tác E', 'CTV-05')
    e1, e2, e3 = (thu(khach(E, f'Khách E{i}'), 'moi', -20, 1_000_000, f'PT2{i}') for i in range(3))
    hai('duyet', e1, e2, e3)
    r = hai('tra', e1)
    kt('chỉ có một Chủ hệ thống: tự ghi, duyệt, trả được, nhật ký nói vì không còn ai khác', r[0] == 200 and 'không còn Chủ hệ thống nào khác' in nk(), (r, nk()))
    sql("UPDATE tai_khoan SET vai_he_thong='chu' WHERE ten_dang_nhap IN('gd','tn')")
    sql("UPDATE tai_khoan SET hoat_dong=0 WHERE ten_dang_nhap='tn'")
    hai_ = m.nguoi('gd')
    r = hai('tra', e2)
    kt('còn Chủ hệ thống khác: người ghi và duyệt tự trả thì bị chặn 403, nói ai bấm được, không kể người đã khóa', r[0] == 403 and 'Người gd' in loi(r) and 'Người tn' not in loi(r) and khoan(e2)['tt'] == 'duyet', r)
    kt('màn biết trước ai bấm được', khoan(e2).get('cho_ai') == ['Người gd'] and khoan(e1).get('cho_ai') == [] and next(k for k in hai_.get(U + '/khoan')[1]['ds'] if k['id'] == e2).get('cho_ai') == [], khoan(e2))
    kt('gộp chung với khoản khác cũng không lách được', hai('tra', e2, e3)[0] == 403)
    r = hai('tra', e2, ai=hai_)
    kt('Chủ hệ thống thứ hai bấm được, nhật ký không ghi là tự làm', r[0] == 200 and 'không còn' not in nk(), (r, nk()))
    kt('khoản đã trả từ trước giữ nguyên', khoan(e1)['tt'] == 'tra' and khoan(e1)['tra_ngay'] == ngay(0))
    hai('bo_duyet', e3)
    hai('duyet', e3, ai=hai_)
    r = hai('tra', e3)
    kt('một người ghi, người kia duyệt, không còn ai thứ ba: không bị kẹt, nhật ký nói rõ', r[0] == 200 and 'không còn' in nk(), (r, nk()))
