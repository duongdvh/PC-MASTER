# PC MASTER

PC MASTER là ứng dụng desktop dành cho Windows, tập hợp các công cụ hẹn giờ hệ thống, quản lý ứng dụng, theo dõi máy tính và bảo trì trong một giao diện dễ dùng.

## Tải và sử dụng trên Windows

Bạn không cần cài Python hay biết dùng dòng lệnh để chạy bản phát hành:

1. Mở [trang tải PC MASTER mới nhất](https://github.com/duongdvh/PC-MASTER/releases/latest).
2. Trong phần **Assets**, tải tệp **PC-MASTER.exe**.
3. Mở tệp vừa tải về để chạy ứng dụng.

Đây là bản chạy trực tiếp, không cần cài đặt thêm. Ứng dụng chưa có chữ ký số nên Windows có thể hiển thị cảnh báo nhà phát hành không xác định. Chỉ tải từ trang Releases chính thức ở trên; nếu không chắc nguồn tệp, đừng mở.

## Tính năng hiện có

- **Hẹn giờ hệ thống:** đếm ngược hoặc chọn giờ thực tế để tắt máy, khởi động lại, ngủ đông, tắt màn hình hoặc ngắt mạng. Có chế độ chờ ứng dụng đóng, cảnh báo trước khi chạy và các tùy chọn chống máy tự ngủ, dọn Temp, tối ưu RAM.
- **Quản lý ứng dụng:** xem ứng dụng đang chạy, mức dùng bộ nhớ và thời gian hoạt động; đóng ứng dụng ngay hoặc đặt lịch đóng.
- **Chặn ứng dụng và hồ sơ tập trung:** chặn ứng dụng trong khoảng thời gian đã chọn, lưu danh sách thành hồ sơ và áp dụng lại khi cần.
- **Không gian làm việc:** lưu ứng dụng hoặc tệp thường dùng để mở cùng lúc; điều chỉnh âm lượng, độ sáng và đặt giờ áp dụng các thiết lập môi trường.
- **Giám sát máy tính:** theo dõi CPU, RAM, pin, tốc độ mạng, hoạt động ổ đĩa và số tiến trình; có công cụ đo nhanh tốc độ tải xuống.
- **Công cụ Windows:** quản lý ứng dụng khởi động cùng Windows, chọn chế độ nguồn, dọn Temp, làm mới địa chỉ IP và mở một số tiện ích bảo trì có sẵn.
- **Khóa và tiện ích:** khóa giao diện bằng mật khẩu, mã khôi phục, thu nhỏ xuống khay hệ thống và chọn giao diện sáng hoặc tối.

## Vì sao nên dùng PC MASTER?

PC MASTER gom những thao tác thường ngày vào một nơi: lên lịch tác vụ hệ thống, mở bộ ứng dụng làm việc, theo dõi tài nguyên máy và quản lý ứng dụng đang chạy. Hồ sơ tập trung và thiết lập không gian làm việc giúp bạn gọi lại cấu hình quen dùng nhanh hơn thay vì tìm từng công cụ trong Windows.

Một số thao tác bảo trì cần quyền Administrator. Kết quả điều khiển độ sáng, âm thanh và một số tiện ích có thể khác nhau tùy máy.

## Tác giả và liên hệ

**Tác giả:** HaiDuong.hackato (**duongdvh**)

- GitHub: [@duongdvh](https://github.com/duongdvh)
- TikTok: [@.d.w.g](https://www.tiktok.com/@.d.w.g)
- Telegram: [@hackatoo](https://t.me/hackatoo)

## Chạy từ mã nguồn

Phần này dành cho người đã cài Python 3.10 trở lên. Mở PowerShell rồi chạy:

```powershell
git clone https://github.com/duongdvh/PC-MASTER.git
cd PC-MASTER
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py .\Duong.py
```

## Tạo bản phát hành mới

Mỗi commit mới lên nhánh `main` sẽ tự chạy GitHub Actions để tạo bản Windows, mã kiểm tra SHA-256 và một GitHub Release để người dùng tải. Nhãn bản tự động có dạng `v0.1.x`.

Bạn cũng có thể tạo bản phát hành có số phiên bản riêng:

1. Mở tab **Actions** của repo.
2. Chọn **Build Windows EXE**, rồi chọn **Run workflow**.
3. Chọn nhánh `main`, nhập nhãn phiên bản mới như `v1.0.0`, rồi chạy workflow.
4. Khi workflow hoàn tất, bản EXE sẽ nằm trong **Releases**.

Người dùng cần tải bản mới từ Releases; ứng dụng hiện chưa tự cập nhật.

## Dữ liệu và lưu ý

Cấu hình và nhật ký hoạt động được lưu tại `%APPDATA%\PCMaster`, bên ngoài thư mục mã nguồn. Nếu bật ghi nhật ký, ứng dụng ghi tên các tiến trình được mở.

Khi máy đang dùng pin và không cắm sạc, ứng dụng hiện tự ngủ đông máy ở mức pin 15%. Hãy lưu công việc trước khi dùng tính năng giám sát pin này.