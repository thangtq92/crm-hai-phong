"""Kiểm nhân sự AI đọc ý tin nhắn: câu hỏi không thành việc dù trò chuyện bật hay tắt, lời giao viết dạng hỏi vẫn là việc, chưa rõ thì trả lời kèm cách giao việc; hết mức tiền thì câu nào cũng nói hết mức.
Máy AI là máy giả trên máy này, không gọi thật. Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_y_kiem.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nv_ai_noi_khung import A, GOI, KIEU, dung  # noqa: E402
from ns_chung import May  # noqa: E402

from trung_tam import nen, nv_ai_khoa as K, nv_ai_nghe as NG, nv_ai_noi as NOI, nv_ai_y as Y  # noqa: E402

HOI_MAU = '''Bài viết dài quá thì rút ngắn thế nào?
Bài viết dài quá thì rút ngắn thế nào? (500)
Viết bài dài bao nhiêu chữ thì vừa?
Dựng video ngắn có khó không?
Bạn viết bài được không?
Nên đăng bài lúc mấy giờ
Làm video mất bao lâu?
Sửa ảnh bìa ở đâu vậy bạn?
Viết tiêu đề thế nào cho hút?
Đăng mỗi ngày mấy bài thì đủ?
Chạy quảng cáo Facebook nên bắt đầu từ đâu
SEO là gì?
Reels với shorts khác nhau chỗ nào
Ảnh bìa dùng màu nào cho nổi?
Bạn làm được những gì?
Thiết kế banner cần những gì?
Cho em hỏi CTR thấp thì sửa gì trước
Kịch bản video có cần mở đầu bằng câu hỏi không?
Bài tuần trước ít người xem là do đâu nhỉ?
Gửi bài cho ai duyệt vậy?
Tạo nhóm quảng cáo mới có tốn thêm tiền không?
Đang có bao nhiêu bài chờ duyệt?
Hãy giải thích SEO là gì
Tốt nhất nên đăng lúc nào?
Viết bài mà không có ảnh thì có sao không?
Em viết bài có cần gửi chị xem trước không?
viet bai dai bao nhieu chu thi vua
Thêm hashtag có giúp bài lên top không?
Lập kế hoạch tháng thì bắt đầu từ đâu?
Vì sao viết giúp khách lời chào lại khó?
Dùng ảnh thật hay ảnh vẽ thì tốt hơn?
Về bài hôm qua, bạn thấy sao?
Mỗi ngày nên đăng mấy bài
Khách hàng thường hỏi gì khi mua phần mềm
Bạn có biết làm video không?
Đăng lúc 8h hay 20h?
Chia nhỏ bài dài ra có tốt hơn không?
Một bài viết chuẩn có mấy phần?
Viết bài làm sao cho hút?
Viết bài thế nào để trả lời câu hỏi của khách?
Làm video có cần trả lời câu hỏi của khách không?'''.split('\n')
GIAO_MAU = '''Viết giúp tôi bài về kho được không?
Dựng video giới thiệu kho nhé
Viết bài về quản lý kho
Hãy viết bài về quản lý kho
Nhờ bạn sửa tiêu đề bài hôm qua cho ngắn lại
Bạn viết giúp mình ba bài về sản xuất trước thứ Sáu nhé
Tôi cần ba bài về kho cho tuần sau
Lập kế hoạch nội dung tháng 2
Bạn có thể viết giúp tôi bài về kho không?
Viết bài về vì sao cần quản lý kho
Thiết kế banner khai trương, màu thế nào cũng được
Em dựng video 30 giây giới thiệu phần mềm đi
Làm giúp anh kịch bản quay kho
Banner trang chủ sửa giúp tôi nhé
soan giup toi bai dang chieu nay
Lên lịch đăng bài tuần sau
Ok bạn viết giúp nhé, bài về kho
Bổ sung giúp từ khóa cho bài máy may
Viết bài "Quản lý kho là gì" cho trang web
Chạy quảng cáo cho bài mới từ ngày mai nhé
Giúp tôi viết bài giới thiệu tính năng báo cáo
Cần gấp một video giới thiệu sản phẩm
Cắt video hôm qua còn 30 giây
Gửi giúp tôi bản nháp bài kho chiều nay được không ạ?
Tôi muốn bạn viết lại đoạn mở đầu
Viết lại bài kho từ đầu
Viết bài 500 chữ giới thiệu kho
Viết bài giới thiệu kho, khoảng 500 chữ
viet bai 500 chu
Đăng bài này lên trang nhà
Vẽ ảnh bìa cho bài quản lý kho
Thêm đánh giá 5 sao vào cuối bài
Viết bài cho máy may công nghiệp
Nhờ em tìm giúp mười từ khóa về kho
Tạo ba tiêu đề cho bài kho nhé bạn
Chuẩn bị kịch bản quay ngày mai
Viết bài tại sao nên dùng phần mềm kho
Viết bài vì sao shop nhỏ vẫn cần quản lý kho
Viết bài giải thích tồn kho là gì
Làm giúp anh video 30 giây giới thiệu kho
Làm giúp em bài về kho
Làm giấy mời họp
Viết giúp tôi bài về kho ạ'''.split('\n')
CHUA_RO_MAU = '''Viết bài về kho được không?
Gợi ý kịch bản video ngắn về bán hàng
Bài về kho đang sai chính tả
Viết bài về kho dài bao nhiêu chữ?
Dựng video giới thiệu kho được chứ?
Khách khen bài hôm qua lắm
Đừng đăng bài đó nữa
Viết bài giải thích có phần mềm thì không lo mất hàng
Nên đăng 2 bài mỗi ngày
Viết bài tại sao lâu thế?
Viết bài về kho: bao nhiêu chữ là vừa?
Dựng video: bao nhiêu giây thì vừa?
Dựng video trả lời câu hỏi khách có nên dùng CRM không?
Viết bài: Làm sao để quản lý kho hiệu quả?
Viết bài: có nên chèn giá không?'''.split('\n')
# Hỏi về chính việc viết, dựng: trả lời, không bao giờ tự thành việc
KHONG_GIAO = '''Viết bài giải thích sản phẩm mất bao lâu
Làm video trả lời câu hỏi khách thì mất bao lâu?
Dựng video hướng dẫn thường dài mấy phút
Làm kịch bản trả lời câu hỏi có khó không
Đăng video giải đáp thắc mắc vào lúc nào thì tốt
Làm video: tại sao toàn bị mờ vậy?
Dựng clip trả lời cho câu hỏi khách có tốn tiền không
Viết bài hướng dẫn khách thì nên xưng hô thế nào
Làm reels giải thích giá liệu có ai xem không
Làm video trả lời thắc mắc có cần người đọc lời không?
Viết bài giải thích kỹ quá khách có đọc hết không nhỉ
Viết bài: làm sao cho hay hơn?
Đăng bài: cách nào để nhiều người thấy hơn?
Viết bài tại sao lâu thế
Dựng video vì sao mất bao lâu
Duyệt bài này chưa em
Em ơi bài tuần này lên chưa nhé
Em làm video đó xong rồi hả
Viết bài mới à
Video này cần ba cảnh à
Cần mấy video cho một chiến dịch là đủ
Làm video này hết nhiều tiền lắm hả em
Viết bài dài hay ngắn thì tốt
Viết bài tại sao lâu
Viết bài tại sao lại tốn nhiều thời gian đến mức đó
Hãy viết bài ngắn: Tại sao hàng tồn lâu?'''.split('\n')
# Năm câu gặp lúc bấm thử: agent đòi thêm ô như lời giao việc
GAP = HOI_MAU[:5]
CACH = 'Muốn giao việc thì nhắc tên tôi'

with May(0) as m:
    k_ = dung(m)
    kt, c, q, a, ai, so, noi, dat, sach, bat_san = (k_[t] for t in 'kt c q a ai so noi dat sach bat_san'.split())

    # ---------- Đọc ý từng câu ----------
    for can, ds in (('hoi', HOI_MAU), ('giao', GIAO_MAU), ('chua_ro', CHUA_RO_MAU), ('tinh_hinh', ['tới đâu rồi?', 'Việc xong chưa', 'Đang làm gì đấy', 'tình hình thế nào'])):
        for s in ds:
            kt(f'{can}: {s}', Y.y_dinh(s) == can, Y.y_dinh(s))
    for s in KHONG_GIAO:
        kt(f'không thành việc: {s}', Y.y_dinh(s) in ('hoi', 'chua_ro'), Y.y_dinh(s))
    kt('câu mẫu chỉ cách giao việc của từng đội: chính máy đọc ra là giao việc', all(Y.y_dinh(s.split('ví dụ: ')[1]) == 'giao' for s in NG.CACH_GIAO.values()) and set(NG.CACH_GIAO) == {'cn', 'mkt', 'media', 'qc'})
    kt('chữ lạ, trống, rất dài: không lỗi, không thành việc', [Y.y_dinh(s) for s in ('', '???', '()', '\n\n', '🙂' * 50)] == ['chua_ro', 'hoi', 'chua_ro', 'chua_ro', 'chua_ro'] and Y.y_dinh('co ' * 3000) and Y.y_dinh('nen ' * 3000))

    # ---------- Trò chuyện đang tắt ----------
    dem = lambda: (so('SELECT COUNT(*) FROM yc_muc'), so("SELECT COUNT(*) FROM tc_tin WHERE khoa GLOB 'hoi:*' OR khoa GLOB 'ghi:*'"))  # noqa: E731
    d0 = dem()
    r = [noi(q, ai + s)[1] for s in GAP]
    kt('đang tắt: năm câu hỏi không thành việc, không bị đòi thêm ô, nói rõ đang tắt', dem() == d0 and all(len(x) == 1 and 'đang tắt' in x[0]['nd'] and 'không giữ việc nào' not in x[0]['nd'] and CACH in x[0]['nd'] for x in r), (dem(), r))
    _, r = noi(q, ai + 'Hãy viết bài về quản lý kho')
    kt('mở đầu bằng Hãy: là giao việc, không bị bỏ qua', r and dem() > d0, r)

    # ---------- Trò chuyện đang bật ----------
    bat_san()
    sach()
    KIEU['chu'] = 'Câu đáp của AI.'
    d0 = dem()
    r = [noi(a, ai + s)[1] for s in GAP]
    kt('đang bật: năm câu hỏi đều do AI trả lời, không thành việc, không kèm dòng giao việc', dem() == d0 and len(GOI) == 5 and all(x and x[0]['nd'] == 'Câu đáp của AI.' for x in r), (len(GOI), r))
    _, r = noi(a, ai + 'Viết bài về kho được không?')
    kt('chưa rõ hỏi hay giao: AI trả lời, thêm một dòng cách giao, không tự tạo việc', dem() == d0 and len(GOI) == 6 and r[0]['nd'].startswith('Câu đáp của AI.\n' + CACH), r)
    noi(a, ai + 'Viết giúp tôi bài về kho được không?')
    kt('lời nhờ viết dạng hỏi: thành việc, không hỏi AI', dem() > d0 and len(GOI) == 6, dem())
    i, _ = noi(a, 'Mở chuyện', .1)
    c.execute("UPDATE tc_tin SET tk_id=? WHERE id=?", (k_['AI']['mkt-bien-tap'], i))
    d0 = dem()
    _, r = noi(a, GAP[0], trich=i)
    kt('trả lời tin của agent mà không nhắc tên: câu hỏi không thành việc, được chỉ cách hỏi', dem() == d0 and len(GOI) == 6 and 'nhắc tên tôi kèm câu hỏi' in r[0]['nd'], r)

    # ---------- Hết mức tiền ----------
    sach()
    KIEU['chu'] = 'Câu đáp của AI.'
    _, vao, ra = K.MODEL['claude-sonnet-5-6']
    can = ((K.CAU_THUONG + K.THEM) * vao + K.RA * ra) / 1e6
    dat(tran=can)
    kt('mức còn vừa đủ một câu thường: màn ghi đang bật, và câu đó được trả lời thật', q.get(A)[1].get('het') is False and noi(q, ai + GAP[0])[1][0]['nd'] == 'Câu đáp của AI.' and len(GOI) == 1, (q.get(A)[1], GOI))
    kt('câu hỏi thường gửi đi không dài hơn mức dùng để báo hết', sum(len(x.encode()) for x in (GOI[0]['than']['system'], GOI[0]['than']['messages'][0]['content'])) <= K.CAU_THUONG, sum(len(x.encode()) for x in (GOI[0]['than']['system'], GOI[0]['than']['messages'][0]['content'])))
    t = q.get(A)[1]
    kt('còn tiền mà không đủ một câu: màn báo hết mức', t.get('het') is True and t['dung'] < t['tran'] and t['chay'] and t['bat'], t)
    r = [noi(u, ai + s)[1] for u, s in ((q, GAP[1]), (q, GAP[2]), (a, 'SEO là gì?'), (q, 'Viết bài về kho được không?'))]
    kt('hết mức: câu thứ nhất, thứ hai, thứ ba đều nói hết mức, không đáp "không giữ việc nào"', len(GOI) == 1 and all('hết mức tiền' in x[0]['nd'] and 'không giữ việc nào' not in x[0]['nd'] for x in r), r)
    kt('báo Chủ sắp hết mức đúng một lần', so("SELECT COUNT(*) FROM tb_tin WHERE khoa LIKE 'ai-noi:%' AND tai_khoan_id=1 AND khoa LIKE ?", f'%:{round(can * 1e6)}') == 1)
    _, r = noi(q, ai + 'tới đâu rồi?')
    kt('hết mức: hỏi tình hình vẫn đáp theo sổ', NOI.HET not in r[0]['nd'] and ('trong sổ' in r[0]['nd'] or 'đang giữ' in r[0]['nd']), r)
    q.post(A, {'viec': 'tat'})
    kt('đang tắt thì không ghi là hết mức', q.get(A)[1].get('het') is False)
    nen.nha()
    c.close()
