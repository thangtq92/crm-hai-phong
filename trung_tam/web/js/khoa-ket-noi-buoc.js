'use strict';
/* Các bước lấy khóa ở từng nơi cho màn Kết nối và khóa. Mỗi mục: [hình, màu, tên ô, chữ gợi trong ô, [bước], lời nhắc]. Nút trên trang bên kia đổi tên thì chỉ sửa ở đây */
const KKN_NGOAI = (d, chu) => html`<a href="${d}" target="_blank" rel="noopener noreferrer">${chu}</a>`;
const KKN_BUOC = {
  pancake: ['hop', '#1c9a6c', 'Khóa API của POS Cake', 'Dán khóa vào đây', [
    html`Mở POS Cake đúng cửa hàng của dự án, vào <b>Cấu hình › Nâng cao › Kết nối bên thứ ba › Webhook/API</b>.`,
    html`Tạo khóa mới, chọn <b>Chỉ đọc</b>, cho xem đơn hàng, khách hàng, sản phẩm, kho, khuyến mại, thống kê, nhân viên. Dự án có đẩy đơn từ CRM sang thì thêm <b>quyền ghi đơn hàng</b>.`,
    'Chép khóa rồi dán vào ô dưới. CRM thử đọc cửa hàng trước, đúng mới lưu.'], 'Lưu xong, vào lại POS Cake xóa khóa cũ.'],
  facebook: ['loa', '#2f6fd6', 'Khóa Facebook', 'EAA…', [
    html`Bạn cần là quản trị viên của doanh nghiệp giữ tài khoản quảng cáo. Mở ${KKN_NGOAI('https://developers.facebook.com/apps', 'trang Ứng dụng')}, tạo hoặc chọn ứng dụng có API Tiếp thị.`,
    html`Mở ${KKN_NGOAI('https://business.facebook.com/settings/system-users', 'Cài đặt doanh nghiệp, mục Người dùng hệ thống')}, chọn hoặc thêm một người dùng hệ thống.`,
    html`Bấm <b>Gán tài sản</b>: chọn ứng dụng trên và các tài khoản quảng cáo, quyền Xem hiệu quả.`,
    html`Bấm <b>Tạo mã</b>, chọn ứng dụng, chọn thời hạn, tích <b>ads_read</b>, rồi chép mã. Facebook chỉ hiện mã một lần.`], 'Đang bật tắt camp từ CRM thì khóa cần thêm quyền ads_management. Khóa có hạn thì ghi lại ngày để đổi trước.'],
  claude: ['diem', '#c8693a', 'Khóa Claude', 'sk-ant-…', [
    html`Mở ${KKN_NGOAI('https://platform.claude.com/settings/keys', 'platform.claude.com, mục API keys')} bằng tài khoản công ty.`,
    'Tạo khóa mới, đặt tên theo dự án để sau này biết khóa nào của ai. Không dùng khóa quản trị (Admin).',
    'Chép khóa rồi dán vào ô dưới. Bên đó chỉ hiện khóa một lần.'], 'Gói Claude Pro, Max không dùng làm khóa được. Tài khoản API phải có tiền thì AI mới chạy.'],
  /* tách hai chữ đầu: viết liền thì bộ gộp gói tưởng là tên kiểu của màn Sức khỏe, đẩy cả tệp kiểu đó về gói đầu */
  gpt: ['diem', '#3d7f6e', 'Khóa OpenAI', 'sk' + '-…', [
    html`Mở ${KKN_NGOAI('https://platform.openai.com/api-keys', 'platform.openai.com, mục API keys')}.`, 'Tạo khóa mới, đặt tên theo dự án.', 'Chép khóa rồi dán vào ô dưới. Bên đó chỉ hiện khóa một lần.'],
    'Gói ChatGPT Plus không dùng làm khóa được. Lưu xong, vào Trợ lý chuyên môn, thẻ Cổng AI để chọn loại AI và nhập giá.'],
  gemini: ['diem', '#4a72d9', 'Khóa Gemini', 'AIza… hoặc AQ.…', [
    html`Mở ${KKN_NGOAI('https://aistudio.google.com/apikey', 'Google AI Studio, mục API keys')}.`, 'Tạo khóa mới trong dự án Google của công ty.', 'Chép khóa rồi dán vào ô dưới.'],
    'Lưu xong, vào Trợ lý chuyên môn, thẻ Cổng AI để chọn loại AI và nhập giá.'],
  chat: ['chat', '#7a5fd0', '', '', [html`Mở dự án, vào màn <b>Tin nhắn</b>, bấm nút cài đặt, mở <b>Thêm Page, đổi khóa</b>.`, html`Trong Pancake: bấm tên tài khoản, <b>Personal Settings, API Access Token</b>, chép khóa.`, 'Dán vào ô Khóa tài khoản, bấm Lấy các Page, chọn Page rồi nối.'], 'Mỗi Page có một khóa riêng nên đổi ở màn Tin nhắn của dự án.'],
  sheet: ['bieudo', '#2b8a4b', '', '', [html`Bấm <b>Mở chỗ cài</b> ở dự án cần nối.`, 'Làm theo các bước hiện ở đó: dán đoạn mã vào Apps Script của bảng tính, rồi dán đường dẫn vào CRM.'], ''],
  drive: ['kho', '#b07a12', '', '', [html`Vào <b>Cài đặt hệ thống › Sao lưu</b>, bấm Nối lại hoặc Đổi ứng dụng.`, 'Đăng nhập tài khoản Google của công ty và bấm đồng ý.', 'Lưu tệp khóa mở bản sao ở nơi ngoài máy chủ. Mất tệp này thì không mở lại được bản sao.'], ''],
  thu: ['chat', '#5b6f8c', '', '', [html`Trong tài khoản Google gửi thư: bật xác minh hai bước, rồi tạo <b>mật khẩu ứng dụng</b> ở ${KKN_NGOAI('https://myaccount.google.com/apppasswords', 'trang Mật khẩu ứng dụng')}.`, html`Vào màn <b>Chấm công</b>, phần Hộp thư gửi, dán mật khẩu ứng dụng đó rồi bấm Kiểm tra và lưu.`], 'Không dùng mật khẩu Gmail thường.'],
  'ai-noi': ['chat', '#c2633a', '', '', [html`Vào <b>Phòng Công nghệ</b>, thẻ Báo cáo đội AI, khối Trò chuyện bằng AI, bấm Dán khóa AI.`, 'Dán khóa, bấm Bật trò chuyện, đặt mức tiền mỗi tháng rồi bấm Thử một câu.'], ''],
  'giao-doi': ['nao', '#7a5bd0', '', '', [html`Vào <b>Sổ yêu cầu</b>, tab Chờ bạn quyết, bấm nối đội với CRM.`, 'Làm theo các bước hiện ở đó: dán địa chỉ lịch chạy và khóa của lịch.'], ''],
  website: ['van_phong', '#3b6ea5', '', '', [html`Bấm <b>Mở chỗ cài</b> để tới màn Website của dự án, rồi bấm nối website.`, html`Trong WordPress: tạo tài khoản riêng cho CRM, mở <b>Hồ sơ</b>, mục <b>Mật khẩu ứng dụng</b>, tạo một mật khẩu tên CRM.`, 'Chép dãy 24 chữ rồi dán vào ô ở màn Website.'], 'Không dùng mật khẩu đăng nhập, không dùng tài khoản quản trị.'],
  'lich-tro-ly': ['nao', '#7a5bd0', '', '', [html`Bấm <b>Mở chỗ cài</b> để tới Trợ lý chuyên môn, thẻ <b>Cổng AI</b>.`, 'Làm theo các bước hiện ở đó: dán địa chỉ lịch chạy và khóa của lịch.'], ''],
  'phien-tro-ly': ['khoa', '#5b6f8c', '', '', [html`Bấm <b>Mở chỗ cài</b> để tới Trợ lý chuyên môn, thẻ <b>Cổng AI</b>.`, html`Ở thẻ Phiên Claude Code, tạo khóa rồi dán vào môi trường chạy Claude. Khóa dùng 90 ngày, chỉ hiện một lần.`], ''],
};
