"""Điểm mù của dự án Dịch vụ: gom đúng, xếp đúng, từng vai chỉ thấy phần mình có quyền kể cả số đếm; chuông yêu cầu và hợp đồng đúng người, không lộ tên khách, số tiền."""
import json
import os
import subprocess
import sys

from kiem.dich_vu import ng, sua_khai

LOI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = {'hd': 'hop-dong', 'phoi': 'phoi-hop', 'ky': 'kpi', 'luc': 'nguon-luc', 'hs': 'ho-so-da', 'sk': 'skill'}


def kiem(t):
    ok, ql, a, b = t.ok, t.ql, t.s1, t.s2
    A, B = t.id1, t.id2
    from crm import core, dv_diem_mu as D, dv_quyen
    luc, nay = core.bay_gio(), core.hom_nay()
    ky = nay[:7]

    def chen(bang, **k):
        t.sql(f"INSERT INTO {bang}({','.join(k)}) VALUES({','.join('?' * len(k))})", *k.values())
        return t.sql(f'SELECT MAX(rowid) FROM {bang}' if bang not in ('dv_dk_ky', 'dv_kpi_so') else 'SELECT 0')[0][0]
    chung = dict(boi=1, created=luc, updated=luc)
    vai = lambda u, r: t.sql('UPDATE users SET role=? WHERE id=?', r, u)  # noqa: E731
    mu = lambda m=ql: m.get('dv/diem-mu')[1]['mu']  # noqa: E731
    co = lambda chu, m=ql: [d for d in mu(m)['ds'] if chu in d['chu']]  # noqa: E731

    def tin():
        """Tiến trình riêng: quyền của dự án Dịch vụ chỉ nạp khi khai đúng loại dự án."""
        ra = subprocess.run([sys.executable, '-X', 'utf8', '-c', 'import json,sys; from crm import core, dv_noi_bo; print(json.dumps(dv_noi_bo.tin(core._noi(sys.argv[1]))))', t.db_path], cwd=LOI, env={**os.environ, 'CRM_DU_AN': t.du_an}, capture_output=True, text=True, encoding='utf-8')
        return json.loads(ra.stdout) if ra.stdout else ok('chuông chạy được', False, ra.stderr[-400:]) or {'tin': [], 'nhan': {}}

    # ---------- Dữ liệu ----------
    hd = chen('dv_hd', loai='hd', so='HD-BI-MAT', ten='Hợp đồng Tên Khách Kín', tu=ng(-200), den=ng(5), bao_truoc=30, tt=1, tien=987654321, **chung)
    dk = lambda ten, **k: chen('dv_dk', **(dict(hd_id=hd, ten=ten, nhom='pham_vi', ben='hp', chu_ky='thang', sl=4, don_vi='bài') | chung | k))  # noqa: E731
    d1, d2, d3 = dk('Bài viết', lam_id=A), dk('Video ngắn'), dk('Thiết kế')
    chen('dv_dot', hd_id=hd, ten='Đợt bí mật', tien=123456789, han=ng(-1), **chung)
    for d, giao in ((d1, 3), (d2, 1)):
        chen('dv_dk_ky', dk_id=d, ky=ky, giao=giao, boi=1, luc=luc)
    hm = lambda ten, **k: chen('dv_hm', **(dict(ten=ten, tt=0) | chung | k))  # noqa: E731
    hm('Đang viết', dk_id=d1, lam_id=A, han=ng(2))
    for i in range(2):
        hm(f'Video {i}', dk_id=d2, lam_id=B, tt=3, xong_luc=luc)
    for i in range(9):
        hm(f'Việc dồn {i}', lam_id=A, han=ng(3))
    chen('dv_kpi', thang=ky, ten='Bài đăng', don_vi='bài', muc=100, updated=luc, boi=1)
    chen('dv_kpi', thang=core.cong_ngay(ky + '-01', -1)[:7], ten='Bài đăng', don_vi='bài', muc=100, updated=luc, boi=1)
    chen('dv_nl', loai='u', ai=A, ky_nang='Viết chuyên sâu', muc=4, can=3, ngay=nay, updated=luc)
    chen('dv_nl', loai='u', ai=A, ky_nang='Dựng phim', muc=3, can=3, ngay=nay, updated=luc)
    chen('dv_nl', loai='u', ai=B, ky_nang='Dựng phim', muc=3, can=3, ngay=nay, updated=luc)
    y1 = chen('dv_yc', ten='Yêu cầu Tên Khách Kín', tt=0, xl_id=A, tra_han=ng(-3), **chung)
    y2 = chen('dv_yc', ten='Yêu cầu chưa ai giữ', tt=0, tra_han=ng(3), **chung)

    # ---------- Luật nhìn hai phần ----------
    m = mu()
    ok('đủ phần, đủ chữ, mức đúng', m and all(d['chu'] and d['vi_sao'] and d['nen'] and d['duong'].startswith('#') and d['muc'] in D.XEP for d in m['ds']) and {d['phan'] for d in m['ds']} == set(MAN), m and {d['phan'] for d in m['ds']})
    ok('đỏ trước, cam, rồi chưa đo được; số đếm khớp', [D.XEP[d['muc']] for d in m['ds']] == sorted(D.XEP[d['muc']] for d in m['ds']) and m['hien'] == 5 and all(m['so'][k] == sum(d['muc'] == k for d in m['ds']) for k in D.XEP), m['so'])
    ok('các dòng đỏ đầu tiên mỗi phần một dòng', len({d['phan'] for d in m['ds'][:3]}) == 3, [d['phan'] for d in m['ds'][:5]])
    ok('ghi đã giao mà không hạng mục nào xong', len(co('ghi đã giao mà')) == 1 and 'Bài viết' in co('ghi đã giao mà')[0]['chu'] and 'Video' not in co('ghi đã giao mà')[0]['chu'], co('ghi đã giao'))
    ok('ghi ít hơn số đã xong', len(co('ít hơn số hạng mục')) == 1 and 'Video ngắn' in co('ít hơn số hạng mục')[0]['chu'], co('ghi đã giao'))
    ok('cam kết chưa có hạng mục, hạng mục chưa gắn điều khoản', co('chưa có hạng mục nào làm') and co('chưa gắn điều khoản, có thể'), m['ds'])
    gioi = co('chỉ có người đang quá tải')
    ok('kỹ năng chỉ người quá tải làm được, không nêu tên người, người khác làm được thì thôi', len(gioi) == 1 and 'Viết chuyên sâu' in gioi[0]['chu'] and 'Dựng phim' not in gioi[0]['chu'] and t.sql('SELECT name FROM users WHERE id=?', A)[0][0] not in gioi[0]['chu'], gioi)
    ok('chỉ số hai tuần liền không ai nhập', len(co('2 tuần liền không ai nhập')) == 1, co('chỉ số'))
    ok('thiếu số thì báo chưa đo được, không coi là ổn', {d['phan'] for d in m['ds'] if d['muc'] == 'xam'} >= {'luc', 'ky'} and all(d['chu'].startswith('Chưa đo được') for d in m['ds'] if d['muc'] == 'xam'), [d for d in m['ds'] if d['muc'] == 'xam'])
    ok('không lặp lại điều Tổng quan đã nói', not any(d['duong'] in D.CHO_DEM for d in m['ds']))
    ok('không dòng nào có con số tiền', '987654321' not in json.dumps(m) and '123456789' not in json.dumps(m))

    # ---------- Từng vai ----------
    for v in ('quanly', 'pho_ql', 'cmo', 'truong_nhom', 'dieu_phoi', 'nv', 'ke_toan'):
        q = set(dv_quyen.CO_SAN[v][2])
        if t.sql('SELECT COUNT(*) FROM vai_tro WHERE id=?', v)[0][0] == 0:
            chen('vai_tro', id=v, ten='Vai ' + v, mo_ta='', quyen=json.dumps(sorted(q)), thu_tu=99)
        vai(B, v)
        r = mu(b)
        if 'xem_het' not in q:
            ok(f'{v}: không xem cả dự án thì không nhận gì, kể cả số đếm', r is None, r)
            continue
        thay = {d['phan'] for d in r['ds']}
        ok(f'{v}: chỉ thấy phần có quyền', thay <= {p for p, k in MAN.items() if k in q} and thay, (v, thay))
        ok(f'{v}: số đếm chỉ tính dòng đã trả', sum(r['so'].values()) == len(r['ds']))
        ok(f'{v}: đợt thanh toán chỉ người có hd_tien', any('thanh toán' in d['chu'] and 'đợt' in d['chu'] for d in r['ds']) == ('hd_tien' in q), [d['chu'] for d in r['ds'] if 'đợt' in d['chu']])
        ok(f'{v}: link nào cũng vào được', all((k := d['duong'][1:].split('?')[0]) in q or k == 'doi-ngu' for d in r['ds']), [d['duong'] for d in r['ds']])

    # ---------- Chuông ----------
    vai(B, 'ke_toan')
    kq = tin()
    cua = lambda u, k: [x for x in kq['tin'] if x['khoa'] == k and u in x['ai']]  # noqa: E731
    QL = t.sql("SELECT id FROM users WHERE role='quanly' AND active=1 ORDER BY id")[0][0]
    ht = [x for x in kq['tin'] if x['khoa'] in ('dv_yc', 'dv_hd')]
    ok('yêu cầu nhắc người xử lý, chưa ai giữ thì nhắc người giao việc', len(cua(A, 'dv_yc')) == 1 and cua(A, 'dv_yc')[0]['ids'] == [f'qua{y1}'] and cua(QL, 'dv_yc')[0]['ids'] == [f'moi{y2}'], ht)
    ok('kế toán: chỉ đợt thanh toán, không yêu cầu, không việc hợp đồng của người khác', not cua(B, 'dv_yc') and len(cua(B, 'dv_hd')) == 1 and all(i.startswith('dot') for i in cua(B, 'dv_hd')[0]['ids']), cua(B, 'dv_hd'))
    ok('người giữ điều khoản mà không vào được màn Hợp đồng thì không nhận, quản lý nhận thay', not cua(A, 'dv_hd') and any(i.startswith('ky') for i in cua(QL, 'dv_hd')[0]['ids']) and any(i.startswith('han') for i in cua(QL, 'dv_hd')[0]['ids']), ht)
    ok('mỗi người mỗi loại một dòng, không trùng mã', all(len(cua(u, k)) <= 1 for u in (A, B, QL) for k in ('dv_yc', 'dv_hd')) and all(len(set(x['ids'])) == len(x['ids']) for x in ht), ht)
    chu = json.dumps(ht, ensure_ascii=False)
    ok('chuông không ghi tên khách, tên hợp đồng, số tiền', not any(s in chu for s in ('Kín', 'HD-BI-MAT', 'bí mật', '987654321', '123456789', 'Khách Mẫu')), chu)
    ok('loại tin Trung tâm đã biết, người nhận nằm trong danh sách nhận', all(x['loai'] == 'dv_rr' and set(x['ai']) <= set(kq['nhan']['dv_rr']) for x in ht), kq['nhan'])
    t.sql('UPDATE dv_yc SET bo=1')
    ok('xử lý xong thì hết nhắc', not [x for x in tin()['tin'] if x['khoa'] == 'dv_yc'])

    # ---------- Hết điểm mù của một phần, vai trò bị rút quyền ----------
    r = ql.post('vai_tro/luu', id='nv', ten='Chỉ xem tiến độ', mo_ta='', quyen=['dashboard', 'ke-hoach', 'xem_het'])
    ok('vai chỉ có Tổng quan, xem cả dự án: không phần nào lộ ra', r[0] == 200 and mu(a) is None, (r, mu(a)))
    ok('chưa đăng nhập thì bị chặn', t.la.get('dv/diem-mu')[0] in (401, 403))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
