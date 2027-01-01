/* Dựng video quảng cáo: node xuat.cjs <mã> <thư mục ra> [--anh 0.5,3,7]. --anh chỉ chụp vài khung để duyệt. Không nằm trong CRM, chạy khi cần dựng lại. Cần Playwright, ffmpeg, python3 có numpy */
const { chromium } = require('playwright'), { spawn, execFileSync } = require('child_process'), fs = require('fs'), path = require('path');
(async () => {
  const [ma, ra] = process.argv.slice(2), k = process.argv.indexOf('--anh'), anh = k > 0 ? process.argv[k + 1].split(',').map(Number) : null, FPS = 30, url = 'file://' + path.join(__dirname, ma + '.html');
  fs.mkdirSync(ra, { recursive: true });
  const b = await chromium.launch(), loi = [], mo = async () => { const p = await b.newPage({ viewport: { width: 1080, height: 1920 } }); p.on('pageerror', e => loi.push(e.message)); p.on('requestfailed', r => loi.push('Thiếu ' + r.url())); await p.goto(url); await p.waitForFunction('V.san', null, { timeout: 15000 }).catch(() => { throw new Error(loi.join('; ') || 'Không mở được'); }); return p; };
  const p0 = await mo(), dl = await p0.evaluate(() => ({ dai: V.p.dai, nhac: V.p.nhac, tieng: V.p.tieng }));
  if (anh) { for (const t of anh) { await p0.evaluate(t => V.toi(t), t); await p0.screenshot({ path: path.join(ra, `${ma}-${String(t).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 80 }); } if (loi.length) throw new Error(loi.join('; ')); return b.close(); }
  const N = Math.round(dl.dai * FPS), M = 4, cho = new Map(), trang = [p0, ...await Promise.all(Array.from({ length: M - 1 }, mo))], wav = path.join(ra, ma + '.wav'), js = path.join(ra, ma + '.json'), mp4 = path.join(ra, `crm-hai-phong-${ma}.mp4`);
  fs.writeFileSync(js, JSON.stringify(dl)); execFileSync('python3', [path.join(__dirname, 'tieng.py'), js, wav]);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', FPS, '-i', '-', '-i', wav, '-vf', 'scale=in_range=full:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', '48000', '-shortest', '-movflags', '+faststart', mp4], { stdio: ['pipe', 'inherit', 'inherit'] });
  let ke = 0, ghi = 0;
  const day = async () => { while (cho.has(ghi)) { const o = cho.get(ghi); cho.delete(ghi++); if (!ff.stdin.write(o)) await new Promise(r => ff.stdin.once('drain', r)); } };
  let hang = Promise.resolve();
  await Promise.all(trang.map(async p => { while (ke < N) { const i = ke++; await p.evaluate(t => V.toi(t), i / FPS); cho.set(i, await p.screenshot({ type: 'jpeg', quality: 95 })); await (hang = hang.then(day)); } }));
  await hang; ff.stdin.end(); const ma_ra = await new Promise(r => ff.on('close', r)); await b.close();
  if (loi.length || ma_ra) throw new Error(loi.join('; ') || 'ffmpeg hỏng'); fs.unlinkSync(wav); fs.unlinkSync(js); console.log(mp4, N, 'khung');
})().catch(e => { console.error(e.message); process.exit(1); });
