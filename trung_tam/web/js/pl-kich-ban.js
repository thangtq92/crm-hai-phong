'use strict';
/* Phòng phát triển hệ thống 5D, phần 2: kịch bản mô phỏng. Một yêu cầu mẫu đi hết năm bước, hai cổng duyệt và một vòng trả lại.
   Đây là việc mẫu để thấy cách đội phối hợp, không phải số thật; màn luôn ghi rõ "Mô phỏng".
   s: số giây, b: bước đang chạy (0 là chưa vào hoặc đã xong), c: cổng đang chờ, lam: {agent: [phòng đang ở, việc]}, loi: agent đang gặp lỗi. */
(() => {
  const PL = window.PL ||= {};
  PL.VIEC_MAU = 'Thêm nút tải bảng công việc ra Excel';
  PL.CANH = [
    { s: 6, b: 0, chu: 'Bạn giao việc', lam: { truong: ['truong', 'Đọc yêu cầu, chọn cỡ đội'], 'dieu-phoi': ['truong', 'Chia việc, tính cần mấy người'] } },
    { s: 11, b: 1, chu: 'Làm rõ yêu cầu', lam: { 'phan-tich-nghiep-vu': ['hieu', 'Tách từng ý, viết tiêu chí nghiệm thu'], 'trai-nghiem': ['hieu', 'Đi thử đường dùng của từng vai'], truong: ['truong', 'Theo dõi, giữ đúng yêu cầu gốc'] } },
    { s: 9, b: 2, chu: 'Bàn giao sang thiết kế', lam: { 'phan-tich-nghiep-vu': ['tke', 'Giao tiêu chí nghiệm thu'], 'kien-truc': ['tke', 'Nhận tiêu chí, soi phần đã có'], 'thiet-ke': ['tke', 'Nhận điểm nghẽn của từng vai'] } },
    { s: 11, b: 2, chu: 'Vẽ khung và mẫu màn', lam: { 'kien-truc': ['tke', 'Chốt đường gọi, quyền, chia tệp'], 'thiet-ke': ['tke', 'Vẽ nút, lúc chờ, lúc lỗi'] } },
    { s: 11, b: 2, c: 1, chu: 'Trình bạn duyệt hướng làm', lam: { truong: ['cong1', 'Trình một trang tóm tắt'], 'kien-truc': ['cong1', 'Giải thích khung hệ thống'], 'thiet-ke': ['cong1', 'Đưa mẫu màn'] } },
    { s: 12, b: 3, chu: 'Hai luồng viết cùng lúc', lam: { 'lap-trinh-may': ['xay', 'Viết đường tải tệp, kiểm quyền'], 'lap-trinh-man': ['xay', 'Dựng nút tải, báo tiến độ'], 'pho-xay-dung': ['xay', 'Giữ nhịp hai luồng, tránh chồng tệp'], truong: ['truong', 'Nhận yêu cầu tiếp theo'] } },
    { s: 9, b: 3, chu: 'Ghép hai phần', lam: { 'pho-xay-dung': ['xay', 'Ghép hai luồng, kiểm trước khi soát'], 'lap-trinh-may': ['xay', 'Chạy nhóm kiểm liên quan'], 'lap-trinh-man': ['xay', 'Viết bài hướng dẫn'] } },
    { s: 12, b: 4, chu: 'Ba người soát độc lập', lam: { 'kiem-thu': ['soat', 'Chạy đủ bộ kiểm, đối chiếu từng ý'], 'bao-mat': ['soat', 'Thử tải bảng của người khác'], 'trai-nghiem': ['soat', 'Dùng thử ở điện thoại, máy tính'], 'pho-chat-luong': ['truong', 'Chờ gom ba báo cáo'] } },
    { s: 11, b: 4, loi: 'lap-trinh-may', chu: 'Có lỗi, trả lại người viết', lam: { 'kiem-thu': ['xay', 'Trả lại: tệp dài mất dòng cuối'], 'lap-trinh-may': ['xay', 'Sửa lỗi, vòng 1 trong 3'], 'bao-mat': ['soat', 'Viết báo cáo rà quyền'], 'pho-chat-luong': ['soat', 'Gộp lỗi trùng, chỉ người sửa'] } },
    { s: 10, b: 4, chu: 'Soát lại, đạt hết', lam: { 'kiem-thu': ['soat', 'Kiểm lại, đạt hết'], 'bao-mat': ['soat', 'Không còn lỗi nặng'], 'trai-nghiem': ['soat', 'Bớt được một bước bấm'], 'pho-chat-luong': ['soat', 'Đối chiếu từng yêu cầu, chốt đạt'] } },
    { s: 10, b: 4, c: 2, chu: 'Chờ bạn duyệt đưa lên', lam: { 'dua-len': ['cong2', 'Đưa ghi chú bản, điều cần hỏi'], truong: ['truong', 'Báo việc đã soát xong'] } },
    { s: 11, b: 5, chu: 'Đưa lên và theo dõi', lam: { 'dua-len': ['len', 'So lỗi mới và tốc độ sau khi lên'], truong: ['truong', 'Chờ kết quả bản mới'] } },
    { s: 8, b: 6, chu: 'Báo cáo cho bạn', lam: { truong: ['truong', 'Báo từng ý đạt hay chưa'], 'dua-len': ['len', 'Tiếp tục trông bản đang chạy'], 'dieu-phoi': ['truong', 'Đo token, chỉ chỗ phí'] } }];
  let t = 0; for (const c of PL.CANH) { c.tu = t; t += c.s; } PL.DAI = t;
  PL.canhLuc = g => { let i = PL.CANH.length - 1; while (i && PL.CANH[i].tu > g) i--; return i; };
  /* Các đoạn trên trục thời gian: gộp cảnh cùng bước, cổng đứng riêng */
  PL.TRUC = PL.CANH.reduce((o, c) => { const k = c.c ? 'c' + c.c : 'b' + c.b, a = o.at(-1); a?.k === k ? a.s += c.s : o.push({ k, b: c.b, c: c.c, tu: c.tu, s: c.s }); return o; }, []);
})();
