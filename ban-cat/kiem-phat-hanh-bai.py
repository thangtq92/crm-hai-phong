# Các bài thử, được kiem-phat-hanh.py nạp vào sau khi dựng xong kho giả và máy chủ giả. Không chạy riêng tệp này.
# ---------- Chốt trước khi làm ----------
viec('mot', 'loi/a.py', 'x2 = 2\n', 'x2 = 200\n'); viec('hai', 'trung_tam/t.py', 'x5 = 5\n', 'x5 = 500\n'); m0 = g('rev-parse', 'main')
r = len_('mot', *du('3.13', duyet=' ')); kt('thiếu lời duyệt: dừng, mã thoát khác 0', r[0] == 1 and 'thiếu lời duyệt' in r[1] and 'KẾT QUẢ: DỪNG' in r[1], r[1])
w(os.path.join(T, 'thieu.md'), '**Cập nhật**\n- a'); r = len_('mot', *du('3.13', ghi=os.path.join(T, 'thieu.md'))); kt('ghi chú thiếu mục: dừng', r[0] and 'bốn phần' in r[1], r[1])
w(os.path.join(C, '.git/ngung-len.json'), json.dumps(dict(tu='2000-01-01T00:00', den='2100-01-01T00:00', vi='khách đang xem'))); r = len_('mot', *du('3.13')); kt('giờ cấm lên: dừng', r[0] and 'khách đang xem' in r[1], r[1]); os.remove(os.path.join(C, '.git/ngung-len.json'))
r = len_('mot', *du('3.12')); kt('số bản đã dùng: dừng', r[0] and 'đã dùng' in r[1], r[1])
r = len_('khong-co', *du('3.13')); kt('tên việc không có: dừng', r[0] and 'không có việc tên' in r[1], r[1])
p = os.path.join(NOI('mot'), 'loi/b.py'); s = doc(p); w(p, s + '# dở\n'); r = len_('mot', *du('3.13')); kt('việc còn tệp chưa commit: dừng', r[0] and 'chưa commit' in r[1], r[1]); w(p, s)
kt('các lần dừng trên chưa gửi gì lên máy chủ, chưa đổi bản chính', not [x for x in mang['goi'] if 'scp' in x or ' bat ' in x] and g('rev-parse', 'main') == m0 and ban() == goc)
for x in ('--bo-kiem', '--khong-kiem', '--tha'):
    try:
        with contextlib.redirect_stderr(io.StringIO()): PH.doc_loi_goi(['mot', x])
        co = True
    except SystemExit: co = False
    kt(f'không có cờ {x}', not co)

# ---------- Chạy thử ----------
r = len_('mot', 'hai', '--thu', '--so', '3.13'); THU = r[1]
kt('--thu: chạy đủ kiểm, in kế hoạch từng lệnh', r[0] == 0 and all(x in r[1] for x in ('[3/7]', '[7/7]', 'len-mot-lan.sh bat', 'git merge --ff-only', 'chạy thật còn thiếu: --tom, --ghi, --duyet')) and len(re.findall(r'(?m)^ +ĐẠT ', r[1])) == 6, r[1])
kt('--thu: màn hình không có địa chỉ máy chủ, tệp khóa', V.MAY.split('@')[-1] not in r[1] and '.ssh' not in r[1] and not re.search(r'(?<![\d.])(?!127\.)(?:\d{1,3}\.){3}\d{1,3}(?![\d.])', r[1]), r[1])
kt('--thu: không nối máy chủ, không đổi bản chính, không để lại gói, thư mục tạm', not mang['goi'] and g('rev-parse', 'main') == m0 and not [f for f in os.listdir(BC) if f.endswith('.tgz')] and 'tam-' not in g('worktree', 'list'), mang['goi'])

# ---------- Chạy thật, rớt mạng hai lần ----------
XA = os.path.join(T, 'xa.git'); xa = lambda r: g('rev-parse', '-q', '--verify', r, o=XA); g('push', '-q', 'origin', 'viec/mot')
kt('--thu: có nêu việc gắn nhãn, chưa gắn thật', 'gắn nhãn v3.13' in THU and not g('tag', '-l') and not xa('v3.13') and xa('viec/mot') != '', THU)
mang['rot'] = [[r'^scp /tmp/ma-', 'truoc', 2]]; r = len_('mot', 'hai', *du('3.13')); m1 = ban(); THAT = r[1]
kt('rớt mạng hai lần khi chép: tự thử lại, giãn dần, rồi lên được', r[0] == 0 and nghi[:2] == [2, 4] and 'Rớt mạng tự nối lại:' in r[1] and m1 != goc and len(re.findall(r'(?m)^      OK ', r[1])) == 7, r[1])
kt('mã đã kiểm ở lần chạy thử, cây không đổi: không chạy lại bộ nào', not doc(DEM) and '6 bộ đã đạt trên đúng mã này' in r[1], doc(DEM) + r[1])
kt('hai việc đều vào bản chính, đẩy GitHub, máy chủ nhận đúng mã đó', 'x2 = 200' in g('show', 'main:loi/a.py') and 'x5 = 500' in g('show', 'main:trung_tam/t.py') and g('ls-remote', 'origin', 'main').split()[0] == g('rev-parse', 'main') and g('rev-parse', 'main~1') == m1 and 'x2 = 200' in doc(os.path.join(M, 'opt/crm-hai-phong/loi/a.py')), g('log', '--oneline', '-5'))
kt('nhãn v3.13 ở đúng mã máy chủ đang chạy, có trên GitHub; nhánh việc đã gộp thì xóa ở đó, nhánh trên máy còn', xa('v3.13^{commit}') == m1 and not xa('viec/mot') and g('rev-parse', '--verify', 'viec/mot') != '' and re.search(r'Nhãn trên GitHub: +v3.13', r[1]), r[1])
kt('ghi lịch sử, gửi lên màn Golive', '**3.13 (đang chạy)**' in lich_su() and lich_su().count('(đang chạy)') == 1 and '3.13' in doc(os.path.join(M, 'var/lib/crm-hai-phong/du-lieu/trung-tam/lich-su-golive.md')), lich_su())
kt('máy chủ chuyển bản đúng một lần, có sao lưu trước, tệp khai báo quản trị sửa còn nguyên', dem('so-lan-chay') == 1 and os.path.isfile(os.path.join(M, f'root/truoc-g{m1[:8]}.tgz')) and 'quan-tri-sua' in doc(os.path.join(M, 'var/lib/crm-hai-phong/du_an/msmile/du_an.json')))
kt('bảng tổng kết đủ mục', all(x in r[1] for x in ('Bản trước:', '3.12', 'Bản sau:', '3.13', 'Số phần đã ghép:', 'Thay đổi:', 'Phép kiểm:', 'Thời gian từng bước:', 'Lâu nhất:', '--quay-lai', 'Nhật ký:')) and '110 phép' in r[1], r[1])
r = len_(*du('3.14')); kt('không có gì mới: dừng', r[0] and 'không có gì mới' in r[1], r[1])

# ---------- Kiểm hỏng, cây đổi ----------
viec('ba', 'loi/a.py', 'x9 = 9\n', 'x9 = "HONG"\n'); m = g('rev-parse', 'main'); r = len_('ba', *du('3.14'))
kt('kiểm hỏng: dừng ngay, nói rõ bộ nào, lệnh chạy lại riêng, chưa đụng gì', r[0] == 1 and 'HỎNG Tấn công' in r[1] and 'B7 lộ dữ liệu' in r[1] and 'Chạy lại riêng: ' in r[1] and 'tan_cong.py' in r[1] and g('rev-parse', 'main') == m and ban() == m1 and not nghi and not [x for x in mang['goi'] if 'scp' in x], r[1])
r = len_('--tiep'); kt('gọi tiếp khi chưa sửa: chỉ chạy lại bộ hỏng, vẫn dừng', r[0] == 1 and 'tan_cong.py' in doc(DEM) and 'bao_mat.py' not in doc(DEM), doc(DEM) + r[1])
viec('ba', 'loi/a.py', 'x9 = "HONG"\n', 'x9 = 90\n'); mang['rot'] = [[r'^scp /tmp/ma-', 'day', 1]]; r = len_('--tiep')
kt('sửa xong, cây đổi: mọi bộ chạy lại từ đầu', len(doc(DEM).splitlines()) == 6, doc(DEM))
kt('lỗi chép không phải do mạng: dừng ngay, không thử lại', r[0] == 1 and 'No space left' in r[1] and not nghi and ban() == m1, r[1])

# ---------- Đứt mạng đúng lúc chuyển bản ----------
mang['rot'] = [[r' bat ', 'sau', 1], [r' xem ', 'truoc', 99]]; n = dem('so-lan-chay'); r = len_('--tiep')
kt('đứt mạng sau khi máy chủ đã nhận lệnh: dừng, dặn gọi --tiep, chưa ghi lịch sử, chưa gắn nhãn', r[0] == 1 and '--tiep' in r[1] and 'thử 5 lần' in r[1] and '3.14' not in lich_su() and not g('tag', '-l', 'v3.14'), r[1])
for _ in range(100):
    if [1 for g_, _, f_ in os.walk(os.path.join(M, 'var/lib/crm-len')) if 'pid' in f_ and 'ma.txt' not in f_]: time.sleep(.3)
    else: break
kt('máy chủ vẫn tự làm trọn dù mất mạng', ban() == g('rev-parse', 'main') != m1 and dem('so-lan-chay') == n + 1, ban())
mang['rot'] = []; r = len_('ba', *du('3.14')); kt('gọi như lần mới khi chưa rõ kết quả: bị chặn', r[0] == 1 and 'chưa rõ máy chủ' in r[1], r[1])
r = len_('--tiep'); m2 = ban(); kt('--tiep: hỏi máy chủ, thấy đã lên, không chuyển lần hai, ghi lịch sử', r[0] == 0 and dem('so-lan-chay') == n + 1 and '**3.14 (đang chạy)**' in lich_su() and not doc(DEM) and xa('v3.14^{commit}') == m2, r[1])

# ---------- Bản mới không chạy được ----------
viec('tu', 'loi/b.py', 'x1 = 1\n', 'x1 = "CHETNGAY"\n'); r = len_('tu', *du('3.15'))
kt('bản mới không mở được: máy chủ tự về bản cũ, công cụ báo rõ, không ghi lịch sử, không gắn nhãn', r[0] == 1 and ban() == m2 and not g('tag', '-l', 'v3.15') and 'vẫn chạy' in r[1] and '3.15' not in lich_su() and doc(os.path.join(M, 'dv')).strip() == 'active', r[1])
viec('tu', 'loi/b.py', 'x1 = "CHETNGAY"\n', 'x1 = 11\n'); w(os.path.join(M, 'dem-hong'), ''); r = len_('--tiep'); os.remove(os.path.join(M, 'dem-hong'))
kt('lệnh hỏng nằm trong hàm lúc dịch vụ đang tắt: vẫn mở lại bản cũ, không nằm im', r[0] == 1 and ban() == m2 and doc(os.path.join(M, 'dv')).strip() == 'active', r[1])
r = len_('--tiep'); m3 = ban(); kt('sửa xong gọi tiếp: lượt mới, lên được', r[0] == 0 and m3 != m2 and '**3.15 (đang chạy)**' in lich_su(), r[1])

# ---------- Phần lạ, bớt phép, gói lệch ----------
viec('nam', 'loi/b.py', 'x3 = 3\n', 'x3 = 33\n'); g('merge', '--no-edit', 'viec/nam'); viec('sau', 'loi/b.py', 'x20 = 20\n', 'x20 = 2020\n'); r = len_('sau', *du('3.16'))
kt('bản chính có phần chưa lên không nêu tên: dừng, liệt kê, đòi mã', r[0] == 1 and 'nam sửa loi/b.py' in r[1] and '--ma ' + g('rev-parse', 'main')[:8] in r[1], r[1])
kt('mỗi việc chỉ nhận phần làm ngay trên nhánh của nó, kể cả khi đã gộp', [[g('log', '-1', '--format=%s', x) for x in PH.ph_len.lam_o_viec(t)] for t in ('nam', 'sau')] == [['nam sửa loi/b.py'], ['sau sửa loi/b.py']], [PH.ph_len.lam_o_viec(t) for t in ('nam', 'sau')])
os.environ['LAM_BAN_GOI'] = '1'; r = len_('sau', *du('3.16', '--ma', g('rev-parse', 'main')[:8])); del os.environ['LAM_BAN_GOI']
kt('bài kiểm lỡ ghi vào mã, gói lệch với cây git: dừng', r[0] == 1 and 'gói khác mã' in r[1] and 'loi/b.py' in r[1] and ban() == m3, r[1])
p = os.path.join(NOI('sau'), 'ban-cat/ra-soat/bao_mat.py'); w(p, doc(p).replace('58', '40')); g('commit', '-qam', 'bớt phép', o=NOI('sau')); r = len_('--tiep')
kt('bộ bảo mật bị bớt phép: dừng', r[0] == 1 and 'bớt phép' in r[1] and '40 phép, phải từ 58' in r[1], r[1])

# ---------- Quay lại ----------
n = dem('so-lan-dung'); r = len_('--quay-lai'); kt('--quay-lai chỉ in: nói bản nào về bản nào, dữ liệu không lùi, không làm gì', r[0] == 0 and 'Đang chạy 3.15' in r[1] and 'Sẽ về 3.14' in r[1] and 'KHÔNG lùi' in r[1] and '--that' in r[1] and ban() == m3 and dem('so-lan-dung') == n, r[1])
w(os.path.join(M, 'var/lib/crm-hai-phong/du_an/msmile/du_an.json'), '{"sua-sau-khi-len": 1}'); mang['rot'] = [[r' bat ', 'truoc', 2]]; r = len_('--quay-lai', '--that')
kt('--quay-lai --that: về bản trước, khai báo sửa sau khi lên còn nguyên, ghi lịch sử', r[0] == 0 and ban() == m2 and 'sua-sau-khi-len' in doc(os.path.join(M, 'var/lib/crm-hai-phong/du_an/msmile/du_an.json')) and '**3.14 (đang chạy)**' in lich_su() and '3.15 (đã quay lại)' in lich_su() and 'đã quay lại bản 3.14' in lich_su(), r[1] + lich_su())
r = len_('--quay-lai'); kt('gọi lần nữa: báo là trở lại bản mới hơn', r[0] == 0 and 'MỚI hơn' in r[1], r[1])
w(os.path.join(M, 'opt/crm-hai-phong.truoc/loi/b.py'), 'CHETNGAY'); r = len_('--quay-lai', '--that'); kt('bản cất không chạy được: trở về bản đang dùng', r[0] == 1 and ban() == m2 and doc(os.path.join(M, 'dv')).strip() == 'active', r[1])

# ---------- Bước cuối hỏng sau khi bản mới đã sống (lỗi thật khi lên 3.74) ----------
MA = lambda: g('rev-parse', 'main')[:8]; viec('bay', 'loi/b.py', 'x12 = 12\n', 'x12 = 1212\n'); w(os.path.join(M, 'sao-hong'), ''); w(os.path.join(M, 'du-an-cham'), ''); n = dem('khach-mo'); r = len_('bay', *du('3.16', '--ma', MA())); os.remove(os.path.join(M, 'sao-hong')); os.remove(os.path.join(M, 'du-an-cham')); m4 = ban()
kt('sao lưu sau khi lên hỏng: vẫn mở lại khách thuê, vẫn ghi lịch sử', r[0] == 0 and m4 != m2 and dem('khach-mo') == n + 1 and '**3.16 (đang chạy)**' in lich_su(), r[1])
kt('và báo to ở cuối, không báo chưa lên', 'ĐÃ LÊN, bước cuối có cảnh báo' in r[1] and 'SAO LUU SAU KHI LEN HONG' in r[1].split('KẾT QUẢ')[-1] and 'CHƯA' not in r[1].split('KẾT QUẢ')[-1], r[1])
kt('có dự án mở mãi chưa xong: báo to, vẫn làm hết các bước sau', 'VAN CO DU AN CHUA MO' in r[1].split('KẾT QUẢ')[-1] and dem('khach-mo') == n + 1, r[1])
viec('tam', 'loi/b.py', 'x13 = 13\n', 'x13 = 1313\n'); viec('tam', 'ban-cat/len.sh', '\nexit 0\n', '\nexit 1\n'); n = dem('so-lan-chay'); g('push', '-q', 'origin', 'viec/tam'); g('tag', 'v3.17', goc, o=XA); r = len_('tam', *du('3.17', '--ma', MA())); m5 = ban()
kt('GitHub đã có nhãn cùng tên ở mã khác: không đè, chỉ nhắc, vẫn là đã lên', r[0] == 0 and xa('v3.17') == goc and 'ĐÃ LÊN CRM bản 3.17' in r[1] and 'Giữ nguyên nhãn cũ' in r[1] and 'CHƯA xong, xem dòng LƯU Ý' in r[1] and not xa('viec/tam'), r[1])
kt('kịch bản trả mã 1 nhưng máy chủ đã ở bản mới: nhận là đã lên, có cảnh báo, ghi lịch sử, không chuyển lần hai', r[0] == 0 and m5 not in (m4, m2) and dem('so-lan-chay') == n + 1 and '**3.17 (đang chạy)**' in lich_su() and 'khach-crm mo-lai' in r[1].split('KẾT QUẢ')[-1], r[1])
kt('mọi dự án mở đủ thì ghi mất mấy giây, không cảnh báo thừa', 'moi du an da mo sau' in r[1] and 'CHUA MO, xem' not in r[1], r[1])
dich = doc(os.path.join(M, 'luc-dich')).split(); kt('dịch sẵn mã khi bản cũ còn chạy, dịch hỏng vẫn lên được', len(dich) >= 3 and set(dich) == {'active'}, dich)
n = dem('khach-mo'); nh_ = g('for-each-ref', 'refs/tags', o=XA); r = len_('--quay-lai', '--that'); kt('quay lại không đụng nhãn nào', nh_ != '' and g('for-each-ref', 'refs/tags', o=XA) == nh_, nh_); kt('quay lại cũng mở lại khách thuê', r[0] == 0 and ban() == m4 and dem('khach-mo') == n + 1, r[1])

# ---------- Chương trình sao lưu thật, tar giả trả mã 1 và mã 2 ----------
SL, KHO = os.path.join(T, 'sao-luu-that'), os.path.join(M, 'var/backups/crm-hai-phong'); w(SL, doi(doc(os.path.join(H, 'sao-luu/sao-luu-crm')))); w(os.path.join(M, 'var/lib/crm-hai-phong/du_an/msmile/__pycache__/m.pyc'), 'x')
GOI = lambda: os.path.join(KHO, time.strftime('crm-%Y-%m-%d.tgz'))
def sao(*ma):
    w(os.path.join(M, 'tar-ma'), ''.join(f'{x}\n' for x in ma)); w(GOI(), 'goi-cu'); k, o = ssh(f'bash {msys(SL)}'); d = open(GOI(), 'rb').read(); ten = ssh(f'/usr/bin/tar -tzf {msys(GOI())}')[1] if d != b'goi-cu' else ''
    return k, o, ten, len(doc(os.path.join(M, 'tar-ma')).split())
r = sao(); kt('sao lưu thường: đủ khai báo và mã dự án, không mang __pycache__', r[0] == 0 and 'du_an/msmile/du_an.json' in r[2] and 'du_an/msmile/m.py' in r[2] and '__pycache__' not in r[2] and 'CANH BAO' not in r[1], r)
r = sao(1); kt('tar mã 1 một lần: tự làm lại, được thì coi như thường', r[0] == 0 and r[3] == 0 and 'du_an/msmile/m.py' in r[2] and 'CANH BAO' not in r[1], r)
r = sao(1, 1, 0); kt('tar mã 1 cả hai lần: giữ gói, cảnh báo, không báo hỏng, không thử mãi', r[0] == 0 and r[3] == 1 and 'CANH BAO' in r[1] and 'du_an/msmile/m.py' in r[2], r)
r = sao(2, 0); kt('tar mã 2: hỏng ngay, không thử lại, gói cũ còn nguyên', r[0] == 2 and r[3] == 1 and 'SAO LUU HONG' in r[1] and not r[2], r)
r = sao(1, 2); kt('lần thử lại ra mã 2: vẫn là hỏng, gói cũ còn nguyên', r[0] == 2 and 'SAO LUU HONG' in r[1] and not r[2], r); w(os.path.join(M, 'tar-ma'), '')

# ---------- Sổ, nhật ký, lệnh cũ, len.cmd ----------
K = chay_kiem.Kq; tep = os.path.join(T, 'k', 'a' * 40 + '-' + 'b' * 12 + '.json'); os.makedirs(os.path.dirname(tep)); s1 = ph_so.So(tep); s1.ghi(K('x', True, 1, 1, 7, 'Đạt 7')); kt('sổ nhớ bộ đã đạt', ph_so.So(tep).dat('x'))
d = json.loads(doc(tep)); d['muc']['y'] = dict(d['muc']['x']); w(tep, json.dumps(d)); kt('sửa tay sổ: cả sổ bị bỏ', not ph_so.So(tep).dat('y') and not ph_so.So(tep).dat('x'))
s1.ghi(K('x', True, 1, 1, 7, 'Đạt 7')); t2 = tep.replace('a' * 40, 'c' * 40); shutil.copy(tep, t2); kt('chép sổ sang cây khác: bị bỏ', ph_so.So(tep).dat('x') and not ph_so.So(t2).dat('x'))
nk = os.path.join(T, 'nk'); os.makedirs(nk); [w(os.path.join(nk, f'2026-01-{i:02d}_000000.log'), '') for i in range(1, 32)]; k = ph_so.NhatKy(nk, io.StringIO()); k.noi('mat_khau="abc123" token: xyz789 còn lại'); k.f.close()
kt('nhật ký giữ 30 lần gần nhất, che bí mật', len(os.listdir(nk)) == 30 and 'abc123' not in doc(k.tep) and 'xyz789' not in doc(k.tep) and 'còn lại' in doc(k.tep), doc(k.tep))
ra = io.StringIO(); k = ph_so.NhatKy(nk, ra); k.noi('ssh: connect to host 203.0.113.7 port 22; root@203.0.113.7:/tmp; -i C:\\Users\\X\\.ssh\\khoa_thu; http://127.0.0.1:8850; Python 3.14.4; mat_khau=abc123'); k.f.close(); x = ra.getvalue()
kt('màn hình và nhật ký không hiện địa chỉ máy chủ, tệp khóa, mật khẩu', not re.search('203\\.0|khoa_thu|abc123', x + doc(k.tep)) and '127.0.0.1:8850' in x and '3.14.4' in x and 'máy chủ' in x, x)
r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(BC, 'viec.py'), 'gop'], cwd=C, capture_output=True, text=True, encoding='utf-8'); kt('viec.py gop dừng: mã thoát 1, có dòng KẾT QUẢ', r.returncode == 1 and 'KẾT QUẢ: DỪNG' in r.stdout, r)
shutil.copy(os.path.join(H, '..', 'len.cmd'), C); r = subprocess.run(['powershell', '-NoProfile', '-Command', f"cd '{C}'; .\\len.cmd mot --so 3.99 --tom 'câu có dấu' --ghi '{GHI_F}' --duyet ' '; exit $LASTEXITCODE"], capture_output=True, text=True, encoding='utf-8', errors='replace')
kt('gõ .\\len.cmd trong PowerShell: nhận chữ có dấu, trả đúng mã thoát', r.returncode == 1 and 'thiếu lời duyệt' in r.stdout and 'câu có dấu' in doc(sorted([os.path.join(BC, 'nhat-ky', f) for f in os.listdir(os.path.join(BC, 'nhat-ky'))], key=os.path.getmtime)[-1]), r)
# ---------- Soi gói: chỉ tệp kết quả thử tấn công của chính lượt kiểm được khác git ----------
os.makedirs(os.path.join(BC, 'ra-soat'), exist_ok=True); shutil.copy(os.path.join(H, 'ra-soat', 'ket_qua.py'), os.path.join(BC, 'ra-soat'))
SG = os.path.join(T, 'soi-goi'); SO_T = ph_len.SO_THU; w(os.path.join(C, SO_T), '{"cu": 1}\n'); g('add', SO_T); g('commit', '-qm', 'so thu cu')
def soi(chu, them=()):
    shutil.rmtree(SG, ignore_errors=True); ma = g('rev-parse', 'HEAD')
    for f in g('ls-tree', '-r', '--name-only', ma, '--', 'chay.py', 'loi', 'trung_tam', 'du_an').splitlines(): w(os.path.join(SG, f), g('show', f'{ma}:{f}') and subprocess.run([GIT, '-C', C, 'show', f'{ma}:{f}'], capture_output=True).stdout.decode())
    if chu is not None: w(os.path.join(SG, SO_T), chu)
    for f in them: w(os.path.join(SG, f), 'la')
    with tarfile.open(SG + '.tgz', 'w:gz') as t_: [t_.add(os.path.join(SG, x), x) for x in os.listdir(SG)]
    return ph_len.soi_goi(SG + '.tgz', ma)
import tarfile; sys.path.insert(0, os.path.join(BC, 'ra-soat')); import ket_qua as KQT; sys.path.pop(0)
def thu(n1, n2, hong=0): KQT.luu('bao_mat', C, [(i >= hong, 'A', f'phep {i}', '') for i in range(n1)]); KQT.luu('tan_cong', C, [(True, 'A', f'do {i}', '') for i in range(n2)]); return KQT._chu(KQT.gop())
s0 = thu(58, 21); kt('soi gói: số thử tấn công mới của lượt kiểm, hoặc bản trong git, đều qua', soi(s0) == [] and soi(None) == [], (soi(s0), soi(None)))
kt('soi gói: tệp số liệu bị sửa một chữ thì dừng', soi(s0.replace('hep 3"', 'hep x"')) == [SO_T])
kt('soi gói: tệp mã khác git thì vẫn dừng, kể cả khi số thử tấn công đúng', soi(s0, ['loi/a.py']) == ['loi/a.py'] and soi(s0, ['loi/la.py']) == ['loi/la.py'])
kt('soi gói: có phép lọt thì dừng', soi(thu(58, 21, 1)) == [SO_T]); kt('soi gói: thiếu phép thì dừng', soi(thu(57, 21)) == [SO_T])
# ---------- Tệp khai Kinh doanh cho Vinalift, gọi đúng như len.sh: tham số là thư mục msmile ----------
DA = os.path.join(T, 'du_an_vl'); w(os.path.join(DA, 'msmile', 'du_an.json'), '{"ma": "msmile"}'); w(os.path.join(DA, 'vinalift', 'du_an.json'), '{"ma": "vinalift", "ten": "V"}')
goi_cua = [x for x in doc(os.path.join(H, 'len.sh')).splitlines() if 'cau-hinh-$T.py' in x and 'python3' in x]
khai = lambda: subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(H, 'cau-hinh-vinalift-kd.py'), os.path.join(DA, 'msmile')], capture_output=True, text=True, encoding='utf-8')
r = khai(); d1 = doc(os.path.join(DA, 'vinalift', 'du_an.json')); r2 = khai(); d = json.loads(d1)
kt('tệp khai Vinalift chạy đúng với cách len.sh gọi, chạy lần hai không đổi, không đụng Msmile', '$G/du_an/msmile' in goi_cua[0] and r.returncode == r2.returncode == 0 and set(d['vai_tro']) == {'kinh_doanh', 'truong_kd'} and len(d['quyen'][0][1]) == 4 and d['ten'] == 'V'
   and doc(os.path.join(DA, 'vinalift', 'du_an.json')) == d1 and doc(os.path.join(DA, 'msmile', 'du_an.json')) == '{"ma": "msmile"}', (goi_cua, r, r2))
kt('không sót thư mục tạm, không sót lượt dở', 'tam-' not in g('worktree', 'list'), g('worktree', 'list'))
if '--in' in sys.argv: print(THU, '\n', '=' * 80, '\n', THAT)
