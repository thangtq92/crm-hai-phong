/* Vẽ ảnh đại diện 1200x630 cho từng màn (hiện khi gửi link qua Zalo, Facebook, Slack). Chạy từ gốc kho: node huong-dan/cong-cu/ve-anh-xem.mjs [mã màn ...]
   Tên, màu, kiểu hình lấy từ trung_tam/man_hinh.py; ảnh ra trung_tam/web/img/xem-<mã màn>.jpg. Hình minh họa là hình vẽ, không phải ảnh chụp màn, không có dữ liệu. */
import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';

const GOC = process.cwd(), RA = path.join(GOC, 'trung_tam/web/img'), nghi = ms => new Promise(r => setTimeout(r, ms));
const { MAN, TEN, MO } = JSON.parse(execFileSync('python', ['-X', 'utf8', '-B', '-c', 'import json,runpy;m=runpy.run_path("trung_tam/man_hinh.py");print(json.dumps({k:m[k] for k in ("MAN","TEN","MO")}))'], { cwd: GOC, encoding: 'utf8' }));
const hinhIcon = ['core'].map(t => fs.readFileSync(`loi/web/js/${t}.js`, 'utf8')).join('\n'), duongIcon = t => hinhIcon.match(new RegExp(`\\b${t}(?::| =) '(M[^']+)'`))?.[1] || '';
const b64 = f => `data:image/png;base64,${fs.readFileSync(path.join(GOC, 'loi/web/img', f)).toString('base64')}`;
const LOGO = b64('logo-trang.png');

const o = (x, y, w, h, m, r = 7) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${m}"/>`;
const NHAT = '#e4ebf5', VUA = '#cfdaea';
/* Mỗi kiểu là một thẻ trắng 470x400 vẽ bằng khối, màu nhấn là màu của màn */
const KIEU = {
  bang: m => [0, 1, 2, 3, 4].map(i => { const y = 92 + i * 60; return `<circle cx="52" cy="${y + 14}" r="17" fill="${i % 2 ? VUA : m}" opacity="${i % 2 ? 1 : .9}"/>` + o(84, y, 130 - i % 3 * 22, 12, '#9db0ca') + o(84, y + 20, 86 + i % 2 * 24, 9, NHAT) + o(268, y + 4, 60, 20, i === 1 ? '#f5d9a8' : '#cfeadd', 10) + o(366, y, 70, 28, i ? NHAT : m, 9); }).join(''),
  cot: m => [96, 142, 118, 178, 156, 214, 250].map((h, i) => o(40 + i * 58, 362 - h, 40, h, i === 6 ? '#f0b94a' : m, 9).replace('/>', ` opacity="${i === 6 ? 1 : .45 + i * .08}"/>`)).join(''),
  duong: m => [0, 1, 2, 3].map(i => o(34, 112 + i * 74, 402, 2, NHAT, 1)).join('') + `<path d="M34 310C80 296 96 240 142 246s62 52 106 12 60-116 104-104 52 4 84-54V362H34z" fill="${m}" opacity=".16"/><path d="M34 310C80 296 96 240 142 246s62 52 106 12 60-116 104-104 52 4 84-54" fill="none" stroke="${m}" stroke-width="8" stroke-linecap="round"/><circle cx="436" cy="100" r="13" fill="#f0b94a" stroke="#fff" stroke-width="5"/>`,
  vong: m => `<g fill="none" stroke-width="40"><circle cx="152" cy="228" r="92" stroke="${NHAT}"/><circle cx="152" cy="228" r="92" stroke="${m}" stroke-dasharray="370 600" stroke-linecap="round" transform="rotate(-90 152 228)"/><circle cx="152" cy="228" r="92" stroke="#f0b94a" stroke-dasharray="66 600" stroke-linecap="round" transform="rotate(168 152 228)"/></g>` + [0, 1, 2, 3].map(i => `<circle cx="304" cy="${142 + i * 58}" r="9" fill="${[m, '#f0b94a', '#8fb1df', VUA][i]}"/>` + o(326, 132 + i * 58, 104 - i * 16, 12, '#9db0ca') + o(326, 151 + i * 58, 62, 8, NHAT)).join(''),
  the: m => [0, 1, 2, 3].map(i => { const x = 34 + i % 2 * 208, y = 92 + (i >> 1) * 142; return o(x, y, 194, 126, i ? '#f3f6fb' : m, 16) + o(x + 18, y + 18, 34, 34, i ? [m, '#f0b94a', '#8fb1df', '#7fc9a8'][i] : '#ffffff', 10) + o(x + 18, y + 68, 110 - i * 12, 13, i ? '#9db0ca' : '#ffffff') + o(x + 18, y + 92, 76, 9, i ? NHAT : '#ffffff99'); }).join(''),
  chat: m => o(34, 94, 260, 62, '#eef3fa', 20) + o(56, 112, 168, 10, '#9db0ca') + o(56, 131, 110, 9, VUA) + o(176, 174, 260, 62, m, 20) + o(198, 192, 180, 10, '#ffffff') + o(198, 211, 120, 9, '#ffffff99') + o(34, 254, 200, 48, '#eef3fa', 20) + o(56, 272, 130, 10, '#9db0ca') + o(34, 324, 330, 40, NHAT, 20) + `<circle cx="408" cy="344" r="22" fill="#f0b94a"/><path d="M400 344h15m-6-6 6 6-6 6" fill="none" stroke="#fff" stroke-width="3.500" stroke-linecap="round" stroke-linejoin="round"/>`,
  lich: m => Array.from({ length: 35 }, (_, i) => o(34 + i % 7 * 59, 94 + (i / 7 | 0) * 55, 49, 45, i === 17 ? '#f0b94a' : [3, 9, 10, 15, 22, 24, 30].includes(i) ? m : '#eef3fa', 10)).join(''),
};
const trang = (ma, [ten, mo, ic, kieu, mau]) => `<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0}body{width:1200px;height:630px;overflow:hidden;font-family:"Segoe UI",Inter,sans-serif;color:#fff;background:radial-gradient(900px 620px at 88% 30%,${mau}66,transparent 70%),linear-gradient(120deg,#0d2546,#1b3f78)}
.chu{position:absolute;left:72px;top:64px;width:560px;height:502px;display:flex;flex-direction:column}.logo{height:66px;align-self:flex-start}
.ic{width:92px;height:92px;border-radius:26px;background:${mau};display:grid;place-items:center;box-shadow:0 14px 34px #0005;margin-top:auto}.ic svg{width:48px;fill:none;stroke:#fff;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
h1{font-size:${ten.length > 20 ? 52 : 64}px;line-height:1.14;font-weight:700;margin:26px 0 16px;letter-spacing:-.5px;text-wrap:balance}p{font-size:28px;line-height:1.42;color:#d3e0f3;text-wrap:pretty}
.the{position:absolute;right:58px;top:104px;width:470px;height:422px;border-radius:28px;background:#fff;box-shadow:0 34px 80px #0007;transform:rotate(2.200deg)}</style>
<div class="chu"><img class="logo" src="${LOGO}"><div class="ic"><svg viewBox="0 0 24 24"><path d="${duongIcon(ic)}"/></svg></div><h1>${ten}</h1><p>${mo}</p></div>
<svg class="the" viewBox="0 0 470 422"><circle cx="46" cy="44" r="12" fill="${mau}"/>${o(70, 35, 150, 17, '#8297b5')}${o(376, 32, 60, 24, NHAT, 12)}${KIEU[kieu](mau)}</svg>`;

const chon = process.argv.slice(2), ds = [['chung', [TEN, MO, 'khach', 'cot', '#2f7de1']], ...Object.entries(MAN)].filter(([k]) => !chon.length || chon.includes(k));
for (const [k, v] of ds) if (!duongIcon(v[2])) throw new Error(`${k}: core.js không có biểu tượng ${v[2]}`);
const EXE = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe', '/opt/pw-browsers/chromium'].find(p => fs.existsSync(p)), CONG = () => fs.readFileSync(path.join(ho, 'DevToolsActivePort'), 'utf8').split('\n')[0];
const ho = fs.mkdtempSync(path.join(os.tmpdir(), 'hp-anh-xem-')), p = spawn(EXE, ['--headless=new', ...(process.platform === 'linux' ? ['--no-sandbox'] : []), '--no-first-run', `--remote-debugging-port=0`, `--user-data-dir=${ho}`, 'about:blank'], { stdio: 'ignore' });
try {
  let t; for (let i = 0; i < 60 && !t; i++) { try { t = await (await fetch(`http://127.0.0.1:${CONG()}/json/new?about:blank`, { method: 'PUT' })).json(); } catch { await nghi(250); } }
  const ws = new WebSocket(t.webSocketDebuggerUrl), doi = {}; let id = 0; await new Promise(r => { ws.onopen = r; });
  ws.onmessage = e => { const x = JSON.parse(e.data); doi[x.id]?.(x.result); };
  const g = (method, params = {}) => new Promise(r => { doi[++id] = r; ws.send(JSON.stringify({ id, method, params })); });
  await g('Page.enable'); await g('Emulation.setDeviceMetricsOverride', { width: 1200, height: 630, deviceScaleFactor: 1, mobile: false });
  const khung = (await g('Page.getFrameTree')).frameTree.frame.id; let nang = 0;
  for (const [k, v] of ds) {
    await g('Page.setDocumentContent', { frameId: khung, html: trang(k, v) });
    const tran = (await g('Runtime.evaluate', { awaitPromise: true, returnByValue: true, expression: `(async()=>{await Promise.all([...document.images].map(i=>i.decode()));const c=document.querySelector('.chu');return c.scrollHeight>c.clientHeight+1}
)()` })).result.value;
    if (tran) console.log('CHỮ TRÀN', k);
    const anh = Buffer.from((await g('Page.captureScreenshot', { format: 'jpeg', quality: 82 })).data, 'base64'); fs.writeFileSync(path.join(RA, `xem-${k}.jpg`), anh); nang += anh.length;
  }
  console.log(`${ds.length} ảnh, ${Math.round(nang / 1024)} KB`);
  g('Browser.close');
} finally {
  await nghi(1500); try { execFileSync('taskkill', ['/PID', String(p.pid), '/T', '/F'], { stdio: 'ignore' }); } catch { p.kill(); } // tắt cả tiến trình con
  for (let i = 0; i < 20; i++) { try { fs.rmSync(ho, { recursive: true, force: true }); break; } catch { await nghi(500); } } // Edge nhả tệp chậm vài giây sau khi tắt
}
