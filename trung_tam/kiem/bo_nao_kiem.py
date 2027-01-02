"""Bản đồ bộ não: nạp, che thông tin nhạy cảm, đánh dấu mục mới, ai xem được gì, nút Cập nhật từ Claude. Dữ liệu trong bài đều là bịa."""
import gzip
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ns_chung as C  # noqa: E402

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def ban(ma, ten='Bản đồ mẫu', tt='c', them=()):
    muc = [{'id': 'a1', 'tt': tt, 'ten': 'Mục một', 'mo': 'Chốt 12/12/2026, ngân sách 25 triệu, gọi 0912 345 678, máy 10.1.2.3', 'noi': ['b1', 'khong-co', 'a1'], 'link': 'https://claude.ai/artifact/abc#x'},
           {'id': 'a2', 'tt': 't', 'ten': 'Mục hai', 'mo': 'Còn trống', 'noi': [], 'link': 'javascript:alert(1)'}, *them]
    return {'ma': ma, 'ten': ten, 'ban': '1-a', 'link': 'https://claude.ai/artifact/abc', 'chan': '', 'quyet': [{'hoi': 'Chọn gì?', 'cham': 'Trễ', 'khuyen': 'Làm A', 'han': '31/12', 'muc': 'a1'}],
            'vung': [{'id': 'v1', 'ten': 'Vùng một', 'mo': 'Mô tả', 'x': .2, 'y': .3, 'muc': muc}, {'id': 'v2', 'ten': 'Vùng hai', 'mo': '', 'x': .7, 'y': .6, 'muc': [{'id': 'b1', 'tt': 'd', 'ten': 'Mục ba', 'mo': 'Đề xuất', 'noi': [], 'link': ''}]}]}


# Chạy mã thật của màn trong Node, trình duyệt và máy vẽ giả tối thiểu: các lỗi chỉ lộ khi hai lượt chạy lệch nhau
JS = r"""
const fs = require('fs'), vm = require('vm'), goc = process.argv[2] + '/bo-nao', cho = ms => new Promise(r => setTimeout(r, ms)), kq = [];
const gia = () => new Proxy(function () { }, { get: (t, k) => k in t && k !== 'name' && k !== 'length' ? t[k] : k === Symbol.toPrimitive ? () => 1 : k === Symbol.iterator ? function* () { } : k === 'then' ? undefined : (t[k] = gia()), set: (t, k, v) => { t[k] = v; return true; }, apply: () => gia(), construct: () => gia() });
const quan = class { observe() { } disconnect() { } };
const mo = (tep, them) => { const w = { console, setTimeout, clearTimeout, setInterval, clearInterval, performance, _i: {}, devicePixelRatio: 1, matchMedia: () => ({ matches: false }), ResizeObserver: quan, IntersectionObserver: quan, Image: class { set src(v) { setTimeout(() => this.onload(), 5); } }, requestAnimationFrame: f => setTimeout(() => f(performance.now()), 5), cancelAnimationFrame: clearTimeout, ...them }; w.window = w; vm.runInNewContext(fs.readFileSync(goc + tep + '.js', 'utf8') + (tep === '-the' ? ';this.BN=window.BN;' : ''), w); return w; };
const ve3 = () => { const gl = gia(); gl.isContextLost = () => false; gl.getParameter = () => 4; gl.checkFramebufferStatus = () => gl.FRAMEBUFFER_COMPLETE; const cv = gia(); cv.getContext = () => gl; const lop = new Set(), khung = gia(); khung.isConnected = true; khung.getBoundingClientRect = () => ({ width: 300, height: 200, left: 0, top: 0 }); khung.classList = { add: x => lop.add(x), remove: x => lop.delete(x) }; const document = gia(); document.hidden = false; document.createElement = t => t === 'canvas' ? cv : gia(); return { cv, khung, lop, document }; };
(async () => {
  /* Lưu: lượt đầu trả về trễ hơn lượt sau */
  { let n = 0, may = ''; const w = mo('-the', { App: { toast() { } }, icon: () => '', html: () => '', api: { post: async (d, o) => { const i = n++; await cho(i ? 5 : 60); may = o.chang; return { ma: 'm', xep: { a: { chang: o.chang } } }; } } });
    w.BN.nap({ ban: [{ ma: 'm', quyet: [], vung: [{ muc: [{ id: 'a', noi: [] }] }] }] }); const m = w.BN.theo['m/a']; await Promise.all([w.BN.luu(m, { chang: '2027-3' }), w.BN.luu(m, { chang: '2027-1' })]);
    kq.push(['kéo thẻ hai lần liền, lượt đầu trả về trễ: màn vẫn theo lượt cuối', m.uu.chang === '2027-1' && may === '2027-1', m.uu.chang + ' ' + may]); kq.push(['link có mục trùng tên hàm sẵn có thì coi là không có', !w.BN.theo['__proto__'] && !w.BN.theo.toString]); }
  /* Rời màn khi còn một lượt vẽ đang chờ */
  { const v = ve3(); let n = 0; const H = gia(); H.MAX = 4; H.hinh = () => [0, 0, 0]; const w = mo('-3d', { document: v.document, NaoHinh: H, NaoBoiCanh: { lay: () => ({ ma: 'may', sang: true }) } }); w.NaoCanh(v.khung, { canh: 'may', neo: () => n++ }); await cho(120); const dang = n; v.khung.isConnected = false; await cho(20); const roi = n; await cho(120);
    kq.push(['não đang hiện thì vẽ, rời màn thì thôi vẽ', dang > 0 && n === roi, [dang, roi, n]]); }
  /* Đổi sang cảnh vũ trụ thứ hai lúc cảnh đầu còn tải, cảnh sau tải lâu hơn */
  { const v = ve3(), canh = () => ({ N0: 1, N: [0, 2], QUANG: 1, SANG: 1, muc: [], nap() { }, huy() { }, xep() { }, than() { }, tren() { }, neo: () => [], vung: () => [], gan() { }, xa: () => 5 }); let cham = 5;
    const T = { kho: () => { const l = cham, K = gia(); K.giu = x => x; K.san = () => cho(l); return K; }, troi: () => gia(), khoiNhieu: () => gia() }, C = { a: canh, b: canh }, w = mo('-vu-tru', { document: v.document, NaoHinh: gia(), NaoTroi: T, NaoVuTruCanh: C, NaoBoiCanh: { lay: ma => ({ ma }) } });
    const m = w.NaoVuTru(v.khung, { canh: 'a', neo() { } }); cham = 80; await m.doiCanh('b'); await cho(80); kq.push(['đổi cảnh vũ trụ lúc cảnh đầu đang tải thì vẫn hiện', !v.lop.has('cho') && v.cv.doNet().khung > 0, [...v.lop, v.cv.doNet().khung]]);
    w.NaoVuTru(v.khung, { canh: 'a', neo() { } }).huy(); kq.push(['bỏ cảnh đang tải thì tắt luôn quầng chờ', !v.lop.has('cho')]); }
  /* Chọn cảnh tải lâu rồi chọn ngay cảnh khác */
  { let nho = 'may', doi, man; const dung = [], lop = {}, san = gia(); san.isConnected = true; san.classList = { toggle: (k, v) => { lop[k] = v; }, add() { } }; const el = gia(); const D = { nay: '2026-12-28', chang: {}, ban: [{ ma: 'm', ten: 'M', vung: [], muc: [], quyet: [] }] };
    const w = mo('', { App: { page: (k, o) => { man = o; }, toast() { } }, BN: { A: '', MAU: ['#ffffff'], D, giu: true, trong: () => [], viec: () => [], theo: {}, ganXong: (e, f) => f(), khiDoi() { } }, location: { hash: '' }, html: () => '', icon: () => '', ve() { }, on() { }, trong: () => '', dienThoai: () => false, taiJs: async () => { }, $: k => k === '.bn-san' ? san : gia(), $$: () => [], soNgay: () => 0, fmt: gia(), CSS: { escape: x => x },
      NaoBoiCanh: { MAC_DINH: 'may', DS: ['may', 'lau', 'nhanh'].map(ma => ({ ma })), lay: ma => ({ ma }), nho: v => (nho = v || nho), nap: ma => cho(ma === 'lau' ? 80 : 5), chon: (a, b, f) => { doi = f; }, dung: (cu, k, goi) => { dung.push(goi.canh); return null; } } });
    await man.render(el, {}); await cho(30); for (const m of ['lau', 'nhanh']) { nho = m; doi(m); } await cho(150); kq.push(['chọn hai bối cảnh liền nhau: hiện đúng cảnh chọn sau', dung.at(-1) === 'nhanh' && lop['canh-nhanh'] === true && !lop['canh-lau'], dung]); }
  console.log(JSON.stringify(kq)); process.exit(0);
})().catch(e => { console.log(JSON.stringify([...kq, ['chạy được phần thử màn', false, e.stack]])); process.exit(0); });
"""

with C.May(8799) as m:
    mt = {**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an'), 'PYTHONUTF8': '1'}
    chu, gd, a = m.nguoi('chu'), m.nguoi('gd'), m.nguoi('a')

    def lenh(*ds):
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-m', 'trung_tam.bo_nao', *ds], cwd=GOC, env=mt, capture_output=True, text=True, encoding='utf-8')
        return r.returncode, (r.stdout.strip().splitlines() or [r.stderr[-300:]])[-1]

    def nap(goi):
        t = os.path.join(m.tam, 'goi.json')
        with open(t, 'w', encoding='utf-8') as f:
            json.dump(goi, f, ensure_ascii=False)
        return lenh('nap', t)

    ma, kq = chu.get('/tt/api/bo-nao')
    m.kt('chưa nạp thì chỉ có bản đồ bài học máy tự dựng, không lỗi', ma == 200 and [x['ma'] for x in kq['ds']] == ['bai-hoc-crm'] and not kq['cho'], kq)
    sys.path.insert(0, GOC)
    from trung_tam import bo_nao_kn as BK, kinh_nghiem as K
    bh = chu.get('/tt/api/bo-nao/xem?ma=bai-hoc-crm')[1]
    mbh = {x['ten']: x for v in bh['vung'] for x in v['muc']}
    m.kt('bản đồ bài học đủ mọi bài trong kho, mỗi mảng một vùng, chưa có gì chặn thì là còn trống', len(mbh) == len(K.doc()) and {v['ten'] for v in bh['vung']} == {K.MANG[d['mang']] for d in K.doc()} and all((mbh[d['ten']]['tt'] == 't') == (d['chan']['loai'] == 'chua') for d in K.doc()), len(mbh))
    m.kt('mỗi bài nói lần sau làm gì, ai cần đọc, máy chặn hay phải nhớ', all(x['mo'].startswith('Lần sau: ') and 'Dành cho: ' in x['mo'] and x['ngay'] and ('Máy tự chặn' in x['mo'] or 'phải nhớ' in x['mo'] or 'Chưa có gì chặn' in x['mo']) for x in mbh.values()), [t for t, x in mbh.items() if 'Dành cho: ' not in x['mo']])
    from trung_tam import bo_nao as BN
    that = K.doc
    lam = lambda ds: BN.lam_sach((setattr(K, 'doc', lambda: ds), BK.dung())[1], '2027-01-02')  # noqa: E731
    cu, moi = lam(that()[1:]), lam(that())
    K.doc = that
    m.kt('thêm một bài thì chỉ đúng một mục mới, các mục khác giữ mã', BN.so_doi(cu, moi, 'x')[::2] == (1, 0), BN.so_doi(cu, moi, 'x'))
    m.kt('bộ che số tiền không nuốt chữ của bài', not [t for t, x in mbh.items() if '[số ' in x['mo'] or '[địa chỉ' in x['mo']], [t for t, x in mbh.items() if '[số ' in x['mo']])
    tm = BK.tom()
    m.kt('phần Bạn nên nhớ: số cộng lại bằng cả kho, lúc nào cũng có câu nhắc, bài nêu ra đều có trên bản đồ', tm['may'] + tm['nho'] == len(K.doc()) and all(k['bai'] for k in tm['nhac']) and {d['id'] for k in tm['nhac'] for d in k['bai']} <= {x['id'] for x in mbh.values()}, tm)
    m.kt('mỗi mảng đều có chỗ trên hình não', set(BK.VUNG) == set(K.MANG))
    ma, kq = nap({'ban': [ban('cong-ty', 'Cả công ty'), ban('mau', 'Dự án mẫu')]})
    m.kt('nạp hai bản đồ', ma == 0, kq)
    ma, d = chu.get('/tt/api/bo-nao/xem?ma=cong-ty')
    muc = {x['id']: x for v in d.get('vung', []) for x in v['muc']}
    m.kt('số tiền, số điện thoại, địa chỉ máy bị che', all(t in muc['a1']['mo'] for t in ('[số tiền]', '[số điện thoại]', '[địa chỉ máy]')) and '25 triệu' not in json.dumps(d, ensure_ascii=False), muc['a1'])
    m.kt('link không phải https bị bỏ, link đúng được giữ', muc['a2']['link'] == '' and muc['a1']['link'].startswith('https://claude.ai/'), muc)
    m.kt('nối tới mã không có hoặc chính nó thì bỏ', muc['a1']['noi'] == ['b1'], muc['a1'])
    m.kt('lấy đúng ngày trong mô tả, ngày chưa tới thì không lấy', muc['a1']['ngay'] == '2026-12-12' and muc['a2']['ngay'] == '', muc['a1'])
    m.kt('lần nạp đầu không coi mục nào là mới', not any('them_luc' in x for x in muc.values()))

    # Cập nhật: đổi trạng thái, thêm mục
    ma, kq = nap({'ban': [ban('cong-ty', 'Cả công ty', 'd', [{'id': 'a9', 'tt': 'c', 'ten': 'Mục mới', 'mo': '', 'noi': [], 'link': ''}])]})
    d = chu.get('/tt/api/bo-nao/xem?ma=cong-ty')[1]
    muc = {x['id']: x for v in d['vung'] for x in v['muc']}
    m.kt('đếm đúng thêm 1, đổi 1', json.loads(kq)[0] == {'ma': 'cong-ty', 'them': 1, 'doi': 1, 'bot': 0}, kq)
    m.kt('đánh dấu mục mới và mục đổi trạng thái', 'them_luc' in muc['a9'] and muc['a1']['tt_cu'] == 'c' and 'doi_luc' not in muc['a2'], muc)
    m.kt('lịch sử có hai lần', len(d['lan']) == 2, d['lan'])

    # Gói hỏng: không ghi gì
    hong = [{'ban': [ban('cong-ty'), {**ban('mau'), 'vung': 'x'}]}, {'ban': 'x'}, [], {'ban': [ban('../x')]}, {'ban': [ban('mau'), ban('mau')]}, {'ban': [ban('mau', tt='z')]}, {'ban': [{**ban('mau'), 'ten': 5}]}]
    m.kt('gói hỏng đều bị từ chối bằng lời dễ hiểu', all(nap(h)[0] == 1 for h in hong), [nap(h) for h in hong])
    m.kt('gói hỏng không đụng bản đang có', chu.get('/tt/api/bo-nao/xem?ma=cong-ty')[1]['ten'] == 'Cả công ty')

    # Ai xem được gì
    m.kt('nhân viên không vào được', a.get('/tt/api/bo-nao')[0] == 403 and a.get('/tt/api/bo-nao/xem?ma=mau')[0] == 403 and a.post('/tt/api/bo-nao/cap-nhat')[0] == 403)
    m.kt('giám đốc chưa ở dự án nào thì không thấy gì', gd.get('/tt/api/bo-nao')[1]['ds'] == [] and gd.get('/tt/api/bo-nao/xem?ma=mau')[0] == 404)
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
    uid = c.execute("SELECT id FROM tai_khoan WHERE ten_dang_nhap='gd'").fetchone()[0]
    c.execute("INSERT INTO du_an(ma,ten) VALUES('mau','Dự án mẫu')")
    c.execute("INSERT INTO thanh_vien(tai_khoan_id,du_an_id,mo) VALUES(?,(SELECT id FROM du_an WHERE ma='mau'),1)", (uid,))
    c.commit()
    c.close()
    ma, kq = gd.get('/tt/api/bo-nao')
    m.kt('giám đốc chỉ thấy dự án mình ở, không thấy bản của công ty', [x['ma'] for x in kq['ds']] == ['mau'] and gd.get('/tt/api/bo-nao/xem?ma=cong-ty')[0] == 404, kq)
    m.kt('giám đốc không nhận link trang gốc', gd.get('/tt/api/bo-nao/xem?ma=mau')[1]['link'] == '' and 'claude.ai/artifact/abc' not in str(gd.get('/tt/api/bo-nao/xem?ma=mau')[1]) + str(gd.get('/tt/api/bo-nao/het')[1]))

    # Nút Cập nhật từ Claude
    m.gio('2026-12-22T09:00:00')
    kq = chu.post('/tt/api/bo-nao/cap-nhat')[1]
    m.gio('2026-12-22T09:05:00')
    kq2 = gd.post('/tt/api/bo-nao/cap-nhat')[1]
    m.kt('bấm cập nhật thì ghi yêu cầu, người sau bấm không ghi chồng', kq['cho'] and kq2['yc_luc'] == kq['yc_luc'], (kq, kq2))
    m.kt('lệnh xem báo có yêu cầu đang chờ và phiên bản đang giữ', json.loads(lenh('xem')[1])['cho'] and json.loads(lenh('xem')[1])['ban']['mau'] == '1-a', lenh('xem'))
    m.gio('2026-12-22T09:10:00')
    nap({'ban': []})
    m.kt('Claude xem xong mà không có gì mới thì hết chờ', not chu.get('/tt/api/bo-nao')[1]['cho'], chu.get('/tt/api/bo-nao')[1])

    # ---- Việc nào trước, quý nào, đã giao ai (bo_nao_ke.py) ----
    m.gio('2026-12-28T08:00:00')
    muc = lambda i, tt, ten, mo='', noi=(): {'id': i, 'tt': tt, 'ten': ten, 'mo': mo, 'noi': list(noi), 'link': ''}
    b = ban('mau', 'Dự án mẫu') | {'quyet': [{'hoi': 'Chọn gì?', 'cham': '', 'khuyen': '', 'han': '31/12/2026', 'muc': 'k1'}], 'chang': [{'quy': '2027-1', 'ten': 'Vững nền', 'dich': 'Có bản sao'}]}
    b['vung'][1]['muc'] = [muc('b1', 'c', 'Đã xong'), muc('k1', 't', 'Việc cần quyết'), muc('k2', 'd', 'Việc tháng Tư', 'Làm vào 04/2027'), muc('k3', 'd', 'Việc xa', 'Hạn 05/06/2029'), muc('k4', 'd', 'Việc thường'), muc('kq', 't', 'Việc quý 4/2026', 'Rủi ro cao, chưa giao')] + [muc(f'n{i}', 'd', f'Việc {i}') for i in range(40)]
    ma, kq = nap({'ban': [b]})
    m.kt('nạp bản đồ kèm chặng', ma == 0, kq)
    m.kt('chặng sai dạng bị từ chối', nap({'ban': [b | {'chang': [{'quy': 'x'}]}]})[0] == 1)

    def xep(ai=chu):
        o = ai.get('/tt/api/bo-nao/het')[1]
        return o, {i['id']: i.get('uu') for g in o['ban'] if g['ma'] == 'mau' for v in g['vung'] for i in v['muc']}
    o, u = xep()
    m.kt('năm quý từ quý này', o['quy'] == ['2026-4', '2027-1', '2027-2', '2027-3', '2027-4'], o['quy'])
    m.kt('việc cần quyết trong 3 ngày là gấp, có lý do đọc được', u['k1']['m'] == 'gap' and u['k1']['chang'] == '2026-4' and 'còn 3 ngày' in u['k1']['ly'][0], u['k1'])
    m.kt('mục đã có thì không xếp', u['b1'] is None)
    m.kt('ngày trong lời quyết định quý, xa quá thì để Sau', u['k2']['chang'] == '2027-2' and u['k3']['chang'] == 'sau', (u['k2'], u['k3']))
    dem = {q: sum(bool(i) and i['chang'] == q for i in u.values()) for q in (*o['quy'], 'sau')}
    m.kt('gợi ý không quá 8 việc một quý, quý sắp hết không nhận việc chưa có hạn', all(dem[q] <= 8 for q in o['quy']) and dem['2026-4'] == 2, dem)
    m.kt('chặng đề xuất hiện ra', o['chang']['mau']['2027-1'] == {'ten': 'Vững nền', 'dich': 'Có bản sao', 'de': True}, o['chang'])

    dat = lambda ai=chu, **k: ai.post('/tt/api/bo-nao/ke', {'ma': 'mau', 'muc': 'k4'} | k)
    ma, kq = dat(ghim=1, chang='2027-3')
    m.kt('ghim và chọn quý', ma == 200 and kq['xep']['k4']['m'] == 'gap' and kq['xep']['k4']['chang'] == '2027-3' and kq['xep']['k4']['chot'], kq)
    nap({'ban': [b | {'ban': '2-b'}]})
    m.kt('nạp bản mới vẫn giữ lựa chọn', xep()[1]['k4']['ghim'] == 1 and xep()[1]['k4']['chot'])
    m.kt('để sau thì xuống cuối', dat(ghim=-1, chang='')[1]['xep']['k4'] | {} and xep()[1]['k4']['chang'] == 'sau')
    dat(ghim=0)
    m.kt('bỏ hết lựa chọn thì về gợi ý', not xep()[1]['k4']['chot'] and xep()[1]['k4']['ghim'] == 0)
    m.kt('giá trị lạ bị từ chối', [dat(ghim=5)[0], dat(ghim='1')[0], dat(ghim=True)[0], dat(chang='2020-1')[0], dat(chang=['sau'])[0], dat()[0], dat(muc='zz', ghim=1)[0], dat(ma='zz', ghim=1)[0]] == [400] * 6 + [404] * 2)

    # Nối phiếu giao việc
    uid_a = next(n['id'] for n in chu.get('/tt/api/viec/giao')[1]['nguoi'] if n['ten'] == a.get('/tt/api/toi')[1]['user']['ten'])
    ma, v = chu.post('/tt/api/viec', {'ten': 'Việc cần quyết', 'xong_khi': 'Có quyết định', 'han': '2026-12-31', 'ai': uid_a})
    truoc = xep()[1]['k1']['d']
    ma, kq = chu.post('/tt/api/bo-nao/noi-viec', {'ma': 'mau', 'muc': 'k1', 'viec_id': v['id']})
    m.kt('nối phiếu: hiện người làm, bớt gấp', ma == 200 and kq['xep']['k1']['viec']['id'] == v['id'] and kq['xep']['k1']['d'] < truoc, kq['xep']['k1'])
    dat(chang='2026-4')
    m.gio('2027-01-03T08:00:00')
    m.kt('sang năm mới: việc đã chốt, việc ghi quý cũ dồn sang quý đang chạy', xep()[0]['quy'][0] == '2027-1' and (xep()[1]['k4']['chang'], xep()[1]['k4']['chot']) == ('2027-1', True) and xep()[1]['kq']['chang'] == '2027-1', (xep()[1]['k4'], xep()[1]['kq']))
    m.kt('phiếu trễ hạn thì gấp lại', 'đang trễ' in ' '.join(xep()[1]['k1']['ly']) and xep()[1]['k1']['m'] == 'gap', xep()[1]['k1'])
    m.gio('2026-12-28T09:00:00')
    dat(chang='')
    m.kt('phiếu không có thì 404, số lạ thì 400', [chu.post('/tt/api/bo-nao/noi-viec', {'ma': 'mau', 'muc': 'k1', 'viec_id': i})[0] for i in (99999, 'x', -1)] == [404, 400, 400])
    m.kt('bỏ nối', chu.post('/tt/api/bo-nao/noi-viec', {'ma': 'mau', 'muc': 'k1', 'viec_id': 0})[1]['xep']['k1']['viec'] is None)

    # Chặng
    ch = lambda ai, **k: ai.post('/tt/api/bo-nao/chang', {'ma': 'mau', 'quy': '2027-1', 'ten': 'Chặng một', 'dich': 'Đích'} | k)
    m.kt('sửa chặng đứng trên đề xuất, bỏ trống thì về đề xuất', ch(gd)[1]['chang']['2027-1'] == {'ten': 'Chặng một', 'dich': 'Đích', 'de': False} and ch(gd, ten='', dich='')[1]['chang']['2027-1']['de'])
    m.kt('chặng công ty chỉ Chủ hệ thống đặt', ch(gd, ma='*')[0] == 404 and ch(chu, ma='*')[0] == 200 and '*' not in gd.get('/tt/api/bo-nao/het')[1]['chang'])
    m.kt('quý lạ, thiếu tên bị từ chối', ch(chu, quy='2030-9')[0] == 400 and ch(chu, ten='')[0] == 400)

    # Bối cảnh: mỗi bối cảnh đủ mã vẽ, hình xem thử và kiểu nền
    js = open(os.path.join(GOC, 'trung_tam/web/js/bo-nao-canh.js'), encoding='utf-8').read()
    css = open(os.path.join(GOC, 'trung_tam/web/css/bo-nao-canh.css'), encoding='utf-8').read()
    canh = re.findall(r"\{ ma: '([\w-]+)', ten:", js)
    m.kt('sáu bối cảnh đều có hình xem thử, nền riêng', len(canh) == 6 and all(os.path.isfile(os.path.join(GOC, f'trung_tam/web/img/nao-canh-{c}.jpg')) and (c == 'dem' or re.search(rf'\.bn-san(\.|:is\([^)]*\.)canh-{c}\b', css)) for c in canh), canh)
    vu = re.findall(r"ma: '([\w-]+)'[^}]*vu: true", js)
    tep_vu = [open(os.path.join(GOC, f'trung_tam/web/js/bo-nao-{t}.js'), encoding='utf-8').read() for t in ('bau-troi', 'ngan-ha', 'hanh-tinh', 'vu-tru')]
    nen = sum(len(gzip.compress(t.encode('utf-8'), 9)) for t in tep_vu)
    m.kt('hai cảnh vũ trụ: mã tải riêng, mỗi tệp dưới 300 dòng, nén chưa tới 25 KB', vu == ['ngan-ha', 'hanh-tinh'] and all(t.count('\n') < 300 for t in tep_vu) and nen < 25000, (vu, nen))
    m.kt('cảnh vũ trụ không nằm trong gói nào của Trung tâm', not any(f"'bo-nao-{t}" in open(os.path.join(GOC, 'trung_tam/tep.py'), encoding='utf-8').read() for t in ('bau-troi', 'ngan-ha', 'hanh-tinh', 'vu-tru')))
    m.kt('bối cảnh ban đầu vẫn là Mây sớm, máy không vẽ được thì về cảnh đó', "MAC_DINH = 'may'" in js and 'veMacDinh' in open(os.path.join(GOC, 'trung_tam/web/js/bo-nao.js'), encoding='utf-8').read())

    node = shutil.which('node')
    if node:
        r = subprocess.run([node, '-', os.path.join(GOC, 'trung_tam/web/js')], input=JS, capture_output=True, text=True, encoding='utf-8', timeout=60)
        for ten, dung, *them in json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else [('mở được mã của màn', False, r.stderr[-600:])]:
            m.kt(ten, dung, them)
    else:
        print('  Phần chạy mã của màn: CHƯA thử, máy này không có Node')

    # Quyền
    m.kt('nhân viên không vào được phần làm việc', [a.get('/tt/api/bo-nao/het')[0], dat(a, ghim=1)[0], ch(a)[0], a.post('/tt/api/bo-nao/noi-viec', {})[0]] == [403] * 4)
    o = gd.get('/tt/api/bo-nao/het')[1]
    m.kt('giám đốc chỉ nhận bản đồ dự án mình, không có link gốc', [i['ma'] for i in o['ban']] == ['mau'] and o['ban'][0]['link'] == '' and set(o['chang']) == {'mau'}, o['chang'])
    m.kt('giám đốc không đụng được bản đồ khác', dat(gd, ma='cong-ty', muc='a1', ghim=1)[0] == 404 and ch(gd, ma='cong-ty')[0] == 404)
