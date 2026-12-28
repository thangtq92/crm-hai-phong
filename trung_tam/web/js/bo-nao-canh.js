'use strict';
/* Bối cảnh của bộ não 3D (bo-nao-3d.js dùng). Mỗi bối cảnh: tên, mô tả, nền sáng hay tối, cách tô vỏ não và đế.
   "dem" là cảnh gốc ở bo-nao-hinh.js. Nền của sân khấu, thẻ tên theo từng bối cảnh ở bo-nao-canh.css (lớp canh-<mã>).
   Cách tô vỏ viết tiếp vào đoạn đầu chung VO_DAU: đã có sẵn q, h (cao thấp của nếp), p, N, V, khuat, d1, d2 (cách tâm vùng gần nhất, gần nhì), m (màu vùng), ro (phần đã có), sang, mo, nv, vien, r, hien. */
window.NaoBoiCanh = (() => {
  const MAC_DINH = 'may', NHO = window.CanhNho('bo-nao', () => 'hp-bn-canh-' + (App.me?.id || ''), () => DS, MAC_DINH);
  const NHIEU = `float bam(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
    float nhieu(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(bam(i),bam(i+vec2(1.,0.)),f.x),mix(bam(i+vec2(0.,1.)),bam(i+vec2(1.,1.)),f.x),f.y);}
    float may(vec2 p){return nhieu(p)*.5+nhieu(p*2.1+7.3)*.27+nhieu(p*4.3+1.7)*.15+nhieu(p*8.9)*.08;}`;
  const DE = chu => NHIEU + `in vec2 q;out vec4 o;uniform float t,vao;void main(){float d=length(q);if(d>2.3)discard;${chu}}`;
  const DS = [
    { ma: 'dem', ten: 'Kính đêm', mo: 'Khối kính, viền sáng', sang: false, quang: true, bui: true },
    { ma: 'may', ten: 'Mây sớm', mo: 'Kính trong, nền trời sáng', sang: true, quang: false, bui: true,
      dau: NHIEU,
      /* Kính mờ: giữa vùng nhuốm màu nhạt, ra mép thì trong dần cho nhẹ */
      vo: `vec3 L=normalize(vec3(-.45,.85,.40));float df=dot(N,L)*.5+.5,sp=pow(max(dot(N,normalize(L+V)),0.),42.),gan=smoothstep(.52,.02,d1);
        float dam=(mix(.20,.46,ro)*mix(.45,1.,gan)+sang*.30)*mix(1.,.25,mo);
        vec3 c=mix(vec3(.80,.87,.96),vec3(1.),smoothstep(.15,.85,df));c*=mix(vec3(1.),mix(vec3(1.),m,.86),dam);
        c*=mix(.86,1.,khuat);c=mix(c,m*.62+.22,smoothstep(.50,.22,h)*.26*mix(1.,.4,mo));
        c=mix(c,vec3(1.),smoothstep(.02,.0,d2-d1)*.75);c+=vec3(1.,.99,.96)*sp*.30;c=mix(c,vec3(.97,.985,1.),vien*.62);
        float a=mix(.88,.40,vien)*hien;o=vec4(min(c,1.)*a,a);`,
      de: DE(`float b=exp(-d*d*1.9)*.22;vec2 u=q*1.5+vec2(t*.035,0.);float w=smoothstep(.46,.80,may(u))*smoothstep(2.25,.8,d)*.85;
        float v=smoothstep(.012,.0,abs(d-1.42))*.35+smoothstep(.010,.0,abs(d-1.86))*.20;float a=clamp(b*(1.-w*.5)+w*.55+v*.5,0.,1.)*smoothstep(0.,.7,vao);
        o=vec4(mix(vec3(.36,.50,.72),vec3(1.),clamp((w*.55+v*.5)/max(a,.001),0.,1.))*a,a);`) },
    { ma: 'sao', ten: 'Ngàn sao', mo: 'Hạt sáng, không còn khối', sang: false, quang: true, bui: true, hat: true,
      de: DE(`float s=exp(-d*d*1.1)*.16+smoothstep(.010,.0,abs(d-1.50))*.22*smoothstep(-.3,1.,sin(atan(q.y,q.x)*2.-t*.4))+smoothstep(.008,.0,abs(d-1.95))*.14;o=vec4(mix(vec3(.62,.70,1.),vec3(1.,.78,.72),.5+.5*sin(atan(q.y,q.x)))*s*smoothstep(0.,.7,vao),0.);`) },
    { ma: 'nuoc', ten: 'Màu nước', mo: 'Nét vẽ trên giấy', sang: true, quang: false, bui: false,
      dau: NHIEU,
      /* Màu loang không đều, đọng ở mép vùng, chừa khe trắng giữa hai vùng; rãnh não là nét mực */
      vo: `float n1=may(q*3.4+3.),n2=nhieu(q*21.),hat=nhieu(q*150.),khe=d2-d1;
        float dam=(.10+.78*smoothstep(.22,.78,n1)*.62+.10*n2)*mix(.62,1.12,ro)+sang*.20;dam+=smoothstep(.085,.020,khe)*.20;dam*=smoothstep(.0,.020,khe)*mix(1.,.30,mo);dam*=.94+.12*hat;
        vec3 L=normalize(vec3(-.4,.9,.35));float df=dot(N,L)*.5+.5;vec3 giay=vec3(1.,.992,.975),c=mix(giay,mix(giay,m,.92),clamp(dam,0.,.92));
        c*=mix(.93,1.,khuat)*mix(.93,1.,smoothstep(.2,.8,df));float w=max(fwidth(h),.004),net=1.-smoothstep(.25,1.7,abs(h-.42)/w);
        float muc=net*(.20+.34*n2)*mix(1.,.45,mo)+smoothstep(.24,.08,nv)*.62*(.55+.45*n2);c=mix(c,m*.30+vec3(.07,.11,.19),clamp(muc,0.,.82));o=vec4(c*hien,hien);`,
      de: DE(`float a=atan(q.y,q.x),g=1.42+.30*(nhieu(vec2(cos(a),sin(a))*1.9+4.)-.5)+.07*(nhieu(q*9.)-.5),b=smoothstep(g,g-.10,d);
        float s=b*(.10+.16*may(q*2.2+9.))+smoothstep(.055,.0,abs(d-g+.05))*.13+exp(-d*d*2.1)*.16;vec3 c=mix(vec3(.34,.56,.78),vec3(.86,.68,.40),smoothstep(.35,.75,may(q*1.1+2.)));o=vec4(c*s,s)*smoothstep(0.,.7,vao);`) },
    /* Hai bối cảnh vũ trụ có máy vẽ riêng (bo-nao-vu-tru.js), mã chỉ tải khi chọn tới */
    { ma: 'ngan-ha', ten: 'Ngân hà', mo: 'Não giữa xoáy thiên hà', sang: false, vu: true },
    { ma: 'hanh-tinh', ten: 'Hành tinh', mo: 'Dự án là hành tinh', sang: false, vu: true },
  ];
  const lay = ma => DS.find(c => c.ma === ma) || DS[0];
  const nho = v => { if (v) NHO.chon(v); return NHO.nay(); };
  const VU = ['bau-troi', 'ngan-ha', 'hanh-tinh', 'vu-tru'], nap = ma => lay(ma).vu ? Promise.all(VU.map(t => taiJs(`/tt/js/bo-nao-${t}.js`))) : taiJs('/tt/js/bo-nao-3d.js');
  /* Máy vẽ cho bối cảnh đang chọn. Cùng là vũ trụ thì giữ máy vẽ cũ, chỉ dời sang khung mới: bay vào dự án không nháy hình */
  const dung = (cu, khung, goi) => { if (cu?.vu && cu.song() && lay(goi.canh).vu) { cu.chuyen(khung, goi); return cu; } cu?.huy(); return (lay(goi.canh).vu ? window.NaoVuTru : window.NaoCanh)(khung, goi); };
  /* Bảng chọn ngay trên sân khấu */
  const chon = (san, nut, doi) => {
    const bang = document.createElement('div'); bang.className = 'bn-bc'; bang.hidden = true; bang.setAttribute('role', 'group'); bang.setAttribute('aria-label', 'Chọn bối cảnh'); san.append(bang);
    const dong = () => { bang.hidden = true; nut.setAttribute('aria-expanded', 'false'); };
    nut.onclick = () => { if (!bang.hidden) return dong(); ve_(); bang.hidden = false; nut.setAttribute('aria-expanded', 'true'); };
    const ve_ = () => { const nay = nho(); ve(bang, html`${DS.map(c => html`<div class="canh-o"><button type="button" data-bc="${c.ma}" aria-pressed="${String(c.ma === nay)}"><img src="/tt/img/nao-canh-${c.ma}.jpg" alt="" width="104" height="66"><span><b>${c.ten}</b><small>${c.mo}</small></span></button>${NHO.nut(c)}</div>`)}`); };
    on(bang, 'click', '[data-md]', b => NHO.bam(b, ma => { dong(); nho(ma); doi(ma); nut.focus(); }).then(() => { if (!bang.hidden) ve_(); }));
    on(bang, 'click', '[data-bc]', b => { const ma = b.dataset.bc; dong(); if (ma !== nho()) { nho(ma); doi(ma); } nut.focus(); });
    san.addEventListener('pointerdown', e => { if (!bang.hidden && !bang.contains(e.target) && !nut.contains(e.target)) dong(); });
    san.addEventListener('keydown', e => { if (e.key === 'Escape' && !bang.hidden) { dong(); nut.focus(); } });
  };
  return { DS, MAC_DINH, lay, nho, hong: NHO.hong, chon, nap, dung };
})();
