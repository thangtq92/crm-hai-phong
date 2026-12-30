"""Kiểm mở phòng ở Chat nội bộ (YC-123): phòng không còn vào được, phòng của dự án khác, danh sách tin vừa bị bỏ để tải lại thì không lỗi, không lộ chủ đề.
Chạy bằng chính mã của trao-doi-man.js, không cần trình duyệt. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/trao_doi_mo_kiem.py"""
import json
import os
import subprocess
import sys

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')
JS = r"""
const fs = require('fs'), vm = require('vm'), ma = fs.readFileSync(process.argv[2] + '/trao-doi-man.js', 'utf8'), nghi = () => new Promise(x => setTimeout(x, 20));
const cat = (dau, cuoi) => { const i = ma.indexOf(dau); if (i < 0) throw new Error('không thấy ' + dau); return ma.slice(i, ma.indexOf(cuoi, i) + cuoi.length); };
/* Màn giả: phòng 1 của dự án đang mở, phòng 2 của dự án khác. moPhong giả dựng chỗ vẽ tin (data-tins) đúng như thật: chỉ khi phòng mở được */
const man = () => {
  const o = {}, nhat = [], el = () => ({ classList: { toggle() { }, contains: () => false }, scrollIntoView() { } });
  const w = { nhat, o, setTimeout, URLSearchParams, Error, xx: '', o1: null, dinh1: true, goc: el(), S: { p: 0, goc: 0, phong: new Map([[1, { id: 1, da: 'a' }], [2, { id: 2, da: 'b' }]]), tin: new Map(), cd: new Map() },
    G: s => o[s.replace(/[[\]]/g, '')] || null, ve: (e, h) => { e.innerHTML = h; }, html: (s, ...a) => String.raw({ raw: s }, ...a), icon: () => '', trong: t => t, loi: e => nhat.push('báo: ' + e.message), saukhi: f => f(), cuoi1() { }, nutXuong() { }, datCua() { }, viTri: () => [0, 9], donPhong() { }, veXem() { }, veTin() { }, veTrong() { w.S.p = 0; },
    moCd: id => nhat.push('chủ đề ' + id), den() { }, NB: { trong: p => p.da === 'a', thoiChon() { }, veDs() { } },
    tai: async () => { throw new Error('Không thấy'); }, taiCd: async () => { throw new Error('Không thấy'); }, layPhong: async () => { throw new Error('Không thấy'); },
    moPhong: (p, tin) => { nhat.push('mở ' + p); for (const k in o) delete o[k]; if (w.S.phong.has(p) && w.NB.trong(w.S.phong.get(p))) o['data-tins'] = o['data-dau-dong'] = {}; if (tin && o['data-tins']) return w.nhayToi(tin); } };
  vm.createContext(w); const co = ma.includes('const moDuoc = ') ? cat('const moDuoc = ', '\n') : '';
  vm.runInContext(co + cat('const nhayToi = async id =>', '\n  };').replace('const nhayToi', 'nhayToi') + cat('const ap = (c, lai) =>', '\n  };').replace('const ap', '\nap'), w); return w;
};
(async () => {
  const kq = {}; let vo = []; process.on('unhandledRejection', e => vo.push(e.constructor.name + ': ' + e.message));
  const thu = async (ten, f) => { vo = []; let r; try { r = await f(); } catch (e) { vo.push(e.message); } await nghi(); kq[ten] = { loi: vo, ra: r }; };
  await thu('mat', async () => { const w = man(); w.ap({ p: 9 }); w.ap({ p: 9, tin: 5 }); await nghi(); return w.nhat; });
  await thu('khac', async () => { const w = man(); w.ap({ p: 2 }); w.ap({ p: 2, tin: 5 }); await nghi(); return w.nhat; });
  await thu('khac_cd', async () => { const w = man(); w.ap({ p: 2, cd: 7 }); return w.nhat; });
  await thu('dung_cd', async () => { const w = man(); w.ap({ p: 1, cd: 7 }); w.ap({ p: 1, cd: 7 }); return w.nhat; });
  await thu('dung_tin', async () => { const w = man(); w.ap({ p: 1 }); w.ap({ p: 1, tin: 5 }); await nghi(); return w.nhat; });
  await thu('vao_lai', async () => { const w = man(); w.ap({ p: 3 }); w.S.phong.set(3, { id: 3, da: 'a' }); w.ap({ p: 3 }); return w.nhat; });
  /* Danh sách tin vừa bị bỏ để tải lại mà dòng cũ còn trên màn: tinO không thấy tin */
  const nut = { icon: "bam('[data-tin] [data-icon]'", phieu: "on(goc, 'click', '[data-phieu]'", viec: "on(goc, 'change', '[data-viec]'" };
  for (const [k, dau] of Object.entries(nut)) await thu('mat_tin_' + k, async () => {
    let f; const gan = (...a) => { f ||= a.at(-1); }, nhat = [], w = { goc: {}, S: { toi: 1 }, bam: gan, on: gan, tinO: () => undefined, thaIcon: t => t.icon, moMT: (b, lam, q) => nhat.push(q), App: { lam: async (i, g) => { await g(); }, viecChung: async () => { } }, NB: {}, goi: async () => { } };
    vm.createContext(w); vm.runInContext(cat(dau, k === 'viec' ? '\n    });' : '});'), w); const i = { dataset: { icon: 'x', phieu: '1', viec: '1' }, checked: true }; await f(i); return [i.checked, nhat.length]; });
  console.log(JSON.stringify(kq)); process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
"""


def main():
    r = subprocess.run(['node', '-', WEB], input=JS, capture_output=True, text=True, encoding='utf-8', timeout=60)
    d = json.loads(r.stdout) if r.returncode == 0 else {}
    sai, so = [], 0

    def kt(ten, dung, them=''):
        nonlocal so
        so += 1
        if not dung:
            sai.append(ten)
            print('  SAI  ', ten, str(them)[:400])

    ra, vo = lambda k: d.get(k, {}).get('ra'), lambda k: d.get(k, {}).get('loi')  # noqa: E731
    kt('chạy được mã mở phòng của màn chat', r.returncode == 0, r.stderr[-600:])
    kt('phòng không còn vào được: mở lại kèm tin thì không lỗi', vo('mat') == [] and ra('mat') == ['mở 9', 'chủ đề 0', 'chủ đề 0'], d.get('mat'))
    kt('phòng của dự án khác: mở lại kèm tin thì không lỗi, không đi tải tin', vo('khac') == [] and ra('khac') == ['mở 2', 'chủ đề 0', 'chủ đề 0'], d.get('khac'))
    kt('phòng của dự án khác: không mở chủ đề của phòng đó', ra('khac_cd') == ['mở 2', 'chủ đề 0'], d.get('khac_cd'))
    kt('phòng của dự án đang mở: chủ đề vẫn mở, không vẽ lại phòng thừa', vo('dung_cd') == [] and ra('dung_cd') == ['mở 1', 'chủ đề 7', 'chủ đề 7'], d.get('dung_cd'))
    kt('phòng của dự án đang mở: nhảy tới tin không tải được thì báo ngay trong phòng', vo('dung_tin') == [] and 'báo: Không thấy' in (ra('dung_tin') or []), d.get('dung_tin'))
    kt('vừa được thêm lại vào phòng: bấm lại là mở được', (ra('vao_lai') or []).count('mở 3') == 2, d.get('vao_lai'))
    for k, ten in (('icon', 'thả icon'), ('phieu', 'mở phiếu'), ('viec', 'đánh dấu xong')):
        kt(f'tin vừa bị bỏ để tải lại: {ten} không lỗi', vo('mat_tin_' + k) == [] and ra('mat_tin_' + k) == [k != 'viec', 0], d.get('mat_tin_' + k))
    print(f'{os.path.basename(__file__)}: {so - len(sai)}/{so} đạt')
    sys.exit(1 if sai else 0)


if __name__ == '__main__':
    main()
