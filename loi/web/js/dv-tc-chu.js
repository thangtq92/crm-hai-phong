'use strict';
/* Chữ do AI viết là dữ liệu lạ: chỉ hiện qua TcChu.md, mọi ký tự đều được thoát trước, không có đường nào chèn HTML thô.
   TcChu.md(chữ) markdown thành html an toàn. TcChu.to(khối, chữ cần tìm, thuộc tính) tô sáng một đoạn, trả true nếu thấy. TcChu.khac(cũ, mới) so hai bản theo từng chữ. */
const TcChu = (() => {
  const XN = /\[CẦN XÁC NHẬN[^\]]*\]/gi;
  /* Trong dòng: mã, đậm, nghiêng, đường dẫn https, thẻ cần xác nhận. Chữ đã thoát từ trước nên chỉ thêm thẻ do mình viết */
  const trongDong = s => {
    const giu = [], cat = h => `\u0001${giu.push(h) - 1}\u0002`;
    let t = esc(String(s).replace(/[\u0001\u0002]/g, ''));
    t = t.replace(/`([^`]+)`/g, (m, a) => cat(`<code>${a}</code>`));
    t = t.replace(/\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g, (m, a, u) => cat(`<a href="${u}" target="_blank" rel="noopener noreferrer nofollow">${a}</a>`));
    t = t.replace(XN, m => cat(`<em class="tc-xn">${m.slice(1, -1)}</em>`));
    t = t.replace(/\*\*(?=\S)(.+?)\*\*/g, '<strong>$1</strong>').replace(/(^|[^*\p{L}\d])\*(?=\S)([^*]+?)\*(?![*\p{L}\d])/gu, '$1<em>$2</em>');
    for (let i = 0; i < 3 && /\u0001/.test(t); i++) t = t.replace(/\u0001(\d+)\u0002/g, (m, n) => giu[n]);
    return t;
  };
  const oBang = d => d.trim().replace(/^\||\|$/g, '').split('|').map(x => x.trim());
  const MUC = /^(\s*)(?:([-*+])|(\d{1,3})[.)])\s+(.*)$/;
  /* Danh sách lồng nhau theo số khoảng trắng đầu dòng */
  const danhSach = (dong, i) => {
    const goc = MUC.exec(dong[i]), lui = goc[1].length, so = !!goc[3]; let ra = so ? `<ol start="${+goc[3]}">` : '<ul>';
    while (i < dong.length) {
      const m = MUC.exec(dong[i]);
      if (!m) { if (dong[i].trim() && /^\s{2,}/.test(dong[i])) { ra = ra.replace(/<\/li>$/, `<br>${trongDong(dong[i].trim())}</li>`); i++; continue; } break; }
      if (m[1].length < lui || m[1].length < lui + 2 && !!m[3] !== so) break;
      if (m[1].length >= lui + 2) { const [h, j] = danhSach(dong, i); ra = ra.replace(/<\/li>$/, h + '</li>'); i = j; continue; }
      ra += `<li>${trongDong(m[4]).replace(/^\[( |x)\]\s*/i, (a, b) => b === ' ' ? '☐ ' : '☑ ')}</li>`; i++;
    }
    return [ra + (so ? '</ol>' : '</ul>'), i];
  };
  const md = chu => {
    const dong = String(chu || '').replace(/\r\n?/g, '\n').split('\n'); let ra = '', doan = [], i = 0;
    const xa = () => { if (doan.length) ra += `<p>${doan.map(trongDong).join('<br>')}</p>`; doan = []; };
    while (i < dong.length) {
      const d = dong[i]; let m;
      if (/^\s*```/.test(d)) { xa(); const ma = []; i++; while (i < dong.length && !/^\s*```/.test(dong[i])) ma.push(dong[i++]); i++; ra += `<pre tabindex="0">${esc(ma.join('\n'))}</pre>`; continue; }
      if (!d.trim()) { xa(); i++; continue; }
      if ((m = /^\s{0,3}(#{1,6})\s+(.*?)\s*#*$/.exec(d))) { xa(); const c = Math.min(6, m[1].length + 2); ra += `<h${c}>${trongDong(m[2])}</h${c}>`; i++; continue; }
      if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(d)) { xa(); ra += '<hr>'; i++; continue; }
      if (/^\s*>/.test(d)) { xa(); const t = []; while (i < dong.length && /^\s*>/.test(dong[i])) t.push(dong[i++].replace(/^\s*>\s?/, '')); ra += `<blockquote>${t.filter(x => x.trim()).map(x => `<p>${trongDong(x)}</p>`).join('')}</blockquote>`; continue; }
      if (d.includes('|') && /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(dong[i + 1] || '')) {
        xa(); const dau = oBang(d), than = []; i += 2; while (i < dong.length && dong[i].includes('|') && dong[i].trim()) than.push(oBang(dong[i++]));
        ra += `<div class="tc-bang" tabindex="0"><table><thead><tr>${dau.map(x => `<th>${trongDong(x)}</th>`).join('')}</tr></thead><tbody>${than.map(r => `<tr>${dau.map((_, j) => `<td>${trongDong(r[j] || '')}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`; continue;
      }
      if (MUC.test(d)) { xa(); const [h, j] = danhSach(dong, i); ra += h; i = j; continue; }
      doan.push(d.trim()); i++;
    }
    xa();
    return new An(`<div class="tc-md">${ra}</div>`);
  };

  /* ---------- Tô sáng ---------- */
  const gon = s => String(s || '').replace(/[*_`#>|]/g, ' ').replace(/^[\s"'“”‘’«».…]+|[\s"'“”‘’«».…]+$/g, '').replace(/\s+/g, ' ').toLowerCase();
  const to = (el, tim, thuoc = {}) => {
    const can = gon(String(tim || '').split(/\.{3}|…/).sort((a, b) => b.length - a.length)[0]); if (can.length < 2) return false;
    const di = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), ky = []; let chu = '', truoc = null;
    for (let n; (n = di.nextNode());) {
      const khoi = n.parentElement.closest('p,li,td,th,h3,h4,h5,h6,pre'); if (truoc && khoi !== truoc && !chu.endsWith(' ')) { chu += ' '; ky.push(null); } truoc = khoi;
      for (let i = 0; i < n.data.length; i++) { const c = /\s/.test(n.data[i]) ? ' ' : n.data[i].toLowerCase(); if (c === ' ' && (!chu || chu.endsWith(' '))) continue; if (c.length !== 1) { chu += ' '; ky.push(null); continue; } chu += c; ky.push([n, i]); }
    }
    let a = chu.indexOf(can); const so = /^[\d.,%\s]+$/.test(can);
    while (so && a >= 0 && (/\d/.test(chu[a - 1] || '') || /\d/.test(chu[a + can.length] || ''))) a = chu.indexOf(can, a + 1); /* 12 không khớp vào giữa 120 */
    if (a < 0) return false;
    const theo = new Map(); for (const x of ky.slice(a, a + can.length)) if (x) { const r = theo.get(x[0]); if (r) r[1] = x[1] + 1; else theo.set(x[0], [x[1], x[1] + 1]); }
    let dau = true;
    for (const [n, [tu, den]] of theo) { const r = document.createRange(), k = document.createElement('mark'); r.setStart(n, tu); r.setEnd(n, den); Object.assign(k.dataset, thuoc.data || {}); k.className = 'tc-to ' + (thuoc.lop || ''); if (dau) { k.tabIndex = 0; k.title = thuoc.ghi || ''; dau = false; } r.surroundContents(k); }
    return true;
  };

  /* ---------- So hai bản ---------- */
  const lcs = (a, b, khoa = x => x) => {
    let d = 0, c = 0; while (d < a.length && d < b.length && khoa(a[d]) === khoa(b[d])) d++; while (c < a.length - d && c < b.length - d && khoa(a[a.length - 1 - c]) === khoa(b[b.length - 1 - c])) c++;
    const x = a.slice(d, a.length - c), y = b.slice(d, b.length - c), n = x.length, m = y.length, ra = a.slice(0, d).map(t => ['=', t]);
    if (n * m > 4e6) ra.push(...x.map(t => ['-', t]), ...y.map(t => ['+', t]));
    else {
      const w = m + 1, L = new Uint16Array((n + 1) * w);
      for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i * w + j] = khoa(x[i]) === khoa(y[j]) ? L[(i + 1) * w + j + 1] + 1 : Math.max(L[(i + 1) * w + j], L[i * w + j + 1]);
      let i = 0, j = 0; while (i < n || j < m) { if (i < n && j < m && khoa(x[i]) === khoa(y[j])) { ra.push(['=', y[j]]); i++; j++; } else if (i < n && (j >= m || L[(i + 1) * w + j] >= L[i * w + j + 1])) ra.push(['-', x[i++]]); else ra.push(['+', y[j++]]); }
    }
    return [...ra, ...a.slice(a.length - c).map(t => ['=', t])];
  };
  const tu = s => s.match(/\s+|[^\s]+/g) || [];
  /* Các chữ đổi sát nhau (chỉ cách nhau khoảng trắng) gom thành một cụm bỏ rồi một cụm thêm, đọc liền câu */
  const trongKhac = (a, b) => {
    const ra = []; let bo = '', them = '', cach = ''; const xa = () => { if (bo.trim()) ra.push(html`<del>${bo.trim()}</del> `); if (them.trim()) ra.push(html`<ins>${them.trim()}</ins>`); if ((bo || them) && (cach || /\s$/.test(them || bo))) ra.push(' '); else if (cach) ra.push(cach); bo = them = cach = ''; };
    for (const [k, t] of lcs(tu(a), tu(b))) { if (k === '=') { if (!t.trim() && (bo || them)) cach += t; else { xa(); ra.push(t); } continue; } if (cach) { bo += cach; them += cach; cach = ''; } if (k === '-') bo += t; else them += t; }
    xa(); return ra;
  };
  /* Dòng giống nhau dài thì gập lại, chỉ chừa một dòng trước và sau chỗ đổi */
  const khac = (cu, moi) => {
    const dong = s => String(s || '').replace(/\r/g, '').split('\n').map(x => x.trim()).filter(Boolean), kq = lcs(dong(cu), dong(moi)), khoi = []; let doi = 0;
    for (let i = 0; i < kq.length;) {
      if (kq[i][0] === '=') { khoi.push(['=', kq[i++][1]]); continue; }
      const bo = [], them = []; while (i < kq.length && kq[i][0] !== '=') (kq[i][0] === '-' ? bo : them).push(kq[i++][1]);
      doi += Math.max(bo.length, them.length);
      for (let j = 0; j < Math.max(bo.length, them.length); j++) khoi.push(['~', bo[j] || '', them[j] || '']);
    }
    const hien = khoi.map((k, i) => k[0] === '~' || khoi[i - 1]?.[0] === '~' || khoi[i + 1]?.[0] === '~'); let an = 0; const ra = [], xa = () => { if (an) ra.push(html`<p class="tc-giu">${an} đoạn giữ nguyên</p>`); an = 0; };
    khoi.forEach((k, i) => { if (!hien[i]) return void an++; xa(); ra.push(k[0] === '=' ? html`<p class="mo">${k[1]}</p>` : html`<p class="tc-cho-doi">${trongKhac(k[1], k[2])}</p>`); }); xa();
    return { doi, html: html`<div class="tc-khac">${ra}</div>` };
  };
  /* Phần chữ để chép sang nơi khác hay đưa vào bản tóm tắt */
  const tho = chu => String(chu || '').replace(/^\s*#{1,6}\s+/gm, '').replace(/\*\*(.+?)\*\*/g, '$1').replace(/^\s*[-*_]{3,}\s*$/gm, '').trim();
  return { md, to, khac, tho };
})();
