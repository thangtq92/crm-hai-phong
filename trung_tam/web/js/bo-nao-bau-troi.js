'use strict';
/* Phần chung của hai cảnh vũ trụ. Cách làm: trung_tam/DOC.md, mục Bản đồ bộ não */
window.NaoTroi = (() => {
  /* Nhiễu đọc từ khối 32x32x32 có sẵn: mỗi lớp chỉ một lần đọc */
  const NHIEU = `uniform highp sampler3D nh;
    vec4 n4(vec3 p){vec3 i=floor(p),f=p-i;f=f*f*f*(f*(f*6.-15.)+10.);return textureLod(nh,(i+f+.5)/32.,0.);}
    vec4 fbm4(vec3 p,int n){vec4 s=vec4(0.);float a=.5;for(int i=0;i<n;i++){s+=a*n4(p);p=vec3(p.y*1.6+p.z*1.2,p.z*1.6-p.y*1.2,p.x*2.02)+vec3(1.7,9.2,3.1);a*=.5;}return s/(1.-2.*a);}
    float fbm(vec3 p,int n){return fbm4(p,n).r;}
    float gan(vec3 p,int n){float s=0.,a=.5;for(int i=0;i<n;i++){float v=1.-abs(2.*n4(p).g-1.);s+=a*v*v;p=vec3(p.y*1.6+p.z*1.2,p.z*1.6-p.y*1.2,p.x*2.02)+vec3(3.1,1.2,7.7);a*=.5;}return s/(1.-2.*a);}`;
  const RUNG = 'float rung(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))))-.5;}'; // nhiễu nhỏ để nền tối không hiện vằn
  const PHU = 'layout(location=0)in vec2 a;out vec2 q;void main(){q=a*.5+.5;gl_Position=vec4(a,0.,1.);}';

  const kho = gl => {
    const H = window.NaoHinh, ds = [], ct = [], hang = [], giu = (x, xoa) => { ds.push([x, xoa]); return x; }, them = c => { giu(c.p, 'deleteProgram'); ct.push(c); return c; };
    const K = {
      giu, ct: (v, f) => them(H.ghepCT(gl, v, f, false, true)), phan(C, chi) { const o = H.chuongTrinh(gl, C, chi); for (const k in o) them(o[k]); return o; },
      dem(tt, du) { const d = H.dem(gl, tt, du); giu(d.b, 'deleteBuffer'); giu(d.v, 'deleteVertexArray'); return d; },
      luoi(x) { giu(x.v, 'deleteVertexArray'); if (x.b) giu(x.b, 'deleteBuffer'); if (x.c) giu(x.c, 'deleteBuffer'); return x; },
      anh(w, h, mip) { const t = giu(gl.createTexture(), 'deleteTexture'); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, mip ? 1 + Math.floor(Math.log2(Math.max(w, h))) : 1, gl.RGBA8, w, h); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return t; },
      /* Vẽ một lần ra ảnh, xếp hàng tới lúc san() */
      nuong(t, w, h, f, nh, dat, mip) {
        const c = K.ct(PHU, f); hang.push(() => { const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gl.viewport(0, 0, w, h); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.useProgram(c.p);
          gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_3D, nh); gl.activeTexture(gl.TEXTURE0); gl.uniform1i(c.u.nh, 1); dat?.(c.u); K.o(); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(fb); if (mip) { gl.bindTexture(gl.TEXTURE_2D, t); gl.generateMipmap(gl.TEXTURE_2D); } }); return t;
      },
      async san() { const x = gl.getExtension('KHR_parallel_shader_compile'); if (x) while (!gl.isContextLost() && ct.some(c => !gl.getProgramParameter(c.p, x.COMPLETION_STATUS_KHR))) await new Promise(r => setTimeout(r, 20)); if (gl.isContextLost()) return; for (const c of ct) c.u; for (const h of hang.splice(0)) h(); },
      huy() { for (const [x, xoa] of ds.splice(0)) gl[xoa](x); },
    }, tam = K.dem([2], new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])); K.o = () => { gl.bindVertexArray(tam.v); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }; return K;
  };
  const ngau = s => () => (s = (s * 16807) % 2147483647) / 2147483647;
  const khoiNhieu = (gl, K) => { const d = new Uint8Array(32 ** 3 * 4), r = ngau(11), t = K.giu(gl.createTexture(), 'deleteTexture'); for (let i = 0; i < d.length; i++) d[i] = r() * 256; gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_3D, t); gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA8, 32, 32, 32, 0, gl.RGBA, gl.UNSIGNED_BYTE, d); gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.activeTexture(gl.TEXTURE0); return t; };

  /* Màu sao theo nhiệt độ: đỏ cam, vàng, trắng, xanh */
  const MAU_SAO = 'vec3 mauSao(float k){return k<.33?mix(vec3(1.,.50,.26),vec3(1.,.78,.50),k*3.):k<.66?mix(vec3(1.,.78,.50),vec3(1.,.96,.92),k*3.-1.):mix(vec3(1.,.96,.92),vec3(.52,.70,1.),k*3.-2.);}';
  const TROI = NHIEU + RUNG + `in vec2 q;out vec4 o;uniform float kieu;void main(){
      vec2 u=(q-.5)*vec2(4.2,3.);vec3 p=vec3(u*.62,3.+kieu*6.3);vec4 w=fbm4(p*1.1,5);vec3 d=(w.xyz-.5)*2.2;vec4 v=fbm4(p*1.35+d*.75+2.,7);vec3 e=(v.xyz-.5)*2.;
      float may=smoothstep(.40,.80,fbm(p*1.2+e*.62+d*.3,8)),soi=gan(p*1.5+d*.9+5.,7),day=smoothstep(.36,.72,v.w+.25*(w.w-.5)),bui=smoothstep(.45,.80,fbm(p*2.1+d*1.2+9.,8));
      vec3 xanh=vec3(.030,.085,.21),tim=vec3(.12,.045,.24),hong=vec3(.42,.10,.20),vang=vec3(.62,.31,.10);
      hong*=mix(.30,1.,kieu);vang*=mix(.16,1.,kieu);vec3 c=vec3(.0022,.0042,.0115)+xanh*day*.30+tim*may*day*.62;
      float nong=may*smoothstep(.45,.74,w.r+.30*(v.g-.5));c+=hong*nong*nong*1.15*(.35+soi);c+=vang*pow(nong,3.)*soi*1.6;c+=mix(xanh,vec3(.10,.30,.50),soi)*pow(soi,3.)*day*.55;
      c*=mix(1.,.16,bui*(1.-.4*nong));c*=mix(.24,.85,kieu);o=vec4(sqrt(max(c,0.))+rung(gl_FragCoord.xy)/255.,1.);}`;

  const troi = (gl, K, nh, nhe, kieu) => {
    const W = nhe ? 640 : 1280, H = nhe ? 460 : 900, nen = K.nuong(K.anh(W, H), W, H, TROI, nh, u => gl.uniform1f(u.kieu, kieu));
    const dan = K.ct(PHU, 'in vec2 q;out vec4 o;uniform sampler2D a;uniform vec4 d;void main(){vec3 c=texture(a,(q-.5)*d.z*vec2(1.,d.w)+.5+d.xy).rgb;o=vec4(c*c,1.);}');
    const sao = K.ct(`layout(location=0)in vec4 a;layout(location=1)in vec2 b;uniform vec4 d;uniform float t,co;out vec4 m;out float s;${MAU_SAO}void main(){float sau=.10+.90*a.z*a.z;vec2 p=mod(a.xy*2.4+d.xy*sau*d.z+1.2,2.4)-1.2;p*=1.+(d.w-1.)*sau;gl_Position=vec4(p,0.,1.);
        float to=pow(b.x,16.),c=co*(.75+.7*a.z+4.6*to);s=to;m=vec4(mauSao(b.y),(.10+.55*a.z*b.x+2.4*to)*(.78+.22*sin(t*(.5+a.w*1.7)+a.w*60.)));m.a*=min(1.,c*c/2.6);gl_PointSize=max(c,1.6);}`,
      'in vec4 m;in float s;out vec4 o;void main(){vec2 p=(gl_PointCoord-.5)*2.;float d=length(p),k=exp(-d*d*mix(3.2,26.,smoothstep(.0,.25,s)))*smoothstep(1.,.7,d);k+=smoothstep(.12,.5,s)*.35*(exp(-abs(p.x)*34.)*exp(-abs(p.y)*4.5)+exp(-abs(p.y)*34.)*exp(-abs(p.x)*4.5))*smoothstep(1.,.5,d);o=vec4(m.rgb*m.a*k,0.);}');
    const n = nhe ? 700 : 2200, r = ngau(77), du = new Float32Array(n * 6); for (let i = 0; i < du.length; i++) du[i] = i % 6 < 2 ? r() - .5 : r(); const ds = K.dem([4, 2], du);
    /* Sao băng: một vệt mảnh, đuôi mờ dần */
    const bang = K.ct('layout(location=0)in vec2 a;uniform vec4 d;uniform vec2 h;out vec2 q;void main(){q=a*.5+.5;vec2 v=normalize(d.zw*h),n=vec2(-v.y,v.x);vec2 p=d.xy*h+d.zw*h*(q.x-1.)+n*a.y*4.5;gl_Position=vec4(p/h,0.,1.);}',
      'in vec2 q;out vec4 o;uniform float s;void main(){float y=abs(q.y-.5)*2.,k=q.x*q.x*q.x*exp(-y*y*mix(60.,9.,q.x*q.x*q.x*q.x));o=vec4((vec3(.55,.75,1.)*k+vec3(1.,.95,.85)*pow(q.x,22.)*exp(-y*y*18.)*2.)*s,0.);}');
    let hen = 5, b = null;
    return {
      nen(z) { gl.disable(gl.BLEND); gl.useProgram(dan.p); gl.bindTexture(gl.TEXTURE_2D, nen); const as = z.W / z.H, ty = .74; gl.uniform4f(dan.u.d, z.dich[0] * .020, z.dich[1] * .020, ty / z.gan ** .12, Math.min(1.25, W / H / as)); K.o(); },
      sao(z) { gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.useProgram(sao.p); gl.uniform4f(sao.u.d, -z.dich[0] * .16, -z.dich[1] * .16, 1, z.gan ** .3); gl.uniform1f(sao.u.t, z.t); gl.uniform1f(sao.u.co, z.net * 1.5); gl.bindVertexArray(ds.v); gl.drawArrays(gl.POINTS, 0, Math.round(n * z.muc)); },
      bang(z) {
        if (z.yen) return; if (!b && z.t > hen) { const g = -.35 - Math.random() * .5, x = Math.random() < .5 ? -1 : 1; b = { t: z.t, x: -x * (.2 + Math.random() * .7), y: .55 + Math.random() * .4, dx: Math.cos(g) * x, dy: Math.sin(g), lau: .75 + Math.random() * .45 }; }
        if (!b) return; const k = (z.t - b.t) / b.lau; if (k >= 1) { b = null; hen = z.t + 7 + Math.random() * 9; return; }
        const di = k * 1.1, dai = .42 * Math.sin(Math.min(1, k * 1.4) * Math.PI * .5); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.useProgram(bang.p); gl.uniform4f(bang.u.d, b.x + b.dx * di, b.y + b.dy * di, b.dx * dai, b.dy * dai); gl.uniform2f(bang.u.h, z.w / 2, z.h / 2); gl.uniform1f(bang.u.s, Math.sin(k * Math.PI) * 1.8); K.o();
      },
    };
  };

  const KINH = { dau: '', vo: `float mem=smoothstep(.02,.24,nv),ria=pow(1.-nv,3.4),w=max(fwidth(h),.004),ranh=1.-smoothstep(.1,1.5,abs(h-.43)/w),gn=smoothstep(.44,.0,d1);vec3 mm=m*m,L=normalize(vec3(-.55,.75,.30));
      float sp=pow(max(dot(N,normalize(L+V)),0.),70.),khe=smoothstep(.018,.0,d2-d1),nhip=exp(-pow((fract(r*.8-t*.07+float(k)*.17)-.5)*7.,2.));
      vec3 c=vec3(.006,.011,.030)+mm*(ria*.95+ranh*(.07+.22*ro+.22*nhip+.5*sang)+gn*(.022+.05*sang)+.012+.05*sang)*mix(1.,.30,mo);
      c+=vec3(.42,.62,1.)*(ria*.30+khe*.05)+vec3(1.,.93,.82)*sp*.30*khuat;float a=mix(.60,.84,ria)*mix(1.,1.12,1.-khuat);o=vec4(c,min(a,1.))*hien*mem;` };
  const HAT = { hat: true, hatRa: 'in vec4 m;out vec4 o;void main(){float d=length(gl_PointCoord-.5)*2.;o=vec4(m.rgb*m.rgb*m.a*m.a*exp(-d*d*4.)*smoothstep(1.,.6,d)*.95,0.);}' };
  const loi = (gl, K, nep, nhe, soHat) => {
    const H = window.NaoHinh, M = { ...K.phan(KINH, ['vo']), ...K.phan(HAT, ['hat']) }, vo = K.luoi(H.vo(gl, nhe)), hat = K.luoi(H.hat(gl, soHat)), X = H.MAX;
    return { ve(z, P, mat, V, mau, vao, to) {
      const vg = new Float32Array(X * 4), mv = new Float32Array(X * 4); V.slice(0, X).forEach((v, i) => { vg.set([...v.q, v.sang, v.mo], i * 4); mv.set([...mau(v), v.pt], i * 4); });
      gl.bindTexture(gl.TEXTURE_2D, nep); gl.enable(gl.BLEND);
      for (const [m, l] of [[M.vo, vo], [M.hat, hat]]) {
        gl.useProgram(m.p); gl.uniformMatrix4fv(m.u.vp, false, P); gl.uniform3fv(m.u.mat, mat); gl.uniform1f(m.u.t, z.t); gl.uniform1f(m.u.vao, vao); gl.uniform1f(m.u.lon, 1); gl.uniform1i(m.u.n, Math.min(X, V.length)); gl.uniform4fv(m.u.vg, vg); gl.uniform4fv(m.u.mv, mv); gl.bindVertexArray(l.v);
        if (m === M.vo) { gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.drawElements(gl.TRIANGLES, l.so, gl.UNSIGNED_INT, 0); gl.depthMask(false); gl.disable(gl.DEPTH_TEST); }
        else { gl.uniform1f(m.u.co, z.h * .0062 * to); gl.blendFunc(gl.ONE, gl.ONE); gl.drawArrays(gl.POINTS, 0, Math.round(l.so * z.muc)); }
      }
    } };
  };
  return { NHIEU, RUNG, PHU, MAU_SAO, kho, ngau, khoiNhieu, troi, loi };
})();
