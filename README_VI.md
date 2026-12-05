# FLEXO DOT MASTER V3.1 — AI CLOUD EXPERT APPROVAL

## Cấu hình
- AI runtime: Cloud OpenAI API
- Phân tích: Expert
- Quyền: Approve (người dùng duyệt từng đề xuất)
- Pixel processing: local/server-side NumPy + SciPy, giữ nguyên TIFF CMYK gốc
- AI vision: nhận preview tổng thể + 4 crop; không gửi nguyên TIFF CMYK
- AI output: Structured JSON Schema
- AI không tự sửa pixel và không tự xuất file

## Kiến trúc
1. File Ingestion đọc TIFF/ảnh theo luồng hiện có.
2. Pixel Engine phân tích CMYK trên máy chủ.
3. AI View Builder tạo ảnh preview/crop JPEG.
4. OpenAI Responses API phân tích ảnh và số liệu pixel đã tổng hợp.
5. AI trả về đối tượng, kênh mực gợi ý, vùng trắng, lỗi có thể có, bounding box ước lượng.
6. Người dùng duyệt từng đề xuất.
7. Phiên bản này chỉ lưu danh sách đề xuất được duyệt; chưa chuyển bounding box AI thành pixel mask.
8. Pixel Engine hiện hữu vẫn là nơi duy nhất chỉnh sửa CMYK.

## Cài đặt
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Cấu hình OpenAI API Key
Không ghi khóa trong app.py, GitHub hoặc README.

### Streamlit Cloud
1. Mở ứng dụng trên Streamlit Community Cloud.
2. Mở Manage app / Settings / Secrets.
3. Thêm:
```toml
OPENAI_API_KEY = "YOUR_OPENAI_API_KEY"
FDM_OPENAI_MODEL = "gpt-6.2-sol"
```
4. Lưu Secrets và Reboot app.

### Local Windows
PowerShell:
```powershell
$env:OPENAI_API_KEY="YOUR_OPENAI_API_KEY"
$env:FDM_OPENAI_MODEL="gpt-6.2-sol"
streamlit run app.py
```

## Model
Mặc định `gpt-6.2-sol` theo cấu hình model có khả năng nhận ảnh trong tài liệu API hiện tại. Nếu API project của bạn chưa có quyền model này, đặt `FDM_OPENAI_MODEL` thành một model vision được cấp quyền trong OpenAI API project.

## Workflow
1. Tải ảnh lên.
2. Chạy PHÂN TÍCH CMYK.
3. Nhấn PHÂN TÍCH AI EXPERT.
4. Xem đối tượng, công thức kênh gợi ý, vùng trắng và lỗi.
5. Chọn "Chấp thuận đề xuất này" cho từng mục.
6. Nhấn LƯU CÁC ĐỀ XUẤT ĐÃ DUYỆT.
7. Kiểm tra Neon Review.
8. Chỉ xuất TIFF khi đã xác nhận duyệt.

## Ranh giới kỹ thuật quan trọng
- Bounding box AI là tọa độ xem xét ước lượng, không phải segmentation mask.
- Không được dùng trực tiếp bounding box để thay đổi pixel.
- AI không đo được dot percentage hoặc giá trị CMYK chính xác từ JPEG preview.
- Số liệu CMYK trong báo cáo đến từ Pixel Engine; một số chỉ số là lấy mẫu stride và được ghi rõ.
- Các đề xuất AI không tự động được áp dụng vào ảnh trong V3.1.
- Để tự động áp dụng trong phiên bản tương lai, cần thêm segmentation/mask chính xác, map mask về độ phân giải TIFF gốc, kiểm tra kênh CMYK và yêu cầu duyệt mask trước khi sửa pixel.
- Luôn RIP proof và kiểm tra separations trước khi in.

## Kiểm thử
```bash
python -m unittest discover -s tests -v
python -m py_compile app.py ai_engine/schema.py ai_engine/vision_analyzer.py
```

## Quyền riêng tư và chi phí
Ảnh preview/crop và số liệu pixel tóm tắt được gửi tới OpenAI API khi người dùng nhấn nút AI. TIFF gốc không được gửi qua module này. Dữ liệu API không được dùng để huấn luyện theo mặc định, nhưng abuse-monitoring logs có thể được lưu giữ tối đa 30 ngày theo chính sách hiện hành. API usage được tính phí riêng theo tài khoản API.
