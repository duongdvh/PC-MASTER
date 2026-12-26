# PC MASTER

PC MASTER là ứng dụng desktop dành cho Windows, tập hợp các công cụ quản lý máy tính, ứng dụng đang chạy, hẹn giờ hệ thống và bảo trì trong một giao diện.

## Tính năng hiện có

- **Hẹn giờ hệ thống:** đếm ngược hoặc chọn giờ thực tế để tắt máy, khởi động lại, ngủ đông, tắt màn hình hoặc ngắt kết nối mạng. Có chế độ chờ một ứng dụng đóng rồi mới thực hiện lệnh, cùng các tùy chọn cảnh báo, chống máy tự ngủ và dọn thư mục Temp.
- **Quản lý ứng dụng:** xem ứng dụng đang chạy, mức dùng bộ nhớ và thời gian hoạt động; đóng ứng dụng ngay hoặc đặt lịch đóng.
- **Chặn ứng dụng và hồ sơ tập trung:** chọn ứng dụng để chặn trong một khoảng thời gian, lưu danh sách thành hồ sơ rồi áp dụng lại khi cần.
- **Không gian làm việc:** lưu các chương trình hoặc tệp thường dùng để mở cùng lúc; điều chỉnh âm lượng và độ sáng, hoặc đặt giờ áp dụng thiết lập môi trường.
- **Giám sát máy tính:** theo dõi CPU, RAM, pin, tốc độ mạng, hoạt động ổ đĩa và số tiến trình; có công cụ đo nhanh tốc độ tải xuống.
- **Công cụ Windows:** quản lý ứng dụng khởi động cùng Windows, chọn chế độ nguồn, dọn Temp, làm mới địa chỉ IP và mở một số tiện ích bảo trì có sẵn của Windows.
- **Khóa và tiện ích:** khóa giao diện bằng mật khẩu, mã khôi phục, thu nhỏ xuống khay hệ thống và chọn giao diện sáng hoặc tối.

## Vì sao nên dùng PC MASTER?

PC MASTER giúp gom các thao tác thường ngày vào một nơi: lên lịch tác vụ hệ thống, mở bộ ứng dụng làm việc, theo dõi tài nguyên máy và quản lý ứng dụng đang chạy. Các hồ sơ tập trung và thiết lập không gian làm việc giúp bạn gọi lại cấu hình quen dùng nhanh hơn, thay vì tìm từng công cụ trong Windows.

Một số thao tác bảo trì cần quyền Administrator. Kết quả điều khiển độ sáng, âm thanh và một số tiện ích có thể khác nhau tùy máy và cấu hình Windows.

## Tác giả và liên hệ

**Tác giả:** HaiDuong.hackato (**duongdvh**)

- GitHub: [@duongdvh](https://github.com/duongdvh)
- TikTok: [@.d.w.g](https://www.tiktok.com/@.d.w.g)
- Telegram: [@hackatoo](https://t.me/hackatoo)

## Cách chạy trên Windows

Yêu cầu Windows 10 hoặc Windows 11 và Python 3.10 trở lên. Mở PowerShell trong thư mục muốn lưu dự án rồi chạy:

```powershell
git clone https://github.com/duongdvh/PC-MASTER.git
cd PC-MASTER
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py .\Duong.py
```

Ứng dụng không tự cài thư viện lúc khởi động. Lệnh cài trong hướng dẫn sẽ cài các thư viện cần thiết vào môi trường ảo của dự án.

## Dữ liệu và lưu ý

Cấu hình và nhật ký hoạt động được lưu tại `%APPDATA%\PCMaster`, bên ngoài thư mục mã nguồn. Nếu bật ghi nhật ký, ứng dụng ghi tên các tiến trình được mở.

Khi máy đang dùng pin và không cắm sạc, ứng dụng hiện tự ngủ đông máy ở mức pin 15%. Hãy lưu công việc trước khi dùng tính năng giám sát pin này.