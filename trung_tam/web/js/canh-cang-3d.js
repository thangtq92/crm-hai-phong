'use strict';
/* Cảnh 3D cổng đăng nhập: cảng Hải Phong bằng WebGL2, tự viết, không thư viện ngoài. Chỉ tải khi mở trang đăng nhập.
   Mặt trời là quả địa cầu xoay (Global), chín tia nắng và sóng lấy từ logo, dải sáng lướt trên mặt nước là dòng chảy đơn hàng. Giữ cảnh thoáng: một mặt trời, một dòng sáng, một con tàu.
   Trời đổi theo giờ thật; chuột lia thì máy quay lia, chạm thì mặt nước lan sóng. Trả về false nếu máy không vẽ được, khi đó dang-nhap.js dùng canh-cang.js */
window.canhCang3D = (cv, khung) => {
  const gl = cv.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance', failIfMajorPerformanceCaveat: true });
  if (!gl) return false;
  const yen = matchMedia('(prefers-reduced-motion: reduce)').matches, TAU = Math.PI * 2;
  const gieo = s => () => (s = (s * 16807) % 2147483647) / 2147483647, r = gieo(20261227);

  /* ===== Trời theo giờ: [đỉnh trời, giữa, chân trời, mặt trời, đáy biển, đèn phố, sao] ===== */
  const TROI = {
    sang: [[.008, .04, .15], [.05, .30, .66], [1, .60, .30], [1, .77, .40], [.01, .10, .25], .95, .5],
    ngay: [[.02, .16, .40], [.07, .38, .70], [.62, .84, .95], [1, .93, .70], [.01, .16, .32], .25, 0],
    chieu: [[.07, .03, .17], [.36, .13, .36], [1, .44, .22], [1, .58, .28], [.05, .04, .15], .9, .3],
    dem: [[.004, .012, .05], [.02, .11, .32], [.08, .42, .78], [1, .90, .66], [.006, .03, .085], 1, 1],
  };
  const g0 = new URLSearchParams(location.search).get('gio'), gio = g0 ? +g0 : new Date().getHours() + new Date().getMinutes() / 60;
  const T = TROI[gio >= 4.5 && gio < 9 ? 'sang' : gio >= 9 && gio < 16 ? 'ngay' : gio >= 16 && gio < 19 ? 'chieu' : 'dem'];

  /* ===== Hình khối: vị trí 3, pháp tuyến 3, màu 3, loại, u, v, hạt giống ===== */
  const kho = () => {
    const d = [], tam = (p, n, mau, loai, uv, g) => { for (const i of [0, 1, 2, 0, 2, 3]) d.push(...p[i], ...n, ...mau, loai, ...uv[i], g); };
    const hop = (x, y, z, w, h, s, mau, loai = 0, g = 0) => { // hộp: tâm đáy x,z, đáy ở y
      const a = x - w / 2, b = x + w / 2, e = y + h, f = z - s / 2, k = z + s / 2, U = w, V = h, t = loai === 3;
      tam([[a, y, k], [b, y, k], [b, e, k], [a, e, k]], [0, 0, 1], mau, loai, t ? [[0, 0], [1, 0], [1, 1], [0, 1]] : [[0, 0], [U, 0], [U, V], [0, V]], g);
      tam([[b, y, f], [a, y, f], [a, e, f], [b, e, f]], [0, 0, -1], mau, loai, t ? [[0, 0], [1, 0], [1, 1], [0, 1]] : [[0, 0], [U, 0], [U, V], [0, V]], g + .1);
      tam([[b, y, k], [b, y, f], [b, e, f], [b, e, k]], [1, 0, 0], mau, loai, t ? [[0, 0], [1, 0], [1, 1], [0, 1]] : [[0, 0], [s, 0], [s, V], [0, V]], g + .2);
      tam([[a, y, f], [a, y, k], [a, e, k], [a, e, f]], [-1, 0, 0], mau, loai, t ? [[0, 0], [1, 0], [1, 1], [0, 1]] : [[0, 0], [s, 0], [s, V], [0, V]], g + .3);
      tam([[a, e, k], [b, e, k], [b, e, f], [a, e, f]], [0, 1, 0], mau, t ? 3 : loai === 2 ? 2 : 0, [[0, 0], [1, 0], [1, 1], [0, 1]], g);
      if (t) tam([[a, y, f], [b, y, f], [b, y, k], [a, y, k]], [0, -1, 0], mau, 3, [[0, 0], [1, 0], [1, 1], [0, 1]], g);
    };
    const thanh = (a, b, w, mau, loai = 0) => { // dầm, dây nối hai điểm
      const u = chuan(tru(b, a)), n1 = chuan(cheo(u, Math.abs(u[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), n2 = cheo(u, n1), q = (p, i, j) => p.map((v, k) => v + (n1[k] * i + n2[k] * j) * w / 2), uv = [[0, 0], [1, 0], [1, 1], [0, 1]];
      for (const [i, j, i2, j2, n] of [[-1, -1, 1, -1, n2.map(v => -v)], [1, -1, 1, 1, n1], [1, 1, -1, 1, n2], [-1, 1, -1, -1, n1.map(v => -v)]]) tam([q(a, i, j), q(a, i2, j2), q(b, i2, j2), q(b, i, j)], n, mau, loai, uv, 0);
    };
    return { d, hop, thanh, tam };
  };
  const tru = (a, b) => a.map((v, i) => v - b[i]), cheo = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], cham = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], chuan = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); };

  /* Phố, cầu, cần cẩu */
  const P = kho(), NHA = [[.035, .10, .20], [.045, .13, .25], [.03, .085, .17], [.06, .15, .27]], THEP = [.10, .17, .28], CAM = [.92, .45, .12];
  for (const [z, n, cao, rong] of [[-96, 30, 17, 8]]) for (let i = 0; i < n; i++) {
    const x = (i / (n - 1) - .5) * 230 + (r() - .5) * 4, xa = Math.min(1, Math.abs(x) / 62), h = cao * (.12 + xa * .88) * (.35 + r() * .75), w = rong * (.6 + r() * .6), s = r() * 90 | 0, zz = z + (r() - .5) * 9, mau = NHA[r() * 4 | 0];
    if (Math.abs(x) < 24 && z > -90) continue;
    P.hop(x, 0, zz, w, h, w * .8, mau, 1, s); if (r() > .7) P.hop(x, h, zz, w * .62, h * .22, w * .5, mau, 1, s + 7);
  }
  P.hop(0, -.2, -84, 260, 1.1, 34, [.05, .10, .17]);
  /* Cầu dây văng: hai trụ, mặt cầu, dây */
  P.hop(0, 4.2, -62, 150, .7, 3.4, [.09, .16, .27]); for (let x = -70; x <= 70; x += 14) if (Math.abs(x) !== 0) P.hop(x, 0, -62, .9, 4.2, 2, THEP);
  for (const s of [-1, 1]) {
    const x = s * 19; for (const q of [-1, 1]) P.thanh([x, 0, -62 + q * 2.6], [x, 21, -62 + q * .3], .95, [.16, .25, .38]); P.hop(x, 21, -62, .7, .7, .7, [1, .75, .35], 2);
    for (let i = 1; i <= 7; i++) for (const h of [-1, 1]) P.thanh([x, 20.6 - i * .5, -62], [x + h * i * 2.5, 4.8, -62], .1, [.85, .62, .30], 4);
  }
  /* Cần cẩu giàn và bãi container */
  const MAU = [[.93, .47, .13], [.13, .45, .75], [.78, .84, .90], [.78, .24, .17], [.10, .52, .48], [.95, .72, .25]];
  const canCau = (x, z, k, h) => {
    const p = (a, b, c = 0) => [x + a * k * h, b * k, z + c * k], t = (a, b, w) => P.thanh(a, b, w * k, [.13, .22, .36]);
    for (const c of [-2, 2]) { t(p(-3.4, 0, c), p(-2.4, 13, c), .62); t(p(3.8, 0, c), p(2.8, 13, c), .62); t(p(-2.4, 13, c), p(-1.4, 20.5, 0), .5); t(p(2.8, 13, c), p(-1.4, 20.5, 0), .4); t(p(-9, 13, c * .4), p(19, 13, c * .4), .6); t(p(-3, 6, c), p(3.4, 6, c), .42); }
    t(p(-1.4, 20.5), p(11, 13.2), .2); t(p(-1.4, 20.5), p(18.5, 13.2), .2); t(p(-1.4, 20.5), p(-8.8, 13.2), .2); t(p(10, 13), p(10, 8), .12); t(p(8.6, 13), p(8.6, 8), .12);
    P.hop(x + 9.3 * k * h, 6.4 * k, z, 3.6 * k, 1.7 * k, 1.6 * k, MAU[0]); P.hop(x - 7 * k * h, 13.4 * k, z, 4 * k, 2 * k, 2.4 * k, [.20, .32, .50]);
    for (const [a, b] of [[-1.4, 20.5], [19, 13.2], [-9, 13.2]]) P.hop(x + a * k * h, b * k, z, .5 * k, .5 * k, .5 * k, [1, .28, .18], 2);
  };
  for (const [x, z, k] of [[-43, -46, .8]]) canCau(x, z, k, 1); for (const [x, z, k] of [[43, -46, .8]]) canCau(x, z, k, -1);
  P.hop(-46, -.2, -44, 46, 1.4, 17, [.07, .13, .21]); P.hop(48, -.2, -46, 40, 1.4, 17, [.07, .13, .21]);


  /* Tàu container, dọc theo trục x, mũi ở +x */
  const S = kho(), DO = [.55, .13, .10], XANH = [.03, .09, .18];
  S.hop(-.6, .5, 0, 17, 1.7, 3.6, XANH); S.hop(-.6, -.5, 0, 17, 1, 3.6, DO); for (const [y0, y1, m] of [[.5, 2.5, XANH], [-.5, .5, DO]]) for (const s of [1, -1]) S.tam(s > 0 ? [[7.9, y0, 1.8], [10.2, y0 + .1, 0], [11.4, y1 + .3, 0], [7.9, y1 - .3 + (y1 < 1 ? .3 : 0), 1.8]] : [[10.2, y0 + .1, 0], [7.9, y0, -1.8], [7.9, y1 - .3 + (y1 < 1 ? .3 : 0), -1.8], [11.4, y1 + .3, 0]], chuan([.6, 0, s]), m, 0, [[0, 0], [1, 0], [1, 1], [0, 1]], 0);
  S.tam([[7.9, 2.2, 1.8], [11.4, 2.8, 0], [11.4, 2.8, 0], [7.9, 2.2, -1.8]], [0, 1, 0], [.10, .18, .30], 0, [[0, 0], [1, 0], [1, 1], [0, 1]], 0);
  S.hop(-7.4, 2.2, 0, 1.9, 4.3, 3.2, [.80, .86, .93]); S.hop(-7.4, 6.5, 0, 2.2, .7, 4, [.88, .92, .97]); S.hop(-8.3, 6.8, 0, .7, 1.6, .9, CAM); S.hop(-6.4, 5.4, 0, .1, .6, 2.8, [1, .85, .5], 2); for (let i = 0; i < 3; i++) S.hop(-7.4, 2.9 + i * .85, 1.62, 1.5, .3, .06, [1, .82, .48], 2); S.thanh([-7.2, 7.2, 0], [-7.2, 9, 0], .12, THEP); S.hop(-7.2, 9, 0, .22, .22, .22, [1, .3, .2], 2);
  for (let i = 0; i < 6; i++) for (let k = 0; k < 3; k++) { const n = 2 + (i * 5 + k * 3) % 3; for (let j = 0; j < n; j++) S.hop(-4.9 + i * 2.25, 2.2 + j * .86, (k - 1) * 1.14, 2.15, .82, 1.08, MAU[(i * 3 + j * 2 + k * 5) % 6]); }

  /* ===== Bộ đổ bóng ===== */
  const CHUNG = `#version 300 es\nprecision highp float;uniform float t;uniform vec3 mTren,mGiua,mChan,mSang;uniform float den;float hs(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}`;
  const SONG = `vec3 song(vec2 p,float d){float h=0.;vec2 g=vec2(0.);float k=exp(-d*.012);
    #define S(ax,az,bien,toc,pha) {float f=dot(p,vec2(ax,az))+t*toc+pha;h+=bien*k*sin(f);g+=bien*k*cos(f)*vec2(ax,az);}
    S(.13,.30,.20,.8,0.) S(-.20,.25,.13,1.,1.7) S(.40,.62,.045,1.5,.4) S(-.7,.52,.03,1.8,2.2)
    return vec3(h,g);}`;
  const dung = (v, f) => {
    const p = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const x = gl.createShader(k); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error('Cảnh 3D: ' + gl.getShaderInfoLog(x)); gl.attachShader(p, x); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('Cảnh 3D: ' + gl.getProgramInfoLog(p));
    const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const a = gl.getActiveUniform(p, i).name; u[a.replace('[0]', '')] = gl.getUniformLocation(p, a); } return { p, u };
  };
  const mTroi = dung(`#version 300 es\nout vec2 q;void main(){vec2 v=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);q=v;gl_Position=vec4(v,1.,1.);}`, CHUNG + `
    in vec2 q;out vec4 o;uniform vec2 mt;uniform float ti,ban,chan,sao,diu,nong;
    float nh(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}
    float may(vec2 p){return nh(p)*.5+nh(p*2.1+7.)*.28+nh(p*4.3+3.)*.14;}
    void main(){
      float y=q.y-chan;vec3 c=mix(mChan,mGiua,smoothstep(0.,.34,y));c=mix(c,mTren,smoothstep(.22,1.25,y));
      vec2 p=(q-mt)*vec2(ti,1.);float l=length(p),a=atan(p.y,p.x)/3.14159265;
      vec2 s=floor(q*vec2(ti,1.)*150.);float h=hs(s);c+=step(.9988,h)*sao*smoothstep(.1,.7,y)*(.55+.45*sin(t*(1.+h*3.)+h*90.))*vec3(.9,.95,1.);
      float m=may(vec2(q.x*ti*1.5+t*.018,y*7.+t*.006));c=mix(c,mix(mChan,mSang,.45),smoothstep(.46,.78,m)*smoothstep(.62,.05,y)*.5);
      c+=mSang*(exp(-l*2.1)*.55+exp(-l*6.)*.6);
      /* chín tia của logo, mỗi tia một hạt sáng */
      float lech=q.x<mt.x||nong>.5?diu:1.;float i=(a-.045)/.11375,k=floor(i+.5);
      if(k>=0.&&k<=8.&&l>ban*1.12){float da=abs(i-k)*.11375*3.14159*l,w=.006+l*.017,tia=smoothstep(w,w*.35,da)*exp(-l*.75);c+=mix(mSang,vec3(1.),.25)*tia*.38*lech;
        for(int j=0;j<1;j++){float f=fract(l*.6-t*(.13+.03*hs(vec2(k,j)))+hs(vec2(k,float(j)+4.)));float v=pow(f,9.)*smoothstep(1.,.985,f);c+=(j==0?vec3(1.,.95,.82):mSang)*v*smoothstep(w*.55,0.,da)*1.6*smoothstep(2.2,.5,l)*lech;}}
      /* quả địa cầu mặt trời: kinh tuyến, vĩ tuyến xoay */
      float d=l/ban;
      if(d<1.){vec3 n=vec3(p/ban,sqrt(max(0.,1.-d*d)));float kd=atan(n.x,n.z)+t*.16,vd=asin(clamp(n.y,-1.,1.));vec2 g=vec2(kd*12./6.28318,vd*8./3.14159);vec2 e=abs(fract(g-.5)-.5)/fwidth(g);float luoi=1.-min(min(e.x,e.y)*.7,1.);
        float dat=smoothstep(.5,.56,may(vec2(kd*1.6+4.,vd*2.4)));vec3 m2=mix(vec3(1.,.985,.93),mSang,d*d*.75);m2=mix(m2,mSang*vec3(1.,.72,.42),dat*.5);m2-=luoi*.20*vec3(.25,.5,.8);c=mix(c,m2,smoothstep(1.,.985,d));}
      o=vec4(c,1.);}`);
  const mVat = dung(CHUNG + `
    layout(location=0)in vec3 aP;layout(location=1)in vec3 aN;layout(location=2)in vec3 aC;layout(location=3)in vec4 aL;
    uniform mat4 vp,mo;uniform float lat;out vec3 n,c,w;out vec4 k;
    void main(){vec4 p=mo*vec4(aP,1.);w=p.xyz;p.y*=lat;n=mat3(mo)*aN;c=aC;k=aL;gl_Position=vp*p;}`, CHUNG + `
    in vec3 n,c,w;in vec4 k;out vec4 o;uniform vec3 mat;uniform float lat,mo2;
    void main(){vec3 N=normalize(n),v=mat-w;float d=length(v);v/=d;float loai=floor(k.x+.5);vec3 m;float al=1.;
      float nguoc=max(dot(N,normalize(vec3(-w.x*.012,.22,-1.))),0.),vien=pow(1.-abs(dot(N,v)),3.);
      m=c*(mix(mGiua,mChan,.18)*1.3+.55)+c*mSang*nguoc*1.6+mix(mSang,mGiua,.4)*vien*.22+c*max(N.y,0.)*.4;
      if(loai==1.){vec2 g=k.yz/vec2(1.05,1.45),i=floor(g),f=fract(g);float h=hs(i+k.w*3.7);
        float cua=step(.22,f.x)*step(f.x,.78)*step(.28,f.y)*step(f.y,.82)*step(.72,h);vec3 mau=h>.88?vec3(.40,.82,1.):h>.60?vec3(1.,.80,.46):vec3(1.,.62,.30);m+=mau*cua*den*(.35+.45*fract(h*17.));}
      else if(loai==2.)m=c*(1.3+.9*step(.35,fract(t*.55+w.x*.13)));
      else if(loai==4.)m=c*.55+mSang*(.18+1.5*pow(fract(k.z*1.-t*.5+w.x*.09),12.));
      m=mix(m,mix(mGiua,mChan,.16)*.85,(1.-exp(-d*.0048))*.72);
      if(lat<0.){m*=.62;al=smoothstep(26.,1.,w.y)*.85;}
      o=vec4(m,al*mo2);}`);
  const mBien = dung(CHUNG + SONG + `
    layout(location=0)in vec2 aG;uniform mat4 vp;uniform vec3 mat;uniform vec4 gon[4];out vec3 w,lan;out float xa;
    void main(){float d=1.2*pow(230.,aG.y);vec2 p=vec2(mat.x*.6+aG.x*(d*1.35+9.),mat.z-d);xa=d;lan=vec3(0.);
      for(int i=0;i<4;i++){float c=t-gon[i].z;if(c>0.&&c<4.){vec2 q=p-gon[i].xy;float l=length(q)+.001,e=exp(-pow((l-c*8.)*.55,2.))*exp(-c*.9);lan+=vec3(e*sin(l*1.5-c*8.)*.8,e*cos(l*1.5-c*8.)*1.1*q/l);}}
      vec3 s=song(p,d)+lan;w=vec3(p.x,s.x,p.y);gl_Position=vp*vec4(w,1.);}`, CHUNG + SONG + `
    in vec3 w,lan;in float xa;out vec4 o;uniform vec3 mat,mDay;uniform float diu;
    void main(){vec3 v=mat-w;float d=length(v);v/=d;vec3 s=song(w.xz,d)+lan;s.yz+=vec2(sin(w.x*2.3+w.z*1.1+t*2.1),cos(w.z*2.9-w.x*.8+t*1.7))*.045*exp(-d*.03);vec3 n=normalize(vec3(-s.y,1.,-s.z));float fr=pow(1.-max(dot(n,v),0.),4.);vec3 r=reflect(-v,n);r.y=abs(r.y);
      vec3 tr=mix(mChan,mGiua,smoothstep(0.,.32,r.y));tr=mix(tr,mTren,smoothstep(.2,.9,r.y));vec3 c=mix(mDay*1.25+mGiua*.22*max(s.x+.35,0.),tr,.10+fr*.5);
      vec3 mt=normalize(vec3(0.,.075,-1.));float g=max(dot(r,mt),0.);c+=mSang*(pow(g,420.)*2.4+pow(g,60.)*.26+pow(g,10.)*.05);
      float gan=exp(-d*.022);
      c+=mSang*min(length(lan),1.)*.4;
      c=mix(c,mix(mChan,mSang,.25),smoothstep(70.,235.,d)*.62);float al=mix(.66,.98,smoothstep(75.,12.,d));o=vec4(c,al);}`);
  /* Dải sáng bay từ thành phố qua đầu máy quay; đường cong bậc hai trong không gian */
  const CONG = `vec3 cong(float s,vec4 a,float b){float k=a.x-.5;vec3 p0=vec3(k*1.5,3.,-150.),p1=vec3(34.+k*4.,1.6+a.y*.8,-62.),p2=vec3(14.+k*7.,.9+a.y*1.,2.),p3=vec3(-24.+k*13.,1.2+a.y*1.4,31.);float u=1.-s;return u*u*u*p0+3.*u*u*s*p1+3.*u*s*s*p2+s*s*s*p3;}`;
  const mDai = dung(CHUNG + CONG + `
    layout(location=0)in vec4 aS;layout(location=1)in vec4 aR;uniform mat4 vp;uniform float ti;out vec2 q;out float g,be;
    void main(){float s=aS.x;vec3 p=cong(s,aR,aS.z),p2=cong(s+.01,aR,aS.z);float x=sin(s*7.+t*.7+aR.x*2.)*.35*s;p.y+=x;p2.y+=x;vec4 a=vp*vec4(p,1.),b=vp*vec4(p2,1.);
      vec2 h=normalize((b.xy/max(b.w,.1)-a.xy/max(a.w,.1))*vec2(ti,1.)+1e-5);float r=min(.10*(1.+aS.w)/max(a.w,2.)*2.,.012);a.xy+=vec2(-h.y/ti,h.x)*aS.y*r*a.w;q=vec2(s,aS.y);g=aS.w;be=p.x;gl_Position=a;}`, CHUNG + `
    in vec2 q;in float g,be;out vec4 o;uniform float diu;
    void main(){float f=fract(q.x*1.1-t*(.10+g*.06)+g*9.),v=pow(f,7.)*smoothstep(1.,.97,f),b=pow(1.-abs(q.y),1.6),ria=smoothstep(0.,.10,q.x)*smoothstep(1.,.82,q.x);vec3 m=g>.7?vec3(.45,.84,1.):mSang;
      o=vec4(mix(m,vec3(1.),v*.45)*b*ria*(.16+v*1.3),1.);}`);
  /* Bụi sáng trôi về phía máy quay (loại 0), xe chạy trên cầu (loại 1) */
  const mHat = dung(CHUNG + `
    layout(location=0)in vec4 aS;layout(location=1)in float aL;uniform mat4 vp;uniform float cao;out vec4 c;
    void main(){vec3 p;float k;if(aL<.5){p=vec3((aS.x-.5)*96.,.6+aS.y*aS.y*30.,mod(aS.z*116.+t*(2.+aS.w*4.),116.)-84.);p.x+=sin(t*.4+aS.w*30.)*1.5;k=.13+aS.w*.12;c=vec4(aS.w>.5?mSang:vec3(.45,.84,1.),.75*smoothstep(-84.,-60.,p.z));}
      else{float ch=aL<1.5?1.:-1.;p=vec3(ch*(fract(aS.x+t*(.018+aS.y*.02))-.5)*150.,5.35,-62.+ch*1.);k=.34;c=vec4(ch>0.?vec3(1.,.95,.8):vec3(1.,.30,.16),1.);}
      gl_Position=vp*vec4(p,1.);gl_PointSize=clamp(k*cao/max(gl_Position.w,1.),1.4,26.);}`, `#version 300 es\nprecision highp float;in vec4 c;out vec4 o;void main(){float d=length(gl_PointCoord-.5)*2.;o=vec4(c.rgb*(exp(-d*d*4.)+smoothstep(.35,.0,d)*.8)*c.a,1.);}`);

  /* ===== Bộ nhớ hình ===== */
  const dem = (du, cot, buoc, chiMuc) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(du), gl.STATIC_DRAW); let o = 0; cot.forEach((n, i) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, buoc * 4, o * 4); o += n; }); if (chiMuc) { gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(chiMuc), gl.STATIC_DRAW); } return { v, n: chiMuc ? chiMuc.length : du.length / buoc }; };
  const vat = k => dem(k.d, [3, 3, 3, 4], 13), bPho = vat(P), bTau = vat(S), rong = gl.createVertexArray();
  const NX = 110, NZ = 130, luoi = [], chi = []; for (let j = 0; j <= NZ; j++) for (let i = 0; i <= NX; i++) luoi.push(i / NX * 2 - 1, j / NZ); for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) { const a = j * (NX + 1) + i, b = a + NX + 1; chi.push(a, a + 1, b, a + 1, b + 1, b); } const bBien = dem(luoi, [2], 2, chi);
  const dai = [], DOAN = 70, SO_DAI = 12; for (let i = 0; i < SO_DAI; i++) { const a = [r(), r(), r(), r()], b = r(), g = r(); a[0] = i / (SO_DAI - 1); for (let j = 0; j < DOAN; j++) for (const [s, y] of [[j, -1], [j + 1, -1], [j, 1], [j, 1], [j + 1, -1], [j + 1, 1]]) dai.push(s / DOAN, y, b, g, ...a); } const bDai = dem(dai, [4, 4], 8);
  const hat = []; for (let i = 0; i < 46; i++) hat.push(r(), r(), r(), r(), 0); for (let i = 0; i < 18; i++) hat.push(r(), r(), r(), r(), 1 + i % 2); const bHat = dem(hat, [4, 1], 5);

  /* ===== Máy quay ===== */
  const nhan = (a, b) => { const o = new Float32Array(16); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) o[j * 4 + i] = a[i] * b[j * 4] + a[4 + i] * b[j * 4 + 1] + a[8 + i] * b[j * 4 + 2] + a[12 + i] * b[j * 4 + 3]; return o; };
  const nhin = (m, d) => { const z = chuan(tru(m, d)), x = chuan(cheo([0, 1, 0], z)), y = cheo(z, x); return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -cham(x, m), -cham(y, m), -cham(z, m), 1]; };
  const dat = (x, y, z, k, xoay = 0, nghieng = 0) => { const c = Math.cos(xoay), s = Math.sin(xoay), a = Math.cos(nghieng), b = Math.sin(nghieng); return new Float32Array([c * a * k, b * k, -s * a * k, 0, -c * b * k, a * k, s * b * k, 0, s * k, 0, c * k, 0, x, y, z, 1]); };
  const TRO = 26 * Math.PI / 180, ch = { x: 0, y: 0, dx: 0, dy: 0 }, gon = new Float32Array(16).fill(-99); let W = 0, H = 0, tiLe = 1, vpNay, matNay, iGon = 0, bat = 0, truoc = 0, cham_ = 0, dem_ = 0, xong = false;
  const co = () => { const b = cv.getBoundingClientRect(); W = b.width; H = b.height; if (!W || !H) return; const d = Math.min(devicePixelRatio || 1, 1.75) * tiLe; cv.width = Math.round(W * d); cv.height = Math.round(H * d); };


  const ve = t => {
    const nho = H < 420, hep = W < 700, vao = yen ? 1 : Math.min(1, (t - bat) / 2.8), e = 1 - (1 - vao) ** 4, ti = W / H, xa = hep ? 6 : 0;
    ch.x += (ch.dx - ch.x) * .045; ch.y += (ch.dy - ch.y) * .045;
    const mat = [Math.sin(t * .13) * 1.7 + ch.x * 6.5 + (1 - e) * 26, 5.6 + Math.sin(t * .31) * .28 - ch.y * 2 + (1 - e) * 26, 34 + xa + (1 - e) * 46], doc = nho ? .13 : .093;
    const dich = [mat[0] * .22 + ch.x * 2.4 + (nho ? 0 : 1.6), mat[1] + 60 * doc - (1 - e) * 30, mat[2] - 60], f = 1 / Math.tan(TRO * (nho ? .82 : 1)), gn = .4, xm = 420;
    const vp = nhan([f / ti, 0, 0, 0, 0, f, 0, 0, 0, 0, (xm + gn) / (gn - xm), -1, 0, 0, 2 * xm * gn / (gn - xm), 0], nhin(mat, dich)); vpNay = vp; matNay = mat;
    const chieu = p => { const w = vp[3] * p[0] + vp[7] * p[1] + vp[11] * p[2] + vp[15] * (p[3] ?? 1); return [(vp[0] * p[0] + vp[4] * p[1] + vp[8] * p[2] + vp[12] * (p[3] ?? 1)) / w, (vp[1] * p[0] + vp[5] * p[1] + vp[9] * p[2] + vp[13] * (p[3] ?? 1)) / w]; };
    const sun = chieu([mat[0] * .55, mat[1] + 11.5, mat[2] - 240]), ngang = chieu([mat[0], mat[1] - .2, mat[2] - 400]);
    const dung_ = (m, them) => { gl.useProgram(m.p); const u = m.u, F = (k, v) => u[k] && gl.uniform1f(u[k], v), V = (k, v) => u[k] && gl.uniform3fv(u[k], v); F('t', t); V('mTren', T[0]); V('mGiua', T[1]); V('mChan', T[2]); V('mSang', T[3]); V('mDay', T[4]); F('den', T[5]); V('mat', mat); F('ti', ti); F('diu', nho ? .45 : .32); u.vp && gl.uniformMatrix4fv(u.vp, false, vp); u.gon && gl.uniform4fv(u.gon, gon); them?.(u, F); };
    const hinh = (b, kieu = gl.TRIANGLES) => { gl.bindVertexArray(b.v); gl.drawArrays(kieu, 0, b.n); };
    gl.viewport(0, 0, cv.width, cv.height); gl.depthMask(true); gl.clear(gl.DEPTH_BUFFER_BIT); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
    dung_(mTroi, (u, F) => { gl.uniform2f(u.mt, ...sun); F('ban', nho ? .27 : .245); F('chan', ngang[1]); F('sao', T[6]); F('nong', nho ? 1 : 0); }); gl.bindVertexArray(rong); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    const tau1 = dat((t * .55 + 8) % 120 - 26 - (hep ? -14 : 0), Math.sin(t * .9) * .16 + .1, hep ? -26 : -16, hep ? .8 : 1.05, .16, Math.sin(t * .7) * .018), NGUYEN = dat(0, 0, 0, 1);
    const vatThe = lat => dung_(mVat, (u, F) => { F('lat', lat); F('mo2', 1); for (const [b, m] of [[bPho, NGUYEN], [bTau, tau1]]) { gl.uniformMatrix4fv(u.mo, false, m); hinh(b); } });
    vatThe(-1); gl.clear(gl.DEPTH_BUFFER_BIT);
    dung_(mBien); gl.bindVertexArray(bBien.v); gl.drawElements(gl.TRIANGLES, bBien.n, gl.UNSIGNED_SHORT, 0);
    vatThe(1);
    gl.depthMask(false); gl.blendFunc(gl.ONE, gl.ONE); dung_(mDai); hinh(bDai); dung_(mHat, (u, F) => F('cao', cv.height * f)); hinh(bHat, gl.POINTS);

    gl.bindVertexArray(null);
    khung.style.setProperty('--lx', ch.x.toFixed(4)); khung.style.setProperty('--ly', ch.y.toFixed(4));
  };

  /* ===== Tương tác: chuột lia máy quay, bấm hay lướt trên nước thì lan sóng ===== */
  const nuoc = (cx, cy) => { // điểm chuột rơi trúng đâu trên mặt nước
    if (!vpNay) return null; const b = cv.getBoundingClientRect(), x = (cx - b.left) / b.width * 2 - 1, y = 1 - (cy - b.top) / b.height * 2, m = vpNay, [ex, ey, ez] = matNay;
    /* giải vp*(x,0,z,1) = w*(nx,ny): hệ hai ẩn */
    const a = m[0] - x * m[3], c = m[8] - x * m[11], g = x * m[15] - m[12], a2 = m[1] - y * m[3], c2 = m[9] - y * m[11], g2 = y * m[15] - m[13], D = a * c2 - c * a2; if (Math.abs(D) < 1e-6) return null; const X = (g * c2 - c * g2) / D, Z = (a * g2 - g * a2) / D; return Z < ez - 2 && Z > -55 && Math.abs(X - ex) < 90 ? [X, Z] : null;
  };
  const tha = (cx, cy) => { const p = nuoc(cx, cy); if (!p) return; gon.set([p[0], p[1], performance.now() / 1000, 0], iGon * 4); iGon = (iGon + 1) % 4; };
  let xaCu = 0, yCu = 0; const bo = new AbortController(), nghe = (k, f) => addEventListener(k, f, { signal: bo.signal, passive: true });
  if (!yen) {
    nghe('pointermove', e => { ch.dx = e.clientX / innerWidth * 2 - 1; ch.dy = e.clientY / innerHeight * 2 - 1; if (e.target === cv && Math.hypot(e.clientX - xaCu, e.clientY - yCu) > 110) { xaCu = e.clientX; yCu = e.clientY; tha(e.clientX, e.clientY); } });
    nghe('pointerdown', e => { if (!e.target.closest?.('.dn-tam')) tha(e.clientX, e.clientY); });
    document.documentElement.addEventListener('pointerleave', () => { ch.dx = ch.dy = 0; }, { signal: bo.signal });
  }
  cv.addEventListener('webglcontextlost', e => { e.preventDefault(); xong = true; bo.abort(); ro.disconnect(); khung.dispatchEvent(new Event('mat-3d')); });
  /* Hạ nét mà không nhanh hơn thì chậm không phải do cảnh (trình duyệt tự giảm nhịp): trả lại nét cũ và thôi dò */
  let nhipCu = 0, thoiDo = false;
  const chinhNet = tb => { if (thoiDo) return; if (nhipCu && tb > nhipCu * .9) { tiLe = 1; thoiDo = true; co(); } else if (tb > 45 && tiLe > .6) { nhipCu = tb; tiLe *= .7; co(); } else nhipCu = 0; };
  const vong = luc => {
    if (xong) return;
    if (!cv.isConnected) { xong = true; bo.abort(); ro.disconnect(); gl.getExtension('WEBGL_lose_context')?.loseContext(); return; }
    if (!document.hidden && W && H && luc - truoc > 24) { /* khoảng 30 đến 40 hình một giây là đủ mượt, để dành sức cho máy yếu */
      const cach = luc - truoc; truoc = luc; ve(luc / 1000);
      /* Máy yếu: hạ độ nét từng nấc cho tới khi mượt */
      if (cach < 400) { cham_ += cach; if (++dem_ >= 45) { chinhNet(cham_ / dem_); cham_ = dem_ = 0; } }
    }
    requestAnimationFrame(vong);
  };
  const ro = new ResizeObserver(() => { const b = cv.getBoundingClientRect(); if (Math.abs(b.width - W) > 1 || Math.abs(b.height - H) > 1) { co(); if (W && H) ve(performance.now() / 1000); } }); ro.observe(cv);
  co(); bat = performance.now() / 1000; if (W && H) ve(bat); if (!yen) requestAnimationFrame(vong);
  return true;
};
