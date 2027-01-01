<div align="right">
  <a href="README.md"><img src="https://img.shields.io/badge/Tiếng_Việt-red" alt="Tiếng Việt"></a>
  <a href="README.en.md"><img src="https://img.shields.io/badge/English-blue" alt="English"></a>
</div>

# PC MASTER

Ứng dụng Windows quản lý phần mềm, hẹn giờ và theo dõi PC.


## Demo

<p align="center"><img src="docs/images/overview.svg" width="880" alt="PC MASTER"></p>

Hình minh họa chức năng, không phải ảnh chụp.

[Mở demo / xem bản phát hành](https://github.com/duongdvh/PC-MASTER/releases)

## Mục lục

- [Giới thiệu](#giới-thiệu)
- [Tính năng chính](#tính-năng-chính)
- [Công nghệ sử dụng](#công-nghệ-sử-dụng)
- [Yêu cầu hệ thống và cài đặt](#yêu-cầu-hệ-thống-và-cài-đặt)
- [Cách dùng](#cách-dùng)
- [Cấu hình và biến môi trường](#cấu-hình-và-biến-môi-trường)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Kiểm thử](#kiểm-thử)
- [Lộ trình](#lộ-trình)
- [Đóng góp](#đóng-góp)
- [Câu hỏi thường gặp](#câu-hỏi-thường-gặp)
- [Giấy phép và liên hệ](#giấy-phép-và-liên-hệ)

## Giới thiệu

Dành cho người dùng Windows muốn quản lý ứng dụng và tác vụ hệ thống từ một giao diện.

## Tính năng chính

- Hẹn tắt/khởi động lại/hibernate, màn hình, mạng; có cảnh báo/hủy.
- Xem tiến trình, đóng ứng dụng, nhóm workspace và hạn chế app.
- CPU, RAM, pin, mạng, đĩa, startup và tiện ích bảo trì.

## Công nghệ sử dụng

Python, CustomTkinter, psutil, PyInstaller, Inno Setup.

## Yêu cầu hệ thống và cài đặt

Windows, Python 3.10+ nếu chạy mã nguồn. Tải Setup hoặc EXE từ trang Releases khi có; ứng dụng chưa ký nên chỉ tải từ repo chính thức. PowerShell:

```powershell
git clone https://github.com/duongdvh/PC-MASTER.git
cd PC-MASTER
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\Duong.py
```

## Cách dùng

Chọn tính năng trong giao diện. Lưu công việc trước khi hẹn shutdown hoặc đóng ứng dụng. Một số thao tác cần quyền quản trị. Đóng cửa sổ có thể chọn thoát hoặc thu nhỏ tray.

## Cấu hình và biến môi trường

Cấu hình/log tại `%APPDATA%\PCMaster`; trình gỡ cài đặt có thể hỏi giữ/xóa. Không tự cập nhật trong app; dùng Releases.

## Cấu trúc thư mục

- `Duong.py`
- `requirements.txt`
- `requirements-build.txt`
- `installer/`
- `.github/workflows/build-windows.yml`

## Kiểm thử

Mở giao diện trên desktop và điện thoại, thực hiện luồng chính, kiểm tra console và đường dẫn tệp.

## Lộ trình

[CẦN BỔ SUNG] — lộ trình chính thức chưa xác nhận.

## Đóng góp

Hướng dẫn `CONTRIBUTING.md`: [CẦN BỔ SUNG]. Mở issue hoặc PR, giữ phạm vi nhỏ, kiểm tra thay đổi, không commit token hoặc dữ liệu riêng tư.

## Câu hỏi thường gặp

**Gỡ cài đặt?** Windows Settings → Apps; nếu dùng EXE portable thì thoát rồi xóa file. Không tắt Windows Security để chạy bản không tin cậy.

## Giấy phép và liên hệ

Xem điều khoản và phạm vi trong [LICENSE hiện có](LICENSE). Tài liệu này không thay đổi giấy phép hoặc quyền đối với tài nguyên.

Chủ repo / liên hệ: [@duongdvh](https://github.com/duongdvh). Báo lỗi tại [Issues](https://github.com/duongdvh/PC-MASTER/issues).

**Tài liệu chi tiết trước lần chuẩn hóa:** [README.md](https://github.com/duongdvh/PC-MASTER/blob/7214540b9a76d4afb42192cd8e4dad21d3791e7d/README.md). Giữ liên kết để tra cứu hướng dẫn nâng cao và quy tắc cũ; kiểm tra lại nếu mã nguồn thay đổi.
