"""Mặc định: giao hạng mục Kế hoạch cho nhân sự AI bị tắt. Đã nối AI, kho còn sẵn việc trong hàng thì vẫn không gọi AI lần nào. Chủ dự án chưa duyệt tốn tiền, 02/01/2027."""
from kiem.dich_vu import sua_khai
from kiem.dv_tc import dung, goi
from kiem.tc_gia import KHOA


def kiem(t):
    ok, ql, g = t.ok, t.ql, dung(t)
    try:
        ql.post('dv/tc/goi/nhap', goi=goi())
        ok('nối Claude', ql.post('dv/tc/cong', ma='claude', khoa=KHOA['claude'], mat_khau=t.mk)[0] == 200)
        dau = len(g.nhan)
        i = ql.post('dv/hm', ten='Viết lại trang chủ', khach_duyet=False)[1]['id']
        truoc = t.sql('SELECT han,uu,ai,lam_ngoai FROM dv_hm WHERE id=?', i)
        r = [ql.post('dv/ai', ids=[i], ai=a) for a in ('tu', 'mkt-bien-tap')] + [ql.post('dv/hm/loat', ids=[i], dat={'ai': 'tu', 'uu': 2})]
        ok('giao cho AI: từ chối, nói rõ đang tắt vì tốn tiền', all(m == 409 and 'đang tắt' in d['loi'] for m, d in r), r)
        h = t.sql('SELECT ten,updated FROM dv_hm WHERE id=?', i)
        r = ql.post('dv/hm', id=i, ten='Tên đổi kèm giao AI', ai='mkt-bien-tap')
        ok('sửa phiếu kèm giao cho AI: từ chối, phiếu không đổi', r[0] == 409 and 'đang tắt' in r[1]['loi'] and t.sql('SELECT ten,updated FROM dv_hm WHERE id=?', i) == h, r)
        ok('bị từ chối thì hạng mục không đổi gì', t.sql('SELECT han,uu,ai,lam_ngoai FROM dv_hm WHERE id=?', i) == truoc and not t.sql('SELECT 1 FROM dv_ai'))
        t.sql("UPDATE dv_hm SET ai='mkt-bien-tap',lam_ngoai='AI' WHERE id=?", i)
        t.sql("INSERT INTO dv_ai(hm_id,ai,tt,created) VALUES(?,'mkt-bien-tap','hong','2027-01-01T00:00:00')", i)
        r = ql.post('dv/ai/viec', id=i, viec='lai')
        ok('kho có sẵn việc đang dừng: không cho chạy lại', r[0] == 409 and 'đang tắt' in r[1]['loi'], r)
        from crm import dv_ai_nhip, core  # nhịp nền chạy trong tiến trình này, mặc định cũng tắt
        t.sql("UPDATE dv_ai SET tt='hang' WHERE hm_id=?", i)
        db = core.mo_db(t.db_path)
        dv_ai_nhip.nhip(db)
        db.commit()
        db.close()
        ok('nhịp nền: việc trong hàng đứng yên, không mở lượt nào', t.sql('SELECT tt,luot_id FROM dv_ai WHERE hm_id=?', i) == [('hang', None)] and not t.sql('SELECT 1 FROM dv_tc_luot'))
        ok('bấm Dừng vẫn lấy việc về được', ql.post('dv/ai/viec', id=i, viec='dung')[0] == 200 and t.sql('SELECT ai FROM dv_hm WHERE id=?', i) == [('',)])
        from crm import dv_tc_chay  # lượt dở từ trước, bước làm đang chờ cổng API: tiếp tục cũng không được gọi AI
        db = core.mo_db(t.db_path)
        sk, ban = db.execute('SELECT id,ban FROM dv_tc_skill LIMIT 1').fetchone()
        db.execute("INSERT INTO dv_tc_luot(id,skill_id,skill_ban,de,cong_lam,cong_kiem,tt,created,updated) VALUES(99,?,?,'Bài','claude','claude','dang','2027-01-01','2027-01-01')", (sk, ban))
        db.execute("INSERT INTO dv_tc_buoc(luot_id,vong,k,cong) VALUES(99,1,'lam','claude')")
        db.execute("INSERT INTO dv_ai(hm_id,ai,tt,luot_id,created) VALUES(?,'mkt-bien-tap','dang',99,'2027-01-01')", (i,))
        dv_tc_chay.tiep(db, 99, 'luon')
        db.commit()
        db.close()
        ok('lượt dở từ trước: bước tới lượt vẫn chờ, không mở', t.sql('SELECT tt FROM dv_tc_buoc WHERE luot_id=99') == [('cho',)])
        ok('không gọi AI lần nào', len(g.nhan) == dau, g.nhan[dau:])
        ok('màn không nhận cờ bật nên không hiện ô chọn nhân sự AI', 'ai_ke_hoach' not in ql.get('meta')[1]['du_an'])
        ok('giao cho người trong dự án vẫn chạy', ql.post('dv/hm/loat', ids=[i], dat={'lam_id': t.id1})[0] == 200)
    finally:
        g.tat()


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
