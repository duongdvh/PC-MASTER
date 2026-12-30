<p align="right"><a href="./README.md"><img src="https://img.shields.io/badge/VN-Ti%E1%BA%BFng%20Vi%E1%BB%87t-138c78?style=for-the-badge" alt="Tiếng Việt"></a> <a href="./README.en.md"><img src="https://img.shields.io/badge/EN-English-355d91?style=for-the-badge" alt="English"></a></p>

# PC MASTER
<p align="center"><strong>Ứng dụng Windows hỗ trợ quản lý phần mềm, hẹn giờ và theo dõi PC.</strong></p>

<p align="center">[Mở ứng dụng / Bản phát hành](https://github.com/duongdvh/PC-MASTER/releases/latest) · [GitHub](https://github.com/duongdvh/PC-MASTER)</p>

<p align="center"><img src="docs/images/overview.svg" alt="PC MASTER" width="880"></p>

<p align="center"><sub>Minh họa tính năng, không phải ảnh chụp ứng dụng.</sub></p>

| Điểm nổi bật | Nội dung |
|---|---|
| 01 | Quản lý ứng dụng |
| 02 | Hẹn giờ tác vụ |
| 03 | Bản cài đặt Windows |

---


PC MASTER là ứng dụng Windows tập hợp các công cụ quản lý ứng dụng, hẹn giờ hệ thống, theo dõi máy tính và bảo trì trong một giao diện tiếng Việt.

## Tải và cài đặt trên Windows

Cách dễ nhất là dùng trình cài đặt:

1. Mở [bản phát hành mới nhất](https://github.com/duongdvh/PC-MASTER/releases/latest).
2. Trong **Assets**, tải **PC-MASTER-Setup.exe**.
3. Mở tệp vừa tải, làm theo hướng dẫn và chọn có tạo biểu tượng ngoài màn hình hay không.
4. Mở **PC MASTER** từ Start hoặc biểu tượng ngoài màn hình nếu đã chọn.

Bạn cũng có thể tải **PC-MASTER.exe** nếu muốn chạy một tệp trực tiếp, không cài đặt.

Windows có thể hiện cảnh báo SmartScreen vì ứng dụng chưa có chữ ký số. Hãy tải tệp từ trang Releases chính thức ở trên. Nếu không chắc nguồn tệp, đừng mở.

## Gỡ cài đặt

Mở **Cài đặt → Ứng dụng → Ứng dụng đã cài đặt** (hoặc **Control Panel → Programs and Features**), tìm **PC MASTER** rồi chọn **Gỡ cài đặt**. Trình gỡ cài đặt sẽ hỏi có xóa cấu hình và nhật ký trong `%APPDATA%\PCMaster` hay không. Chọn **Không** để giữ dữ liệu nếu bạn định cài lại.

Bản `PC-MASTER.exe` chạy trực tiếp không có mục gỡ cài đặt; thoát app rồi xóa tệp đó.

## Cách đóng ứng dụng

Nút đóng cửa sổ sẽ hỏi bạn muốn thoát hẳn hay thu nhỏ xuống khay hệ thống. Chọn **Có** để tắt hẳn; chọn **Không** để giữ app chạy trong khay. Thanh bên cũng có nút **Thu nhỏ xuống khay hệ thống**.

## Tính năng hiện có

- **Hẹn giờ hệ thống:** lên lịch tắt máy, khởi động lại, ngủ đông, tắt màn hình hoặc ngắt mạng; có cảnh báo và tùy chọn hủy.
- **Quản lý ứng dụng:** xem tiến trình, mức dùng bộ nhớ và thời gian chạy; đóng ứng dụng hoặc đặt lịch đóng.
- **Chặn ứng dụng:** chọn ứng dụng, đặt thời gian chặn và lưu hồ sơ để áp dụng lại.
- **Không gian làm việc:** mở nhóm ứng dụng và tệp cùng lúc, lưu cấu hình âm lượng/độ sáng.
- **Giám sát máy:** xem CPU, RAM, pin, mạng và hoạt động ổ đĩa; đo nhanh tốc độ tải xuống.
- **Tiện ích nâng cao:** quản lý một số tiến trình nền và tính năng hỗ trợ.
- **Công cụ Windows:** quản lý ứng dụng khởi động, dọn tệp tạm, đổi chế độ nguồn và mở tiện ích bảo trì có sẵn.

Một số thao tác cần quyền quản trị Windows. Hãy lưu công việc trước khi dùng hẹn giờ tắt máy hoặc công cụ bảo trì.

## Tác giả và liên hệ

**Tác giả:** HaiDuong.hackato  
**Hỗ trợ phát triển:** ChatGPT

- GitHub: [@duongdvh](https://github.com/duongdvh)
- TikTok: [@.d.w.g](https://www.tiktok.com/@.d.w.g)
- Telegram: [@hackatoo](https://t.me/hackatoo)

## Chạy từ mã nguồn

Cần Python 3.10 trở lên. Mở PowerShell trong thư mục dự án rồi chạy:

```powershell
git clone https://github.com/duongdvh/PC-MASTER.git
cd PC-MASTER
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py .\Duong.py
```

## Tạo bản phát hành

Mỗi lần cập nhật nhánh `main`, GitHub Actions tự đóng gói ứng dụng Windows thành EXE chạy trực tiếp và Setup.exe, tính SHA-256, rồi đính kèm các tệp vào GitHub Release. Mã nguồn và hướng dẫn cũng được lưu trong repository.

Để tạo bản phát hành có nhãn riêng, mở **Actions → Build Windows EXE → Run workflow**, nhập nhãn như `v1.0.0` rồi chạy. Người dùng tải bản mới từ Releases; ứng dụng hiện chưa tự cập nhật bên trong app.


## Quy tắc đặt tên và commit

Những điểm bên dưới ghi nhận cấu trúc hiện có và đề xuất cách thống nhất cho thay đổi mới; không yêu cầu đổi tên tệp hoặc sửa commit cũ.

### Đặt tên

- Giữ tên điểm vào `Duong.py` và tệp cài đặt `installer/PC-MASTER.iss`; các tập tin Python mới ưu tiên `snake_case.py`, hàm/biến `snake_case`, lớp `PascalCase` theo ngữ cảnh.
- Với tệp/thư mục mới, ưu tiên tên mô tả rõ, chữ thường và gạch ngang khi phù hợp với loại dự án; không áp dụng máy móc cho tên framework, file Python hoặc những tên đã có. Đường dẫn phân biệt chữ hoa/thường; khi đổi tên cần sửa mọi tham chiếu.
- Nhánh mới có thể đặt theo mục đích như `feat/mo-ta-ngan` hoặc `fix/mo-ta-ngan`; giữ nguyên nhánh mặc định hiện tại.

### Commit

Lịch sử gần đây có thông điệp tiếng Việt và tiếng Anh mô tả trực tiếp. Với commit mới, viết câu ngắn bắt đầu bằng động từ và nêu thay đổi, ví dụ `Sửa hiển thị nút cài đặt` hoặc `Update installer guide`.

- Chỉ đưa một nhóm thay đổi liên quan vào mỗi commit; kiểm tra `git status`, `git diff`, phần đã chọn bằng `git diff --cached` và chạy kiểm tra phù hợp trước khi commit.
- Không commit mật khẩu, token, `.env` thật, dữ liệu riêng tư hoặc file sinh không cần thiết. Khi dùng mã/tài nguyên bên ngoài, kiểm tra giấy phép, giữ thông báo bản quyền và ghi nguồn theo yêu cầu.
- Nếu có đồng tác giả thật sự, chỉ thêm `Co-authored-by: Tên <email>` khi thông tin chính xác và được đồng ý; không sửa tác giả hay viết lại lịch sử đã chia sẻ.
- Trên GitHub dùng **Commit changes…**; trên máy có thể chọn tệp bằng `git add <đường-dẫn>`, xem `git diff --cached`, rồi dùng `git commit -m "Mô tả thay đổi"`. Đẩy lên nhánh đã chọn và tạo pull request khi cần xem lại.


## Naming and commit conventions

These notes describe the current structure and suggest a consistent approach for new changes; existing file names and history are not automatically renamed or rewritten.

### Naming

- Keep the `Duong.py` entry point and `installer/PC-MASTER.iss` paths. For new Python modules/functions use `snake_case`, and `PascalCase` for classes.
- Prefer descriptive names for new files and folders; use lowercase kebab-case where appropriate, without overriding framework conventions or existing Python/module names. Paths are case-sensitive; update references if a rename is necessary.
- New branch names may describe their purpose, e.g. `feat/short-description` or `fix/short-description`; keep the existing default branch.

### Commits

The history contains direct Vietnamese and English descriptions. Use a short action-oriented subject for new commits, such as `Sửa hiển thị nút cài đặt` or `Update installer guide`.

- Keep each commit focused; inspect `git status`, `git diff`, and `git diff --cached`, then run the checks relevant to the change.
- Never commit secrets, real `.env` files, private data, or unnecessary generated files. Check third-party licenses and retain required notices and attribution.
- Add a `Co-authored-by: Name <email>` trailer only for a real consenting co-author; do not rewrite shared history. On GitHub use **Commit changes…**, or stage specific files and use `git commit -m "Describe the change"`.

