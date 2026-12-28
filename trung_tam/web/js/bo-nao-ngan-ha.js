'use strict';
/* Cảnh Ngân hà. Cách làm: trung_tam/DOC.md, mục Bản đồ bộ não */
(window.NaoVuTruCanh ||= {})['ngan-ha'] = ({ gl, K, nh, nep, NHE }) => {
  const T = window.NaoTroi, H3 = window.NaoHinh, TO = .84, N0 = .98, OM = -.016; // OM: tốc độ quay của cánh tay
  const XOAN = 'float xoan(float r){return -2.35*log(r+.075);}'; // góc của cánh tay theo bán kính

  /* ===== Đĩa ===== */
  const DIA = T.NHIEU + T.RUNG + XOAN + `in vec2 q;out vec4 o;void main(){vec2 u=(q-.5)*2.;float r=length(u);if(r>=1.){o=vec4(0.);return;}
      float g=xoan(r),c=cos(g),s=sin(g);vec2 v=vec2(c*u.x+s*u.y,c*u.y-s*u.x);              /* duỗi cánh tay ra thẳng để nhiễu chạy dọc theo tay */
      vec4 w=fbm4(vec3(v*3.4,1.),7),w2=fbm4(vec3(u*4.6,6.),7);float a=atan(v.y,v.x)+(w.r-.5)*1.25*smoothstep(.06,.4,r);
      float t2=pow(.5+.5*cos(2.*a),2.6),t4=pow(.5+.5*cos(4.*a+1.9),3.6)*smoothstep(.18,.5,r)*.55,tay=max(t2,t4),bien=smoothstep(1.,.42,r+(w2.g-.5)*.42);
      float soi=gan(vec3(v*6.5,3.)+w.xyz*1.6,7),xop=gan(vec3(u*7.5,9.)+w2.xyz*1.3,7),may=smoothstep(.30,.78,w2.r*.55+w.g*.55),d=exp(-r*1.62)*bien;vec4 min_=fbm4(vec3(u*34.,4.),4);
      vec3 xanh=vec3(.17,.40,1.08),tim=vec3(.46,.30,.98),am=vec3(1.,.66,.36);
      vec3 e=mix(xanh,tim,smoothstep(.42,.64,w2.b))*tay*d*(.10+1.5*may*may+.55*soi*soi+.5*xop*xop)*(.35+1.3*min_.r)*1.55;
      e+=am*exp(-r*5.6)*.46*(.75+.5*w.b)+vec3(1.,.80,.56)*exp(-r*r*120.)*.5+mix(am,tim,.35)*exp(-r*2.8)*.16*bien*(.6+.8*min_.g);
      vec4 k2=fbm4(vec3(u*13.,2.),5);float hg=smoothstep(.565,.74,k2.g)*pow(tay,1.4)*smoothstep(.14,.28,r)*bien;e+=vec3(1.,.17,.34)*hg*.75*exp(-r*.9)+vec3(1.,.66,.74)*pow(hg,3.)*.55;
      e+=vec3(.70,.84,1.)*pow(n4(vec3(u*95.,5.)).b,14.)*tay*bien*2.2*exp(-r*.8);
      float lan=pow(.5+.5*cos(2.*(a+.50)),4.),lan4=pow(.5+.5*cos(4.*a+3.6),7.)*.5;float bui=(max(lan,lan4)*(.30+.9*xop)+.95*pow(xop,3.)*tay+.5*pow(soi,3.)*tay)*smoothstep(.05,.17,r)*smoothstep(.98,.5,r);bui=clamp(bui*smoothstep(.26,.60,w.a*.6+w2.a*.5)*1.45,0.,.95);
      e*=1.-bui*.90;e+=vec3(.30,.10,.035)*bui*(1.-bui)*exp(-r*2.4)*.8;o=vec4(sqrt(max(e,0.)/3.)+rung(gl_FragCoord.xy)/255.,bui*.80);}`;
  const CO = NHE ? 704 : 1408, dia = K.nuong(K.anh(CO, CO, true), CO, CO, DIA, nh, null, true);
  const tam = K.ct('layout(location=0)in vec2 a;uniform mat4 vp;uniform vec3 X,Y,Z,O;uniform vec4 d;out vec2 q;void main(){q=a*.5+.5;float c=cos(d.x),s=sin(d.x);vec2 p=vec2(c*a.x-s*a.y,s*a.x+c*a.y);gl_Position=vp*vec4(O+X*p.x+Z*p.y+Y*d.y,1.);}',
    'in vec2 q;out vec4 o;uniform sampler2D a;uniform vec4 d;void main(){vec4 c=texture(a,q,d.z);float l=length(q-.5)*2.;o=vec4(c.rgb*c.rgb*3.*d.w,d.z<.5?c.a:0.)*smoothstep(1.,.9,l);}');

  /* ===== Hạt sao ===== */
  const n = NHE ? 13000 : 52000, r = T.ngau(31), du = new Float32Array(n * 6);
  for (let i = 0; i < n; i++) { const loi = r() < .20, R = loi ? .26 * r() ** 1.5 : Math.min(1, .05 - Math.log(1 - r() * .93) * .37), day = (loi ? .16 * Math.exp(-R * 6) + .012 : .012 + .012 * R) * (r() + r() + r() - 1.5) * 1.6; du.set([R, r() * 6.2832, day, r(), r(), loi ? 0 : 1], i * 6); }
  const ds = K.dem([4, 2], du);
  const sao = K.ct(`layout(location=0)in vec4 a;layout(location=1)in vec2 b;uniform mat4 vp;uniform vec3 X,Y,Z,O,mat;uniform float t,co,truoc;uniform vec4 d;out vec4 m;out float s;${XOAN + T.MAU_SAO}
    void main(){float r=a.x,th=a.y+t*${OM.toFixed(3)}*(1.+.62/(r+.10)),f=2.*(th-xoan(r)-d.x),k=.90*smoothstep(.05,.24,r);th-=k*sin(f)*.5;r+=.018*cos(f*2.+a.w*6.)*b.y;
      float gan=pow(.5+.5*cos(2.*(th-xoan(r)-d.x)),2.);vec3 p=O+(X*cos(th)+Z*sin(th))*r+Y*a.z;gl_Position=vp*vec4(p,1.);if(truoc>.5&&dot(p-O,normalize(mat))<d.y)gl_Position=vec4(9.,9.,9.,1.);
      float to=pow(a.w,22.),nong=mix(.18+.45*b.x,mix(.25+.5*b.x,.70+.30*b.x,gan),b.y);s=to;float c=co*(.62+.85*b.x+6.2*to)/gl_Position.w*5.9;
      m=vec4(mix(mauSao(nong),vec3(1.,.36,.55),step(.965,b.x)*gan*b.y*.8),(.16+.5*a.w*a.w+3.2*to)*mix(.42,1.,gan)*mix(.45,1.,smoothstep(.03,.22,a.x))*(.82+.18*sin(t*(.4+b.x*1.8)+a.w*80.))*smoothstep(1.02,.75,a.x)*d.z*min(1.,c*c/2.2));gl_PointSize=max(c,1.5);}`,
    'in vec4 m;in float s;out vec4 o;void main(){vec2 p=(gl_PointCoord-.5)*2.;float d=length(p),k=exp(-d*d*mix(3.4,22.,smoothstep(.0,.3,s)))*smoothstep(1.,.7,d);k+=smoothstep(.15,.6,s)*.30*(exp(-abs(p.x)*30.)*exp(-abs(p.y)*4.)+exp(-abs(p.y)*30.)*exp(-abs(p.x)*4.))*smoothstep(1.,.5,d);o=vec4(m.rgb*m.a*k,0.);}');

  /* ===== Não, chấm, dây ===== */
  const loi = T.loi(gl, K, nep, NHE, NHE ? 5000 : 13000), M = K.phan({ sang: false }, ['diem', 'noi']); let D = [], V = [], diem = null, noi = null, to = 2.3;
  /* Hướng của đĩa: ngửa về phía người xem rồi nghiêng chéo cho có thế */
  const huong = () => { const a = .42, g = -.30, z = [0, Math.sin(N0), Math.cos(N0)], xo = v => { const c = Math.cos(g), s = Math.sin(g), d = v[0] * z[0] + v[1] * z[1] + v[2] * z[2], k = [z[1] * v[2] - z[2] * v[1], z[2] * v[0] - z[0] * v[2], z[0] * v[1] - z[1] * v[0]]; return v.map((x, i) => x * c + k[i] * s + z[i] * d * (1 - c)); }; return { X: xo([1, 0, 0]), Y: xo([0, Math.cos(a), -Math.sin(a)]), Z: xo([0, Math.sin(a), Math.cos(a)]) }; };
  const A = huong(), O = [0, -.10, 0], nhan = (P, s) => P.map((v, i) => i < 12 ? v * s : v), nen = p => p.map(x => x * TO);
  const dat = (m, z) => { gl.useProgram(m.p); gl.uniformMatrix4fv(m.u.vp, false, z.P); gl.uniform3fv(m.u.X, A.X.map(v => v * to)); gl.uniform3fv(m.u.Y, A.Y.map(v => v * to)); gl.uniform3fv(m.u.Z, A.Z.map(v => v * to)); gl.uniform3fv(m.u.O, O); };
  const veSao = (z, truoc, manh) => { dat(sao, z); gl.uniform3fv(sao.u.mat, z.e); gl.uniform1f(sao.u.t, z.t); gl.uniform1f(sao.u.co, z.net * Math.max(.8, Math.min(1.35, z.H / 640))); gl.uniform1f(sao.u.truoc, truoc ? 1 : 0); gl.uniform4f(sao.u.d, OM * z.t, .62, manh, 0); gl.blendFunc(gl.ONE, gl.ONE); gl.bindVertexArray(ds.v); gl.drawArrays(gl.POINTS, 0, Math.round(n * z.muc)); };
  return {
    N0, N: [.62, 1.40], QUANG: .9, SANG: 1.0, VAO: .82,
    xa: (W, H, giua) => Math.max(5.7, 4.15 / Math.min(1, W / H * giua * 1.06)),
    nap(v) { V = v; D = H3.xepMuc(V); diem = H3.diem(gl, D, V, diem); noi = H3.noi(gl, D, V, noi); for (const x of D) x.p = nen(x.p); this.muc = D; }, muc: [],
    xep(z) { to = Math.max(2.3, Math.min(3.1, z.W / 2 / z.px0 * 1.22)); },
    than(z) {
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.bindTexture(gl.TEXTURE_2D, dia); const no = .55 + .45 * Math.min(1, z.vao * 1.4);
      for (const [cao, mo, s] of z.bac > 2 ? [[0, 0, 1]] : [[-.035, 3.2, .22], [0, 0, .86], [.035, 2.6, .22]]) { dat(tam, z); gl.uniform4f(tam.u.d, OM * z.t, cao, mo, s * no * .42); K.o(); }
      veSao(z, false, no); const e = z.e.map(v => v / TO); loi.ve(z, nhan(z.P, TO), e, z.V, v => v.m, z.vao, .95); veSao(z, true, no * .8);
    },
    tren(z) {
      const P = nhan(z.P, TO), iv = z.V.findIndex(v => v.id === (z.chon || z.re));
      if (noi?.so) { gl.useProgram(M.noi.p); gl.uniformMatrix4fv(M.noi.u.vp, false, P); gl.uniform1f(M.noi.u.t, z.t); gl.uniform1f(M.noi.u.vao, z.vao); gl.uniform2f(M.noi.u.co, z.w, z.h); gl.uniform1f(M.noi.u.day, z.net * .95); gl.uniform1f(M.noi.u.chon, iv); gl.bindVertexArray(noi.v); gl.drawArrays(gl.TRIANGLES, 0, noi.so); }
      if (diem?.so) { gl.useProgram(M.diem.p); gl.uniformMatrix4fv(M.diem.u.vp, false, P); gl.uniform1f(M.diem.u.t, z.t); gl.uniform1f(M.diem.u.vao, z.vao); gl.uniform1f(M.diem.u.co, z.h * (NHE ? .100 : .090) * Math.max(.5, Math.min(1, Math.sqrt(64 / Math.max(1, D.length))))); gl.uniform1f(M.diem.u.chon, iv); gl.uniform1f(M.diem.u.re, z.reMuc ? D.indexOf(z.reMuc) : -1); gl.bindVertexArray(diem.v); gl.drawArrays(gl.POINTS, 0, diem.so); }
    },
    neo: z => V.map(v => { const [x, y] = z.chieu(nen(H3.hinh(v.q, .05))); return { id: v.id, x, y }; }),
    vung: z => { const r = Math.min(z.W, z.H) * .21; return V.map(v => { const [x, y] = z.chieu(nen(H3.hinh(v.q, .05))); return { id: v.id, x, y, r }; }); },
    gan(id, bay) { const v = V.find(x => x.id === id); if (!v) return null; const p = nen(H3.hinh(v.q, .05)); return bay ? { p: p.map(x => x * .75), xa: .52, lau: 620 } : { p: p.map(x => x * .22), xa: .90 }; },
    huy() { for (const x of [diem, noi]) if (x) { gl.deleteBuffer(x.b); gl.deleteVertexArray(x.v); } },
  };
};
