"""Màn nhóm Marketing chạy thử bằng Node với máy chủ giả: lưu kịch bản, đổi ngày nhập chi, bấm hai lần liền, mất mạng khi đổi cách xem."""
import json
import os
import re
import shutil
import subprocess

JS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')
CHAY = r"""
const fs = require('fs'), vm = require('vm'), goc = process.argv[2], doc = t => fs.readFileSync(goc + '/' + t, 'utf8'), kq = {};
const doi = ms => new Promise(r => setTimeout(r, ms)), rong = () => '';
/* Khung giả: nhớ lại từng nút đã gắn, bao = các lỗi người dùng thấy */
const khung = them => {
  const nut = [], bao = [], w = { window: {}, console, setTimeout, clearTimeout, Event: class { }, nut, bao, html: (s, ...a) => String.raw({ raw: s }, ...a.flat()), icon: rong, o: rong, chon: rong, oNgay: rong, trong: (...a) => a.join(' '), ve: (n, c) => { n.chu = String(c); }, tre: f => f,
    on: (el, ev, sel, fn) => nut.push([ev, sel, fn]), fmt: { so: String, ngay: String, ngayNgan: String, gio: String, tien: String }, homNay: () => '2026-01-10', ddNV: rong, nvChon: rong, $$: () => [],
    App: { toast: (m, l) => { if (l === 'loi') bao.push(m); }, nap: (k, fn) => fn(), lamMoi() { }, tenNV: rong, async lam(n, fn) { try { await fn(); return true; } catch (e) { bao.push(e.message); return false; } } }, ...them };
  w.bam = (sel, b = { dataset: {} }, ev = 'click') => Promise.all(nut.filter(x => x[0] === ev && x[1].includes(sel)).map(x => x[2](b, {})));
  return vm.createContext(w);
};
const kichBan = async () => {
  let v = 1, dat = false; const nghe = {}, o = {};
  const w = khung({ Md: { nap: async () => ({ buoc: ['a', 'b', 'c', 'd', 'e', 'f'], chang: {}, muc_tieu: [], kenh: {}, dang: {}, skill: {} }), COT: 6, kqNut: rong, kqPhan: rong, kqGan() { } },
    $: s => o[s] ||= { value: 'Lời mới' },
    api: {
      get: async () => ({ sua: true, bai: { id: 1, buoc: 1, ten: 'Video' }, kb: [{ id: 5, v, tt: 0, ban: 'A', canh: [{ loi: '', hinh: '', chu: '' }], loi: [] }], ke: [], lenh: [], nk: [], mau: [] }),
      post: async (u, b) => { if (u.endsWith('kb/luu')) { if (b.v !== v) throw new Error('Kịch bản vừa được người khác sửa'); return { v: ++v }; } if (u.endsWith('kb/gui') && !dat) throw new Error('Còn lỗi phải sửa'); return {}; },
    } });
  w.App.modal = () => ({ addEventListener: (e, f) => { nghe[e] = f; }, dong() { } });
  vm.runInContext(doc('media-xem.js'), w); await w.Md.xem(1, 'kb');
  const go = () => nghe.input({ target: { closest: () => true } });
  go(); await w.bam('[data-luu]'); kq.luu = [...w.bao]; w.bao.length = 0;
  go(); await w.bam('[data-gui]'); dat = true; go(); await w.bam('[data-gui]'); kq.gui = [...w.bao];
};
const nhapChi = async () => {
  const thu = async (tre, viec) => {
    const s = doc('mkt-quang-cao.js'), a = s.indexOf('const nhapChi = async'), ghi = []; let hop;
    const w = khung({ nen: rong, oTien: rong, ganTien() { }, suaCamp() { }, $: q => q.includes('chi_1') ? { value: '500.000' } : {},
      api: { get: async (u, q) => { const t = tre[q.ngay] || 0; if (t < 0) throw new Error('Mất mạng'); await doi(t); return { ngay: q.ngay, ds: [{ id: 1, chi: null, ma: 'QC001', ten: 'Camp' }] }; }, post: async (u, b) => { ghi.push(b.ngay); } } });
    w.App.modal = x => (hop = x, {});
    await vm.runInContext(s.slice(a, s.indexOf('const ganCamp = async')) + '; nhapChi("2026-01-10")', w);
    const i = { value: '2026-01-10', dispatchEvent() { } }, dat = n => { i.value = n; return w.bam('[name=ngay]', i, 'change'); }, luu = () => hop.luu({ ngay: i.value }).then(() => '', e => e.message);
    return { ...await viec(dat, luu, i), ghi };
  };
  kq.mat_mang = await thu({ '2026-01-08': -1 }, async (dat, luu, i) => { await dat('2026-01-08'); await luu(); return { o: i.value }; });
  kq.nhanh = await thu({ '2026-01-08': 40, '2026-01-07': 5 }, async (dat, luu, i) => { await Promise.all([dat('2026-01-08'), dat('2026-01-07')]); await luu(); return { o: i.value }; });
  kq.chua_tai = await thu({ '2026-01-08': 40 }, async (dat, luu) => { const p = dat('2026-01-08'), loi = await luu(); await p; return { loi }; });
};
const taiBao = async () => {
  const w = khung({ api: {}, $: () => ({}) }), noi = { chu: 'cũ' };
  vm.runInContext(doc('dv-mkt-chung.js') + ';globalThis.Mk = Mk', w);
  const lan = [() => doi(30).then(() => { throw new Error('Lượt cũ hỏng'); }), async () => { noi.chu = 'danh sách'; }, async () => { throw new Error('Mất mạng'); }];
  const tai = w.Mk.taiBao({}, noi, () => lan.shift()());
  await Promise.all([tai(), tai()]); kq.luot_cu = noi.chu; await tai(); kq.hong = noi.chu;
};
(async () => {
  for (const f of [kichBan, nhapChi, taiBao]) try { await f(); } catch (e) { kq[f.name] = e.stack.slice(0, 500); }
  console.log(JSON.stringify(kq));
})();
"""
MO = r'(?:suaCamp|nhapChi|ganCamp|xemBai|App\.suaBai|moBai|keMau|Md\.(?:them|xem|xemMau))\('


def kiem(t):
    ok = t.ok
    ho = []
    for tep in ('media.js', 'marketing.js', 'mkt-quang-cao.js', 'dv-chien-dich.js', 'dv-noi-dung.js', 'dv-bai.js'):
        with open(os.path.join(JS_DIR, tep), encoding='utf-8') as f:
            for doan in re.split(r'(?=\bon\()', f.read()):
                goi = re.search(MO + (r'|(?<![.\w])(?:mo|sua)\(' if tep == 'dv-bai.js' else r'|(?<![.\w])mo\(' if tep.startswith('dv-') else ''), doan.split('\n')[0])
                if doan.startswith('on(') and "'click'" in doan[:40] and goi and not re.search(r'App\.lam\(|\.(?:dong|close)\(\)', doan[:goi.start()]):
                    ho.append(f'{tep}: {doan[:70]}')
    ok('nút mở hộp phải chờ máy chủ thì khóa lúc chờ, bấm hai lần không ra hai hộp', not ho, ho)
    node = shutil.which('node')
    if not node:
        return print('  CHƯA chạy thử màn: máy này không có Node')
    r = subprocess.run([node, '-', JS_DIR], input=CHAY, capture_output=True, text=True, encoding='utf-8', timeout=60)
    kq = json.loads(r.stdout) if r.returncode == 0 and r.stdout else {'hong': r.stderr[-600:]}
    ok('sửa kịch bản rồi Lưu và chấm lại không báo nhầm người khác vừa sửa', kq.get('luu') == [], kq)
    ok('gửi duyệt bị chặn, sửa tiếp rồi gửi lại được', kq.get('gui') == ['Còn lỗi phải sửa'], kq)
    ok('đổi ngày nhập chi mà mất mạng: ô ngày về ngày cũ, tiền ghi đúng ngày trên ô', kq.get('mat_mang') == {'o': '2026-01-10', 'ghi': ['2026-01-10']}, kq)
    ok('đổi ngày nhanh hai lần: tiền ghi vào ngày chọn sau cùng', kq.get('nhanh') == {'o': '2026-01-07', 'ghi': ['2026-01-07']}, kq)
    ok('số của ngày mới chưa về thì chưa cho lưu', kq.get('chua_tai', {}).get('loi') and not kq['chua_tai']['ghi'], kq)
    ok('danh sách tải hỏng thì báo rõ, có nút Thử lại; lượt cũ hỏng không đè lượt mới', 'data-thu-lai' in kq.get('hong', '') and 'Mất mạng' in kq['hong'] and kq.get('luot_cu') == 'danh sách', kq)


kiem.dich_vu = True
