/* Chụp ảnh nền cho "Câu của ngày" ở Trang của tôi từ cảnh cảng 3D của trang đăng nhập (canh-cang-3d.js). Ảnh tự dựng nên không vướng bản quyền.
   Chạy từ gốc kho: node huong-dan/cong-cu/chup-cham-ngon.mjs    Ra: trung_tam/web/img/cn-<chủ đề>.jpg, tên chủ đề ở trung_tam/cham_ngon.py */
import { spawn, execFileSync } from 'node:child_process'; import fs from 'node:fs'; import http from 'node:http'; import os from 'node:os'; import path from 'node:path';
const nghi = ms => new Promise(r => setTimeout(r, ms)), RA = 'trung_tam/web/img', MA = fs.readFileSync('trung_tam/web/js/canh-cang-3d.js', 'utf8');
/* [chủ đề, giờ trong cảnh, góc trái, góc trên của khung cắt 1600x520]. Cảnh vẽ một khung hình duy nhất (chế độ giảm chuyển động) nên chụp nhanh cả khi máy không có card đồ họa */
const DS = [['khoi-dau', 6, 300, 200], ['khach', 11, 560, 190], ['dong-doi', 17.5, 0, 210], ['kien-tri', 21, 300, 170], ['he-thong', 14, 0, 200], ['cuoc-song', 18, 600, 190]];
const sv = http.createServer((q, r) => { r.setHeader('Content-Type', q.url.endsWith('.js') ? 'text/javascript; charset=utf-8' : 'text/html; charset=utf-8'); r.end(q.url.endsWith('.js') ? MA : '<!doctype html><style>*{margin:0}main,canvas{display:block;width:100vw;height:100vh}</style><main><canvas></canvas></main><script>const g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(k,o){return g.call(this,k,{...o,failIfMajorPerformanceCaveat:false})}</script><script src="/c.js"></script><script>window.kq=canhCang3D(document.querySelector("canvas"),document.querySelector("main"))</script>'); }).listen(0, '127.0.0.1');
await nghi(100); const U = `http://127.0.0.1:${sv.address().port}/`;
const EXE = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(p => fs.existsSync(p)), CONG = () => fs.readFileSync(path.join(ho, 'DevToolsActivePort'), 'utf8').split('\n')[0];
setTimeout(() => { console.log('QUÁ GIỜ'); try { execFileSync('taskkill', ['/PID', String(p.pid), '/T', '/F'], { stdio: 'ignore' }); } catch { } process.exit(1); }, 80000).unref();
const ho = fs.mkdtempSync(path.join(os.tmpdir(), 'hp-cn-')), p = spawn(EXE, ['--headless=new', '--no-first-run', '--enable-unsafe-swiftshader', `--remote-debugging-port=0`, `--user-data-dir=${ho}`, 'about:blank'], { stdio: 'ignore' });
try {
  let ok; for (let i = 0; i < 60 && !ok; i++) { try { ok = await (await fetch(`http://127.0.0.1:${CONG()}/json/version`)).json(); } catch { await nghi(250); } }
  const t = await (await fetch(`http://127.0.0.1:${CONG()}/json/new?about:blank`, { method: 'PUT' })).json(), ws = new WebSocket(t.webSocketDebuggerUrl), doi = {}; let id = 0; await new Promise(r => { ws.onopen = r; });
    ws.onmessage = e => { const x = JSON.parse(e.data); doi[x.id]?.(x.result); }; const g = (method, params = {}) => new Promise(r => { doi[++id] = r; ws.send(JSON.stringify({ id, method, params })); });await g('Page.enable');
  for (const [ten, gio, x, y] of DS) {
    await g('Emulation.setDeviceMetricsOverride', { width: 2200, height: 900, deviceScaleFactor: 1, mobile: false }); await g('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] }); await g('Page.navigate', { url: U + '?gio=' + gio }); await nghi(1500);
    const kq = (await g('Runtime.evaluate', { expression: 'window.kq', returnByValue: true })).result.value; if (!kq) throw new Error('Máy này không vẽ được cảnh 3D');
    const a = Buffer.from((await g('Page.captureScreenshot', { format: 'jpeg', quality: 80, clip: { x, y, width: 1600, height: 520, scale: 1 } })).data, 'base64'); fs.writeFileSync(`${RA}/cn-${ten}.jpg`, a); console.log(ten, Math.round(a.length / 1024) + ' KB');
  }
} finally {
  sv.close(); sv.closeAllConnections(); await nghi(500); try { execFileSync('taskkill', ['/PID', String(p.pid), '/T', '/F'], { stdio: 'ignore' }); } catch { p.kill(); }
  for (let i = 0; i < 20; i++) { try { fs.rmSync(ho, { recursive: true, force: true }); break; } catch { await nghi(500); } }
}
process.exit(0);
