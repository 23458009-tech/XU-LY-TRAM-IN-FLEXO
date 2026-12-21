def convert_to_cmyk_with_icc(img_rgb, uploaded_icc, gcr_strength=0.65):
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

    # Chuyển đổi RGB -> CMYK có tích hợp tạo kênh Đen (GCR) cho in Flexo
    rgb = np.array(img_rgb, dtype=np.float32) / 255.0
    C = 1.0 - rgb[:, :, 0]
    M = 1.0 - rgb[:, :, 1]
    Y = 1.0 - rgb[:, :, 2]

    # Tìm thành phần trung tính chung của 3 màu để chuyển sang kênh K
    K_base = np.minimum(np.minimum(C, M), Y)
    K = K_base * gcr_strength

    # Rút bớt C, M, Y tương ứng để tránh chồng mực quá dày
    denom = np.maximum(1.0 - K, 1e-5)
    C = np.clip((C - K) / denom, 0.0, 1.0)
    M = np.clip((M - K) / denom, 0.0, 1.0)
    Y = np.clip((Y - K) / denom, 0.0, 1.0)

    cmyk_arr = (np.stack([C, M, Y, K], axis=-1) * 255.0).astype(np.uint8)
    return Image.fromarray(cmyk_arr, mode="CMYK"), False
