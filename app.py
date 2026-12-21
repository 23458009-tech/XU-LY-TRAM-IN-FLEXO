import streamlit as st
from PIL import Image, ImageCms
import numpy as np
import io

st.set_page_config(page_title="Flexo Prepress Pro - ICC & Cảnh báo lỗi", layout="wide")

st.title("🖨️ Hệ thống Kiểm tra Chế bản & Xuất TIFF Flexo 4 Màu (Pro)")
st.markdown("Tích hợp **GCR tạo kênh K chuẩn Flexo**, lọc kênh màu rác, bù trừ **Dot Gain**, **cảnh báo vùng lỗi** và xuất **`.tif` CMYK (LZW)**.")

# --- SIDEBAR: CẤU HÌNH ICC & THÔNG SỐ FLEXO ---
st.sidebar.header("1. Hồ sơ màu & Tách kênh K")
icc_file = st.sidebar.file_uploader(
    "Tải lên file ICC CMYK (VD: CoatedFOGRA39.icc)", 
    type=["icc", "icm"],
    help="Nếu bỏ trống, hệ thống dùng thuật toán GCR tự động bên dưới."
)
gcr_strength = st.sidebar.slider(
    "Độ đậm kênh Đen tự động - GCR (%)", 
    min_value=0, max_value=100, value=70,
    help="Tăng chỉ số này để trích xuất nhiều độ sâu từ 3 màu CMY sang trục K (chỉ áp dụng khi không dùng file ICC)."
)

st.sidebar.header("2. Thông số Kỹ thuật Flexo")
min_dot = st.sidebar.slider("Hạt tram tối thiểu - Min Dot (%)", 1, 8, 3, help="Chống gãy chân tram trên bản Polymer")
max_dot = st.sidebar.slider("Hạt tram tối đa - Max Dot (%)", 80, 98, 88, help="Chống bết mực vùng tối")
dot_gain = st.sidebar.slider("Bù trừ phình tram - Dot Gain (%)", 0, 20, 10, help="Giảm mật độ vùng trung tính (50%)")
tac_limit = st.sidebar.slider("Giới hạn tổng mực - TAC (%)", 220, 300, 260, help="Tổng C+M+Y+K tối đa cho phép")

st.sidebar.header("3. Tối ưu kênh & Xuất file")
clean_cyan = st.sidebar.checkbox("Làm sạch nền Xanh Cyan (Khử M thừa)", value=True)
clean_yellow = st.sidebar.checkbox("Làm sạch khối Vàng/Đỏ (Khử C thừa)", value=True)
dpi_val = st.sidebar.number_input("Độ phân giải xuất (DPI)", min_value=150, max_value=600, value=300)

# --- HÀM CHUYỂN ĐỔI ICC & GCR ---
def convert_to_cmyk_with_icc(img_rgb, uploaded_icc, gcr_pct):
    if uploaded_icc is not None:
        try:
            srgb_profile = ImageCms.createProfile("sRGB")
            cmyk_profile = ImageCms.ImageCmsProfile(io.BytesIO(uploaded_icc.getvalue()))
            transform = ImageCms.buildTransformFromOpenProfiles(
                srgb_profile,
                cmyk_profile,
                "RGB",
                "CMYK",
                renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
                flags=ImageCms.FLAGS["BLACKPOINTCOMPENSATION"]
            )
            return ImageCms.applyTransform(img_rgb, transform), True
        except Exception as e:
            st.sidebar.error(f"Lỗi đọc file ICC: {e}. Đã chuyển về chế độ GCR tự động.")

    # Chuyển đổi RGB -> CMYK có tích hợp GCR tạo kênh K rõ nét
    rgb = np.array(img_rgb, dtype=np.float32) / 255.0
    C = 1.0 - rgb[:, :, 0]
    M = 1.0 - rgb[:, :, 1]
    Y = 1.0 - rgb[:, :, 2]

    K_base = np.minimum(np.minimum(C, M), Y)
    K = K_base * (gcr_pct / 100.0)

    denom = np.maximum(1.0 - K, 1e-5)
    C = np.clip((C - K) / denom, 0.0, 1.0)
    M = np.clip((M - K) / denom, 0.0, 1.0)
    Y = np.clip((Y - K) / denom, 0.0, 1.0)

    cmyk_arr = (np.stack([C, M, Y, K], axis=-1) * 255.0).astype(np.uint8)
    return Image.fromarray(cmyk_arr, mode="CMYK"), False

def process_flexo_cmyk(cmyk_img, min_d, max_d, d_gain, tac_max, c_cyan, c_yellow):
    raw_data = np.array(cmyk_img, dtype=np.float32)
    C_raw, M_raw, Y_raw, K_raw = raw_data[:, :, 0], raw_data[:, :, 1], raw_data[:, :, 2], raw_data[:, :, 3]

    # Quét cảnh báo lỗi TRƯỚC khi sửa
    raw_pct = (raw_data / 255.0) * 100.0
    raw_tac = np.sum(raw_pct, axis=-1)
    raw_min_dot_error = np.any((raw_pct > 0.2) & (raw_pct < min_d), axis=-1)
    raw_tac_error = raw_tac > tac_max

    C, M, Y, K = C_raw.copy(), M_raw.copy(), Y_raw.copy(), K_raw.copy()

    # 1. Lọc kênh màu rác (Giữ lại kênh K để tạo chiều sâu)
    if c_cyan:
        cyan_mask = (C > 100) & (Y < 50)
        M = np.where(cyan_mask, M * 0.1, M)

    if c_yellow:
        yellow_mask = (Y > 80) & (C < 100)
        C = np.where(yellow_mask, 0, C)

    # 2. Áp đường cong Curves bù Dot Gain
    def apply_curve(channel):
        pct = (channel / 255.0) * 100.0
        non_zero = pct > 0.2
        gamma = np.log((50.0 - d_gain) / 100.0) / np.log(0.5)
        pct_curved = np.where(non_zero, 100.0 * ((pct / 100.0) ** gamma), 0.0)
        pct_curved = np.where(non_zero & (pct_curved < min_d), min_d, pct_curved)
        pct_curved = np.clip(pct_curved, 0, max_d)
        return (pct_curved / 100.0) * 255.0

    C = apply_curve(C)
    M = apply_curve(M)
    Y = apply_curve(Y)
    K = apply_curve(K)

    # 3. Khống chế Tổng lượng mực (TAC)
    total_ink = ((C + M + Y + K) / 255.0) * 100.0
    over_tac = total_ink > tac_max
    if np.any(over_tac):
        scale_factor = np.where(over_tac, tac_max / np.maximum(total_ink, 1e-5), 1.0)
        C *= scale_factor
        M *= scale_factor
        Y *= scale_factor
        K *= scale_factor

    processed_data = np.stack([C, M, Y, K], axis=-1).astype(np.uint8)
    
    final_pct = (processed_data.astype(np.float32) / 255.0) * 100.0
    final_tac = np.sum(final_pct, axis=-1)
    final_min_dot_error = np.any((final_pct > 0.2) & (final_pct < min_d), axis=-1)
    final_tac_error = final_tac > (tac_max + 0.5)

    errors = {
        "raw_min_dot": raw_min_dot_error,
        "raw_tac": raw_tac_error,
        "final_min_dot": final_min_dot_error,
        "final_tac": final_tac_error,
        "max_tac_before": np.max(raw_tac),
        "max_tac_after": np.max(final_tac)
    }

    return Image.fromarray(processed_data, mode="CMYK"), processed_data, errors

def generate_error_overlay(base_rgb, min_dot_mask, tac_mask):
    gray = np.array(base_rgb.convert("L"), dtype=np.float32) * 0.4 + 150
    overlay = np.stack([gray, gray, gray], axis=-1).astype(np.uint8)
    overlay[min_dot_mask] = [0, 102, 255]
    overlay[tac_mask] = [255, 0, 50]
    return Image.fromarray(overlay)

# --- GIAO DIỆN CHÍNH ---
uploaded_file = st.file_uploader("📂 Tải lên file ảnh thiết kế (PNG, JPG, TIFF)", type=["png", "jpg", "jpeg", "tif", "tiff"])

if uploaded_file is not None:
    raw_img = Image.open(uploaded_file)
    if raw_img.mode == "RGBA":
        bg = Image.new("RGB", raw_img.size, (255, 255, 255))
        bg.paste(raw_img, mask=raw_img.split()[3])
        rgb_img = bg
    else:
        rgb_img = raw_img.convert("RGB")

    with st.spinner("Đang phân tích và tách màu Flexo..."):
        cmyk_initial, used_icc = convert_to_cmyk_with_icc(rgb_img, icc_file, gcr_strength)
        cmyk_result, cmyk_arr, errors = process_flexo_cmyk(
            cmyk_initial, min_dot, max_dot, dot_gain, tac_limit, clean_cyan, clean_yellow
        )

    if used_icc:
        st.success("✅ Đã áp dụng thành công hồ sơ màu ICC Profile chuẩn!")
    else:
        st.info(f"ℹ️ Đang tách kênh bằng thuật toán GCR tự động (Độ đậm kênh K: {gcr_strength}%).")

    tab1, tab2 = st.tabs(["🚨 Bản đồ Cảnh báo Lỗi Chế bản", "🔍 Soi Tách Bản 4 Trục (C-M-Y-K)"])

    with tab1:
        st.markdown(f"""
        **Chú giải bản đồ nhiệt kiểm tra lỗi:**
        * 🟦 **Màu Xanh dương:** Vùng có hạt tram quá nhỏ (`0.2% – {min_dot}%`), dễ bị gãy chân tram.
        * 🟥 **Màu Đỏ rực:** Vùng vượt tổng lượng mực cho phép (`> {tac_limit}%`), dễ bị bết mực.
        """)

        col_err1, col_err2 = st.columns(2)
        with col_err1:
            st.subheader(f"Trước xử lý (Max TAC: {errors['max_tac_before']:.1f}%)")
            err_img_before = generate_error_overlay(rgb_img, errors["raw_min_dot"], errors["raw_tac"])
            st.image(err_img_before, use_container_width=True)
            
            pct_dot_err = np.mean(errors["raw_min_dot"]) * 100
            pct_tac_err = np.mean(errors["raw_tac"]) * 100
            st.warning(f"Phát hiện: **{pct_dot_err:.2f}%** diện tích dính tram nhỏ <{min_dot}% | **{pct_tac_err:.2f}%** diện tích vượt mức TAC.")

        with col_err2:
            st.subheader(f"Sau xử lý Flexo (Max TAC: {errors['max_tac_after']:.1f}%)")
            err_img_after = generate_error_overlay(rgb_img, errors["final_min_dot"], errors["final_tac"])
            st.image(err_img_after, use_container_width=True)
            st.success("Đã tự động nâng chân tram an toàn và nén tổng lượng mực về ngưỡng cho phép!")

        st.markdown("---")
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Ảnh Gốc (RGB)")
            st.image(rgb_img, use_container_width=True)
        with c2:
            st.subheader("Mô phỏng Màu In Thực Tế (CMYK)")
            st.image(cmyk_result.convert("RGB"), use_container_width=True)

    with tab2:
        st.subheader("Kiểm tra mật độ hạt tram trên từng trục bản in")
        c_col, m_col, y_col, k_col = st.columns(4)
        channels = [
            (c_col, "Trục Cyan (C)", cmyk_arr[:, :, 0], [0, 255, 255]),
            (m_col, "Trục Magenta (M)", cmyk_arr[:, :, 1], [255, 0, 255]),
            (y_col, "Trục Yellow (Y)", cmyk_arr[:, :, 2], [255, 255, 0]),
            (k_col, "Trục Black (K)", cmyk_arr[:, :, 3], [0, 0, 0]),
        ]
        for col, title, ch_data, color_rgb in channels:
            with col:
                plate = np.ones((ch_data.shape[0], ch_data.shape[1], 3), dtype=np.uint8) * 255
                ratio = ch_data[:, :, None] / 255.0
                plate = (plate * (1 - ratio) + np.array(color_rgb) * ratio).astype(np.uint8)
                max_pct = np.max(ch_data) / 255.0 * 100
                st.image(plate, caption=f"{title} (Max: {max_pct:.1f}%)", use_container_width=True)

    # --- XUẤT FILE TIFF ---
    st.markdown("---")
    buf = io.BytesIO()
    cmyk_result.save(
        buf,
        format="TIFF",
        compression="tiff_lzw",
        dpi=(dpi_val, dpi_val)
    )

    st.download_button(
        label="⬇️ Tải xuống file TIFF chuẩn In Flexo (CMYK - Nén LZW)",
        data=buf.getvalue(),
        file_name=f"{uploaded_file.name.rsplit('.', 1)[0]}_FLEXO_PRO.tif",
        mime="image/tiff",
        type="primary"
    )
