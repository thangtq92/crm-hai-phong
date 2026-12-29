// Chụp ảnh cho tài liệu từ CRM MẪU đang mở (may_mau.py). Dùng: CONG=88xx node huong-dan/cong-cu/chup.mjs [tên kịch bản...]
// Kịch bản ở huong-dan/anh/kich-ban/<tên>.json: [{ten, vai, trang, may:"pc|dt", cho:1800, buoc:["js"], cat:"css" hoặc [x,y,rộng,cao], diem:{"mã điểm":"css hoặc chữ trên màn"}}]
// Mỗi ảnh ra anh/<ten>.jpg và anh/<ten>.json (vị trí từng điểm, phần trăm). Bài viết gọi điểm bằng mã, số thứ tự tự đánh, nên chụp lại là số tự về đúng chỗ.
// Ảnh nào còn tên dự án, tên hàng thật thì không lưu.
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const HD = path.dirname(import.meta.dirname), ANH = path.join(HD, 'anh'), KB = path.join(ANH, 'kich-ban'), U = 'http://127.0.0.1:' + process.env.CONG;
const CAM = /An Cung|Msmile|Thezela|dầu gội|thảo mộc|đồ bộ(?! não)|lụa|cung đình|haiphongglobal|\d{1,3}(\.\d{1,3}){3}\b(?!đ)|\b0(?!9000)\d{9}\b/i;
const cac = process.argv.slice(2), loc = process.env.ANH_NAO?.split(','), ds = fs.readdirSync(KB).filter(f => f.endsWith('.json') && (!cac.length || cac.includes(f.slice(0, -5)))).flatMap(f => JSON.parse(fs.readFileSync(path.join(KB, f), 'utf8').replace(/^\uFEFF/, ''))).filter(s => !loc || loc.includes(s.ten));
const mk = fs.readFileSync(process.env.MAU_MK || path.join(HD, '..', '..', '..', 'slide-crm-hai-phong', 'mat-khau-thu.txt'), 'utf8').trim(), ngu = ms => new Promise(r => setTimeout(r, ms));
const C = () => fs.readFileSync(path.join(tam, 'DevToolsActivePort'), 'utf8').split('\n')[0], tam = fs.mkdtempSync(path.join(os.tmpdir(), 'chup-'));
// Chrome trên Windows nhả tệp chậm: chờ rồi xóa lại; lần nào vẫn sót (quá 1 giờ) thì lần sau dọn, để hồ sơ tạm không dồn đầy ổ C
for (const f of fs.readdirSync(os.tmpdir())) if (f.startsWith('chup-')) try { const d = path.join(os.tmpdir(), f); if (Date.now() - fs.statSync(d).mtimeMs > 36e5) fs.rmSync(d, { recursive: true, force: true }); } catch { } // donCu
const xoaHoSo = async () => { for (let i = 0; i < 25; i++) try { return fs.rmSync(tam, { recursive: true, force: true }); } catch { await new Promise(r => setTimeout(r, 200)); } };
const cr = spawn(process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe', [...(process.platform === 'linux' ? ['--no-sandbox'] : []), '--headless=new', `--remote-debugging-port=0`, `--user-data-dir=${tam}`, '--no-first-run', '--no-proxy-server', '--disable-extensions', '--remote-allow-origins=*', '--lang=vi', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore', env: { ...process.env, LANGUAGE: 'vi' } });
setTimeout(() => { console.log('QUÁ GIỜ'); cr.kill(); process.exit(1); }, 30000 + 12000 * ds.length).unref();
const MAY = { pc: [1100, 680, 1.5, false], dt: [390, 800, 1.6, true] };
const TRO = `window.cho=ms=>new Promise(r=>setTimeout(r,ms));window.thay=e=>e&&e.getClientRects().length>0;window.tim=q=>{let e;try{e=[...document.querySelectorAll(q)].find(thay)}catch{}return e||[...document.querySelectorAll('button,a,summary,label,th,td,h1,h2,h3,b,small,span,p,div,dt,em')].filter(e=>thay(e)&&e.textContent.trim().startsWith(q)).sort((a,b)=>a.textContent.length-b.textContent.length)[0]};
window.bam=async q=>{let e;for(let i=0;i<40&&!(e=tim(q));i++)await cho(100);if(!e)throw Error('Không thấy: '+q);e.scrollIntoView({block:'nearest'});e.click();await cho(600)};window.go=async(q,v)=>{const e=tim(q);if(!e)throw Error('Không thấy ô: '+q);e.focus();e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));await cho(600)};0`;
let t; for (let i = 0; i < 60 && !t; i++) { await ngu(200); try { t = await (await fetch(`http://127.0.0.1:${C()}/json/new?about:blank`, { method: 'PUT' })).json(); } catch { } }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let n = 0, hong = 0, dang; const doi = {}; ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { doi[m.id]?.(m); delete doi[m.id]; } };
const g = (method, params = {}) => new Promise((r, x) => { const k = ++n; doi[k] = r; setTimeout(() => { if (doi[k]) { delete doi[k]; x(Error('quá 15 giây ở ' + method)); } }, 15000).unref(); ws.send(JSON.stringify({ id: k, method, params })); });
const js = async s => { const r = await g('Runtime.evaluate', { expression: `(async()=>{${s}})()`, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw Error(r.result.exceptionDetails.exception?.description?.split('\n')[0]); return r.result?.result?.value; };
await g('Page.enable'); await g('Runtime.enable');
await g('Page.addScriptToEvaluateOnNewDocument', { source: "try{localStorage.setItem('hp-moi-bao',String(Date.now()))}catch{}" }); // lời mời bật thông báo che mất màn
for (const s of ds) try {
  const [w, h, z, dt] = MAY[s.may || 'pc'];
  await g('Emulation.setDeviceMetricsOverride', { width: w, height: s.cao || h, deviceScaleFactor: z, mobile: dt });
  if (dang !== s.vai) {
    await g('Network.clearBrowserCookies'); await g('Page.navigate', { url: U + '/healthz' }); await ngu(300);
    const r = await js(`const r=await fetch('/tt/api/vao',{method:'POST',headers:{'X-CRM':'1','Content-Type':'application/json'},body:JSON.stringify({ten_dang_nhap:${JSON.stringify(s.vai)},mat_khau:${JSON.stringify(mk)}})});return r.status`); if (r !== 200) throw Error('đăng nhập ' + s.vai + ' ' + r);
    dang = s.vai;
  }
  await g('Page.navigate', { url: U + '/healthz?' + n }); await ngu(150); await g('Page.navigate', { url: U + s.trang }); await ngu(s.cho || 1800); await js(TRO);
  for (const b of s.buoc || []) { const k = await js(b); if (k !== undefined) console.log('  →', JSON.stringify(k).slice(0, 3000)); }
  await js(`document.querySelectorAll('.chip-mau,.ve-dau,.bao-ban-moi,.bm-hop').forEach(e=>e.style.display='none');document.activeElement?.blur();`); await ngu(400);
  const lo = (await js(`return [...document.querySelectorAll('body *')].filter(e=>thay(e)&&!e.children.length).map(e=>e.value||e.textContent).join('\\n')`)).match(CAM); if (lo) throw Error('còn chữ phải che: ' + lo[0]);
  const v = await js(`const c=${JSON.stringify(s.cat || null)};let v=[0,0,innerWidth,innerHeight];if(Array.isArray(c))v=c;else if(c){const e=tim(c);if(!e)throw Error('Không thấy khung cắt');const r=e.getBoundingClientRect();v=[Math.max(0,r.left),Math.max(0,r.top),0,0];v[2]=Math.min(innerWidth,r.right)-v[0];v[3]=Math.min(innerHeight,r.bottom)-v[1]}return v`);
  const diem = {}, khung = {}, thieu = [];
  for (const [k, q] of Object.entries(s.diem || {})) {
    const r = await js(`const e=tim(${JSON.stringify(q)});if(!e)return null;const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]`);
    if (!r || r[0] > v[0] + v[2] || r[1] > v[1] + v[3] || r[1] + r[3] < v[1]) { thieu.push(k + ' (' + q + ')'); continue; }
    diem[k] = [(r[0] - v[0] - 7) / v[2] * 100, (r[1] - v[1] - 4) / v[3] * 100].map(x => Math.round(Math.min(98.5, Math.max(2, x)) * 10) / 10);
    const cat = (a, i) => Math.min(v[2 + i], Math.max(0, a - v[i])) / v[2 + i] * 100, o = [cat(r[0], 0), cat(r[1], 1), cat(r[0] + r[2], 0), cat(r[1] + r[3], 1)]; // ô của điểm, cho khung sáng ôm đúng khối
    khung[k] = [o[0], o[1], o[2] - o[0], o[3] - o[1]].map(x => Math.round(x * 10) / 10);
  }
  if (thieu.length) throw Error('không thấy điểm trong ảnh: ' + thieu.join(', '));
  const m = Object.entries(diem); for (let i = 0; i < m.length; i++) for (let j = 0; j < i; j++) if (Math.hypot((m[i][1][0] - m[j][1][0]) * v[2], (m[i][1][1] - m[j][1][1]) * v[3]) < 3000) console.log(`  chú ý: ${m[i][0]} và ${m[j][0]} sát nhau`);
  const a = await g('Page.captureScreenshot', { format: 'jpeg', quality: 78, clip: { x: v[0], y: v[1], width: v[2], height: v[3], scale: 1 } });
  fs.writeFileSync(path.join(ANH, s.ten + '.jpg'), Buffer.from(a.result.data, 'base64')); fs.writeFileSync(path.join(ANH, s.ten + '.json'), JSON.stringify({ rong: Math.round(v[2]), cao: Math.round(v[3]), may: s.may || 'pc', diem, khung }) + '\n'); console.log(s.ten, 'xong', Math.round(a.result.data.length * .75 / 1024) + ' KB');
} catch (e) { hong++; console.log(s.ten, 'HỎNG', e.message); }
await g('Browser.close').catch(() => { }); await ngu(500); cr.kill(); await xoaHoSo(); process.exit(hong ? 1 : 0);