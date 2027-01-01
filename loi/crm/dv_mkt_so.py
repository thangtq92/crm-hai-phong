"""Số đo marketing của dự án Dịch vụ cho màn Phòng Marketing và Phòng Media ở Trung tâm (GET /noi-bo/dv/marketing). Chỉ đọc, chỉ trả số đếm: không tên bài, không yêu cầu, không tên người.
Vai của đội là skill ở Trợ lý chuyên môn có mã bắt đầu bằng một trong TIEN; nạp vai bằng Nhập gói trong dự án."""
from . import dv_bai, dv_kpi, dv_tc_cong, dv_tc_mo, media
from .core import bay_gio, cong_ngay, hom_nay, one, rows

TIEN = ('mkt-', 'media-', 'qc-')
CHO_LAU = 1  # bài chờ duyệt quá từng này ngày thì báo


def vai(db):
    """{mã skill: {ten, ban, bat, dang, cho, hong, dat7, cuoi, lan, dat1, lai}}. dang gồm cả lượt chờ người dán kết quả; hong tính 7 ngày gần nhất.
    lan: lượt đã duyệt đạt hoặc đã bị trả lại, dat1: đạt ngay vòng một, lai: số lần bị trả. Không tính lượt mẫu."""
    tu = cong_ngay(hom_nay(), -6)
    return {r.pop('ma'): r for r in rows(db.execute(f"""SELECT s.ma,s.ten,s.ban,s.bat,COALESCE(SUM(l.tt IN('cho_ai','dang')),0) dang,COALESCE(SUM(l.tt='cho_duyet'),0) cho,COALESCE(SUM(l.tt='hong' AND l.updated>=?),0) hong,
        COALESCE(SUM(l.tt='dat' AND l.xong>=?),0) dat7,COALESCE(MAX(l.updated),'') cuoi,
        COALESCE(SUM(l.mau=0 AND (l.tt='dat' OR l.vong>1)),0) lan,COALESCE(SUM(l.mau=0 AND l.tt='dat' AND l.vong=1),0) dat1,COALESCE(SUM(CASE WHEN l.mau=0 THEN l.vong-1 ELSE 0 END),0) lai FROM dv_tc_skill s LEFT JOIN dv_tc_luot l ON l.skill_id=s.id WHERE {' OR '.join(['s.ma>=? AND s.ma<?'] * len(TIEN))} GROUP BY s.id ORDER BY s.ma""", (tu, tu, *(x for t in TIEN for x in (t, t[:-1] + '.')))))}


def video(db):
    """{buoc: [số video theo media.BUOC], cho_chi: lệnh chờ duyệt chi, tre: video quá hạn đăng, do7: video có số trong 7 ngày}"""
    buoc, nay = [0] * len(media.BUOC), hom_nay()
    for b, n in db.execute('SELECT buoc,COUNT(*) FROM md_bai WHERE bo=0 AND mau=0 GROUP BY buoc'):
        buoc[b] = n
    return {'buoc': buoc, 'cho_chi': db.execute("SELECT COUNT(*) FROM md_lenh l JOIN md_bai b ON b.id=l.bai_id WHERE l.tt='cho_duyet_chi' AND b.bo=0 AND b.mau=0").fetchone()[0],
            'tre': db.execute("SELECT COUNT(*) FROM md_bai WHERE bo=0 AND mau=0 AND buoc<? AND han<>'' AND han<?", (media.DANG, nay)).fetchone()[0],
            'do7': db.execute('SELECT COUNT(DISTINCT k.bai_id) FROM md_kq k JOIN md_bai b ON b.id=k.bai_id WHERE k.so_luc>=? AND b.bo=0 AND b.mau=0', (cong_ngay(nay, -6),)).fetchone()[0]}


def so(db, b=None, q=None):
    """-> {vai, video, cd: [số chiến dịch theo bước], bai: [số bài theo bước], tre, cho_lau, dang7, kpi: {co, dat}, cong: có cổng AI tự chạy nào sẵn sàng, ctx: số tệp bối cảnh}"""
    nay, cd, bai = hom_nay(), [0] * 4, [0] * len(dv_bai.TT)
    for t, n in db.execute('SELECT tt,COUNT(*) FROM dv_cd WHERE bo=0 GROUP BY tt'):
        cd[t] = n
    for t, n in db.execute('SELECT tt,COUNT(*) FROM dv_bai WHERE bo=0 GROUP BY tt'):
        bai[t] = n
    r = one(db.execute(f"""SELECT COALESCE(SUM(tt<{dv_bai.DANG} AND ngay<>'' AND ngay<?),0) tre,COALESCE(SUM(tt={dv_bai.CHO} AND gui_luc<>'' AND gui_luc<?),0) cho_lau,
        COALESCE(SUM(tt={dv_bai.DANG} AND dang_ngay>=?),0) dang7 FROM dv_bai WHERE bo=0""", (nay, cong_ngay(nay, -CHO_LAU) + bay_gio()[10:], cong_ngay(nay, -6))))
    kpi = [k['muc_do'] for k in dv_kpi.thang(db, nay[:7], nay) if k['muc_do'] != 'xam']
    return r | {'vai': vai(db), 'video': video(db), 'cd': cd, 'bai': bai, 'kpi': {'co': len(kpi), 'dat': kpi.count('la')}, 'cong': any(c['san'] for c in dv_tc_cong.ds(db) if c['ma'] in dv_tc_cong.API) or not dv_tc_mo.ly_do(db), 'ctx': db.execute('SELECT COUNT(*) FROM dv_tc_ctx').fetchone()[0]}
