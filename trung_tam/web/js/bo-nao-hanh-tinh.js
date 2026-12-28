'use strict';
/* Cảnh Hành tinh. Cách làm: trung_tam/DOC.md, mục Bản đồ bộ não */
(window.NaoVuTruCanh ||= {})['hanh-tinh'] = ({ gl, K, nh, nep, NHE, goi }) => {
  const T = window.NaoTroi, H3 = window.NaoHinh, N0 = .70, MAX = H3.MAX, kep = (v, a, b) => Math.max(a, Math.min(b, v)), em = k => { k = kep(k, 0, 1); return k * k * (3 - 2 * k); };
  /* Loại theo thứ tự màu dự án: 0 đại dương, 1 khí, 2 băng, 3 sa mạc; vành: bán kính trong, ngoài; nghiêng trục */
  const LOAI = [[0, 0, 0, .35], [1, 1.75, 2.1, 1.05], [1, 0, 0, .12], [1, 1.45, 2.35, .42], [2, 0, 0, .28], [3, 0, 0, .40], [1, 1.5, 2.2, .50], [0, 0, 0, .2], [3, 0, 0, .3], [1, 0, 0, .5], [2, 0, 0, .1], [1, 0, 0, .3], [3, 0, 0, .2], [2, 0, 0, .4]];

  const CAU = T.NHIEU + `in vec2 q;out vec4 o;uniform vec3 L,nv,m;uniform mat3 B;uniform float t,s,pt,mo,aa,sg,hien,cung;uniform vec2 vg;uniform int ty,oc;
    vec3 qy(vec3 p,float a){float c=cos(a),d=sin(a);return vec3(c*p.x+d*p.z,p.y,c*p.z-d*p.x);}
    float vanh(float r){float x=(r-vg.x)/(vg.y-vg.x);if(x<=0.||x>=1.)return 0.;float b=n4(vec3(r*13.,s,1.)).r*.6+n4(vec3(r*37.,s,4.)).g*.4;return smoothstep(0.,.10,x)*smoothstep(1.,.86,x)*mix(.20,1.,smoothstep(.22,.72,b))*(1.-.88*smoothstep(.055,.02,abs(x-.63)));}
    vec3 khi(vec3 p,vec3 a,vec3 b,vec3 c){vec3 r=vec3(0.);vec3 st=normalize(vec3(cos(s*2.),-.42,sin(s*2.)));float ds=length((p-st)*vec3(1.,1.75,1.));
      for(int k=0;k<2;k++){float u=fract(t*.010+float(k)*.5),w=1.-abs(2.*u-1.),v=n4(vec3(p.y*5.2,s,2.)).r-.5;vec3 g=qy(p,v*(u-.5)*2.4+exp(-ds*ds*26.)*3.),d=fbm4(g*vec3(2.1,5.,2.1)+s,oc-1).xyz-.5;
        float e=n4(vec3(s,p.y*3.6+d.x*.85,3.)).r*.62+n4(vec3(s,p.y*9.5+d.y*1.25,7.)).g*.38,f=fbm(g*vec3(3.2,12.,3.2)+d*2.6+s,oc);vec3 z=mix(a,b,smoothstep(.28,.70,e));z=mix(z,c,smoothstep(.46,.72,f)*.62);r+=z*(.45+1.1*f)*w;}
      float ma=smoothstep(.25,.17,ds);return mix(r,a*1.5+vec3(.16,.035,.01),ma*.72)+b*smoothstep(.035,.0,abs(ds-.235))*.22;}
    void main(){float d=length(q);vec3 mm=m*m,c=vec3(0.);float al=0.;vec3 kq=mix(mm*1.5+.03,vec3(.30,.55,1.),ty==0?.65:.30);
      float lim=dot(q/max(d,1e-3),L.xy)/max(length(L.xy),1e-3),phu=smoothstep(1.+aa,1.-aa,d);
      /* khí quyển tỏa ra ngoài mép, sáng ở phía có nắng */
      c+=kq*(exp(-max(d-1.,0.)*(sg>.5?9.:15.))*.85+exp(-max(d-1.,0.)*4.2)*.10)*smoothstep(-.75,.9,lim)*(1.-phu)*smoothstep(1.95,1.2,d);
      vec3 V3=vec3(q,0.);float zv=9.,vr=0.;vec3 vc=vec3(0.);
      if(vg.y>0.){zv=-dot(nv.xy,q)/nv.z;V3.z=zv;float r=length(V3);vr=vanh(r)*.86;float b=dot(V3,L),dd=length(V3-L*b),bg=b<0.?mix(.05,1.,smoothstep(.94,1.05,dd)):1.;vc=mix(mm*1.1+.05,vec3(1.,.80,.56),.55+.25*sin(r*9.+s))*(.30+.85*abs(dot(nv,L)))*bg;}
      if(vr>0.&&(zv<0.||d>1.)){c=mix(c,vc,vr);al=vr;}
      if(phu>0.){float zz=sqrt(max(0.,1.-min(d*d,.99995)));vec3 N=vec3(q,zz),p=B*N,g=vec3(0.),em=vec3(0.);float lam=dot(N,L),go=0.,bong=0.,mc=0.;
        if(ty==1){g=khi(p,mm*.42+vec3(.012,.008,.010),mix(mm*1.1,vec3(1.,.84,.66),.40),mix(mm*1.25,vec3(1.,.52,.26),.36));}
        else{vec3 x=p*(ty==2?1.7:1.55)+s;vec4 w=fbm4(x,oc-1);vec3 y=x*1.25+(w.xyz-.5)*1.3;float h=fbm(y,oc),k=gan(y*1.7+3.,oc),hl=fbm(y+(L*B)*.055,oc),kl=ty==0?k:gan(y*1.7+3.+(L*B)*.07,oc),cuc=abs(p.y)+(w.g-.5)*.32;
          if(ty==0){float dat=smoothstep(.500,.522,h);vec3 bien=mix(vec3(.004,.022,.075),vec3(.012,.13,.26),smoothstep(.36,.505,h))+mm*.10,lun=mix(vec3(.045,.115,.030),vec3(.34,.23,.105),smoothstep(.52,.66,h+.10*(k-.4)));lun=mix(lun,vec3(.10,.17,.06),smoothstep(.5,.2,abs(p.y))*.4);
            g=mix(bien,lun,dat);g=mix(g,vec3(.80,.88,.95),smoothstep(.80,.88,cuc));go=(hl-h)*6.*dat;bong=1.-dat;vec3 cp=qy(p,t*.012);vec3 cw=fbm4(cp*vec3(1.5,2.6,1.5)+s+4.,oc-1).xyz-.5;mc=smoothstep(.53,.74,fbm(cp*vec3(2.1,3.7,2.1)+cw*2.3+s,oc));g=mix(g,vec3(.84,.87,.92),mc*.88);bong*=1.-mc;
            em=vec3(1.,.62,.24)*dat*(1.-mc)*smoothstep(.56,.74,n4(p*34.).r*.6+w.b*.4)*1.3;}
          else if(ty==2){vec3 da=mix(mm*.55+vec3(.05,.12,.20),vec3(.72,.88,.98),smoothstep(.30,.66,h));float nu=pow(1.-abs(2.*n4(y*2.6+(w.rgb-.5)*2.).b-1.),18.)+.7*pow(1.-abs(2.*n4(y*5.3+(w.gbr-.5)*2.).r-1.),16.);g=mix(da,mm*.35+vec3(.01,.06,.14),clamp(nu,0.,1.)*.75);g=mix(g,vec3(.95),smoothstep(.72,.90,cuc)*.8);go=(hl-h)*4.+(kl-k)*1.2;bong=.45;}
          else{vec3 a1=mix(mm*.75+vec3(.05,.015,.005),vec3(.86,.50,.27),.45),a2=mix(mm*.18,vec3(.10,.032,.016),.65);g=mix(a2,a1,smoothstep(.34,.62,h+.16*(k-.4)));float lop=n4(vec3(1.,y.y*9.+h*7.,s)).r;g*=.72+.5*lop;g=mix(g,vec3(.95,.80,.66),smoothstep(.60,.76,h)*.5);g=mix(g,vec3(.92,.90,.90),smoothstep(.87,.93,cuc)*.85);go=(hl-h)*7.+(kl-k)*2.2;}
        }
        float bvan=1.;if(vg.y>0.){float u=-dot(nv,N)/dot(nv,L);if(u>0.)bvan=1.-.80*vanh(length(N+L*u));}
        float nang=clamp(lam*1.12+.06+go*smoothstep(-.1,.35,lam)*(1.-mc),0.,1.6)*bvan;vec3 R=reflect(-L,N);float loa=pow(max(R.z,0.),ty==0?38.:14.)*bong*step(0.,lam)*bvan;
        vec3 ho=mix(vec3(1.,.42,.16),vec3(1.,.97,.92),smoothstep(-.02,.42,lam));vec3 be=g*(nang*ho*1.18+vec3(.010,.017,.036))+vec3(1.,.86,.66)*loa*(ty==0?.55:.16);
        be+=em*smoothstep(.06,-.16,lam);float f=pow(1.-zz,2.6);be=mix(be,be*.75,f)+kq*f*(.05+1.15*smoothstep(-.28,.7,lam));be+=mm*sg*.10*(1.-zz);
        c=mix(c,be,phu);al=mix(al,1.,phu);}
      if(vr>0.&&zv>0.&&d<=1.&&zv>sqrt(max(0.,1.-d*d))){c=mix(c,vc,vr);al=mix(al,1.,vr);}
      c*=mix(1.,.30,mo);
      /* vòng vàng: phần đã có, tính từ đỉnh theo chiều kim đồng hồ */
      if(cung>0.){float e=max(.0040,aa*.85),k=smoothstep(e+aa*1.3,e,abs(d-1.215)),g=fract(atan(q.x,q.y)/6.28318+1.),x=smoothstep(.004,-.004,g-pt)*step(.001,pt);float dau=exp(-pow(length(q-1.215*vec2(sin(pt*6.28318),cos(pt*6.28318)))/max(.018,aa*3.),2.));c+=((vec3(1.,.58,.17)*x*1.25+vec3(.42,.62,1.)*.13*(1.-x))*k+vec3(1.,.72,.34)*dau*1.6*step(.01,pt)*step(pt,.995))*cung*mix(1.,.35,mo);}
      o=vec4(c,al)*hien;}`;
  const cau = K.ct('layout(location=0)in vec2 a;uniform mat4 vp;uniform vec3 X,Y,O;uniform vec2 r;out vec2 q;void main(){q=a*r.y;gl_Position=vp*vec4(O+(X*q.x+Y*q.y)*r.x,1.);}', CAU);
  /* Quầng ấm sau lõi não */
  const quang = K.ct('layout(location=0)in vec2 a;uniform mat4 vp;uniform vec3 X,Y;uniform float r;out vec2 q;void main(){q=a;gl_Position=vp*vec4((X*a.x+Y*a.y)*r,1.);}', 'in vec2 q;out vec4 o;uniform float k;void main(){float d=length(q);o=vec4((vec3(1.,.70,.38)*exp(-d*d*16.)*.20+vec3(.34,.40,1.)*exp(-d*4.2)*.16)*smoothstep(1.,.5,d)*k,0.);}');
  /* Quỹ đạo: nét mảnh dày đều, sáng dần tới hành tinh, có đốm sáng chạy */
  const DOAN = 160, dq = new Float32Array((DOAN + 1) * 4); for (let i = 0; i <= DOAN; i++) dq.set([i / DOAN, -1, i / DOAN, 1], i * 4); const lq = K.dem([2], dq);
  const quy = K.ct('layout(location=0)in vec2 a;uniform mat4 vp;uniform vec4 d;uniform vec2 co;uniform float day,th;out vec2 q;vec4 P(float u){float g=th+u*6.28318;return vp*vec4(d.x*cos(g),d.x*(d.y*cos(g)+d.z*sin(g)),d.x*sin(g),1.);}void main(){vec4 p=P(a.x),r=P(a.x+.004);vec2 v=normalize((r.xy/r.w-p.xy/p.w)*co+1e-5);p.xy+=vec2(-v.y,v.x)*a.y*day/co*p.w*2.;q=a;gl_Position=p;}',
    'in vec2 q;out vec4 o;uniform vec3 m;uniform float k,t;void main(){float e=smoothstep(1.,.2,abs(q.y)),v=pow(q.x,5.)*.80+.11+pow(fract(q.x-t),70.)*1.6;o=vec4((m*m*.75+vec3(.05,.08,.15))*v*e*k,0.);}');
  /* Bụi trên mặt phẳng quỹ đạo */
  const nb = NHE ? 1400 : 5200, rb = T.ngau(5), db = new Float32Array(nb * 4); for (let i = 0; i < nb; i++) db.set([.55 + 1.9 * Math.sqrt(rb()), rb() * 6.2832, (rb() + rb() - 1) * .09, rb()], i * 4); const lb = K.dem([4], db);
  const bui = K.ct(`layout(location=0)in vec4 a;uniform mat4 vp;uniform float t,co,k;out vec3 m;void main(){float g=a.y+t*.05/pow(a.x,1.5);gl_Position=vp*vec4(a.x*cos(g),a.z,a.x*sin(g),1.);float n=.5+.5*sin(a.x*17.),c=co*(.7+1.5*a.w*a.w)/gl_Position.w*6.;m=mix(vec3(1.,.62,.30),vec3(.40,.60,1.),fract(a.w*7.))*(.05+.22*a.w*a.w)*n*k*min(1.,c*c/2.);gl_PointSize=max(c,1.5);}`, 'in vec3 m;out vec4 o;void main(){float d=length(gl_PointCoord-.5)*2.;o=vec4(m*exp(-d*d*3.)*smoothstep(1.,.7,d),0.);}');
  /* Vệ tinh: việc gấp. Khối cầu nhỏ có sáng tối, viền đỏ cam */
  const ve = K.ct('layout(location=0)in vec4 a;layout(location=1)in vec4 b;uniform mat4 vp;uniform float co,chon,re;out vec4 m;out float r;void main(){gl_Position=vp*vec4(a.xyz,1.);float on=chon<-.5?1.:abs(chon-b.w)<.5?1.25:.7;r=abs(float(gl_VertexID)-re)<.5?1.:0.;m=vec4(b.rgb,a.w*(on<.9?.45:1.));gl_PointSize=co*on*(1.+.4*r);}',
    'in vec4 m;in float r;out vec4 o;uniform vec3 L;uniform float t;void main(){vec2 p=(gl_PointCoord-.5)*vec2(2.,-2.);float d=length(p),a=fwidth(d);if(d>1.)discard;float R=.44,k=smoothstep(R+a,R-a,d);vec3 N=vec3(p/R,sqrt(max(0.,1.-d*d/R/R)));float l=max(dot(N,L),0.);vec3 c=(vec3(.98,.90,.84)*pow(l,.75)+vec3(.13,.10,.13))*k;float v=smoothstep(.055+a,.055-a*.5,abs(d-.66));c+=m.rgb*v*(1.+r);c+=m.rgb*exp(-pow((d-.6)*5.,2.))*.22;o=vec4(c*m.a,max(k,v*.8)*m.a);}');
  /* Cung nối các mục, đầu mút chạy theo thiên thể */
  const cung = K.ct(`layout(location=0)in vec4 a;layout(location=1)in vec4 b;layout(location=2)in float s;uniform mat4 vp;uniform vec4 bd[${MAX}];uniform vec3 X,Y,Z,mau[${MAX}];uniform vec2 co;uniform float day,chon;out vec4 m;out vec3 k;
    vec3 D(vec4 b,vec2 o){float c=cos(b.w),s=sin(b.w);return b.xyz+X*(c*o.x-s*o.y)+Y*(s*o.x+c*o.y);}
    void main(){int i=int(a.z),j=int(b.z);vec3 A=D(bd[i],a.xy),C=D(bd[j],b.xy),G=(A+C)*.5;G+=Y*(.10+.16*length(A-C))+Z*.25;vec2 e[2];vec4 p;for(int n=0;n<2;n++){float u=b.w+float(n)*.04;vec4 r=vp*vec4(mix(mix(A,G,u),mix(G,C,u),u),1.);if(n==0)p=r;e[n]=r.xy/r.w;}
      vec2 d=normalize((e[1]-e[0])*co+1e-5);bool on=abs(chon-a.z)<.5||abs(chon-b.z)<.5;p.xy+=vec2(-d.y,d.x)*a.w*day*(on?1.7:1.5)/co*p.w*2.;gl_Position=p;m=vec4(mix(mau[i],mau[j],b.w),chon<-.5?.055:on?.62:.02);k=vec3(b.w,a.w,s);}`,
    'in vec4 m;in vec3 k;out vec4 o;uniform float t,vao;void main(){float f=fract(k.x-t*(.16+k.z*.12)+k.z*7.),v=pow(f,18.);o=vec4((m.rgb*.55+(m.rgb*.7+.3)*v*1.2)*smoothstep(1.,.25,abs(k.y))*m.a*smoothstep(0.,.1,k.x)*smoothstep(1.,.9,k.x)*vao,0.);}');

  const loi = T.loi(gl, K, nep, true, NHE ? 2600 : 6500), M = K.phan({ sang: false }, ['diem']);
  let V = [], D = [], hang = [], B = [], tam = null, diem = null, dGap = null, dNoi = null, du = null, dg = null, khoa = '', X = [], Y = [], Z = [], so = 1, L = [];
  const coso = (q, n) => { const z = [Math.sin(q) * Math.cos(n), Math.sin(n), Math.cos(q) * Math.cos(n)], x = [Math.cos(q), 0, -Math.sin(q)]; return [x, [z[1] * x[2], z[2] * x[0] - z[0] * x[2], -z[1] * x[0]], z]; }, tron = (a, b, c, k) => [0, 1, 2].map(i => a[i] * k[0] + b[i] * k[1] + c[i] * k[2]), cham = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const LW = (() => { const [x, y, z] = coso(0, N0), v = tron(x, y, z, [-.74, .46, .40]), l = Math.hypot(...v); return v.map(i => i / l); })();
  const rGiua = (hw, loai) => .47 * kep(hw / 1.15, .68, 1.12) * (LOAI[loai % LOAI.length][2] ? .80 : 1);

  const nap = v => {
    V = v; tam = goi().tam || null; D = []; const nhieu = Math.max(1, ...V.map(x => x.muc.length));
    for (const [ben, ds] of [[-1, V.filter(x => x.x < .5)], [1, V.filter(x => x.x >= .5)]]) ds.sort((a, b) => a.y - b.y).forEach((x, k) => { x.ben = ben; x.u = ds.length > 1 ? k / (ds.length - 1) * 2 - 1 : 0; });
    V.forEach((x, i) => { x.co = Math.sqrt(x.muc.length / nhieu); const hien = x.muc.filter(m => !m.an); x.da = hien.filter(m => m.tt === 'c').length / Math.max(1, x.muc.length); let a = 0, b = 0; for (const m of [...x.muc].sort((p, q) => 'cdt'.indexOf(p.tt) - 'cdt'.indexOf(q.tt))) D.push({ k: m.k, ten: m.ten, tt: m.tt, noi: m.noi || [], an: !!m.an, gap: m.gap && m.tt !== 'c', vung: x.id, i, j: m.gap && m.tt !== 'c' ? b++ : a++, p: [0, 0, 0], o: [0, 0] }); x.nGap = b; });
    for (const x of [diem, dGap, dNoi]) if (x) { gl.deleteBuffer(x.b); gl.deleteVertexArray(x.v); } hang = D.filter(x => !x.gap); const G = D.filter(x => x.gap); du = new Float32Array(hang.length * 8); dg = new Float32Array(G.length * 8); hang.gap = G;
    hang.forEach((x, k) => du.set([0, 0, 0, x.an ? 9 : 'cdt'.indexOf(x.tt), ...(x.an ? [0, 0, 0] : H3.MAU_TT[x.tt]), x.i], k * 8)); G.forEach((x, k) => dg.set([0, 0, 0, x.an ? 0 : 1, 1, .42, .30, x.i], k * 8));
    diem = hang.length ? H3.dem(gl, [4, 4], du) : null; dGap = G.length ? H3.dem(gl, [4, 4], dg) : null; dNoi = null; khoa = '';
  };
  /* Chỗ đứng: hàng dọc khớp thứ tự thẻ tên, bề ngang vừa phần trống giữa hai cột thẻ */
  const xep = z => {
    ({ x: X, y: Y, z: Z } = z); L = [cham(LW, X), cham(LW, Y), cham(LW, Z)]; const hw = z.W * z.giua / 2 / z.px0, ks = kep(hw / 1.15, .76, 1.18), c1 = Math.sin(N0); so = ks;
    B = V.map((v, i) => { const u = v.u, ys = u * (tam ? .86 : .80) - .05, xx = kep(hw - (tam ? .36 : .36 + .17 * (ks - .76)) * ks, .50, tam ? 1.24 : 1.16) * (1 - (tam ? .16 : .05) * u * u) * (1 - ys * .115), zz = ys / (c1 + ys * Math.cos(N0) / z.d0), h = Math.round((u + 1) * 7), R = Math.hypot(xx, zz), th = Math.atan2(zz, v.ben * xx) + .10 / R * Math.sin(z.t * .10 + i * 1.9), a = .07 * Math.cos(h * 2.4 + .6), b = .07 * Math.sin(h * 2.4 + .6), no = em(z.vao * 1.5 - i * .05), rr = R * (.30 + .70 * no), p = [rr * Math.cos(th), rr * (a * Math.cos(th) + b * Math.sin(th)), rr * Math.sin(th)], sau = z.d0 - cham(p, Z);
      return { p, R: rr, th, a, b, no, r: ks * (tam ? .066 + .040 * v.co : .108 + .072 * v.co) * (LOAI[i % LOAI.length][2] ? .86 : 1) * (sau / z.d0) ** .6, g: z.t * .03 * (i % 2 ? 1 : -1) }; });
    const k = [Math.round(ks * 100), D.length, tam?.id].join(); if (k !== khoa) { khoa = k; D.forEach(x => { const r = B[x.i].r, v = V[x.i], sp = (tam ? .072 : .060) * ks; if (x.gap) { const g = x.j / Math.max(1, v.nGap) * 6.2832 + x.i; x.o = [Math.cos(g) * r * 1.50, Math.sin(g) * r * 1.50]; return; }
        /* các mục xếp thành vòng đều quanh hành tinh, đã có trước rồi tới đề xuất, còn trống */
        let R = r * (v.nGap ? 1.80 : 1.55), j = x.j, con = v.muc.length - v.nGap; for (;;) { const cho = Math.floor(6.2832 * R / sp), n = Math.min(cho, con); if (j < cho) { const g = j / (con < cho && con > cho * .6 ? con : cho) * 6.2832 - 1.5708 * (v.ben > 0 ? 1 : -1); x.o = [Math.cos(g) * R, Math.sin(g) * R]; break; } j -= cho; con -= n; R += sp * 1.05; } }); if (tam) taoNoi(); }
    D.forEach(x => { const b = B[x.i], c = Math.cos(b.g), s = Math.sin(b.g), ox = (c * x.o[0] - s * x.o[1]) * b.no, oy = (s * x.o[0] + c * x.o[1]) * b.no; for (let i = 0; i < 3; i++) x.p[i] = b.p[i] + X[i] * ox + Y[i] * oy; });
    hang.forEach((x, i) => du.set(x.p, i * 8)); hang.gap?.forEach((x, i) => dg.set(x.p, i * 8)); for (const [b, d] of [[diem, du], [dGap, dg]]) if (b) { gl.bindBuffer(gl.ARRAY_BUFFER, b.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d); }
  };
  const taoNoi = () => {
    if (dNoi) { gl.deleteBuffer(dNoi.b); gl.deleteVertexArray(dNoi.v); } const theo = Object.fromEntries(D.map(x => [x.k, x])), da = new Set(), d = [], S = 20; let n = 0;
    for (const x of D) for (const k of x.noi) { const y = theo[k], c = [x.k, k].sort().join('|'); if (!y || y === x || x.an || y.an || da.has(c) || n > 400) continue; da.add(c); const h = (++n * .618) % 1; for (let e = 0; e < S; e++) for (const [u, w] of [[0, -1], [0, 1], [1, -1], [0, 1], [1, 1], [1, -1]]) d.push(...x.o, x.i, w, ...y.o, y.i, (e + u) / S, h); }
    dNoi = d.length ? H3.dem(gl, [4, 4, 1], new Float32Array(d)) : null;
  };

  const hanhTinh = (z, i, loai, p, r, mau, da, hien, mo, sg) => {
    const [ty, v0, v1, ng] = LOAI[loai % LOAI.length], u = cau.u, vv = v1 > 0, goc = .35 + loai * 1.3, tr = [Math.sin(ng) * Math.cos(goc), Math.cos(ng), Math.sin(ng) * Math.sin(goc)], q0 = Math.abs(tr[1]) > .95 ? [1, 0, 0] : [0, 1, 0]; let a = [tr[1] * q0[2] - tr[2] * q0[1], tr[2] * q0[0] - tr[0] * q0[2], tr[0] * q0[1] - tr[1] * q0[0]]; const l = Math.hypot(...a); a = a.map(x => x / l); const b = [a[1] * tr[2] - a[2] * tr[1], a[2] * tr[0] - a[0] * tr[2], a[0] * tr[1] - a[1] * tr[0]], w = z.t * (ty === 1 ? .050 : .032) + loai * 2.1, c = Math.cos(w), s = Math.sin(w), e1 = a.map((x, k) => x * c + b[k] * s), e3 = b.map((x, k) => x * c - a[k] * s);
    /* hệ máy quay sang hệ thân hành tinh */ const m3 = [X, Y, Z].flatMap(k => [cham(e1, k), cham(tr, k), cham(e3, k)]), nv = [cham(tr, X), cham(tr, Y), cham(tr, Z)], rp = r * z.px * z.d / Math.max(.4, z.d - cham(p.map((x, k) => x - z.tamNhin[k]), Z)) * z.net;
    gl.uniform3fv(u.O, p); gl.uniform2f(u.r, r, vv ? v1 + .06 : 1.95); gl.uniform3fv(u.nv, nv); gl.uniform3fv(u.m, mau); gl.uniformMatrix3fv(u.B, false, m3); gl.uniform1f(u.s, loai * 3.7 + 1.3); gl.uniform1f(u.pt, da); gl.uniform1f(u.mo, mo); gl.uniform1f(u.aa, .8 / Math.max(4, rp)); gl.uniform1f(u.sg, sg); gl.uniform1f(u.hien, hien); gl.uniform1f(u.cung, 1); gl.uniform2f(u.vg, vv ? v0 : 0, vv ? v1 : 0); gl.uniform1i(u.ty, ty); gl.uniform1i(u.oc, Math.max(3, (rp > 60 ? 7 : rp > 26 ? 6 : 5) - z.bac)); K.o();
  };
  const moRong = (z, i) => z.bay && V[i]?.id !== z.bayId ? 1 - em((z.bay - .35) / .5) : 1;
  return {
    N0, N: [.38, 1.25], QUANG: .62, SANG: 1.0, nap, xep, get muc() { return D; },
    xa: () => 6.2,
    than(z) {
      const mau = v => v.m, vao = em(z.vao * 1.4), kb = z.bay ? 1 - em((z.bay - .3) / .5) : 1; gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
      gl.useProgram(bui.p); gl.uniformMatrix4fv(bui.u.vp, false, z.P); gl.uniform1f(bui.u.t, z.t); gl.uniform1f(bui.u.co, z.net * z.H / 700); gl.uniform1f(bui.u.k, vao * kb); gl.bindVertexArray(lb.v); gl.drawArrays(gl.POINTS, 0, Math.round(nb * z.muc));
      gl.useProgram(quy.p); gl.uniformMatrix4fv(quy.u.vp, false, z.P); gl.uniform2f(quy.u.co, z.w, z.h); gl.uniform1f(quy.u.day, z.net * .8); gl.bindVertexArray(lq.v); B.forEach((b, i) => { const v = V[i]; gl.uniform4f(quy.u.d, b.R, b.a, b.b, 0); gl.uniform1f(quy.u.th, b.th); gl.uniform1f(quy.u.t, z.t * .045 / b.R ** 1.5 + i * .37); gl.uniform3fv(quy.u.m, v.m); gl.uniform1f(quy.u.k, b.no * kb * (1 + v.sang * 1.2) * (1 - v.mo * .7) * (tam ? .55 : .8)); gl.drawArrays(gl.TRIANGLE_STRIP, 0, lq.so); });
      if (!tam) { gl.useProgram(quang.p); gl.uniformMatrix4fv(quang.u.vp, false, z.P); gl.uniform3fv(quang.u.X, X); gl.uniform3fv(quang.u.Y, Y); gl.uniform1f(quang.u.r, 1.25 * so); gl.uniform1f(quang.u.k, vao * kb); K.o(); }
      /* xa vẽ trước, gần vẽ sau, lõi ở giữa */
      const ds = B.map((b, i) => [cham(b.p, Z), i]); ds.push([0, -1]); ds.sort((a, b) => a[0] - b[0]);
      for (const [, i] of ds) {
        if (i < 0 && !tam) { /* não ngửa thêm về phía người xem cho rõ hình */ const s = .42 * so, c = Math.cos(.32) * s, n = Math.sin(.32) * s, P = z.P, e = z.e; if (kb > .02) loi.ve(z, P.map((v, k) => k < 4 ? v * s : k < 8 ? v * c + P[k + 4] * n : k < 12 ? v * c - P[k - 4] * n : v), [e[0] / s, (e[1] * c + e[2] * n) / s / s, (e[2] * c - e[1] * n) / s / s], V, mau, Math.min(vao, kb), .62); continue; }
        gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(cau.p); gl.uniformMatrix4fv(cau.u.vp, false, z.P); gl.uniform3fv(cau.u.X, X); gl.uniform3fv(cau.u.Y, Y); gl.uniform3fv(cau.u.L, L); gl.uniform1f(cau.u.t, z.t); gl.uniform1i(cau.u.nh, 1);
        if (i < 0) hanhTinh(z, -1, tam.i, [0, 0, 0], rGiua(z.W * z.giua / 2 / z.px0, tam.i), tam.m ||= [1, 3, 5].map(k => parseInt(tam.mau.slice(k, k + 2), 16) / 255), tam.pt, 1, 0, 0); else hanhTinh(z, i, i, B[i].p, B[i].r, V[i].g, V[i].da, B[i].no * moRong(z, i), V[i].mo, V[i].sang);
      }
    },
    tren(z) {
      const iv = V.findIndex(v => v.id === (z.chon || z.re)), kb = z.bay ? 1 - em(z.bay / .45) : 1, vao = em(z.vao * 1.6 - .5) * kb; if (vao < .02) return;
      if (dNoi && tam) { gl.useProgram(cung.p); gl.uniformMatrix4fv(cung.u.vp, false, z.P); gl.uniform4fv(cung.u.bd, B.flatMap(b => [...b.p, b.g])); gl.uniform3fv(cung.u.mau, V.flatMap(v => v.m)); gl.uniform3fv(cung.u.X, X); gl.uniform3fv(cung.u.Y, Y); gl.uniform3fv(cung.u.Z, Z); gl.uniform2f(cung.u.co, z.w, z.h); gl.uniform1f(cung.u.day, z.net * .9); gl.uniform1f(cung.u.chon, iv); gl.uniform1f(cung.u.t, z.t); gl.uniform1f(cung.u.vao, vao); gl.bindVertexArray(dNoi.v); gl.drawArrays(gl.TRIANGLES, 0, dNoi.so); }
      if (diem) { gl.useProgram(M.diem.p); gl.uniformMatrix4fv(M.diem.u.vp, false, z.P); gl.uniform1f(M.diem.u.t, z.t); gl.uniform1f(M.diem.u.vao, vao); gl.uniform1f(M.diem.u.co, z.net * z.px * (tam ? .092 : .086) * so ** .5); gl.uniform1f(M.diem.u.chon, iv); gl.uniform1f(M.diem.u.re, z.reMuc ? hang.indexOf(z.reMuc) : -1); gl.bindVertexArray(diem.v); gl.drawArrays(gl.POINTS, 0, diem.so); }
      if (dGap) { gl.useProgram(ve.p); gl.uniformMatrix4fv(ve.u.vp, false, z.P); gl.uniform1f(ve.u.co, z.net * z.px * (tam ? .078 : .064) * so ** .5 * vao); gl.uniform1f(ve.u.chon, iv); gl.uniform1f(ve.u.re, z.reMuc ? hang.gap.indexOf(z.reMuc) : -1); gl.uniform3fv(ve.u.L, L); gl.bindVertexArray(dGap.v); gl.drawArrays(gl.POINTS, 0, dGap.so); }
    },
    vung: z => B.map((b, i) => { const [x, y, w] = z.chieu(b.p), r = b.r * z.px * z.d / w; return { id: V[i].id, x, y, r: Math.max(r * 1.9, 24), rp: r }; }),
    neo(z) { return this.vung(z).map((b, i) => NHE ? { id: b.id, x: b.x + V[i].ben * b.rp * .95, y: b.y + b.rp * .95 } : { id: b.id, x: b.x + V[i].ben * b.rp * 1.215, y: b.y }); },
    gan(id, bay, z) { xep({ ...z, vao: 1 }); const i = V.findIndex(v => v.id === id); if (i < 0) return null; const b = B[i]; return bay ? { p: [...b.p], toi: () => B[i]?.p || b.p, xa: b.r / rGiua(z.W * z.giua / 2 / z.px0, i), q: 0, n: N0, lau: 1050 } : { p: b.p.map(v => v * .24), xa: .88 }; },
    huy() { for (const x of [diem, dGap, dNoi]) if (x) { gl.deleteBuffer(x.b); gl.deleteVertexArray(x.v); } },
  };
};
