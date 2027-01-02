"""Kiểm một chỉ tiêu ra cùng một số ở mọi màn của Phòng AI và Phòng Công nghệ: Phòng Claude, Phòng AI, Sổ yêu cầu, Báo cáo, Đội agent, Báo cáo đội AI, Điều phối. Số trên ô bằng danh sách mở ra.
Chạy: python3 -X utf8 -B trung_tam/kiem/so_khop_kiem.py. Sổ yêu cầu, nhánh, luồng đều bịa, không gọi ra ngoài."""
import datetime as dt
import json
import os
import shutil
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
JS = r'''const fs = require('fs'), noi = v => Array.isArray(v) ? v.map(noi).join('') : v == null || v === false ? '' : String(v), K = JSON.parse(process.argv[2]), kq = {};
const html = (s, ...v) => s.reduce((a, x, i) => a + noi(v[i - 1]) + x), fmt = new Proxy({ so: String }, { get: (o, k) => o[k] || (x => String(x ?? '')) }), rong = () => '', vat = {};
const nap = (t, ten, ra) => new Function(...Object.keys(ten), fs.readFileSync(K.noi + t, 'utf8') + ';' + ra)(...Object.values(ten));
const sb = nap('sa-ban-ai.js', { window: {}, html, fmt, api: {} }, 'return window.SaBanAi');
kq.ai = K.ai.map(a => ({ man: sb.nut(a, false).man.map(x => x[1]), the: sb.the(a) }));
const bang = nap('phong-claude-bang.js', { html, fmt, ve: rong, on: rong, chon: rong, phanTrang: rong, trong: rong, icon: rong, soDong: () => 20, $: s => vat[s] ||= {}, PC_BUOC: [], PC_TEN: {}, PC_XONG: b => b === 'xong', pcDangChay: () => () => false, pcGiay: () => 0, pcIm: () => '', document: { activeElement: null } }, 'return pcBang')({ contains: () => false });
bang.dat(K.claude); kq.bang = vat['[data-so-luong]'].textContent;
(async () => {
  let o; const Tam = { nhom: x => { o = x.ds; throw new Error('du'); } }, chung = { html, fmt, Tam, icon: rong, plThe: rong, ve: rong, on: rong, chon: rong, trong: rong, $: rong, $$: rong, NS: { nutHinh: rong, khoiHinh: rong }, thanhKy: rong };
  await nap('pl-doi-bc.js', { ...chung, App: {}, api: { get: async () => K.doi }, plMat: rong }, 'return veDoiBC')({}, {}).catch(e => { if (e.message !== 'du') throw e; });
  kq.doi = o; let man;
  nap('so-yeu-cau.js', { ...chung, App: { page: (_, x) => { man = x; } }, api: { get: async u => u.endsWith('/duyet') ? { dem: { moi: 0 } } : K.so }, ky: { doc: () => ['het', '', ''] }, soDong: () => 20, ycTab: rong, chuDau: rong, ycDuyet: rong, ycLichSu: rong }, '');
  await man.render({}, {}).catch(e => { if (e.message !== 'du') throw e; });
  kq.so = o; console.log(JSON.stringify(kq));
})();'''


def luc(phut=0):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def ngay(n, gio):
    return f'{dt.date.today() - dt.timedelta(days=n)}T{gio}'


# Giờ trong Sổ chỉ tới phút; để lọt giây thì Python 3.14 trên GitHub báo hỏng
def dong(i, tt='xong', l=None, **k):
    return {'id': f'kt-{i}', 'luc': (l or ngay(0, '00:00'))[:16], 'xong_luc': '', 'phien': 'x', 'kieu': 'yeu_cau', 'nguon': 'claude', 'nguon_ten': 'x', 'nguon_link': '', 'nhom': 'kiem', 'tt': tt, 'hoi': f'Việc {i}', 'ket_qua': '', 'van_de': '', 'giai_phap': '',
            'loai_vd': '', 'ban': '', 'ma': '', 'tk': 'lc', 'tham_chieu': [], 'tien_trinh': [], '_tim': '', **k}


with May(0) as m:
    kt = m.kt
    DUONG = ['/tt/api/so-yeu-cau', '/tt/api/phong-claude', '/tt/api/phong-lap-trinh/bao-cao', '/tt/api/phong-lap-trinh/dieu-phoi', '/tt/api/doi-ai/bao-cao']
    kt('người không giao việc cho đội không đọc được màn nào', [n.get(d)[0] for n in map(m.nguoi, ('a', 'gd', 'chu')) for d in DUONG] == [403] * 15)
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    from trung_tam import lo_trinh as LT, nen, nv_ai_bc as NB, nv_ai_ca as CA, phong_ai as AI, phong_claude as P, pl_bao_cao as BC, pl_dau_vao as DV, pl_dieu_phoi as DP, pl_hang as H, so_yeu_cau as S
    nen.DB_PATH, nen.DU_LIEU = os.path.join(m.tam, 'trung-tam', 'crm.db'), m.tam

    class X:
        def __init__(self, **q):
            self.q, self.user = q, {'id': 1, 'vai_he_thong': 'chu', 'ten_dang_nhap': 'quyetthang', 'ten': 'x'}
    that = S.doc()

    # ---------- Duyệt việc, Sổ yêu cầu, Phòng Claude, đội AI ----------
    for i, tt in enumerate(('hang', 'hang', 'hang', 'moi', 'moi', 'gui')):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,uu) VALUES(?,?,'tay',?,?,?,3)", (90_000 + i, f'tay:kt{i}', f'Việc duyệt {i}', tt, luc()))
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,uu) VALUES(90010,'so:kt-c1','so','Câu hỏi đã gom','loai',?,3)", (luc(),))
    S.doc = lambda: [dong('d', 'dang', luc(), duyet=['YC-90000']), dong('b', 'dang', ngay(1, '08:00')), dong('x', duyet=['YC-90001']), dong('c1', 'cho_ban'), dong('c2', 'cho_ban', duyet=['YC-90003']), dong('c3', 'cho_ban'), dong('c4', 'cho_ban', ngay(40, '08:00'), duyet=['YC-90004'])]
    yc, so = P.yeu_cau(), S.xem(X())
    kt('dữ liệu thử: một việc chờ làm, hai việc chờ duyệt, một câu còn ở sổ', (yc['duyet'], yc['moi'], yc['ban']) == (1, 2, 1), yc)
    cho = next(r['so'] for r in so['tk']['tt'] if r['khoa'] == 'cho_ban')
    kt('Chờ bạn ở sổ trừ phần đã đưa sang Duyệt việc thì bằng Phòng Claude', (cho, so['tk']['da_chuyen']) == (4, 3) and cho - so['tk']['da_chuyen'] == yc['ban'] == len(S.xem(X(tt='cho_ban'))['ds']) - 3, (so['tk'], yc))
    kt('lọc ngày thì phần đã đưa sang cũng theo ngày', S.xem(X(tu=ngay(1, '')[:10]))['tk']['da_chuyen'] == 2)
    ca = {v['khoa']: v['so'] for v in CA.do('cn')}
    san = sum(v['ngan'] == 'san' for v in DV.gom())
    kt('đội AI đếm việc chờ nhận, chờ duyệt bằng Phòng Claude và Đầu vào', (ca['yc:hang'], ca['yc:moi'], san) == (yc['duyet'], yc['moi'], yc['duyet']), (ca['yc:hang'], ca['yc:moi'], san))

    # ---------- Báo cáo đội AI ----------
    bc = NB.bao_cao(X(ky='ngay'))
    phan = sum(n['phan']['toi']['so'] for n in bc['nguoi'])
    kt('một việc chia nhiều vai vẫn là một việc sắp tới, bằng Đầu vào', bc['toi'] == san == 1 < phan, (bc['toi'], phan))
    cu = NB.bao_cao(X(ky='ngay', ngay=ngay(3, '')[:10]))
    kt('xem ngày cũ thì không có việc sắp tới', (cu['toi'], sum(n['phan']['toi']['so'] for n in cu['nguoi'])) == (0, 0))

    # ---------- Phòng AI ----------
    bao = lambda phien, luong, **k: P.luu(P.doc_than(json.dumps({'phien': [{'ma': phien, 'ten': phien, 'tt': 'chay'}], 'luong': [{'ma': f'l{i}', 'phien': phien, 'ten': f'Luồng {i}', 'buoc': b, 'tu': luc(5), 'luc': luc(), 'ghi': ''} for i, b in enumerate(luong)], **k})))  # noqa: E731
    bao('pa', ['viet'] * 5)
    a0 = AI.gom()
    bao('pa', ['viet'] * 5, kiem={'dang': 0, 'dat': 1, 'hong': 0, 'ghi': ''})
    a1 = AI.gom()
    kt('chưa có tin kiểm thì nói là chưa, có tin thì số 0 là thật', (a0['cu'], a0['kiem']['co'], a1['kiem']['co'], a1['kiem']['dang']) == (False, False, True, 0), (a0['kiem'], a1['kiem']))
    lt = {r['k']: r['so'] for r in LT.tong()['tt']}
    kt('dữ liệu thử: luồng nhiều hơn yêu cầu', a1['lam'] == 5 > a1['dang'] == sum(lt.get(k, 0) for k in ('dang', 'gui', 'vuong')) == 2, (a1['lam'], a1['dang'], lt))
    kt('việc trong sổ bỏ từ hôm qua: Lộ trình, Phòng AI, Đầu vào đều không đếm là đang làm', lt['bo'] == 1 == sum(v['ngan'] == 'bo' for v in DV.gom()) and LT.viec('sap', '', '', 'Việc b', 1, 20)['ds'][0]['ten_tt'] == 'Chưa ai làm', lt)

    # ---------- Một phiên, bảng luồng ----------
    bao('pb', ['xong'] * 5 + ['viet'])
    c.execute("UPDATE pc_luong SET luc=? WHERE phien='pb' AND buoc='xong'", (luc(60 * 48),))
    hop = P.viec('phien', 'pb')
    kt('hộp một phiên: số xong, tất cả bằng đúng danh sách', {s['k']: s['so'] for s in hop['so']} == {'chay': 1, 'xong': 0, 'tong': 1} and hop['tong'] == len(hop['ds']) == 1, hop)
    c.execute("UPDATE pc_luong SET buoc='xong',luc=? WHERE phien='pb'", (luc(60 * 48),))
    c.execute("UPDATE pc_phien SET xong=9,tong=9 WHERE ma='pb'")
    hop = P.viec('phien', 'pb')
    kt('mọi luồng xong đã lâu thì là 0, không lấy lại số cũ phiên tự khai', [s['so'] for s in hop['so']] == [0, 0, 0] and hop['tong'] == 0, hop)
    for p in ('pc', 'pd'):
        bao(p, ['xong'] * 80)
    r = P.tong()
    kt('bảng cắt 120 luồng nhưng vẫn nói tổng thật', len(r['luong']) == 120 and r['chang']['lam']['luong'] == 165 and r['tom']['xong'] == 160, (len(r['luong']), r['chang']['lam'], r['tom']))

    # ---------- Báo cáo ----------
    ag = lambda *ds: [{'ma': a, 'viec': 'làm', 'ket_qua': 'xong'} for a in ds]  # noqa: E731
    buoc = lambda ai, l='2026-12-30T08:00': [{'ten': 'Viết', 'luc': l, 'ai': ai}]  # noqa: E731
    S.doc = lambda: [dong('1', agent=ag('lap-trinh-may', 'lap-trinh-may'), bai_hoc='Nhớ kiểm', loai_vd='loi', van_de='Hỏng'), dong('2', l=ngay(1, '23:59'), tien_trinh=buoc(['dua-len', 'kiem-thu']), van_de='Chỉ ghi chú'),
                     dong('3', l=ngay(6, '00:00'), agent=ag('kiem-thu'), tien_trinh=buoc('kiem-thu'), bai_hoc='Không có.'), dong('4', l=ngay(7, '23:59'), tien_trinh=buoc(['bao-mat'], ''), bai_hoc='Bài cũ', tk='qt')]
    lay = lambda **k: BC.bao_cao(X(moi='100', **k))  # noqa: E731
    kt('1 ngày là hôm nay, 7 ngày là bảy ngày lịch kể cả hôm nay, bằng Sổ yêu cầu', [lay(ngay=str(n))['tong'] for n in (1, 7, 30, 0)] == [1, 3, 4, 4] and [S.xem(X(tu=ngay(n - 1, '')[:10]))['tk']['viec'] for n in (1, 7, 30)] == [1, 3, 4], [lay(ngay=str(n))['tong'] for n in (1, 7, 30, 0)])
    d = lay(ngay='0')
    so_ag = {a['ma']: a['so'] for a in d['agent'] if a['so']}
    kt('mỗi agent một lần cho mỗi việc, tính cả người ghi ở bước đã xong', so_ag == {'lap-trinh-may': 1, 'dua-len': 1, 'kiem-thu': 2}, so_ag)
    kt('mở một việc thấy đủ agent đã đếm', {r['id']: sorted(a['ma'] for a in r['agent']) for r in d['ds']} == {'kt-1': ['lap-trinh-may'], 'kt-2': ['dua-len', 'kiem-thu'], 'kt-3': ['kiem-thu'], 'kt-4': []}, d['ds'])
    kt('nhãn Có vướng trên dòng bằng ô và bộ lọc', sum(r['co_vd'] for r in d['ds']) == lay(ngay='0', chi='vuong')['tong'] == sum(t['vuong'] for t in d['tk']) == 1)
    kt('ô bài học theo kỳ, bằng bộ lọc Có rút kinh nghiệm', all(sum(t['bai'] for t in lay(ngay=n)['tk']) == lay(ngay=n, chi='bai')['tong'] == dung for n, dung in (('1', 1), ('7', 1), ('0', 2))))

    def khop():
        r, hs = lay(ngay='0'), H.ho_so()
        return [(a['ma'], a['so'], hs[a['ma']]['viec'], lay(ngay='0', agent=a['ma'])['tong']) for a in r['agent'] if not a['so'] == hs[a['ma']]['viec'] == lay(ngay='0', agent=a['ma'])['tong']]
    kt('thẻ agent bằng danh sách mở ra và bằng hồ sơ Đội agent', not khop(), khop())
    S.doc = lambda: that
    kt('với Sổ thật cũng vậy', not khop(), khop())

    # ---------- Điều phối ----------
    def kho(*nhanh):
        sha = {n: f'{i:040x}' for i, (n, _) in enumerate(nhanh, 1)}
        g = {'ref': {'main': 'f' * 40, **{'viec/' + n: s for n, s in sha.items()}}, 'thay': {}, 'du': [], 'luc': luc(), 'loi': '', 'so': {}, 'chay': {n: {'nhanh': 'viec/' + n, 'sha': sha[n], 'kq': 'dang', 'chu': 'Sửa', 'tu': luc(p), 'xong': ''} for n, p in nhanh}}
        for k, v in (('pl_github', g), ('pl_git', {'loi': '', 'luc': luc(), 'nhanh': {}})):
            c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (k, json.dumps(v)))
        return [v['ma'] for v in DP.tong()['viec']]
    c.execute("INSERT INTO dp_phieu(id,tk,yc_id,viec,boi,luc) VALUES(1,'lc',90002,'Việc giao lc',1,?)", (luc(60),))
    kt('phiếu chưa ai nhận thì là một thẻ', kho() == ['p1'])
    kt('tài khoản khác làm việc đó sau lúc giao: một việc một thẻ', kho(('th-yc-90002-nut', 5)) == ['th-yc-90002-nut'], kho(('th-yc-90002-nut', 5)))
    kt('nhánh bỏ dở từ trước lúc giao không che phiếu mới, mã gần giống cũng không', kho(('th-yc-90002-nut', 300)) == ['th-yc-90002-nut', 'p1'] and 'p1' in kho(('th-yc-900021', 5)))

    # ---------- Chữ trên màn ----------
    if shutil.which('node'):
        gl = {**a1['golive'], 'cho': '9.1', 'tt': 'cho_duyet'}
        than = {'noi': os.path.join(GOC, 'trung_tam', 'web', 'js') + os.sep, 'ai': [a0, {**a1, 'cho_len': 149, 'golive': gl}], 'claude': r, 'doi': bc, 'so': {**so, 'tong': 0, 'tk': {**so['tk'], 'tong': 0}}}
        tep = os.path.join(m.tam, 'kt-man.js')
        with open(tep, 'w', encoding='utf-8') as f:
            f.write(JS.replace('JSON.parse(process.argv[2])', "JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))"))
        with open(tep + 'on', 'w', encoding='utf-8') as f:
            json.dump(than, f)
        pr = subprocess.run(['node', tep, tep + 'on'], capture_output=True, text=True, encoding='utf-8', timeout=60)
        k = json.loads(pr.stdout) if pr.returncode == 0 else {}
        kt('chạy được phần vẽ của bốn màn', bool(k), pr.stderr[-900:])
        if k:
            kt('Phòng AI: Đang làm là số yêu cầu, chưa có tin kiểm thì gạch ngang, Chờ lên không cộng bản', [x['man'][2:] for x in k['ai']] == [['2', '–', str(a0['cho_len'])], ['2', '0', '149']], [x['man'] for x in k['ai']])
            kt('bản chờ duyệt có dòng riêng, không có bản thì không có dòng', 'Bản 9.1</a>' in k['ai'][1]['the'] and 'Chờ bạn duyệt lên' not in k['ai'][0]['the'])
            kt('bảng luồng ghi số đang liệt kê trên tổng thật', k['bang'] == '120 trên 165 luồng', k['bang'])
            o = {x['khoa']: x for x in k['doi']}
            kt('ô Việc sắp tới là số việc, nói rõ chia mấy phần', o['toi']['so'] == 1 and o['toi']['phu'] == f'chia {phan} phần cho các vai' and o['xong']['phu'].startswith('phần việc'), o['toi'])
            kt('ô Chờ bạn của sổ nói phần đã đưa sang Duyệt việc', [x.get('phu') for x in k['so'] if x.get('phu')] == ['3 đã đưa sang Duyệt việc'], k['so'])
    c.close()
