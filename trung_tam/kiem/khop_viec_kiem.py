"""Số về việc và thông báo phải khớp giữa các màn: việc trễ, đang mở, xong hôm nay, số tin theo dự án, số việc của mục tiêu, khách mới của tôi.
Chạy: python -X utf8 -B trung_tam/kiem/khop_viec_kiem.py"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_du_an import May360, goi, ng  # noqa: E402

T, V = '/tt/api/', '/tt/api/viec'
GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Chạy đúng đoạn mã của màn; khối giao diện chung thì trả lại dữ liệu nhận được
JS = r"""
const [ma, ten, doi] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const chay = (than, ...a) => { let ra; const an = new Proxy({}, { get: () => () => '' }), html = (s, ...v) => String.raw({ raw: s }, ...v.map(x => Array.isArray(x) ? x.join('') : x ?? ''));
  const Tam = { nhom: o => JSON.stringify(o.ds), the: (o, t) => t, luoi: d => d.join(''), vong: () => '' }, fmt = { so: n => String(n), tien: n => n + 'đ', ngay: d => d, ngayNgan: d => d, thuNgay: d => d };
  const r = new Function('html', 'Tam', 'fmt', 'MT', 'U', 'api', 'lay', 've', 'trong', 'icon', 'hanChu', 'gonTien', 'lech', 'dong', 'App', 'homNay', 'HINH_MUC', 'MUC', `${than}`)(html, Tam, fmt, { mat: () => '' }, '', { get: async () => a[0] }, q => q, (_, h) => { ra = h; }, () => '', () => '', h => 'hạn ' + h, n => String(n), () => '', () => '', {}, () => '2000-01-01', an, { lam: 'Cần làm' });
  return Promise.resolve(r(...a)).then(k => k ?? ra); };
(async () => { const kq = []; for (const [than, ...a] of ma) kq.push(await chay(than, ...a)); console.log(JSON.stringify(kq)); })().catch(e => { console.error(e); process.exit(1); });
"""


def doan(tep, dau, cuoi):
    """Đoạn mã từ dòng bắt đầu bằng dau tới hết cuoi."""
    with open(os.path.join(GOC, tep), encoding='utf-8') as f:
        s = f.read()
    i = s.index(dau)
    return s[i:s.index(cuoi, i) + len(cuoi)]


def man(*ca):
    r = subprocess.run(['node', '-e', JS], input=json.dumps([ca, '', '']), capture_output=True, text=True, encoding='utf-8', timeout=60)
    return json.loads(r.stdout) if r.returncode == 0 else [r.stderr[-600:]] * len(ca)


def ngay(n):
    return (dt.date.today() + dt.timedelta(n)).isoformat()


with May360(0) as m:
    kt = m.kt
    m.gio(ngay(0) + 'T09:00:00')
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'x')]))
    chu, gd, tn, a, b = (m.nguoi(t) for t in ('chu', 'gd', 'tn', 'a', 'b'))
    I = {k: u.get(T + 'toi')[1]['user']['id'] for k, u in dict(chu=chu, tn=tn, a=a, b=b).items()}

    def giao(ten, ai='a', **k):
        return tn.post(V, {'ten': ten, 'xong_khi': 'Xong là được', 'han': ngay(3), 'ai': I[ai], 'uu': False, 'duyet': True} | k)[1]['id']

    def buoc(u, i, v):
        return u.post(V + '/buoc', {'id': i, 'viec': v} | ({'ly_do': 'Đã làm xong'} if v == 'xong' else {}))[0]
    nop, tre, cu, moi = giao('Việc đã nộp'), giao('Việc trễ thật'), giao('Việc xong hôm kia', duyet=False), giao('Việc xong hôm nay', duyet=False)
    kt('dựng việc', [buoc(a, i, v) for i in (nop, cu, moi) for v in ('nhan', 'xong')] == [200] * 6)
    m.crm('UPDATE giao_viec SET han=? WHERE id IN(?,?)', ngay(-2), nop, tre)
    m.crm('UPDATE giao_viec SET xong_luc=? WHERE id=?', ngay(-2) + 'T10:00:00', cu)
    toi, tong = a.get(V + '/toi')[1], a.get(V + '/tong')[1]
    cot = lambda q='', u=a: {c['khoa']: c for c in u.get(f'{V}/bang?nhom=han{q}')[1]['cot']}  # noqa: E731

    # ---------- Ô Xong hôm nay mở ra đúng danh sách ----------
    c = cot('&cot=xong&xong=nay')
    kt('lọc xong hôm nay: số và danh sách bằng ô Xong hôm nay', tong['xong_nay'] == c['xong']['tong'] == 1 and [v['id'] for v in c['xong']['ds']] == [moi] and c['xong']['ten'] == 'Xong hôm nay', c['xong'])
    kt('các cột khác không đổi, bỏ lọc thì đủ việc đã xong', c['tre']['tong'] == cot()['tre']['tong'] == 1 and cot()['xong']['tong'] == 2)
    kt('ngày xong lạ bị từ chối, người ngoài không thấy việc', a.get(f'{V}/bang?xong=x')[0] == 400 and cot('&cot=xong&xong=nay', b)['xong']['tong'] == 0)
    kt('đang mở của Tổng hợp bằng số đang có của từng người', tong['dang'] == sum(n['mo'] for n in tong['nguoi']) == 2, tong)

    # ---------- Số tin theo dự án ----------
    m.crm('DELETE FROM tb_tin')
    for ma, muc in (('mot', 'lam'), ('mot', 'biet'), ('hai', 'gap'), ('', 'lam')):
        m.crm("INSERT INTO thanh_vien(tai_khoan_id,du_an_id) SELECT ?,id FROM du_an d WHERE ma=? AND NOT EXISTS(SELECT 1 FROM thanh_vien v WHERE v.tai_khoan_id=? AND v.du_an_id=d.id)", I['a'], ma, I['a'])
        m.crm("INSERT INTO tb_tin(tai_khoan_id,loai,muc,tieu,nd,duong,nut,noi,luc,ma) VALUES(?,'viec_moi',?,'Tin thử','','','','x',?,?)", I['a'], muc, ngay(0) + 'T08:00:00', ma)
    so = lambda loc, da: a.get(f'{T}tb?loc={loc}&da={da}')[1]  # noqa: E731
    kt('lọc theo nơi: số trên tab bằng số dòng trong danh sách', [(so('chua', d)['theo']['chua'], so('lam', d)['theo']['lam']) for d in ('mot', 'hai', 'chung', 'la')] == [(so('chua', d)['tong'], so('lam', d)['tong']) for d in ('mot', 'hai', 'chung', 'la')] == [(2, 1), (1, 1), (1, 1), (0, 0)], so('chua', 'mot'))
    kt('số trên chuông vẫn là của mọi nơi', so('chua', 'mot')['chua'] == 4 and so('chua', 'mot')['gap'] == 1 and 'theo' not in a.get(T + 'tb?loc=chua')[1])
    kt('người khác không thấy', b.get(f'{T}tb?loc=chua&da=mot')[1]['theo'] == {'chua': 0, 'gap': 0, 'lam': 0})

    # ---------- Việc của mục tiêu ----------
    q = (dt.date.today().month + 2) // 3
    m.crm("INSERT INTO muc_tieu(id,quy,ten,ai,tao_boi,tao) VALUES(900,?,'Mục tiêu thử',?,?,?)", f'{dt.date.today().year}-{q}', I['a'], I['chu'], ngay(0))
    m.crm("INSERT INTO ket_qua(id,muc_tieu_id,ten,nguon,dv,dau,dich,ai) VALUES(900,900,'Số thử','tay','việc',0,100,?)", I['a'])
    for i in range(18):
        m.crm("INSERT INTO giao_viec(ten,xong_khi,han,ai,giao,tt,tao,kq_id) VALUES(?,'x',?,?,?,1,?,900)", f'Việc {i}', ngay(5), I['a' if i < 15 else 'b'], I['chu'], ngay(0))
    ct = {k: u.get(T + 'muc-tieu/mot?id=900')[1] for k, u in (('a', a), ('chu', chu))}
    kt('chi tiết mục tiêu: 12 việc đầu, đủ số còn lại và số việc của người khác', [(len(d['viec']), d['viec_tong'], d['viec_khac']) for d in (ct['a'], ct['chu'])] == [(12, 15, 3), (12, 18, 0)], {k: {i: v for i, v in d.items() if i != 'viec'} for k, d in ct.items()})
    r = a.get(f'{T}muc-tieu?quy={dt.date.today().year}-{q}')[1]
    kt('cộng lại bằng số việc ghi ở thẻ mục tiêu', [k['viec']['mo'] for x in r['ds'] if x['id'] == 900 for k in x['kq']] == [18], r)

    # ---------- Trang của tôi: khách mới ----------
    x1 = a.get(T + 'trang-toi')[1]
    if x1['so'] is None:
        m.crm('UPDATE thanh_vien SET nguoi_id=1 WHERE tai_khoan_id=?', I['a'])
    else:
        m.crm('UPDATE thanh_vien SET nguoi_id=1 WHERE tai_khoan_id=? AND nguoi_id IS NULL', I['a'])
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'x', khach=6, khach_moi=2)]))
    u = a.get(f'{T}trang-toi?tu={ngay(-1)}&den={ngay(0)}')[1]['so']
    kt('Trang của tôi có riêng khách mới và khách đang giữ', u and u['khach_moi'] > 0 and u['khach'] == 3 * u['khach_moi'], u)

    # ---------- Vinh danh thiếu dự án thì phải nói ----------
    kt('đủ dự án thì không báo thiếu', a.get(T + 'vinh-danh?ky=thang')[1]['thieu'] == 0)
    m.ghi_so('hai', {'loi': 'Dự án đang bận'})
    r = a.get(T + 'vinh-danh?ky=thang_truoc')[1]
    with open(os.path.join(GOC, 'trung_tam/web/js/vinh-danh.js'), encoding='utf-8') as f:
        kt('một dự án lỗi thì bảng vinh danh báo thiếu một, không lộ tên dự án', r['thieu'] == 1 and 'hai' not in [n['ma'] for n in r['nguon']] and '${D.thieu} dự án chưa trả lời' in f.read(), r['thieu'])

    # ---------- Màn dùng đúng các số trên ----------
    if not shutil.which('node'):
        print('  phần màn hình: CHƯA thử, máy này không có Node')
    else:
        W = 'trung_tam/web/js/'
        viec = doan(W + 'trang-toi.js', '  const theViec = V =>', '</p>`); };') + '; return theViec;'
        oso = doan(W + 'trang-toi.js', '  const oSo = (D, s, k) =>', '}])] }); };') + '; return oSo;'
        th = doan(W + 'viec-bang.js', '  MT.veTong = async (el, q) =>', '\n  };') + '; return MT.veTong;'
        con = doan(W + 'mt-chi-tiet.js', '  const conViec = C =>', "` : ''; };") + '; return conViec;'
        nhom = doan('loi/web/js/chuong.js', '  const nhom = ds =>', '\n  };') + '; return nhom;'
        D = {'cty': {'khach': 50}}
        ca = [f'return (...a) => (() => {{ {x} }})()(...a);' for x in (viec, oso, th, con, nhom)]
        o = man([ca[0], toi], [ca[1], D, {'khach': 6, 'khach_moi': 2, 'lien_he': 0}, 'nay'], [ca[2], tong, {}], [ca[3], {'viec': [0] * 12, 'viec_tong': 15, 'viec_khac': 3}], [ca[3], {'viec': [0], 'viec_tong': 1, 'viec_khac': 0}],
                [ca[4], [{'muc': 'lam', 'doc': '', 'luc': ngay(0)}] * 2])
        kt('Trang của tôi: việc đã nộp không bị đếm là trễ', re.search(r'<b class="so">(\d+)</b>trễ hạn', str(o[0])) and re.search(r'<b class="so">(\d+)</b>trễ hạn', o[0])[1] == '1' and 'Chờ duyệt' in o[0], o[0])
        kt('Trang của tôi: ô Khách mới lấy khách tạo trong kỳ', o[1][:1] == '[' and next(i['so'] for i in json.loads(o[1]) if i['ten'] == 'Khách mới') == 2, o[1])
        the = {i['ten']: i for i in json.loads(re.search(r'\[\{.*?\}\]', str(o[2]))[0])} if '[{' in str(o[2]) else {}
        kt('Tổng hợp: ô Đang mở bằng số đang có, ô Xong hôm nay mở đúng bộ lọc', the and the['Đang mở']['so'] == 2 and the['Xong hôm nay']['href'].endswith('cot=xong&xong=nay'), o[2])
        kt('mục tiêu: nói rõ còn bao nhiêu việc', 'Còn 3 việc nữa' in o[3] and '3 việc của người khác' in o[3] and o[4] == '', o[3:5])
        kt('đầu nhóm thông báo không ghi số của riêng trang đang tải', 'Cần làm' in str(o[5]) and ' tin' not in str(o[5]), o[5])
        with open(os.path.join(GOC, W + 'thong-bao.js'), encoding='utf-8') as f:
            kt('màn Thông báo: số trên tab theo nơi đang lọc', 'TB.so(k, D.theo || D)' in f.read())
