import streamlit as st
from PIL import Image, ImageCms
import numpy as np
import io

st.set_page_config(page_title="Flexo Prepress Pro - Tối ưu Độ Trong & Sắc Nét", layout="wide")

st.title("🖨️ Hệ thống Kiểm tra Chế bản & Xuất TIFF Flexo 4 Màu (Pro)")
st.markdown("Tối ưu độ trong trẻo màu sắc, khóa kênh K vùng sáng, bù trừ **Dot Gain** và xuất **`.tif` CMYK (LZW)**.")

# --- SIDEBAR: CẤU HÌNH ICC & THÔNG SỐ FLEXO ---
st.sidebar.header("1. Hồ sơ màu & Tách kênh K")
icc_file = st.sidebar.file_uploader(
    "Tải lên file ICC CMYK (VD: CoatedFOGRA39.icc)", 
    type=["icc", "icm"],
    help="Khuyên dùng CoatedFOGRA39.icc để chuyển đổi màu chuẩn nhất."
)
gcr_strength = st.sidebar.slider(
    "Độ sâu kênh Đen vùng tối - GCR (%)", 
    min_value=0, max_value=100, value=75,
    help="Chỉ tác động vào vùng tối sâu, không làm đục vùng sáng."
)

st.sidebar.header("2. Thông số Kỹ thuật Flexo")
min_dot = st.sidebar.slider("Hạt tram tối thiểu - Min Dot (%)", 1, 6, 3, help="Chống gãy chân tram trên bản Polymer")
max_dot = st.sidebar.slider("Hạt tram tối đa - Max Dot (%)", 82, 98, 90, help="Chống bết mực vùng tối")
dot_gain = st.sidebar.slider("Bù trừ phình tram - Dot Gain (%)", 0, 20, 8, help="Giảm mật độ vùng trung tính (50%)")
tac_limit = st.sidebar.slider("Giới hạn tổng mực - TAC (%)", 220, 300, 260, help="Tổng C+M+Y+K tối đa cho phép")

st.sidebar.header("3. Tăng độ trong & Xuất file")
contrast_boost = st.sidebar.slider("Tăng độ trong & Tương phản (%)", 0, 30, 12, help="Khử lớp sương mù xám khi chuyển sang CMYK")
clean_cyan = st.sidebar.checkbox("Làm sạch nền Xanh Cyan (Khử M, K thừa)", value=True)
clean_yellow = st.sidebar.checkbox("Làm sạch khối Vàng/Đỏ (Khử C, K thừa)", value=True)
dpi_val = st.sidebar.number_input("Độ phân giải xuất (DPI)", min_value=150, max_value=600, value=300)

# --- HÀM CHUYỂN ĐỔI ICC & GCR THÔNG MINH ---
def convert_to_cmyk_smart(img_rgb, uploaded_icc, gcr_pct):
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
            st.sidebar.error(f"Lỗi đọc file ICC: {e}. Đã chuyển về chế độ GCR thông minh.")

    rgb = np.array(img_rgb, dtype=np.float32) / 255.0
    C = 1.0 - rgb[:, :, 0]
    M = 1.0 - rgb[:, :, 1]
    Y = 1.0 - rgb[:, :, 2]

    K_base = np.minimum(np.minimum(C, M), Y)
    K_delayed = np.clip((K_base - 0.25) / 0.75, 0.0, 1.0)
    K = (K_delayed ** 1.2) * (gcr_pct / 100.0)

    denom = np.maximum(1.0 - K, 1e-5)
    C = np.clip((C - K) / denom, 0.0, 1.0)
    M = np.clip((M - K) / denom, 0.0, 1.0)
    Y = np.clip((Y - K) / denom, 0.0, 1.0)

    cmyk_arr = (np.stack([C, M, Y, K], axis=-1) * 255.0).astype(np.uint8)
    return Image.fromarray(cmyk_arr, mode="CMYK"), False

def process_flexo_cmyk(cmyk_img, min_d, max_d, d_gain, tac_max, c_cyan, c_yellow, contrast_pct):
    raw_data = np.array(cmyk_img, dtype=np.float32)
    C_raw, M_raw, Y_raw, K_raw = raw_data[:, :, 0], raw_data[:, :, 1], raw_data[:, :, 2], raw_data[:, :, 3]

    raw_pct = (raw_data / 255.0) * 100.0
    raw_tac = np.sum(raw_pct, axis=-1)
    raw_min_dot_error = np.any((raw_pct > 0.5) & (raw_pct < min_d), axis=-1)
    raw_tac_error = raw_tac > tac_max

    C, M, Y, K = C_raw.copy(), M_raw.copy(), Y_raw.copy(), K_raw.copy()

    if c_cyan:
        cyan_mask = (C > 90) & (Y < 60)
        M = np.where(cyan_mask, M * 0.05, M)
        K = np.where(cyan_mask & (C < 210), 0, K)

    if c_yellow:
        yellow_mask = (Y > 70) & (C < 110)
        C = np.where(yellow_mask, 0, C)
        K = np.where(yellow_mask & (M < 120), 0, K)

    def apply_clear_curve(channel, is_black=False):
        pct = (channel / 255.0) * 100.0
        clean_mask = pct >= 1.5
        x = pct / 100.0

        if not is_black and d_gain > 0:
            gamma = np.log((50.0 - d_gain) / 100.0) / np.log(0.5)
            x = np.power(x, gamma)

        if contrast_pct > 0:
            c_factor = (contrast_pct / 100.0) * 1.5
            x = x - c_factor * np.sin(2 * np.pi * x) / (2 * np.pi)
            x = np.clip(x, 0.0, 1.0)

        pct_curved = np.where(clean_mask, x * 100.0, 0.0)
        pct_curved = np.where(clean_mask & (pct_curved < min_d), min_d, pct_curved)
        pct_curved = np.clip(pct_curved, 0, max_d)
        return (pct_curved / 100.0) * 255.0

    C = apply_clear_curve(C, is_black=False)
    M = apply_clear_curve(M, is_black=False)
    Y = apply_clear_curve(Y, is_black=False)
    K = apply_clear_curve(K, is_black=True)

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
    final_min_dot_error = np.any((final_pct > 0.5) & (final_pct < min_d), axis=-1)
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

def cmyk_to_srgb_preview(cmyk_img, uploaded_icc):
    if uploaded_icc is not None:
        try:
            cmyk_profile = ImageCms.ImageCmsProfile(io.BytesIO(uploaded_icc.getvalue()))
            srgb_profile = ImageCms.createProfile("sRGB")
            transform = ImageCms.buildTransformFromOpenProfiles(
                cmyk_profile, srgb_profile, "CMYK", "RGB",
                renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC
            )
            return ImageCms.applyTransform(cmyk_img, transform)
        except Exception:
            pass
    
    arr = np.array(cmyk_img, dtype=np.float32) / 255.0
    C, M, Y, K = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    R = (1.0 - C) * (1.0 - K)
    G = (1.0 - M) * (1.0 - K)
    B = (1.0 - Y) * (1.0 - K)
    return Image.fromarray((np.stack([R, G, B], axis=-1) * 255.0).astype(np.uint8))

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

    with st.spinner("Đang tối ưu độ trong và tách màu Flexo..."):
        cmyk_initial, used_icc = convert_to_cmyk_smart(rgb_img, icc_file, gcr_strength)
        cmyk_result, cmyk_arr, errors = process_flexo_cmyk(
            cmyk_initial, min_dot, max_dot, dot_gain, tac_limit, clean_cyan, clean_yellow, contrast_boost
        )
        preview_rgb = cmyk_to_srgb_preview(cmyk_result, icc_file)

    # --- NÚT TẢI FILE TIFF (ĐẶT NGAY TRÊN ĐẦU ĐỂ DỄ THẤY) ---
    buf = io.BytesIO()
    cmyk_result.save(
        buf,
        format="TIFF",
        compression="tiff_lzw",
        dpi=(dpi_val, dpi_val)
    )

    st.download_button(
        label="⬇️ TẢI XUỐNG FILE TIFF CHUẨN IN FLEXO (CMYK - NÉN LZW)",
        data=buf.getvalue(),
        file_name=f"{uploaded_file.name.rsplit('.', 1)[0]}_FLEXO_PRO.tif",
        mime="image/tiff",
        type="primary",
        use_container_width=True
    )

    st.markdown("---")
    tab1, tab2 = st.tabs(["🎨 So sánh Độ Trong & Cảnh báo Lỗi", "🔍 Soi Tách Bản 4 Trục (C-M-Y-K)"])

    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("1. Ảnh Gốc (RGB)")
            st.image(rgb_img, use_container_width=True)
        with c2:
            st.subheader("2. Mô phỏng Màu In Flexo (Đã khử mù)")
            st.image(preview_rgb, use_container_width=True)

        st.markdown("---")
        st.subheader("🚨 Bản đồ Cảnh báo Lỗi Chế bản")
        st.markdown(f"🟦 **Xanh dương:** Tram quá nhỏ (`0.5% – {min_dot}%`) dễ gãy chân tram | 🟥 **Đỏ rực:** Vượt tổng mực (`> {tac_limit}%`) dễ bết màu.")

        col_err1, col_err2 = st.columns(2)
        with col_err1:
            st.caption(f"Trước xử lý (Max TAC: {errors['max_tac_before']:.1f}%)")
            st.image(generate_error_overlay(rgb_img, errors["raw_min_dot"], errors["raw_tac"]), use_container_width=True)
        with col_err2:
            st.caption(f"Sau xử lý Flexo (Max TAC: {errors['max_tac_after']:.1f}%)")
            st.image(generate_error_overlay(rgb_img, errors["final_min_dot"], errors["final_tac"]), use_container_width=True)

    with tab2:
        st.subheader("Kiểm tra mật độ hạt tram trên từng trục bản in")
        c_col, m_col, y_col, k_col = st.columns(4)
        channels = [
            (c_col, "Trục Cyan (C)", cmyk_arr[:, :, 0], [0, 255, 255]),
            (m_col, "Trục Magenta (M)", cmyk_arr[:, :, 1], [255, 0, 255]),
            (y_col, "Trục Yellow (Y)", cmyk_arr[:, :, 2], [255, 255, 0]),
