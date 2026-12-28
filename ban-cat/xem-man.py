"""Mở bằng trình duyệt thật: mọi vai, mọi màn trên menu của một bản mã, dữ liệu bịa. Bắt màn trắng, lỗi JS, tràn ngang.
Dùng: python -X utf8 -B xem-man.py <thư mục bản mã> <thư mục trong scratchpad> [cổng 88xx] [nhóm]. Hỏng thì thoát mã 1.
Nhóm: ban-le (mặc định: An Cung, Msmile, 8 vai), dich-vu (EIA, Vinalift), trung-tam (Trung tâm hai vai, Thezela)."""
import http.cookiejar, json, os, re, shutil, socket, subprocess, sys, time, urllib.error, urllib.request
B, T, cong = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), (sys.argv[3:] or ['8851'])[0]
# (vai, dự án) mỗi nhóm, và màn chưa mở được bằng cách này (cảnh 3D nặng, có bài kiểm riêng)
NHOM = {'ban-le': ([('quantri', 'an-cung'), ('mau-a', 'an-cung'), ('mau-b', 'an-cung'), ('mau-gd', 'an-cung'), ('mau-tn', 'an-cung'), ('quantri', 'msmile'), ('mau-c', 'msmile'), ('mau-d', 'msmile')], []),
        'dich-vu': ([('quantri', 'eia'), ('quantri', 'vinalift')], ['van-phong', 'suc-khoe', 'bo-nao']),
        'trung-tam': ([('quantri', 'admin'), ('mau-gd', 'admin'), ('quantri', 'thezela')], ['van-phong'])}
ten_nhom = (sys.argv[4:] or ['ban-le'])[0]; VAI, BO_QUA = NHOM[ten_nhom]
W = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(os.path.join(W, 'slide-crm-hai-phong')):  # mã có thể nằm ở thư mục việc hay thư mục tạm trong .git
    assert os.path.dirname(W) != W, 'không thấy thư mục slide-crm-hai-phong'; W = os.path.dirname(W)
W = os.path.join(W, 'slide-crm-hai-phong'); dl = os.path.join(T, 'du-lieu')
assert 'scratchpad' in T.lower() and 8800 <= int(cong) < 8900
with socket.socket() as o:
    if not o.connect_ex(('127.0.0.1', int(cong))): sys.exit(f'Cổng {cong} đang có máy thử khác, chọn cổng khác trong 8800 tới 8899')
shutil.rmtree(dl, ignore_errors=True); os.makedirs(os.path.join(T, 'anh'), exist_ok=True); shutil.copytree(os.path.join(W, 'du-lieu'), dl)
env = {**os.environ, 'HP_PORT': cong, 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': dl, 'HP_DU_AN': os.path.join(B, 'du_an'), 'PYTHONUTF8': '1'}
p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(B, 'chay.py')], cwd=B, env=env, stdout=open(os.path.join(T, 'log.txt'), 'w'), stderr=subprocess.STDOUT)
# Mỗi bước dưới 8 giây (giới hạn của chup.mjs): trạng thái để ở window._x, bước sau mở tiếp màn còn lại
DAU = ("const x=window._x={kq:[],loi:[],i:0,t:0};addEventListener('error',e=>x.loi.push(e.message));addEventListener('unhandledrejection',e=>x.loi.push(String(e.reason&&e.reason.message||e.reason)));"
       "for(let i=0;i<65&&!(typeof App!=='undefined'&&App.me&&document.querySelector('[data-nav]'));i++)await cho(100);"
       "x.ds=typeof App!=='undefined'&&App.me?[...new Set([...document.querySelectorAll('[data-nav]')].map(a=>a.dataset.nav))]:[];x.ds=x.ds.filter(m=>!" + json.dumps(BO_QUA) + ".includes(m));if(!x.ds.length)x.kq.push('không vào được')")
TIEP = ("const x=window._x,het=Date.now()+6000;while(x.i<x.ds.length&&Date.now()<het){const m=x.ds[x.i];if(!x.t){x.t=Date.now();location.hash='#'+m}await cho(100);"
        "const t=document.querySelector('#trang'),s=t?t.innerText.trim():'',xong=Date.now()-x.t>400&&App.hien===m&&s.length>15&&!t.querySelector('.khung-cho,[aria-busy=true]');if(!xong&&Date.now()-x.t<10000)continue;"
        "if(s.length<=15)x.kq.push(m+' TRẮNG');else if(!xong)x.kq.push(m+' CHỜ MÃI');if(/Chưa tải được|Không tải được|đã xảy ra lỗi/i.test(s))x.kq.push(m+' BÁO LỖI');if(document.documentElement.scrollWidth>innerWidth+1)x.kq.push(m+' TRÀN');x.i++;x.t=0}")
def cuoi(ten): return ("const x=window._x;if(x.i<x.ds.length)x.kq.push('mới mở '+x.i+'/'+x.ds.length+' màn');"
                       "return 'XEM '+JSON.stringify({ten:" + json.dumps(ten) + ",trang:x.ds.length,loi:[...x.kq,...x.loi.filter(l=>!/ResizeObserver/.test(l))]})")
kb = [dict(ten=f'{v}-{d}-{m}', vai=v, trang='/admin' if d == 'admin' else f'/{d}/', may=m, cho=1000 if ten_nhom == 'ban-le' else 5000, buoc=[DAU] + [TIEP] * 6 + [cuoi(f'{v}-{d}-{m}')]) for v, d in VAI for m in ('pc', 'dt')]
hong = 0
try:
    for _ in range(80):
        try: urllib.request.urlopen(f'http://127.0.0.1:{cong}/', timeout=1); break
        except Exception: time.sleep(.3)
    # Dự án mới bật thì Trung tâm trả trang chờ tự làm mới: chờ hết trang chờ rồi mới thử, không thì mất trạng thái giữa chừng
    for d in sorted({d for _, d in VAI} - {'admin'}):
        for _ in range(100):
            try:
                if 'http-equiv="refresh"' not in urllib.request.urlopen(f'http://127.0.0.1:{cong}/{d}/', timeout=5).read().decode('utf-8', 'replace'): break
            except Exception: pass
            time.sleep(.3)
        else: sys.exit(f'Dự án {d} không khởi động được')
    if ten_nhom != 'ban-le':  # dữ liệu mẫu chưa có quản trị trong các dự án này: tự thêm, vai nào dự án có thì nhận
        mo = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        def goi(d, b): return json.loads(mo.open(urllib.request.Request(f'http://127.0.0.1:{cong}{d}', json.dumps(b).encode(), {'X-CRM': '1', 'Content-Type': 'application/json'}), timeout=60).read())
        def them(ma):
            for _ in range(60):
                for vt in ('quanly', 'admin', 'ceo', 'quan_ly', 'dieu_phoi', 'leader', 'giam_doc'):
                    try: goi('/tt/api/nhan-su/du-an', {'id': 1, 'ma': ma, 'vai_tro': vt}); return
                    except urllib.error.HTTPError as e:
                        if e.code == 503: time.sleep(.5); break
            sys.exit(f'Không thêm được quản trị vào dự án {ma}')
        goi('/tt/api/vao', {'ten_dang_nhap': 'quantri', 'mat_khau': open(os.path.join(W, 'mat-khau-thu.txt'), encoding='utf-8').read().strip()})
        for ma in sorted({d for _, d in VAI} - {'admin'}): them(ma)
    def chay(nhom):
        """[(kịch bản, kết quả hoặc None)] của mọi lượt, mỗi nhóm một trình duyệt chạy cùng lúc."""
        ps, ra = [], []
        for i, ds in enumerate(nhom):
            f = os.path.join(T, f'kb{i}.json'); json.dump(ds, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
            ps.append((ds, subprocess.Popen(['node', os.path.join(W, 'cong-cu', 'chup.mjs'), f, os.path.join(T, 'anh')], env={**os.environ, 'CONG': cong, 'GIAY': '160'}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)))
        for ds, q in ps:
            chu = q.communicate(timeout=175)[0].decode('utf-8', 'replace'); co = {r['ten']: r for r in (json.loads(json.loads('"' + x + '"')) for x in re.findall(r'"XEM ((?:[^"\\]|\\.)*)"', chu))}
            if 'HỎNG' in chu or 'QUÁ GIỜ' in chu: print(chu[-600:].replace('HỎNG', 'lượt chụp hỏng'))
            ra += [(k, co.get(k['ten'])) for k in ds]
        return ra
    kq = chay([kb[i::3] for i in range(3) if kb[i::3]])
    # Trang tự tải lại giữa chừng (vừa có bản mới, máy bận) thì mất trạng thái: chạy lại riêng đúng lượt đó một lần, vẫn thiếu mới tính là hỏng
    if thieu := [k for k, r in kq if not r]:
        print('Chạy lại', len(thieu), 'lượt chưa có kết quả:', *[k['ten'] for k in thieu]); lai = {k['ten']: r for k, r in chay([[k | {'cho': 4000} for k in thieu]])}
        kq = [(k, r or lai.get(k['ten'])) for k, r in kq]
    for k, r in kq:
        if not r or r['loi'] or not r['trang']: hong += 1; print('HỎNG', k['ten'], r or 'thiếu kết quả')
        else: print('đạt', k['ten'], r['trang'], 'màn')
finally:
    p.terminate()
print('XEM MÀN:', 'ĐẠT HẾT' if not hong else f'{hong} chỗ hỏng'); sys.exit(1 if hong else 0)
