# Checklist triển khai FLEXO AI INTELLIGENCE V3.1

- [ ] Cập nhật toàn bộ thư mục dự án lên GitHub.
- [ ] Kiểm tra `requirements.txt` có `openai`.
- [ ] Thêm `OPENAI_API_KEY` trong Streamlit Cloud Secrets.
- [ ] Không commit secrets.toml có API key thật.
- [ ] Reboot ứng dụng.
- [ ] Tải TIFF CMYK 8-bit và chạy Pixel Analysis.
- [ ] Nhấn AI Expert, kiểm tra báo cáo JSON.
- [ ] Kiểm tra từng checkbox approve.
- [ ] Lưu kế hoạch duyệt.
- [ ] Xác nhận ảnh gốc và `result["processed"]` không đổi sau khi AI chạy.
- [ ] Duyệt Neon Review và xuất TIFF.
- [ ] Thử lỗi API key sai, model không có quyền, timeout, và ảnh preview lỗi.
