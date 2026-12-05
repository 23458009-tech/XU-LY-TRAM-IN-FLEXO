# FLEXO DOT MASTER V3.2 — SECURITY SHIELD STRICT + PRIVATE

## Bắt buộc bật Private trên Streamlit Cloud
1. Mở ứng dụng → Manage app → Settings → Sharing.
2. Chọn **Only specific people can view this app**.
3. Chỉ mời đúng email.
4. Đặt GitHub repository thành Private và kiểm tra quyền thành viên.
5. Lưu ý: `FDM_DEPLOYMENT_ACCESS="private"` chỉ là chốt cấu hình trong app, không tự thay đổi Sharing của nền tảng.

## Streamlit Secrets
```toml
OPENAI_API_KEY = "YOUR_OPENAI_API_KEY"
FDM_OPENAI_MODEL = "gpt-6.2-sol"
FDM_SECURITY_MODE = "strict"
FDM_DEPLOYMENT_ACCESS = "private"
FDM_ALLOW_AI_CLOUD = "true"
FDM_MAX_UPLOAD_MB = "500"
```

## Quy tắc dữ liệu
- TIFF gốc không được gửi tới OpenAI bởi module AI hiện tại.
- Chỉ preview/crop JPEG và số liệu CMYK tổng hợp được gửi khi người dùng tích checkbox đồng ý và bấm AI Expert.
- Không bật cache cho ảnh.
- Nút XÓA PHIÊN xóa dữ liệu `fdm_*` khỏi session_state và reset uploader.
- API key chỉ đọc từ Streamlit Secrets hoặc environment variables.
- Không ghi ảnh/pixel CMYK vào log.
- AI chỉ đề xuất; không tự sửa pixel.

## Giới hạn phải hiểu
- Nút xóa phiên không thể thu hồi dữ liệu đã gửi tới OpenAI hoặc xóa log của nhà cung cấp/hạ tầng.
- OpenAI API không dùng dữ liệu API để huấn luyện mặc định. Abuse monitoring logs mặc định có thể lưu tối đa 30 ngày. `store=False` không tự bật Zero Data Retention.
- ZDR/Modified Abuse Monitoring cần điều kiện và phê duyệt ở cấp tổ chức; không thể bật bằng code đơn thuần.
- Streamlit Community Cloud dùng hạ tầng cloud; Python không thể bảo đảm xóa vật lý RAM. Với tài liệu có yêu cầu bảo mật hợp đồng cao, cân nhắc máy chủ riêng.
- Giới hạn upload 500 MB không bảo đảm đủ RAM; cần thử tải theo dung lượng thực tế.
