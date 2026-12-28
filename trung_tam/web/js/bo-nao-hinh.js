'use strict';
/* Hình và bộ đổ bóng cho bộ não 3D (bo-nao-3d.js dùng): vỏ não kính, đế ánh sáng, điểm tri thức, cung nối, bụi sáng, quầng sáng. Không giữ trạng thái màn.
   chuongTrinh(gl, C): C là một bối cảnh ở bo-nao-canh.js; C.sang thì điểm, cung nối tô đặc thay vì cộng sáng (cộng sáng trên nền trắng không thấy gì). */
window.NaoHinh = (() => {
  const MAX = 14;
  /* q là điểm trong vòng tròn đơn vị (não trải phẳng từ đỉnh xuống), h là cao thấp của nếp */
  const HINH = `const float PM=2.05;
    vec3 hinh(vec2 q,float h){float r=length(q),f=r*PM;vec2 u=r>1e-4?q/r:vec2(0.);vec3 d=vec3(sin(f)*u.x,cos(f),sin(f)*u.y);
      vec3 p=d*vec3(.80,.60,1.02);p.x*=1.+.10*d.z;p.z*=1.-.05*abs(d.x);if(p.y<0.)p.y*=.55;
      float k=exp(-pow(p.x/.055,2.));p.y-=.15*k*max(d.y,0.);p.z*=1.-.05*k;return p+d*(h-.5)*.085*(1.-.5*k)*(1.-.65*r*r*r);}`;
  const phang = (x, y) => [(x - .5) * 1.42, (y - .5) * 1.28]; // chỗ của vùng trên bản đồ gốc -> q
  const hinh = ([a, b], cao = 0) => { const r = Math.hypot(a, b), f = r * 2.05, u = r ? [a / r, b / r] : [0, 0], d = [Math.sin(f) * u[0], Math.cos(f), Math.sin(f) * u[1]]; const p = [d[0] * .8 * (1 + .1 * d[2]), d[1] * .6 * (d[1] < 0 ? .55 : 1), d[2] * 1.02 * (1 - .05 * Math.abs(d[0]))]; return p.map((x, i) => x + d[i] * (cao + .03)); };

  /* Đoạn đầu chung của mọi cách tô vỏ não */
  const VO_DAU = `in vec2 q;out vec4 o;uniform sampler2D anh;uniform vec3 mat;uniform float t,vao;uniform int n;uniform vec4 vg[${MAX}];uniform vec4 mv[${MAX}];${HINH}
        float cao(vec2 p){return texture(anh,p*.5+.5).r;}
        void main(){float e=.0075,h=cao(q);vec3 p=hinh(q,h),N=normalize(cross(hinh(q+vec2(0.,e),cao(q+vec2(0.,e)))-p,hinh(q+vec2(e,0.),cao(q+vec2(e,0.)))-p));if(dot(N,p)<0.)N=-N;
          float khuat=texture(anh,q*.5+.5).g;vec2 l=q+(vec2(cao(q*.55+.21),cao(q*.55-.33))-.5)*.10;
          float d1=9.,d2=9.;int k=0;for(int i=0;i<n;i++){vec2 g=l-vg[i].xy;float d=length(g)+(abs(vg[i].x)>.05&&q.x*vg[i].x<0.?.6:0.);if(d<d1){d2=d1;d1=d;k=i;}else if(d<d2)d2=d;}
          vec3 m=n>0?mv[k].rgb:vec3(.35,.65,1.);float ro=n>0?mv[k].a:.4,sang=n>0?vg[k].z:0.,mo=n>0?vg[k].w:0.;
          vec3 V=normalize(mat-p);float nv=max(dot(N,V),0.),vien=pow(1.-nv,2.4),r=length(q),hien=smoothstep(-.25,.0,vao*1.5-r);`;
  /* Ghép một bộ đổ bóng, trả { p, u: chỗ các biến }. sang: xem C.sang ở trên. cham: chưa hỏi kết quả ngay (hỏi là phải chờ), lần đầu đọc u mới hỏi */
  const ghepCT = (gl, v, f, sang, cham) => {
    const p = gl.createProgram(), sh = [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].map(([k, s]) => { const x = gl.createShader(k); gl.shaderSource(x, '#version 300 es\nprecision highp float;\nprecision highp int;\n#define SANG ' + (sang ? 1 : 0) + '\n' + s); gl.compileShader(x); gl.attachShader(p, x); return x; });
    gl.linkProgram(p);
    const soi = () => {
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('Não 3D: ' + (sh.map(x => gl.getShaderInfoLog(x)).join(' ').trim() || gl.getProgramInfoLog(p))); sh.forEach(x => gl.deleteShader(x));
      const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const a = gl.getActiveUniform(p, i).name.replace('[0]', ''); u[a] = gl.getUniformLocation(p, a); } return u;
    };
    if (!cham) return { p, u: soi() }; let u = null; return { p, get u() { return u ||= soi(); } };
  };
  /* chi: chỉ ghép những phần cần (bối cảnh vũ trụ dùng lại vỏ não, hạt, điểm, cung nối) */
  const chuongTrinh = (gl, C, chi) => {
    const mot = (v, f) => ghepCT(gl, v, f, C.sang, !!chi);
    const PHU = 'layout(location=0)in vec2 a;out vec2 q;void main(){q=a*.5+.5;gl_Position=vec4(a,0.,1.);}';
    const PHAN = {
      vo: () => mot(`layout(location=0)in vec2 a;uniform mat4 vp;uniform sampler2D anh;uniform float lon;out vec2 q;${HINH}void main(){q=a;float h=texture(anh,a*.5+.5).r;gl_Position=vp*vec4(hinh(a,h)*lon,1.);}`,
        C.vo ? C.dau + VO_DAU + C.vo + '}' : VO_DAU + `
          vec3 L=normalize(vec3(-.5,.9,-.45)),H=normalize(L+V);float df=max(dot(N,L),0.),sp=pow(max(dot(N,H),0.),60.);
          float song=smoothstep(.42,.92,h),w=max(fwidth(h),.004),mep=1.-smoothstep(.3,2.1,abs(h-.44)/w),mep2=1.-smoothstep(.3,1.7,abs(h-.74)/w);
          float nhip=exp(-pow((fract(r*.75-t*.10+float(k)*.13)-.5)*8.,2.)),quet=exp(-pow((p.z+1.5-mod(t*.55,5.2))*5.5,2.));
          float luc=(mix(.42,1.,ro)+sang*.55)*mix(1.,.42,mo),gan=smoothstep(.40,.0,d1);
          vec3 kinh=mix(vec3(.020,.060,.150),vec3(.045,.125,.290),df*.8+.2)*mix(.55,1.,khuat);
          vec3 c=kinh+m*luc*(song*(.10+.46*df)*mix(.6,1.,khuat)+gan*.10+vien*.42);
          c+=m*luc*(mep*(.30+.75*nhip+quet*.8)+mep2*(.10+.22*nhip));
          c+=mix(vec3(.25,.62,1.),vec3(.66,.48,1.),.5+.5*N.x)*vien*.34+vec3(.72,.88,1.)*sp*.55*khuat;
          c+=vec3(.55,.85,1.)*(smoothstep(.016,.0,d2-d1)*.34*mix(1.,.4,mo)+quet*.07);
          o=vec4(c*hien,mix(.90,.97,vien)*hien);}`),
      /* Đế ánh sáng: vòng tròn, vạch chia, lưới mờ, tỏa dần ra ngoài */
      de: () => mot('layout(location=0)in vec2 a;uniform mat4 vp;out vec2 q;void main(){q=a*2.3;gl_Position=vp*vec4(q.x,-.50,q.y,1.);}',
        C.de || `in vec2 q;out vec4 o;uniform float t,vao;float v(float d,float r,float w){return smoothstep(w,0.,abs(d-r));}
        void main(){float d=length(q),a=atan(q.y,q.x),w=fwidth(d)*1.4;if(d>2.3)discard;
          float s=exp(-d*d*.95)*.34;s+=v(d,1.16,w)*.75+v(d,1.62,w)*.30+v(d,2.02,w)*.16;
          s+=smoothstep(.055,.045,abs(d-1.30))*step(.62,fract((a+t*.05)*11.4592))*.28;
          s+=smoothstep(.022,.014,abs(d-1.45))*smoothstep(.25,1.,sin(a*2.-t*.55))*.95;s+=smoothstep(.016,.010,abs(d-1.82))*smoothstep(.55,1.,sin(a*3.+t*.4))*.6;
          float f=fract(t*.16);s+=v(d,.9+f*1.3,.05)*(1.-f)*.24;
          vec2 g=abs(fract(q*4.)-.5)/fwidth(q*4.);s+=(1.-min(min(g.x,g.y),1.))*.055*smoothstep(2.2,.9,d);
          vec3 c=mix(vec3(.16,.52,1.),vec3(.98,.78,.40),smoothstep(.022,.0,abs(d-1.45))*.85);o=vec4(c*s*smoothstep(0.,.7,vao),0.);}`),
      /* Bối cảnh Ngàn sao: não là các hạt nằm đúng trên vỏ, mặt sau mờ hơn, vài hạt bay ra ngoài */
      hat: () => C.hat ? mot(`layout(location=0)in vec4 a;uniform mat4 vp;uniform sampler2D anh;uniform vec3 mat;uniform float t,vao,co,lon;uniform int n;uniform vec4 vg[${MAX}];uniform vec4 mv[${MAX}];out vec4 m;${HINH}
        void main(){vec2 q=a.xy;float h=texture(anh,q*.5+.5).r;vec3 p=hinh(q,h),N=normalize(p/vec3(.64,.30,1.04));float d1=9.;int k=0;for(int i=0;i<n;i++){vec2 g=q-vg[i].xy;float d=length(g)+(abs(vg[i].x)>.05&&q.x*vg[i].x<0.?.6:0.);if(d<d1){d1=d;k=i;}}
          float bay=smoothstep(.93,1.,a.w),r=length(q),mat_=dot(N,normalize(mat-p));p*=lon*(1.+.008*sin(t*.7+a.z*44.)+bay*(.10+.30*a.z));p.y+=bay*.05*sin(t*.4+a.z*20.);gl_Position=vp*vec4(p,1.);
          float dam=n>0?mix(.45,1.,mv[k].a)*mix(1.,.28,vg[k].w)+vg[k].z*.5:.6,lap=.72+.28*sin(t*(.6+a.z)+a.w*70.);
          float s=mix(.16,1.,smoothstep(-.35,.55,mat_))*(.16+1.15*smoothstep(.30,.85,h))*dam*lap*smoothstep(-.25,.0,vao*1.5-r);
          m=vec4(mix(n>0?mv[k].rgb:vec3(.6,.75,1.),vec3(1.,.97,.95),.22+.38*a.z),s);gl_PointSize=max(1.2,co*(.55+1.1*a.z*a.z+bay*.4)/gl_Position.w*4.9);}`,
        C.hatRa || 'in vec4 m;out vec4 o;void main(){float d=length(gl_PointCoord-.5)*2.;o=vec4(m.rgb*m.a*smoothstep(1.,.1,d),0.);}') : null,
      diem: () => mot(`layout(location=0)in vec4 a;layout(location=1)in vec4 b;uniform mat4 vp;uniform float co,chon,re,vao;out vec4 m;flat out float l;out float r;void main(){gl_Position=vp*vec4(a.xyz,1.);float on=chon<-.5?1.:abs(chon-b.w)<.5?1.35:.55;r=abs(float(gl_VertexID)-re)<.5?1.:0.;gl_PointSize=co*on*(1.+r*.5)*(a.w>2.5?1.9:SANG==1?.86:1.)/gl_Position.w*4.9*smoothstep(.35,1.,vao);l=a.w;m=vec4(b.rgb,on>.9?1.:.35);}`,
        `in vec4 m;flat in float l;in float r;out vec4 o;uniform float t;
        void main(){vec2 p=(gl_PointCoord-.5)*2.;float d=length(p),a=atan(p.y,p.x),s=0.,k=0.;if(d>1.)discard;
          if(SANG==1){vec3 u=l<.5?vec3(.80,.55,.10):l<1.5?vec3(.16,.47,.78):l<2.5?vec3(.86,.35,.23):m.rgb*.86;float x=0.,g=smoothstep(.47,.42,d);vec3 c=vec3(1.);
            if(l<.5){x=smoothstep(.37,.32,d);}else if(l<1.5){x=smoothstep(.09,.05,abs(d-.31))+smoothstep(.13,.09,d);}else if(l<2.5){x=smoothstep(.09,.05,abs(d-.31))*smoothstep(-.15,.25,sin(a*5.+t));}
            else{float f=fract(t*.45);g=smoothstep(.27,.23,d);x=smoothstep(.20,.16,d);float w=smoothstep(.04,.012,abs(d-.38))*.8+smoothstep(.05,.0,abs(d-(.32+f*.5)))*(1.-f)*.45;c=mix(c,u,w*(1.-g));g=max(g,w);}
            x=max(min(x,1.),r*smoothstep(.05,.015,abs(d-.52)));g=max(g,r*smoothstep(.06,.02,abs(d-.52)));o=vec4(mix(c,u,x),1.)*g*m.a;return;}
          float q=exp(-d*d*6.)*.42*smoothstep(1.,.6,d);vec3 c=m.rgb*q;
          if(l<.5){s=smoothstep(.36,.30,d);c+=m.rgb*s*(.55+.75*sqrt(max(0.,1.-d*d/.13)))+vec3(1.,.97,.9)*exp(-dot(p+vec2(.11,.11),p+vec2(.11,.11))*85.)*s;}
          else if(l<1.5){s=smoothstep(.09,.04,abs(d-.32))+smoothstep(.14,.09,d);c+=m.rgb*s*1.1;k=smoothstep(.32,.29,d)*.55;}
          else if(l<2.5){s=smoothstep(.09,.04,abs(d-.32))*smoothstep(-.15,.25,sin(a*5.+t));c+=m.rgb*s*1.15;k=smoothstep(.32,.29,d)*.45;}
          else{float f=fract(t*.45);s=smoothstep(.20,.15,d);c+=mix(m.rgb,vec3(1.),.45)*s+m.rgb*(smoothstep(.05,.015,abs(d-.40))*.9+smoothstep(.06,.0,abs(d-(.34+f*.55)))*(1.-f)*.7);}
          c+=vec3(1.)*r*smoothstep(.05,.015,abs(d-.52));o=vec4(c*m.a,min(1.,max(s,k))*.9*m.a);}`),
      /* Cung nối dày đều theo điểm ảnh, đốm sáng chạy dọc cung */
      noi: () => mot(`layout(location=0)in vec4 a;layout(location=1)in vec4 b;layout(location=2)in vec4 c;layout(location=3)in vec2 g;uniform mat4 vp;uniform vec2 co;uniform float day,chon;out vec4 m;out vec2 k;out float s;
        void main(){vec4 p=vp*vec4(a.xyz,1.),r=vp*vec4(b.xyz,1.);vec2 d=normalize((r.xy/r.w-p.xy/p.w)*co+1e-5);bool on=abs(chon-c.w)<.5||abs(chon-g.x)<.5;s=a.w;p.xy+=vec2(-d.y,d.x)*a.w*day*(on?2.6:1.9)/co*p.w*2.;gl_Position=p;m=vec4(c.rgb,chon<-.5?.62:on?1.:.10);k=vec2(b.w,g.y);}`,
        'in vec4 m;in vec2 k;in float s;out vec4 o;uniform float t,vao;void main(){float f=fract(k.x-t*(.18+k.y*.12)+k.y*7.),v=pow(f,16.),e=smoothstep(1.,.25,abs(s)),q=smoothstep(0.,.12,k.x)*smoothstep(1.,.88,k.x);if(SANG==1){float a=e*(m.a>.9?.85:m.a*.20)*mix(.45,1.,q)*(.55+.45*v)*smoothstep(.6,1.,vao);o=vec4(mix(min(m.rgb,1.),vec3(.40,.56,.78),m.a>.9?.1:.45)*a,a);return;}o=vec4((m.rgb*.42+(m.rgb*.7+.3)*v*1.25)*e*m.a*mix(.55,1.,q)*smoothstep(.6,1.,vao),0.);}'),
      bui: () => mot('layout(location=0)in vec4 a;uniform mat4 vp;uniform float t,co;out float s;void main(){vec3 p=a.xyz;p.y=-.5+mod(a.y+t*(.03+a.w*.05),1.75);gl_Position=vp*vec4(p,1.);s=smoothstep(-.5,-.2,p.y)*smoothstep(1.25,.6,p.y)*(.3+.7*pow(.5+.5*sin(t*(.5+a.w)+a.w*90.),2.));gl_PointSize=co*(1.+a.w*1.5)/gl_Position.w*4.9;}',
        'in float s;out vec4 o;void main(){float d=length(gl_PointCoord-.5)*2.;if(SANG==1){float a=smoothstep(1.,.2,d)*s*.5;o=vec4(vec3(.62,.76,.94)*a,a);return;}o=vec4(vec3(.45,.78,1.)*smoothstep(1.,0.,d)*s*.55,0.);}'),
      loc: () => mot(PHU, 'in vec2 q;out vec4 o;uniform sampler2D a;uniform vec2 b;void main(){vec3 c=(texture(a,q+b).rgb+texture(a,q-b).rgb+texture(a,q+vec2(b.x,-b.y)).rgb+texture(a,q+vec2(-b.x,b.y)).rgb)*.25;float l=max(c.r,max(c.g,c.b));o=vec4(c*smoothstep(.38,.95,l),1.);}'),
      nhoe: () => mot(PHU, 'in vec2 q;out vec4 o;uniform sampler2D a;uniform vec2 b;void main(){vec3 c=texture(a,q).rgb*.227;c+=(texture(a,q+b*1.385).rgb+texture(a,q-b*1.385).rgb)*.316+(texture(a,q+b*3.231).rgb+texture(a,q-b*3.231).rgb)*.0703;o=vec4(c,1.);}'),
      ghep: () => mot(PHU, 'in vec2 q;out vec4 o;uniform sampler2D a1,a2;uniform float k;void main(){vec4 c=texture(a1,q);vec3 s=texture(a2,q).rgb*k;vec3 r=c.rgb+s*.85*(1.-c.rgb*.5);o=vec4(r,clamp(max(c.a,max(s.r,max(s.g,s.b))*.35),0.,1.));}'),
    };
    return Object.fromEntries((chi || Object.keys(PHAN)).map(k => [k, PHAN[k]()]));
  };

  const dem = (gl, tt, du, cu) => {
    if (cu) { gl.deleteBuffer(cu.b); gl.deleteVertexArray(cu.v); }
    const v = gl.createVertexArray(), b = gl.createBuffer(), rong = tt.reduce((s, x) => s + x, 0); let o = 0; gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, du, gl.STATIC_DRAW);
    tt.forEach((x, i) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, x, gl.FLOAT, false, rong * 4, o); o += x * 4; }); return { v, b, so: du.length / rong };
  };
  const vo = (gl, nhe) => { // lưới tròn, vòng dày dần ra ngoài
    const A = nhe ? 200 : 300, B = nhe ? 90 : 130, d = new Float32Array((A + 1) * (B + 1) * 2), chi = new Uint32Array(A * B * 6); let i = 0;
    for (let j = 0; j <= B; j++) for (let k = 0; k <= A; k++) { const r = j / B, t = k / A * Math.PI * 2; d[i++] = r * Math.cos(t); d[i++] = r * Math.sin(t); }
    i = 0; for (let j = 0; j < B; j++) for (let k = 0; k < A; k++) { const g = j * (A + 1) + k; chi.set([g, g + 1, g + A + 1, g + 1, g + A + 2, g + A + 1], i); i += 6; }
    const x = dem(gl, [2], d), c = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, c); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, chi, gl.STATIC_DRAW); return { ...x, c, so: chi.length };
  };
  const vuong = gl => dem(gl, [2], new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])).v;
  const bui = (gl, n) => { const d = new Float32Array(n * 4); for (let i = 0; i < n; i++) { const a = i * 2.39996, r = .5 + 1.7 * Math.sqrt(i / n); d.set([Math.cos(a) * r, (i * .618) % 1 * 1.75, Math.sin(a) * r, (i * .7549) % 1], i * 4); } return dem(gl, [4], d); };

  /* Hạt của bối cảnh Ngàn sao: xếp xoắn đều trên đĩa, hai số ngẫu nhiên cho cỡ và nhịp */
  const hat = (gl, n) => { const d = new Float32Array(n * 4); let s = 7; const ng = () => (s = (s * 16807) % 2147483647) / 2147483647; for (let i = 0; i < n; i++) { const a = i * 2.39996323 + (ng() - .5) * .5, r = Math.min(.995, Math.sqrt((i + .5) / n) + (ng() - .5) * .006); d.set([Math.cos(a) * r, Math.sin(a) * r, ng(), ng()], i * 4); } return dem(gl, [4], d); };

  /* Mục xếp quanh tâm vùng theo vòng xoắn, không lấn sang nửa não bên kia, không ra ngoài vỏ */
  const MAU_TT = { c: [1, .80, .36], d: [.40, .82, 1], t: [1, .50, .40] };
  const xepMuc = V => {
    const D = [], n = V.length, day = V.reduce((s, v) => s + v.muc.length, 0) / Math.max(1, n), rong = n > 9 ? .19 : day > 12 ? (n < 5 ? .40 : .31) : .235; // nhiều mục mà ít vùng thì xếp thưa ra
    V.forEach((v, i) => { const s = v.muc.length; v.muc.forEach((m, j) => {
      const g = j * 2.39996 + i, r = rong * Math.sqrt((j + 1.1) / (s + .6)); let a = v.q[0] + Math.cos(g) * r, b = v.q[1] + Math.sin(g) * r; const ben = Math.sign(v.q[0]) || 1; if (Math.abs(v.q[0]) > .05 && a * ben < .07) a = .07 * ben; const l = Math.hypot(a, b); if (l > .86) { a *= .86 / l; b *= .86 / l; }
      D.push({ k: m.k, ten: m.ten, tt: m.tt, noi: m.noi || [], an: !!m.an, vung: v.id, i, p: hinh([a, b], .035) });
    }); }); return D;
  };
  const diem = (gl, D, V, cu) => { const d = []; D.forEach(x => d.push(...x.p, x.an ? 9 : 'cdt'.indexOf(x.tt), ...(x.an ? [0, 0, 0] : MAU_TT[x.tt]), x.i)); V.forEach((v, i) => d.push(...hinh(v.q, .05), 3, ...v.m, i)); const r = dem(gl, [4, 4], new Float32Array(d), cu); return r; };
  const noi = (gl, D, V, cu) => {
    const theo = Object.fromEntries(D.map(x => [x.k, x])), da = new Set(), N = [];
    for (const x of D) { if (x.an) continue; const mo = Math.min(1, 5 / V[x.i].muc.length); N.push([hinh(V[x.i].q, .05), x.p, V[x.i].m.map(m => m * mo), x.i, x.i, .05]); for (const k of x.noi) { const y = theo[k], c = [x.k, k].sort().join('|'); if (y && y !== x && !y.an && !da.has(c) && N.length < 700) { da.add(c); N.push([x.p, y.p, V[x.i].m.map((m, i) => (m + V[y.i].m[i]) / 2), x.i, y.i, .16 + Math.hypot(...x.p.map((p, i) => p - y.p[i])) * .30]); } } }
    const DOAN = 18, d = [], bot = Math.max(.2, Math.min(1, 90 / Math.max(1, N.length))); for (const x of N) x[2] = x[2].map(m => m * bot); // nhiều dây thì mỗi dây mờ đi, còn thấy nếp não

    N.forEach(([p, r, m, i, j, cong], s) => {
      const c = p.map((x, k) => (x + r[k]) / 2), l = Math.hypot(...c) || 1, g = c.map((x, k) => x + (k === 1 ? cong * 1.25 : x / l * cong * .5)), hat = (s * .618) % 1, tai = u => [0, 1, 2].map(k => (1 - u) ** 2 * p[k] + 2 * u * (1 - u) * g[k] + u * u * r[k]);
      for (let e = 0; e < DOAN; e++) { const a = tai(e / DOAN), b = tai((e + 1) / DOAN), f = tai((e + 2) / DOAN), dinh = (x, y, ben, u) => d.push(...x, ben, ...y, u, ...m, i, j, hat); const u0 = e / DOAN, u1 = (e + 1) / DOAN; dinh(a, b, -1, u0); dinh(a, b, 1, u0); dinh(b, f, -1, u1); dinh(a, b, 1, u0); dinh(b, f, 1, u1); dinh(b, f, -1, u1); }
    });
    return dem(gl, [4, 4, 4, 2], new Float32Array(d), cu);
  };
  return { MAX, HINH, MAU_TT, phang, hinh, ghepCT, chuongTrinh, dem, vo, vuong, bui, hat, xepMuc, diem, noi };
})();
