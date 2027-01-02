# Cách làm việc: mỗi phiên độc lập, không chờ nhau

Chủ dự án yêu cầu ngày 26/12/2026. Áp dụng cho mọi phiên sửa mã trong `crm-hai-phong`. Người mới đọc `README.md` trước, tệp này ghi phần chi tiết.

- Làm trên cloud: theo mục **Hai tài khoản** và **Xếp lượt lên Golive**.
- Làm trên máy Windows: quy ước chung vẫn ở mục Hai tài khoản, lệnh ở mục **Làm trên máy Windows**.

## Hai tài khoản

Chủ dự án yêu cầu ngày 29/12/2026. GitHub là chỗ chung duy nhất: hai tài khoản Claude không thấy chat, bộ nhớ của nhau. Điều gì bên kia cần biết thì phải nằm trong kho.

| | `qt`: tài khoản chủ dự án | `lc`, `th`: tài khoản thứ hai, thứ ba |
|---|---|---|
| Nhánh | `viec/qt-<tên-việc>` | `viec/lc-<tên-việc>`, `viec/th-<tên-việc>` |
| Nhận việc | Mọi việc đã duyệt | Việc có mã `YC-<số>` đã duyệt, hoặc chủ dự án giao |
| Sửa mã, kiểm, đẩy nhánh của mình | Được | Được |
| Gộp vào `main`, viết `BAN-TIEP.md`, đưa lên Golive | Được, theo `CLAUDE.md` mục 7 | Được, theo `CLAUDE.md` mục 7 |
| Quyết việc phải hỏi riêng (giá, lương, quyền, xóa dữ liệu, mở ra ngoài) | Chủ dự án | Chủ dự án, không tự quyết |

**Đọc việc từ CRM.** Phiên cloud chạy `python3 -X utf8 -B ban-cat/doc_yeu_cau.py YC-<số> ... --anh <thư mục>`, thêm `--tk qt|lc|th` khi biết mình là ai. Không gọi tay bằng curl: CRM coi là máy quét và không nói được lý do. Lệnh báo không cho đọc thì chép nguyên các bước nó in ra cho chủ dự án, không đoán nội dung việc. Đọc Sổ lỗi thì chạy `ban-cat/doc_so_loi.py`, khóa riêng, gắn ở dòng `X-Xem-Key`.

**Phiếu từ thẻ Điều phối trong CRM.** `python3 -X utf8 -B ban-cat/doc_yeu_cau.py --cua <mã>` in việc mới giao cho mình, việc người khác chuyển sang và thứ tự lên bản. Việc mới thì mở nhánh `viec/<mã>-yc-<số>-<tên>` để màn nhận ra. Việc chuyển sang thì làm tiếp đúng nhánh ghi trong phiếu; đó là lời giao tiếp việc, nên được đẩy vào nhánh của tài khoản kia. Chưa gắn khóa đọc thì vẫn theo phiếu `GIAO VIỆC` trong nhánh như bên dưới.

**Mã của người lạ và tệp tự chạy.** Mở một nhánh là Claude Code chạy luôn hook trong `.claude/settings.json` của nhánh đó.
- Không mở, không checkout nhánh từ fork hay pull request của người lạ trong phiên Claude. Chỉ đọc phần khác nhau: `gh pr diff <số>` hoặc xem trên GitHub.
- Sửa `.claude/settings.json`, `ban-cat/agent_chay.py`, `ban-cat/claude_nhip.py` thì phải có agent `bao-mat` soát trước khi gộp, người soát khác người viết, ghi vào trường `agent` của Sổ.

**Một việc đi qua năm bước**
1. **Xem.** `python3 -X utf8 -B ban-cat/ai_lam.py` cho biết ai đang làm gì. Thêm tên tệp để hỏi riêng các tệp sắp sửa.
2. **Nhận.** Cắt nhánh từ `main` mới nhất (cloud: `git fetch origin main`, rồi `git switch -c viec/lc-<tên> origin/main`). Ghi dòng `dang` vào Sổ yêu cầu, commit với `[skip ci]` trong lời ghi, đẩy lên ngay. Từ lúc này bên kia thấy việc đã có người nhận. Hai bên cùng nhận một việc thì nhánh đẩy lên trước được làm.
3. **Làm.** Mỗi nhánh một việc, cố gộp trong một hai ngày. Commit và đẩy sau mỗi phần chạy được. Tệp nhật ký tên `<ngày>-<mã>-<tên-việc>.json`, không ghi chung một tệp.
4. **Báo xong.** Lấy `main` mới nhất vào nhánh (`git merge origin/main`), chạy `python3 -X utf8 -B ban-cat/kiem_truoc.py` tới khi báo ĐẨY ĐƯỢC, đẩy, chờ GitHub xanh. Commit cuối không có `[skip ci]`, có `[tan-cong]` để GitHub chạy cả thử tấn công. Muốn bên kia xem trước thì mở pull request, không bắt buộc.
5. **Gộp và lên Golive.** Ai làm người đó gộp, theo mục ngay dưới.

### Xếp lượt lên Golive
1. `git fetch origin main`, rồi `git ls-remote origin "refs/kiem/$(git rev-parse origin/main)"`. Không in ra gì là bản trên `main` chưa kiểm xong hoặc hỏng: xem thẻ Actions, chờ xong hoặc sửa xong mới tới lượt mình.
2. Có dòng in ra thì lấy `origin/main` vào nhánh mình. Viết `BAN-TIEP.md` với số bản kế tiếp số đang có trong tệp đó trên `main`. Dòng `Cần hỏi:` khai thật. Nếu bản trong tệp chưa lên Golive thì giữ nguyên các ý chưa lên của bên kia, thêm ý của mình vào, và giữ cả lý do `Cần hỏi` của họ.
3. Kiểm, đẩy nhánh, chờ GitHub xanh trên đúng mã đó, rồi `python3 -X utf8 -B ban-cat/chan_tu_giao.py && git push origin HEAD:main`. Lệnh đầu báo DỪNG là nhánh có việc CRM tự giao mà chủ dự án chưa bấm Cho lên bản, hoặc Sổ hỏng: không gộp. Mã đã đạt đủ ở nhánh, có `[tan-cong]`, thì `main` dùng lại kết quả, không kiểm lần hai. Trên Windows dùng `viec.py gop`.
4. GitHub từ chối vì `main` đã đổi: bên kia vừa gộp trước. Làm lại từ bước 1, không bao giờ `--force`.
5. Bản đủ điều kiện thì máy chủ tự lên hoặc chờ bấm duyệt trong CRM. Chỉ báo "đã lên" khi thấy bản đó đang chạy ở thẻ Lịch sử Golive. Rồi chốt Sổ luôn: `python3 -X utf8 -B ban-cat/chot_so.py <mã bản đang chạy> --ghi`. Dòng nó in `CÒN VIỆC` thì làm nốt, không tự ghi xong.

**Để không trùng số, không làm kẹt nhau** (bổ sung ngày 30/12/2026)
- **Số bản thuộc nhánh đẩy lên trước.** Trước khi lấy số, xem số đang có trên `main` và trên các nhánh chưa gộp, rồi lấy số kế tiếp: `for b in $(git branch -r --no-merged origin/main); do echo "$b $(git show $b:BAN-TIEP.md | head -1 | cut -c1-60)"; done`.
- **Lên bản không phụ thuộc máy cá nhân** (chủ dự án yêu cầu ngày 31/12/2026). Đường chính là GitHub: vào `main`, kiểm đạt, máy chủ tự nhận, chủ dự án bấm Duyệt trong CRM. Tính năng cần khai thêm trong `du_an.json`, `kich_ban.json` thì gộp mã trước, KHÔNG đổi hai tệp đó trong cùng bản; phần khai để ở `ban-cat/cau-hinh-*.py` và làm thành bước riêng, bài kiểm chạy trên bản sao đã khai (mẫu: `du_an/vinalift/kiem/kiem_kinh_doanh.py`). Hai dòng dưới chỉ dùng khi không tách được.
- **Thử nâng từ bản đang chạy trước khi gộp** (chủ dự án nhắc ngày 31/12/2026, sau khi 7.9 làm Vinalift dừng). GitHub đạt chưa đủ khi bản đụng `du_an/`, `du_lieu.py`, hàm `nang_cap` hay khai báo dự án: mở cả hệ thống bằng mã đang chạy ở trang chính, rồi mở lại đúng dữ liệu đó bằng mã mới và giữ `du_an.json` cũ như `len.sh`. Mọi dự án sống mới được gộp. Lên xong thì xem màn Dự án, không dự án nào báo Gặp lỗi mới được báo là xong.
- **Bản đổi `du_an.json` hoặc `kich_ban.json` thì gộp sau cùng.** Máy chủ chỉ xét bản mới nhất đã kiểm đạt trên `main` và không tự lên bản có đổi hai tệp này, nên gộp sớm là mọi bản trước đó kẹt theo. Chỉ gộp khi đủ ba điều: bản đang có trên `main` đã lên Golive, chủ dự án đồng ý, có người sẵn sàng chạy `len.cmd --cau-hinh` ngay sau đó.
- **Bản phải lên bằng `len.cmd` thì làm đúng thứ tự, không nhảy bước** (chủ dự án dặn ngày 30/12/2026, sau khi 7.3 kẹt nhiều giờ): (1) đọc `LỊCH CHUNG` của `qt` và Sổ yêu cầu, ghi mình nhận việc; (2) có câu đồng ý do chính chủ dự án gõ; (3) chạy `.\len.cmd <ten-viec> --thu` trọn bộ trên máy Windows khi nhánh CHƯA gộp, sửa hết chỗ hỏng; (4) GitHub đạt; (5) gộp `main`; (6) lên thật ngay. Gộp trước rồi mới thử trên Windows là mọi bản khác phải đứng chờ.
- **Trước lượt kiểm dài trên Windows:** cắm sạc, tắt hẹn giờ ngủ, không gập máy. Chốt mã rồi mới kiểm, vì đổi mã là kiểm lại từ đầu. Bộ hỏng thì tìm ra lý do trước khi chạy lại, không chạy lại cho tới khi đạt. Bộ nặng khai `nang`, bộ có vòng chờ ở nền thêm vào `CHO_NEN` trong `ban-cat/chot.py`.
- **Nhánh phải chờ thì cứ để trên GitHub**, ghi `cho_ban` và lý do trong Sổ yêu cầu của mình. Bản khác vào `main` trước thì nhánh chờ ghép lại và đổi số.

### Lên kế hoạch một chuyến
Chủ dự án yêu cầu ngày 30/12/2026: làm tuần tự, có kế hoạch, không để kẹt lâu trên Git. Số đo ngày đó: một lượt GitHub kiểm khoảng 10 phút, một lượt hỏng là mất thêm một vòng, ba bản lên riêng là ba vòng.
1. **Kế hoạch trước khi viết mã.** Phiên `qt` nêu: chuyến gồm việc nào, ai làm, tệp nào, việc nào chạy song song được, giờ dự kiến từng chặng. Việc chung tệp thì làm lần lượt.
2. **Chạy song song phần viết.** Mỗi tài khoản một nhánh, chốt đường gọi và dạng trả về trong phiếu trước. Việc rà bảo mật giao cho agent chạy cùng lúc với bài kiểm, không nối đuôi.
3. **Kiểm đủ ở phiên rồi mới đẩy.** `kiem_truoc.py` phải báo ĐẨY ĐƯỢC. Đẩy để dò lỗi là mất một vòng. GitHub bắt được lỗi mà lệnh này bỏ sót thì thêm phép đó vào `HAY_HONG_TT` hoặc `nhanh()` ngay trong chuyến.
4. **Gom chuyến.** Các nhánh đã đạt kiểm thì phiên tới lượt ghép hết vào một nhánh, viết một `BAN-TIEP.md`, kiểm một lần, gộp một lần. Nhánh đã gom thì chủ nhánh không gộp riêng nữa.
5. **Việc phải hỏi chủ dự án thì hỏi từ đầu chuyến**, không đợi tới lúc lên bản. Việc chờ trả lời thì tách ra, không giữ cả chuyến.
6. **Đẩy xong phải thấy lượt kiểm chạy.** Sau khoảng 30 giây, hỏi `gh api "repos/<kho>/actions/runs?head_sha=$(git rev-parse HEAD)" -q '.workflow_runs[].status'`. Không ra gì là GitHub bỏ sót lần đẩy: đẩy commit kế tiếp có thật, đừng ngồi chờ. Ngày 30/12/2026 mất 8 phút vì chờ một lượt kiểm không có.
7. **Một lịch, một bên giữ lượt** (th đề nghị ngày 30/12/2026). Thứ tự lên bản chỉ ghi ở `viec/qt-dieu-phoi`, nhánh khác không ghi lịch riêng. Bên giữ lượt mới lấy số bản và viết `BAN-TIEP.md`; nhánh chờ thì kiểm sẵn, tới lượt mới ghép.
8. **GitHub đang kiểm thì làm việc kế tiếp ở nhánh khác.** Không sửa thêm nhánh đang kiểm, vì đẩy mới là kiểm lại từ đầu.

### Chia luồng cho nhịp nhàng
Chủ dự án yêu cầu ngày 29/12/2026. Phiên `qt` điều phối: xếp thứ tự lên bản, chỉ ra chỗ trùng. Điều phối không thay lời duyệt của chủ dự án.
- **Nhận việc là phải có commit.** Nhánh đẩy lên mà chưa có commit nào thì `ai_lam.py` không hiện, bên kia không biết. Ngày 29/12/2026 hai bên cùng làm phần kiểm nhanh vì lỗi này.
- **Chia theo vùng mã, không chia theo bước.** Mỗi luồng giữ trọn một vùng, từ máy chủ tới màn, ví dụ một luồng Trung tâm, một luồng bán hàng ở lõi. Hai luồng cùng vùng thì làm lần lượt.
  Vùng đang giữ từ 29/12/2026: `qt` điều phối, phần kiểm, đưa lên; `lc` Trung tâm, Phòng Công nghệ, đội agent; `th` bán hàng và dự án dịch vụ (`loi/`, `du_an/`). Việc của chủ dự án giao thẳng thì đi trước vùng, miễn là không trùng tệp.
- **Mỗi tài khoản tối đa hai nhánh đang mở.** Xong nhánh cũ rồi mới mở nhánh mới.
- **Tệp ai cũng đụng** (`BAN-TIEP.md`, `huong-dan/da-soat.json`, `trung_tam/DOC.md`) chỉ sửa ở bước cuối, sau khi đã lấy `main` mới nhất.
- **Một chuyến một lúc.** Nhánh tới lượt lên thì nhánh kia cứ làm tiếp nhưng chưa ghép `main`, để khỏi phải ghép và kiểm nhiều lần. Bản nhỏ thì gom hai, ba việc vào một chuyến.
- **Thứ tự lên:** sửa lỗi đang ảnh hưởng người dùng, rồi việc bên kia đang chờ, rồi tính năng mới.

### Giao việc giữa các tài khoản
Các phiên không nhắn thẳng cho nhau được, nên bản giao việc nằm trong nhánh.
1. Chủ dự án nêu yêu cầu ở phiên `qt`. Phiên này chia thành các phần không chung tệp, nói cho chủ dự án biết ai làm phần nào.
2. Với phần của tài khoản khác, phiên `qt` cắt nhánh `viec/<mã>-<tên-việc>` từ `main`, thêm tệp nhật ký có một dòng `dang`, trường `ket_qua` mở đầu bằng `GIAO VIỆC:` rồi ghi cần làm gì, thế nào là xong, được sửa tệp nào, không đụng tệp nào, chờ phần nào. Commit có `[skip ci]`, đẩy lên. Từ lúc đó phiên `qt` không đẩy vào nhánh này nữa.
3. Phiên nhận việc chạy `ai_lam.py`, mở nhánh mang mã của mình, đọc dòng `GIAO VIỆC:`, làm tiếp trên đúng nhánh đó. Bản giao việc không thay lời duyệt: việc phải hỏi riêng thì vẫn hỏi chủ dự án.
4. Xong thì sửa lại dòng đó theo kết quả thật, tự gộp theo mục Xếp lượt lên Golive. Cần sửa tệp ngoài phần được giao thì ghi vào `van_de` rồi hỏi, không tự mở rộng.
5. Hai phần phải khớp nhau, ví dụ API và màn, thì chốt đường gọi và dạng trả về trong bản giao việc trước. Phần máy chủ gộp trước, phần màn gộp sau.

**Khi trùng tệp:** nhánh đẩy lên trước giữ tệp đó. Bên còn lại chọn việc khác, chờ gộp xong rồi lấy `main` mới, hoặc tách phần của mình sang tệp riêng. Ghép tay thì giữ đủ phần của cả hai, chạy lại bài kiểm của cả hai việc.

**Giao việc dở sang tài khoản kia:** đẩy hết lên nhánh, ghi trong dòng Sổ yêu cầu đã tới đâu, còn gì, vướng gì. Bên nhận làm tiếp trên đúng nhánh đó, bên giao thôi không đẩy nữa.

Các nhánh `viec/...` cũ không có mã `qt`, `lc` thì `ai_lam.py` không tính. Muốn làm tiếp nhánh nào thì cắt lại thành tên mới.

### Thêm người mới
1. Chủ dự án mời tài khoản GitHub của người đó vào kho, quyền Write.
2. Chọn mã đúng hai chữ cái, chưa ai dùng. Thêm một dòng vào `TK` ở đầu `ban-cat/ai_lam.py` và một dòng ở mục 8 trong `CLAUDE.md`. Thiếu dòng trong `ai_lam.py` thì nhánh của người đó không ai thấy.
3. Người mới sửa mã, kiểm, đẩy nhánh của mình, xong thì mở pull request rồi dừng. Muốn tự gộp vào `main` và đưa lên Golive thì chủ dự án cho phép, ghi vào mục 8 trong `CLAUDE.md`.
4. Người đó dán câu mở đầu trong `README.md` để bắt đầu.

## Làm trên máy Windows

1. **Mở việc riêng.** Đứng ở `crm-hai-phong`, chạy `python -X utf8 -B ban-cat/viec.py moi <ten-viec>`. Sửa và commit trong `AGENT\crm-viec\<ten-viec>`. Không sửa thẳng trong `crm-hai-phong`: thư mục đó chỉ giữ bản chính.
2. **Xong thì tự gộp.** Trong thư mục việc, chạy `python -X utf8 -B ban-cat/viec.py gop`. Lệnh lấy bản chính mới nhất, chạy đủ bài kiểm, đạt mới gộp và đẩy GitHub. Trùng chỗ sửa thì lệnh dừng và nêu tên tệp: ghép tay trong thư mục việc rồi gọi lại. Phần làm dở thì đừng gộp.
   - **Cất phần làm dở lên GitHub:** commit rồi chạy `python -X utf8 -B ban-cat/viec.py day`. Lệnh đẩy đúng nhánh việc đang đứng, chưa gộp gì. Tệp chưa commit thì không lên.
   - `gop` dừng giữa chừng (trùng chỗ sửa, kiểm hỏng) thì tự cất nhánh việc lên GitHub. Gộp xong thì tự xóa nhánh đó trên GitHub, chỉ khi mọi phần của nó đã nằm trong `main` ở đó; `viec/cloud` thì giữ. Nhánh và thư mục việc trên máy còn nguyên.
   - GitHub có phần mới hơn (phiên trên cloud vừa đẩy) thì lệnh không ép, mà nói cách lấy về.
3. **Được duyệt thì tự đẩy.** Chạy `viec.py xem` để biết những gì sẽ lên, nói cho người dùng nghe, chờ họ đồng ý, rồi chạy `viec.py len <mã 8 ký tự> --so ... --tom ... --ghi ... --duyet "nguyên văn"`. Bản chính đổi sau lúc duyệt thì lệnh dừng: xem và hỏi lại.
   **Một lệnh cho cả gộp lẫn đẩy** (gõ trong PowerShell, đứng ở gốc kho). Hai lệnh `gop`, `len` ở trên vẫn dùng được.
   - Chạy thử: `.\len.cmd <ten-viec> [<ten-viec> ...] --thu`. Ghép và kiểm ở thư mục tạm, in kế hoạch, không đụng bản chính và máy chủ.
   - Chạy thật: `.\len.cmd <ten-viec> --so 3.74 --tom "..." --ghi ghi-chu.md --duyet "nguyên văn"`. Không nêu tên việc thì đưa bản chính hiện có lên.
   - Dừng giữa chừng: sửa xong gọi `.\len.cmd --tiep`. Bài nào mà mọi tệp nó đọc còn nguyên thì không chạy lại.
   - Thấy "ĐÃ LÊN, bước cuối có cảnh báo": bản mới đang chạy rồi, đừng lên lại. Chỉ còn sao lưu sau khi lên hoặc mở lại khách thuê bị hỏng, làm theo lệnh ghi trong dòng cảnh báo. Lệnh `viec.py len` cũng báo như vậy: nó hỏi mã bản thật trên máy chủ chứ không đoán theo mã thoát.
   - Quay lại bản trước: `.\len.cmd --quay-lai` chỉ in việc sẽ làm, thêm `--that --duyet "..."` mới đổi. Dữ liệu không lùi.
   - Nhật ký từng lần ở `ban-cat/nhat-ky/`, giữ 30 lần. Đừng nối ống `| tail` sau lệnh: ống nuốt mất mã thoát.
   - Không có cờ bỏ qua bài kiểm. Không gửi riêng phần đã đổi: gói đủ chỉ tốn thêm khoảng 9 giây (tính với đường truyền 20 Mbit/s).
   - **Nhãn trên GitHub:** lên xong, cả `len.cmd` và `viec.py len` tự gắn nhãn `v<số bản>` (ví dụ `v3.80`) vào đúng mã đang chạy trên trang chính rồi đẩy lên GitHub. Nhãn đã có thì không đè. Không gắn hay không đẩy được thì chỉ có dòng LƯU Ý kèm lệnh làm tay: bản mới vẫn là đã lên, đừng lên lại. Quay lại bản trước không đổi nhãn.
   **Không qua máy cá nhân** (dùng được khi máy chủ đã cài `ban-cat/tu-len`): viết `BAN-TIEP.md` ở gốc kho, đẩy vào `main` cùng lượt với mã. GitHub kiểm đạt thì máy chủ tự lên nếu chủ dự án đang bật Tự đưa lên, không thì chờ bấm duyệt trong CRM. Dòng `Cần hỏi:` phải khai thật: có đổi giá, lương, quyền, xóa dữ liệu, mở ra ngoài thì ghi rõ, không ghi `không`. Chi tiết: `ban-cat/tu-len/DOC.md`.
4. **Không cần nhắn nhau để xin lượt.** Hai phiên gộp, kiểm hay đẩy cùng lúc thì khóa tự xếp lượt. Chỉ nhắn khi trùng chỗ sửa mà không rõ nên giữ bên nào.

## GitHub tự kiểm và các điều cấm

**GitHub tự kiểm sớm.** Mỗi lần đẩy nhánh `viec/...` hoặc `main`, GitHub chạy phần lõi (An Cung, Msmile), bài riêng của từng dự án (`du_an/*/kiem/`) và Trung tâm trên Linux, theo giờ Việt Nam, mỗi phần chia hai máy cho nhanh. Xem ở thẻ Actions.
- Đây là vòng báo sớm, không thay `gop`: trọn bộ, dữ liệu thật, thử tấn công, mở từng màn vẫn chỉ chạy trên Windows. Dấu đỏ thì xem trước khi gộp; lệnh `gop` không chờ và không đọc kết quả này.
- Bộ hỏng khi chạy chung mà đạt khi chạy riêng thì vẫn xanh nhưng có dòng cảnh báo. Lặp lại nhiều lần thì phải xem.
- Chạy tay trên máy cloud: `python3 -X utf8 -B ban-cat/kiem_linux.py [loi-an-cung|loi-msmile|trung-tam] [--chi trao_doi]`. Bộ nào bị bỏ qua thì có in lý do.
- Kho riêng tư có 2.000 phút miễn phí mỗi tháng, kho công khai thì không tính phút. Đo ngày 29/12/2026: một lượt đủ cả thử tấn công tốn khoảng 33 phút, chạy trên nhánh rồi trên `main` là hai lượt, trừ khi mã đã đạt đủ ở nhánh thì `main` dùng lại. Từ khi chia hai máy mỗi phần thì tốn thêm vài phút mỗi lượt. Vì vậy commit xong một phần rồi hãy đẩy, đừng đẩy từng lần sửa nhỏ. Đẩy lần mới thì lần đang chạy dở của nhánh đó tự hủy. Chỉ đổi tệp `.md` ở gốc kho thì không chạy.

**Không bao giờ:** `push --force`, `reset --hard`, `stash`, đổi nhánh trong `crm-hai-phong`; đưa dữ liệu khách, mật khẩu, khóa, tệp Excel vào kho; chạy thẳng `len.sh` (lệnh `len` mới kiểm được bản đang chạy có bị mất phần nào không).

`du_an.json`, `kich_ban.json` không nằm trong gói vì quản trị sửa ngay trên máy chủ. Có đổi hai tệp này thì viết tệp sửa và thêm `--cau-hinh`.

**Lần đẩy đầu theo cách này:** máy chủ chưa ghi mã bản. Phải so gói đang chạy với bản chính, chắc chắn bản chính có đủ, rồi thêm `--lan-dau`.

**Tài liệu hướng dẫn đi cùng phần mềm.** Đổi màn, nút, con số hay cách tính thì chạy `python -X utf8 -B huong-dan/dung.py soat`, sửa các bài được nhắc rồi commit cùng đợt. Cách viết: `huong-dan/DOC.md`. Lệnh `xem` và `len` cũng tự nhắc.
