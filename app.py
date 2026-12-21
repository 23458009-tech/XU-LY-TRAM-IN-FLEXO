import streamlit as st
from PIL import Image, ImageCms
import numpy as np
import io

st.set_page_config(page_title="Flexo Prepress Pro", layout="wide")

st.title("🖨️ Hệ thống Kiểm tra Chế bản & Xuất TIFF Flexo 4 Màu (Pro)")
st.markdown("Tối ưu độ trong màu sắc, khóa kênh K vùng sáng, bù trừ **Dot Gain** và xuất **`.tif` CMYK (LZW)**.")

# --- SIDEBAR ---
st.sidebar.header("1. Hồ sơ màu & Tách kênh K")
icc_file = st.sidebar.file_uploader("Tải lên file ICC CMYK (VD: CoatedFOGRA39.icc)", type=["icc", "icm"])
gcr_strength = st.sidebar.slider("Độ sâu kênh Đen vùng tối - GCR (%)", 0, 100, 75)

st.sidebar.header("2. Thông số Kỹ thuật Flexo")
min_dot = st.sidebar.slider("Hạt tram tối thiểu - Min Dot (%)", 1, 6, 3)
max_dot = st.sidebar.slider("Hạt tram tối đa - Max Dot (%)", 82, 98, 90)
dot_gain = st.sidebar.slider("Bù trừ phình tram - Dot Gain (%)", 0, 20, 8)
tac_limit = st.sidebar.slider("Giới hạn tổng mực - TAC (%)", 220, 300, 260)

st.sidebar.header("3. Tăng độ trong & Xuất file")
contrast_boost = st.sidebar.slider("Tăng độ trong & Tương phản (%)", 0, 30, 12)
clean_cyan = st.sidebar.checkbox("Làm sạch nền Xanh Cyan (Khử M, K thừa)", value=True)
clean_yellow = st.sidebar.checkbox("Làm sạch khối Vàng/Đỏ (Khử C, K thừa)", value=True)
dpi_val = st.sidebar.number_input("Độ phân giải xuất (DPI)", min_value=150, max_value=600, value=300)

def convert_to_cmyk_smart(img_rgb, uploaded_icc, gcr_pct):
    if uploaded_icc is not None:
        try:
            srgb_p = ImageCms.createProfile("sRGB")
            cmyk_p = ImageCms.ImageCmsProfile(io.BytesIO(uploaded_icc.getvalue()))
            tf = ImageCms.buildTransformFromOpenProfiles(
                srgb_p, cmyk_p, "RGB", "CMYK",
                renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
                flags=ImageCms.FLAGS["BLACKPOINTCOMPENSATION"]
            )
            return ImageCms.applyTransform(img_rgb, tf), True
        except Exception as e:
            st.sidebar.error(f"Lỗi ICC: {e}")

    rgb = np.array(img_rgb, dtype=np.float32) / 255.0
    C, M, Y = 1.0 - rgb[:, :, 0], 1.0 - rgb[:, :, 1], 1.0 - rgb[:, :, 2]
    K_base = np.minimum(np.minimum(C, M), Y)
    K_delayed = np.clip((K_base - 0.25) / 0.75, 0.0, 1.0)
    K = (K_delayed ** 1.2) * (gcr_pct / 100.0)

    denom = np.maximum(1.0 - K, 1e-5)
    C = np.clip((C - K) / denom, 0.0, 1.0)
    M = np.clip((M - K) / denom, 0.0, 1.0)
    Y = np.clip((Y - K) / denom, 0.0, 1.0)
    return Image.fromarray((np.stack([C, M, Y, K], axis=-1) * 255.0).astype(np.uint8), mode="CMYK"), False

def process_flexo_cmyk(cmyk_img, min_d, max_d, d_gain, tac_max, c_cyan, c_yellow, contrast_pct):
    raw_data = np.array(cmyk_img, dtype=np.float32)
    C, M, Y, K = raw_data[:, :, 0].copy(), raw_data[:, :, 1].copy(), raw_data[:, :, 2].copy(), raw_data[:, :, 3].copy()

    raw_pct = (raw_data / 255.0) * 100.0
    raw_tac = np.sum(raw_pct, axis=-1)
    raw_min_err = np.any((raw_pct > 0.5) & (raw_pct < min_d), axis=-1)
    raw_tac_err = raw_tac > tac_max

    if c_cyan:
        c_mask = (C > 90) & (Y < 60)
        M = np.where(c_mask, M * 0.05, M)
        K = np.where(c_mask & (C < 210), 0, K)

    if c_yellow:
        y_mask = (Y > 70) & (C < 110)
        C = np.where(y_mask, 0, C)
        K = np.where(y_mask & (M < 120), 0, K)

    def apply_curve(ch, is_k=False):
        pct = (ch / 255.0) * 100.0
        clean = pct >= 1.5
        x = pct / 100.0
        if not is_k and d_gain > 0:
            gamma = np.log((50.0 - d_gain) / 100.0) / np.log(0.5)
            x = np.power(x, gamma)
        if contrast_pct > 0:
            cf = (contrast_pct / 100.0) * 1.5
            x = np.clip(x - cf * np.sin(2 * np.pi * x) / (2 * np.pi), 0.0, 1.0)
        out = np.where(clean, x * 100.0, 0.0)
        out = np.where(clean & (out < min_d), min_d, out)
        return (np.clip(out, 0, max_d) / 100.0) * 255.0

    C, M, Y, K = apply_curve(C), apply_curve(M), apply_curve(Y), apply_curve(K, True)

    tot = ((C + M + Y + K) / 255.0) * 100.0
    over = tot > tac_max
    if np.any(over):
        sf = np.where(over, tac_max / np.maximum(tot, 1e-5), 1.0)
        C, M, Y, K = C * sf, M * sf, Y * sf, K * sf

    res = np.stack([C, M, Y, K], axis=-1).astype(np.uint8)
    f_pct = (res.astype(np.float32) / 255.0) * 100.0
    f_tac = np.sum(f_pct, axis=-1)

    errs = {
        "raw_min": raw_min_err,
        "raw_tac": raw_tac_err,
        "fin_min": np.any((f_pct > 0.5) & (f_pct < min_d), axis=-1),
        "fin_tac": f_tac > (tac_max + 0.5),
        "max_b": np.max(raw_tac),
        "max_a": np.max(f_tac)
    }
    return Image.fromarray(res, mode="CMYK"), res, errs

def cmyk_to_preview(cmyk_img, uploaded_icc):
    if uploaded_icc is not None:
        try:
            cp = ImageCms.ImageCmsProfile(io.BytesIO(uploaded_icc.getvalue()))
            sp = ImageCms.createProfile("sRGB")
            tf = ImageCms.buildTransformFromOpenProfiles(cp, sp, "CMYK", "RGB", renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC)
            return ImageCms.applyTransform(cmyk_img, tf)
        except Exception:
            pass
    arr = np.array(cmyk_img, dtype=np.float32) / 255.0
    C, M, Y, K = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    R, G, B = (1.0 - C) * (1.0 - K), (1.0 - M) * (1.0 - K), (1.0 - Y) * (1.0 - K)
    return Image.fromarray((np.stack([R, G, B], axis=-1) * 255.0).astype(np.uint8))

def make_overlay(base_rgb, m_mask, t_mask):
    g = np.array(base_rgb.convert("L"), dtype=np.float32) * 0.4 + 150
    ov = np.stack([g, g, g], axis=-1).astype(np.uint8)
    ov[m_mask] = (0, 102, 255)
    ov[t_mask] = (255, 0, 50)
    return Image.fromarray(ov)

# --- MAIN UI ---
up = st.file_uploader("📂 Tải lên file ảnh thiết kế (PNG, JPG, TIFF)", type=["png", "jpg", "jpeg", "tif", "tiff"])

if up is not None:
    raw = Image.open(up)
    if raw.mode == "RGBA":
        rgb_img = Image.new("RGB", raw.size, (255, 255, 255))
        rgb_img.paste(raw, mask=raw.split()[3])
    else:
        rgb_img = raw.convert("RGB")

    with st.spinner("Đang xử lý tách màu Flexo..."):
        cmyk_init, _ = convert_to_cmyk_smart(rgb_img, icc_file, gcr_strength)
        cmyk_res, cmyk_arr, errs = process_flexo_cmyk(
            cmyk_init, min_dot, max_dot, dot_gain, tac_limit, clean_cyan, clean_yellow, contrast_boost
        )
        prev_rgb = cmyk_to_preview(cmyk_res, icc_file)

    buf = io.BytesIO()
    cmyk_res.save(buf, format="TIFF", compression="tiff_lzw", dpi=(dpi_val, dpi_val))

    st.download_button(
        label="⬇️ TẢI XUỐNG FILE TIFF CHUẨN IN FLEXO (CMYK - NÉN LZW)",
        data=buf.getvalue(),
        file_name=f"{up.name.rsplit('.', 1)[0]}_FLEXO_PRO.tif",
        mime="image/tiff",
        type="primary",
        use_container_width=True
    )

    st.markdown("---")
    t1, t2 = st.tabs(["🎨 So sánh & Cảnh báo Lỗi", "🔍 Soi Tách Bản 4 Trục (C-M-Y-K)"])

    with t1:
        c1, c2 = st.columns(2)
        c1.subheader("1. Ảnh Gốc (RGB)")
        c1.image(rgb_img, use_container_width=True)
        c2.subheader("2. Mô phỏng Màu In Flexo")
        c2.image(prev_rgb, use_container_width=True)

        st.markdown("---")
        st.subheader("🚨 Bản đồ Cảnh báo Lỗi Chế bản")
        st.markdown(f"🟦 **Xanh dương:** Tram quá nhỏ (`0.5% – {min_dot}%`) | 🟥 **Đỏ rực:** Vượt tổng mực (`> {tac_limit}%`)")
        e1, e2 = st.columns(2)
        e1.caption(f"Trước xử lý (Max TAC: {errs['max_b']:.1f}%)")
        e1.image(make_overlay(rgb_img, errs["raw_min"], errs["raw_tac"]), use_container_width=True)
        e2.caption(f"Sau xử lý (Max TAC: {errs['max_a']:.1f}%)")
        e2.image(make_overlay(rgb_img, errs["fin_min"], errs["fin_tac"]), use_container_width=True)

    with t2:
        st.subheader("Kiểm tra mật độ hạt tram trên từng trục bản in")
        cols = st.columns(4)
        names = ("Trục Cyan (C)", "Trục Magenta (M)", "Trục Yellow (Y)", "Trục Black (K)")
        tints = ((0, 255, 255), (255, 0, 255), (255, 255, 0), (0, 0, 0))
        for i in range(4):
            ch = cmyk_arr[:, :, i]
            plate = np.ones((ch.shape[0], ch.shape[1], 3), dtype=np.uint8) * 255
            r = ch[:, :, None] / 255.0
            plate = (plate * (1 - r) + np.array(tints[i]) * r).astype(np.uint8)
            cols[i].image(plate, caption=f"{names[i]} (Max: {np.max(ch)/2.55:.1f}%)", use_container_width=True)
