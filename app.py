import asyncio
import gradio as gr
import edge_tts

from src.pipeline import create_project


# ============================================================
# 01. Voice Configuration
# ============================================================

EDGE_VOICE_CACHE = None

ALIYUN_VOICES = [
    ("芊悦 · 阳光自然女声 / Cherry", "Cherry"),
    ("苏瑶 · 温柔女声 / Serena", "Serena"),
    ("晨煦 · 温暖男声 / Ethan", "Ethan"),
    ("千雪 · 可爱女声 / Chelsie", "Chelsie"),
    ("茉兔 · 活泼女声 / Momo", "Momo"),
    ("十三 · 个性女声 / Vivian", "Vivian"),
    ("月白 · 帅气男声 / Moon", "Moon"),
    ("Maia · 知性温柔女声", "Maia"),
    ("Kai · 沉稳男声", "Kai"),
    ("Nofish · 特殊发音男声", "Nofish"),
]


def get_edge_voice_list():
    """Get and cache the available Edge-TTS voices."""
    global EDGE_VOICE_CACHE

    if EDGE_VOICE_CACHE is None:
        try:
            EDGE_VOICE_CACHE = asyncio.run(edge_tts.list_voices())
        except Exception:
            EDGE_VOICE_CACHE = []

    return EDGE_VOICE_CACHE


def get_voice_options(provider, language):
    """Return voice choices and the default voice."""

    if provider == "aliyun":
        return ALIYUN_VOICES, "Cherry"

    if provider == "voxcpm":
        import requests
        from src.config import VOXCPM_SERVICE_URL

        try:
            response = requests.get(
                f"{VOXCPM_SERVICE_URL}/profiles",
                timeout=5,
            )
            response.raise_for_status()
            profiles = response.json().get("profiles", [])

            choices = []

            language_names = {
                "zh": "中文",
                "en": "英文",
            }

            for profile in profiles:
                if language not in profile.get("languages", []):
                    continue

                profile_id = profile.get("id", "")
                profile_name = profile.get("name", profile_id)

                choices.append(
                    (
                        f"{profile_name} · {language_names.get(language, language)}",
                        profile_id,
                    )
                )

            if choices:
                default_voice = (
                    "personal_male"
                    if any(v == "personal_male" for _, v in choices)
                    else choices[0][1]
                )
                return choices, default_voice

        except Exception as e:
            print(f"VoxCPM 档案获取失败：{e}")

        return [], None

    voices = get_edge_voice_list()

    if language == "zh":
        prefix = "zh-CN"
        default_voice = "zh-CN-XiaoxiaoNeural"
        fallback = [
            ("晓晓 · 中文女声 / Xiaoxiao", "zh-CN-XiaoxiaoNeural"),
            ("云希 · 中文男声 / Yunxi", "zh-CN-YunxiNeural"),
        ]
    else:
        prefix = "en-"
        default_voice = "en-US-AriaNeural"
        fallback = [
            ("Aria · 英文女声", "en-US-AriaNeural"),
            ("Guy · 英文男声", "en-US-GuyNeural"),
        ]

    choices = []

    for item in voices:
        short_name = item.get("ShortName", "")
        locale = item.get("Locale", "")

        if not short_name:
            continue

        if locale.startswith(prefix):
            gender = (
                "女声"
                if item.get("Gender") == "Female"
                else "男声"
            )
            choices.append(
                (f"{short_name} · {gender}", short_name)
            )

    if not choices:
        choices = fallback

    if not any(value == default_voice for _, value in choices):
        default_voice = choices[0][1]

    return choices, default_voice


def update_voice_options(provider, language):
    """Update the voice dropdown when provider or language changes."""

    choices, default_voice = get_voice_options(
        provider,
        language,
    )

    return gr.update(
        choices=choices,
        value=default_voice,
    )


# ============================================================
# 02. Interface CSS
# ============================================================

CSS = """
:root {
    --tm-bg: #080d18;
    --tm-panel: #101a2b;
    --tm-panel-soft: #0d1727;
    --tm-line: rgba(135, 169, 210, .16);
    --tm-text: #e8f0fb;
    --tm-muted: #8fa2bc;
    --tm-cyan: #55d9e8;
    --tm-blue: #528cff;
}

.gradio-container {
    max-width: 1440px !important;
    margin: 0 auto !important;
    padding: 18px 28px 42px !important;
    background:
        radial-gradient(ellipse at 12% 0%, rgba(44, 112, 170, .18), transparent 34%),
        radial-gradient(ellipse at 92% 8%, rgba(46, 78, 155, .15), transparent 30%),
        var(--tm-bg) !important;
    color: var(--tm-text) !important;
}

body, .dark {
    background: var(--tm-bg) !important;
}

.gradio-container,
.gradio-container * {
    scrollbar-color: #334760 transparent;
}

.tm-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
    padding: 10px 4px 22px;
    border-bottom: 1px solid var(--tm-line);
}

.tm-brand {
    display: flex;
    align-items: center;
    gap: 12px;
}

.tm-logo {
    display: flex;
    align-items: center;
    justify-content: center;
    flex: 0 0 52px;
    width: 52px;
    height: 44px;
    white-space: nowrap;
    border-radius: 13px;
    color: #07121e;
    font-size: 14px;
    font-weight: 900;
    letter-spacing: -1px;
    background: linear-gradient(135deg, #6be7e7, #5b91ff);
    box-shadow: 0 0 28px rgba(77, 205, 230, .22);
}

.tm-logo span { color: #07121e; }

.tm-brand-title {
    color: #f0f6ff;
    font-size: 21px;
    font-weight: 800;
    letter-spacing: -.5px;
}

.tm-brand-sub {
    color: #7188a7;
    font-size: 9px;
    letter-spacing: 2.3px;
    margin-top: 2px;
}

.tm-header-right {
    display: flex;
    align-items: center;
    gap: 9px;
    color: #8298b5;
    font-size: 10px;
    letter-spacing: 1.3px;
}

.tm-status-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #42d6a4;
    box-shadow: 0 0 10px rgba(66, 214, 164, .8);
}

.tm-version {
    padding: 5px 9px;
    border: 1px solid var(--tm-line);
    border-radius: 20px;
    color: #a9bdd7;
    letter-spacing: .5px;
}

.tm-intro {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 24px;
    padding: 30px 4px 26px;
}

.tm-eyebrow {
    color: var(--tm-cyan);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 2px;
}

.tm-intro h1 {
    color: #f1f6ff;
    font-size: clamp(25px, 3vw, 35px);
    font-weight: 800;
    letter-spacing: -1px;
    margin: 9px 0 7px;
}

.tm-intro p, .tm-advanced-heading p {
    color: var(--tm-muted);
    font-size: 13px;
    margin: 0;
}

.tm-workflow {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 11px 14px;
    border: 1px solid var(--tm-line);
    border-radius: 12px;
    background: rgba(16, 26, 43, .68);
}

.tm-step {
    display: flex;
    align-items: center;
    gap: 7px;
    color: #8295af;
    font-size: 11px;
    white-space: nowrap;
}

.tm-step b {
    display: grid;
    place-items: center;
    width: 23px;
    height: 23px;
    border-radius: 7px;
    color: #9cb0c9;
    background: #1b2a40;
    font-size: 10px;
}

.tm-step.active { color: #e5f8ff; }
.tm-step.active b {
    color: #07131d;
    background: linear-gradient(135deg, #66e4e4, #66a3ff);
}

/* Improve contrast for inactive workflow steps */
.tm-step:not(.active) {
    color: #b3c2d5;
}
.tm-step:not(.active) b {
    color: #d8e6f6;
    background: #263951;
    border: 1px solid #3b526d;
}

.tm-workflow i {
    width: 20px;
    height: 1px;
    background: #34465e;
}

.tm-main-grid { gap: 18px !important; }

.tm-panel {
    min-width: 0;
    padding: 22px !important;
    border: 1px solid var(--tm-line);
    border-radius: 16px;
    background: linear-gradient(160deg, rgba(19, 31, 50, .96), rgba(12, 21, 36, .96));
    box-shadow: 0 14px 40px rgba(0, 0, 0, .14);
}

.tm-section-head, .tm-result-heading {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 17px;
}

.tm-section-number {
    display: grid;
    place-items: center;
    flex: 0 0 34px;
    width: 34px;
    height: 34px;
    border: 1px solid rgba(85, 217, 232, .3);
    border-radius: 10px;
    color: var(--tm-cyan);
    background: rgba(85, 217, 232, .08);
    font-size: 12px;
    font-weight: 800;
}

.tm-section-title {
    color: #edf5ff;
    font-size: 16px;
    font-weight: 750;
}

.tm-section-desc {
    color: #7188a5;
    font-size: 9px;
    letter-spacing: 1.2px;
    margin-top: 3px;
}

.tm-divider {
    height: 1px;
    margin: 20px 0;
    background: var(--tm-line);
}

.tm-hint {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    padding: 10px 12px;
    border: 1px solid rgba(85, 217, 232, .14);
    border-radius: 9px;
    color: #92a9c2;
    background: rgba(61, 167, 190, .06);
    font-size: 11px;
    line-height: 1.6;
}

.tm-hint-icon { color: var(--tm-cyan); }

/* Radio choices: override Gradio's pale default button surface */
.tm-choice label,
.tm-choice .wrap label,
.tm-choice [role="radio"] {
    color: #dce8f6 !important;
    background: #1a2a40 !important;
    border: 1px solid #3a526e !important;
    border-radius: 9px !important;
    opacity: 1 !important;
    box-shadow: none !important;
}

.tm-choice label span,
.tm-choice .wrap label span,
.tm-choice [role="radio"] span {
    color: #dce8f6 !important;
    opacity: 1 !important;
}

.tm-choice label:has(input:checked),
.tm-choice .wrap label:has(input:checked),
.tm-choice [role="radio"][aria-checked="true"] {
    color: #f3fbff !important;
    background: rgba(46, 137, 174, .28) !important;
    border: 1px solid #50cddd !important;
    box-shadow: inset 0 0 0 1px rgba(80, 205, 221, .12) !important;
}

.tm-choice label:has(input:checked) span,
.tm-choice .wrap label:has(input:checked) span,
.tm-choice [role="radio"][aria-checked="true"] span {
    color: #f3fbff !important;
}

.tm-choice input[type="radio"] {
    accent-color: #42cddd !important;
    opacity: 1 !important;
}

.tm-choice label:hover,
.tm-choice .wrap label:hover,
.tm-choice [role="radio"]:hover {
    border-color: #5c9fbd !important;
    background: #223750 !important;
}

.tm-script textarea {
    min-height: 275px !important;
    line-height: 1.8 !important;
    font-size: 14px !important;
}

.tm-advanced-heading {
    display: flex;
    justify-content: space-between;
    padding: 28px 4px 14px;
}

.tm-advanced-heading h2 {
    color: #edf5ff;
    font-size: 20px;
    margin: 5px 0;
}

.tm-advanced-panel {
    padding: 12px 18px !important;
}

.tm-generate-intro {
    text-align: center;
    padding: 28px 10px 12px;
}

.tm-generate-title {
    color: #eff7ff;
    font-size: 21px;
    font-weight: 750;
    margin: 7px 0 5px;
}

.tm-generate-desc {
    color: var(--tm-muted);
    font-size: 12px;
}

.generate-btn {
    min-height: 58px !important;
    margin: 8px 0 26px !important;
    border: 1px solid rgba(117, 235, 244, .5) !important;
    border-radius: 13px !important;
    color: #06131e !important;
    background: linear-gradient(100deg, #65e1df, #6c9fff) !important;
    box-shadow: 0 8px 28px rgba(73, 173, 222, .2) !important;
    font-size: 15px !important;
    font-weight: 850 !important;
    letter-spacing: .4px;
    transition: transform .18s ease, box-shadow .18s ease !important;
}

.generate-btn:hover {
    transform: translateY(-1px);
    box-shadow: 0 12px 34px rgba(73, 173, 222, .3) !important;
}

.tm-result-heading { margin: 8px 0 15px; }

.tm-result-card {
    min-width: 0;
    padding: 16px !important;
    border: 1px solid var(--tm-line);
    border-radius: 14px;
    background: rgba(16, 26, 43, .8);
}

.tm-footer {
    display: flex;
    justify-content: space-between;
    padding: 25px 4px 0;
    border-top: 1px solid var(--tm-line);
    color: #617691;
    font-size: 9px;
    letter-spacing: 1.8px;
}

.gradio-container label,
.gradio-container .wrap label {
    color: #b9c9dc !important;
    font-size: 11px !important;
    font-weight: 650 !important;
    letter-spacing: .2px;
}

.gradio-container input,
.gradio-container textarea,
.gradio-container button,
.gradio-container [role="listbox"],
.gradio-container .block {
    border-color: var(--tm-line) !important;
}

.gradio-container input,
.gradio-container textarea {
    color: #e8f1fb !important;
}

.gradio-container textarea,
.gradio-container input:not([type="checkbox"]):not([type="radio"]) {
    background: rgba(7, 14, 25, .7) !important;
}

.gradio-container .block,
.gradio-container .form,
.gradio-container .wrap {
    background-color: transparent;
}

.gradio-container .accordion {
    border: 1px solid var(--tm-line) !important;
    border-radius: 12px !important;
    background: rgba(13, 23, 39, .72) !important;
}

.gradio-container .accordion > button {
    color: #dce9f8 !important;
    font-weight: 700 !important;
}

.gradio-container .tabs button {
    color: #a9bdd4 !important;
}

.gradio-container .selected {
    color: #e9fbff !important;
}

.gradio-container .file-preview,
.gradio-container .audio-container,
.gradio-container .video-container {
    border-radius: 10px !important;
}


/* ---------------------------------------------------------
   Global dark-theme contrast pass for ALL later form controls
   Covers uploaders, radio groups, checkboxes, dropdowns,
   sliders, accordions, and their helper/empty-state text.
   --------------------------------------------------------- */

/* Keep all standard control labels readable on dark panels. */
.gradio-container label,
.gradio-container legend,
.gradio-container .svelte-1gfkn6j,
.gradio-container [data-testid="block-info"],
.gradio-container .wrap > span,
.gradio-container .wrap > p {
    color: #d2deed !important;
    opacity: 1 !important;
}

/* File upload cards and drag-and-drop zones. */
.gradio-container [data-testid="file-upload"],
.gradio-container [data-testid="file-upload"] > div,
.gradio-container .upload-container,
.gradio-container .file-upload,
.gradio-container .file-preview,
.gradio-container .file-preview > div,
.gradio-container .uploading,
.gradio-container [data-testid="dropzone"] {
    color: #dce8f6 !important;
    background: #111f32 !important;
    border-color: #405873 !important;
    opacity: 1 !important;
}

.gradio-container [data-testid="file-upload"] *,
.gradio-container .upload-container *,
.gradio-container .file-upload *,
.gradio-container .file-preview *,
.gradio-container [data-testid="dropzone"] * {
    color: #dce8f6 !important;
    opacity: 1 !important;
}

/* Upload buttons: never use the default white button surface. */
.gradio-container [data-testid="file-upload"] button,
.gradio-container .upload-container button,
.gradio-container .file-upload button,
.gradio-container button.upload-button,
.gradio-container .file-preview button {
    color: #e8f4ff !important;
    background: #203650 !important;
    border: 1px solid #4b6888 !important;
    border-radius: 8px !important;
}

.gradio-container [data-testid="file-upload"] button:hover,
.gradio-container .upload-container button:hover,
.gradio-container .file-upload button:hover,
.gradio-container .file-preview button:hover {
    color: #ffffff !important;
    background: #294765 !important;
    border-color: #65cddd !important;
}

/* Empty uploader instructions and icons. */
.gradio-container [data-testid="file-upload"] p,
.gradio-container [data-testid="file-upload"] span,
.gradio-container [data-testid="file-upload"] svg,
.gradio-container .upload-container p,
.gradio-container .upload-container span,
.gradio-container .upload-container svg,
.gradio-container [data-testid="dropzone"] p,
.gradio-container [data-testid="dropzone"] span,
.gradio-container [data-testid="dropzone"] svg {
    color: #b9cbe0 !important;
    fill: currentColor;
    opacity: 1 !important;
}

/* Radio controls everywhere, including image-fit and subtitle settings. */
.gradio-container [role="radio"],
.gradio-container [role="radiogroup"] label,
.gradio-container fieldset label:has(input[type="radio"]) {
    color: #dce8f6 !important;
    background: #1a2a40 !important;
    border: 1px solid #3a526e !important;
    opacity: 1 !important;
}

.gradio-container [role="radio"] *,
.gradio-container [role="radiogroup"] label * {
    color: #dce8f6 !important;
    opacity: 1 !important;
}

.gradio-container [role="radio"][aria-checked="true"],
.gradio-container [role="radiogroup"] label:has(input:checked),
.gradio-container fieldset label:has(input[type="radio"]:checked) {
    color: #f4fcff !important;
    background: rgba(37, 132, 166, .34) !important;
    border-color: #55d8e6 !important;
}

.gradio-container [role="radio"][aria-checked="true"] *,
.gradio-container [role="radiogroup"] label:has(input:checked) * {
    color: #f4fcff !important;
}

/* Checkbox labels and checkbox cards. */
.gradio-container label:has(input[type="checkbox"]),
.gradio-container [role="checkbox"] {
    color: #dce8f6 !important;
    opacity: 1 !important;
}
.gradio-container label:has(input[type="checkbox"]) span,
.gradio-container [role="checkbox"] span {
    color: #dce8f6 !important;
    opacity: 1 !important;
}
.gradio-container input[type="checkbox"],
.gradio-container input[type="radio"] {
    accent-color: #55d8e6 !important;
}

/* Dropdowns and selected values. */
.gradio-container [role="combobox"],
.gradio-container [role="listbox"],
.gradio-container [role="option"],
.gradio-container [data-testid="dropdown"] {
    color: #e4eef9 !important;
    background-color: #111f32 !important;
    border-color: #405873 !important;
}
.gradio-container [role="option"] * {
    color: #dce8f6 !important;
}
.gradio-container [role="option"][aria-selected="true"] {
    background: #24445f !important;
    color: #ffffff !important;
}

/* Sliders: values, tick labels, and helper text. */
.gradio-container input[type="range"] {
    accent-color: #55d8e6 !important;
}
.gradio-container input[type="range"] + span,
.gradio-container .slider-label,
.gradio-container .range-slider,
.gradio-container [data-testid="slider"] * {
    color: #d2deed !important;
    opacity: 1 !important;
}

/* Accordion headings and secondary descriptions. */
.gradio-container .accordion,
.gradio-container .accordion button,
.gradio-container .accordion button span,
.gradio-container .accordion p {
    color: #dce8f6 !important;
    opacity: 1 !important;
}

/* Disabled controls remain distinguishable rather than washed out. */
.gradio-container button:disabled,
.gradio-container input:disabled,
.gradio-container [aria-disabled="true"] {
    color: #9aacc2 !important;
    opacity: .82 !important;
}

/* Preserve the bright primary action while keeping other buttons dark. */
.gradio-container button:not(.generate-btn):not([data-testid="copy"]):not([aria-label*="Close"]) {
    color: #dce8f6;
}

/* Remove pale label chips/backgrounds from the requested section headings.
   Scoped to image-fit, video-fit, and generated-result controls only. */
.gradio-container .tm-heading-clean,
.gradio-container .tm-heading-clean > label,
.gradio-container .tm-heading-clean > .wrap,
.gradio-container .tm-heading-clean .wrap,
.gradio-container .tm-heading-clean [data-testid="block-label"],
.gradio-container .tm-heading-clean legend,
.gradio-container .tm-heading-clean label {
    background: transparent !important;
    background-color: transparent !important;
    box-shadow: none !important;
}

.gradio-container .tm-heading-clean > label,
.gradio-container .tm-heading-clean [data-testid="block-label"],
.gradio-container .tm-heading-clean legend {
    color: #dce8f6 !important;
    border: 0 !important;
    padding-left: 0 !important;
    padding-right: 0 !important;
}

.gradio-container .tm-heading-clean label span,
.gradio-container .tm-heading-clean legend span {
    color: #dce8f6 !important;
    background: transparent !important;
}

.tm-result-heading,
.tm-result-heading .tm-section-title,
.tm-result-heading .tm-section-desc {
    background: transparent !important;
    box-shadow: none !important;
}

footer { display: none !important; }

@media (max-width: 900px) {
    .gradio-container { padding: 12px 14px 30px !important; }
    .tm-intro { align-items: flex-start; flex-direction: column; }
    .tm-workflow { width: 100%; box-sizing: border-box; justify-content: space-between; }
    .tm-panel { padding: 16px !important; }
}

@media (max-width: 560px) {
    .tm-header-right { display: none; }
    .tm-workflow { gap: 5px; padding: 9px; }
    .tm-step { gap: 4px; font-size: 9px; }
    .tm-workflow i { width: 9px; }
}
"""


# ============================================================
# 03. Generate Function
# ============================================================

def generate(
    text,
    provider,
    language,
    voice,
    rate,
    mode,
    background_mode,
    background_image,
    background_video,
    wave_style,
    vinyl_speed,
    background_color,
    image_fit,
    video_fit,
    vinyl_size,
    vinyl_x,
    vinyl_y,
    wave_color,
    wave_height,
    music_enabled,
    background_music,
    music_volume,
    music_loop,
    music_fade_in,
    music_fade_out,
    width,
    height,
    subtitle_font_size,
    subtitle_max_chars,
    subtitle_position,
    subtitle_outline,
):
    """Create audio, subtitle and video files."""

    if not text or not text.strip():
        raise gr.Error(
            "请输入需要转换的文字 / Please enter some text."
        )

    if mode == "Audio + video":

        if background_mode == "image" and not background_image:
            raise gr.Error(
                "请上传背景图片 / Please upload a background image."
            )

        if background_mode == "video" and not background_video:
            raise gr.Error(
                "请上传背景视频 / Please upload a background video."
            )

        if music_enabled and not background_music:
            raise gr.Error(
                "请上传背景音乐 / Please upload background music."
            )

    elif music_enabled:
        raise gr.Error(
            "背景音乐仅用于视频输出 / "
            "Background music is available for video output only."
        )

    try:
        result = create_project(
            text=text,
            provider=provider,
            language=language,
            output_base="output/web-created",
            voice=(voice or "").strip(),
            rate=rate,
            make_video_file=(mode == "Audio + video"),

            width=int(width),
            height=int(height),

            subtitle_font_size=int(subtitle_font_size),
            subtitle_max_chars=int(subtitle_max_chars),
            subtitle_position=subtitle_position,
            subtitle_outline=subtitle_outline,

            background_mode=background_mode,
            background_image=background_image or "",
            background_video=background_video or "",

            wave_style=wave_style,
            vinyl_speed=vinyl_speed,
            background_color=background_color,
            image_fit=image_fit,
            video_fit=video_fit,

            vinyl_size=int(vinyl_size),
            vinyl_x=int(vinyl_x),
            vinyl_y=int(vinyl_y),

            wave_color=wave_color,
            wave_height=int(wave_height),

            background_music=background_music or "",
            music_enabled=music_enabled,
            music_volume=float(music_volume),
            music_loop=music_loop,
            music_fade_in=float(music_fade_in),
            music_fade_out=float(music_fade_out),
        )

    except Exception as exc:
        raise gr.Error(str(exc)) from exc

    return (
        result.get("audio"),
        result.get("subtitle"),
        result.get("video"),
        "\n".join(
            f"{key}: {value}"
            for key, value in result.items()
        ),
    )


# ============================================================
# 04. Gradio Application
# ============================================================

with gr.Blocks(
    title="Text2Media | AI Media Studio",
    theme=gr.themes.Base(
        primary_hue="cyan",
        secondary_hue="blue",
        neutral_hue="slate",
    ),
    css=CSS,
) as demo:

    # --------------------------------------------------------
    # Header / Brand
    # --------------------------------------------------------

    gr.HTML(
        """
        <div class="tm-header">
            <div class="tm-brand">
                <div class="tm-logo"><span>T2M</span></div>
                <div>
                    <div class="tm-brand-title">Text2Media</div>
                    <div class="tm-brand-sub">AI MEDIA STUDIO</div>
                </div>
            </div>
            <div class="tm-header-right">
                <span class="tm-status-dot"></span>
                <span>LOCAL WORKSPACE</span>
                <span class="tm-version">v1.1.0</span>
            </div>
        </div>
        <div class="tm-intro">
            <div>
                <div class="tm-eyebrow">CREATE · SYNTHESIZE · PUBLISH</div>
                <h1>把文字，变成声音与影像。</h1>
                <p>从语音合成到字幕与视频，在一个工作台完成你的创作。</p>
            </div>
            <div class="tm-workflow">
                <div class="tm-step active"><b>01</b><span>内容与语音</span></div>
                <i></i>
                <div class="tm-step"><b>02</b><span>画面与声音</span></div>
                <i></i>
                <div class="tm-step"><b>03</b><span>生成与导出</span></div>
            </div>
        </div>
        """
    )

    # --------------------------------------------------------
    # Main Creation Workspace
    # --------------------------------------------------------

    with gr.Row(equal_height=False, elem_classes=["tm-main-grid"]):

        # LEFT: script and voice
        with gr.Column(scale=7, min_width=420, elem_classes=["tm-panel"]):

            gr.HTML(
                """
                <div class="tm-section-head">
                    <div class="tm-section-number">01</div>
                    <div>
                        <div class="tm-section-title">创作内容</div>
                        <div class="tm-section-desc">SCRIPT EDITOR · 输入要转换的文字</div>
                    </div>
                </div>
                """
            )

            text = gr.Textbox(
                label="文稿内容 / SCRIPT",
                placeholder=(
                    "在这里粘贴或输入你的文稿……\n\n"
                    "建议按自然段落组织内容，系统会自动分句合成语音并生成同步字幕。"
                ),
                lines=13,
                max_lines=24,
                elem_classes=["tm-script"],
            )

            gr.HTML('<div class="tm-divider"></div>')

            gr.HTML(
                """
                <div class="tm-section-head">
                    <div class="tm-section-number">02</div>
                    <div>
                        <div class="tm-section-title">语音引擎</div>
                        <div class="tm-section-desc">VOICE ENGINE · 选择服务、语言与声音</div>
                    </div>
                </div>
                """
            )

            with gr.Row():
                provider = gr.Dropdown(
                    choices=[
                        ("Edge-TTS · 免费在线语音", "edge"),
                        ("阿里云百炼 · Qwen TTS", "aliyun"),
                        ("VoxCPM · 本地语音克隆", "voxcpm"),
                    ],
                    value="edge",
                    label="语音服务 / PROVIDER",
                    scale=3,
                )
                language = gr.Dropdown(
                    choices=[
                        ("中文 / Chinese", "zh"),
                        ("英文 / English", "en"),
                    ],
                    value="zh",
                    label="合成语言 / LANGUAGE",
                    scale=2,
                )

            initial_voice_choices, initial_voice = get_voice_options("edge", "zh")

            with gr.Row():
                voice = gr.Dropdown(
                    choices=initial_voice_choices,
                    value=initial_voice,
                    label="声音档案 / VOICE PROFILE",
                    allow_custom_value=False,
                    scale=3,
                )
                rate = gr.Textbox(
                    value="+0%",
                    label="语速 / RATE",
                    placeholder="+10% / -10%",
                    scale=1,
                )

            gr.HTML(
                """
                <div class="tm-hint">
                    <span class="tm-hint-icon">✦</span>
                    VoxCPM 使用本地声音档案；选择语言后，列表会自动筛选可用的标准声音与个人克隆声音。
                </div>
                """
            )

        # RIGHT: output mode and visual background
        with gr.Column(scale=5, min_width=330, elem_classes=["tm-panel"]):

            gr.HTML(
                """
                <div class="tm-section-head">
                    <div class="tm-section-number">03</div>
                    <div>
                        <div class="tm-section-title">输出与画面</div>
                        <div class="tm-section-desc">OUTPUT & VISUAL · 选择作品形式</div>
                    </div>
                </div>
                """
            )

            mode = gr.Radio(
                choices=[
                    ("仅音频", "Audio only"),
                    ("音频 + 视频", "Audio + video"),
                ],
                value="Audio + video",
                label="输出类型 / OUTPUT",
                elem_classes=["tm-choice"],
            )

            gr.HTML('<div class="tm-divider"></div>')

            background_mode = gr.Radio(
                choices=[
                    ("纯色", "solid"),
                    ("黑胶唱片", "vinyl"),
                    ("动态音波", "wave"),
                    ("本地图片", "image"),
                    ("本地视频", "video"),
                ],
                value="vinyl",
                label="视频背景 / BACKGROUND",
                elem_classes=["tm-choice"],
            )

            background_color = gr.ColorPicker(
                label="背景颜色 / BACKGROUND COLOR",
                value="#202020",
            )

            background_image = gr.File(
                label="上传背景图片 / IMAGE",
                file_types=["image"],
                type="filepath",
                elem_classes=["tm-heading-clean"],
            )

            image_fit = gr.Radio(
                choices=[
                    ("铺满裁切 / Cover", "cover"),
                    ("完整显示 / Contain", "contain"),
                ],
                value="cover",
                label="图片适配 / IMAGE FIT",
                elem_classes=["tm-heading-clean"],
            )

            background_video = gr.File(
                label="上传背景视频 / VIDEO",
                file_types=["video"],
                type="filepath",
                elem_classes=["tm-heading-clean"],
            )

            video_fit = gr.Radio(
                choices=[
                    ("铺满裁切 / Cover", "cover"),
                    ("完整显示 / Contain", "contain"),
                ],
                value="cover",
                label="视频适配 / VIDEO FIT",
                elem_classes=["tm-heading-clean"],
            )

    # --------------------------------------------------------
    # Advanced controls
    # --------------------------------------------------------

    gr.HTML(
        """
        <div class="tm-advanced-heading">
            <div>
                <div class="tm-eyebrow">FINE-TUNE YOUR PROJECT</div>
                <h2>精细化设置</h2>
                <p>常用功能保持在主界面，更多参数按需展开。</p>
            </div>
        </div>
        """
    )

    with gr.Row(equal_height=False):

        with gr.Column(scale=1, elem_classes=["tm-panel", "tm-advanced-panel"]):

            with gr.Accordion("音效与动态画面 / VISUAL EFFECTS", open=False):

                gr.Markdown("**动态音波 / AUDIO VISUALIZER**")

                wave_style = gr.Radio(
                    choices=[
                        ("横向波形 / Waveform", "wave"),
                        ("动态频谱 / Spectrum", "spectrum"),
                    ],
                    value="wave",
                    label="音波样式 / STYLE",
                )

                with gr.Row():
                    wave_color = gr.ColorPicker(
                        label="音波颜色 / COLOR",
                        value="#35D6C5",
                    )
                    wave_height = gr.Slider(
                        minimum=50,
                        maximum=150,
                        value=100,
                        step=5,
                        label="音波高度 / HEIGHT (%)",
                    )

                gr.Markdown("---")
                gr.Markdown("**黑胶唱片 / VINYL RECORD**")

                vinyl_speed = gr.Dropdown(
                    choices=[
                        ("慢速 / Slow", "slow"),
                        ("标准 / Normal", "normal"),
                        ("快速 / Fast", "fast"),
                    ],
                    value="normal",
                    label="旋转速度 / ROTATION",
                )

                vinyl_size = gr.Slider(
                    minimum=40,
                    maximum=90,
                    value=68,
                    step=1,
                    label="唱片尺寸 / SIZE (%)",
                )

                with gr.Row():
                    vinyl_x = gr.Slider(
                        minimum=0,
                        maximum=100,
                        value=50,
                        step=1,
                        label="水平位置 / X (%)",
                    )
                    vinyl_y = gr.Slider(
                        minimum=0,
                        maximum=100,
                        value=50,
                        step=1,
                        label="垂直位置 / Y (%)",
                    )

        with gr.Column(scale=1, elem_classes=["tm-panel", "tm-advanced-panel"]):

            with gr.Accordion("背景音乐 / BACKGROUND MUSIC", open=False):

                gr.Markdown(
                    "背景音乐只混入最终 MP4，独立 MP3 始终保留纯旁白。"
                )

                music_enabled = gr.Checkbox(
                    value=False,
                    label="启用背景音乐 / ENABLE MUSIC",
                )

                background_music = gr.File(
                    label="上传音乐 / UPLOAD MUSIC",
                    file_types=["audio"],
                    type="filepath",
                )

                music_volume = gr.Slider(
                    minimum=0,
                    maximum=0.5,
                    value=0.15,
                    step=0.01,
                    label="音乐音量 / VOLUME",
                )

                music_loop = gr.Checkbox(
                    value=True,
                    label="循环播放 / LOOP MUSIC",
                )

                with gr.Row():
                    music_fade_in = gr.Slider(
                        minimum=0,
                        maximum=5,
                        value=1.5,
                        step=0.5,
                        label="淡入秒数 / FADE IN",
                    )
                    music_fade_out = gr.Slider(
                        minimum=0,
                        maximum=5,
                        value=2,
                        step=0.5,
                        label="淡出秒数 / FADE OUT",
                    )

            with gr.Accordion("字幕与画面尺寸 / SUBTITLE & CANVAS", open=False):

                with gr.Row():
                    width = gr.Number(
                        label="视频宽度 / WIDTH",
                        value=720,
                        precision=0,
                    )
                    height = gr.Number(
                        label="视频高度 / HEIGHT",
                        value=1080,
                        precision=0,
                    )

                gr.Markdown("**字幕样式 / SUBTITLE STYLE**")

                with gr.Row():
                    subtitle_font_size = gr.Slider(
                        minimum=10,
                        maximum=36,
                        value=14,
                        step=1,
                        label="字幕字号 / FONT SIZE",
                    )
                    subtitle_max_chars = gr.Slider(
                        minimum=8,
                        maximum=30,
                        value=18,
                        step=1,
                        label="每行字数 / MAX CHARACTERS",
                    )

                subtitle_position = gr.Radio(
                    choices=[
                        ("底部 / Bottom", "bottom"),
                        ("居中 / Center", "center"),
                        ("顶部 / Top", "top"),
                    ],
                    value="bottom",
                    label="字幕位置 / POSITION",
                )

                subtitle_outline = gr.Checkbox(
                    value=True,
                    label="字幕描边 / OUTLINE",
                )

    # --------------------------------------------------------
    # Generate action
    # --------------------------------------------------------

    gr.HTML(
        """
        <div class="tm-generate-intro">
            <div class="tm-eyebrow">READY WHEN YOU ARE</div>
            <div class="tm-generate-title">准备好开始创作了吗？</div>
            <div class="tm-generate-desc">确认文稿与设置后，生成音频、字幕和视频文件。</div>
        </div>
        """
    )

    run = gr.Button(
        "✦  生成我的作品  /  GENERATE PROJECT",
        variant="primary",
        elem_classes=["generate-btn"],
    )

    # --------------------------------------------------------
    # Results
    # --------------------------------------------------------

    gr.HTML(
        """
        <div class="tm-result-heading">
            <div class="tm-section-number">04</div>
            <div>
                <div class="tm-section-title">生成结果</div>
                <div class="tm-section-desc">YOUR OUTPUT · 预览并获取生成文件</div>
            </div>
        </div>
        """
    )

    with gr.Row(equal_height=False, elem_classes=["tm-results"]):

        with gr.Column(scale=1, elem_classes=["tm-result-card"]):
            audio_out = gr.Audio(
                label="生成音频 / AUDIO PREVIEW",
                elem_classes=["tm-heading-clean"],
            )
            subtitle_out = gr.File(
                label="字幕文件 / SUBTITLE FILE",
                elem_classes=["tm-heading-clean"],
            )

        with gr.Column(scale=1, elem_classes=["tm-result-card"]):
            video_out = gr.Video(
                label="生成视频 / VIDEO PREVIEW",
                elem_classes=["tm-heading-clean"],
            )

    files_out = gr.Textbox(
        label="项目文件位置 / PROJECT FILES",
        lines=3,
        interactive=False,
        elem_classes=["tm-heading-clean"],
    )

    gr.HTML(
        """
        <div class="tm-footer">
            <span>TEXT2MEDIA</span>
            <span>AI MEDIA STUDIO · LOCAL FIRST</span>
        </div>
        """
    )

    # --------------------------------------------------------
    # Events: preserve original voice switching behavior
    # --------------------------------------------------------

    provider.change(
        fn=update_voice_options,
        inputs=[provider, language],
        outputs=voice,
    )

    language.change(
        fn=update_voice_options,
        inputs=[provider, language],
        outputs=voice,
    )

    # --------------------------------------------------------
    # Events: preserve original generation parameter order
    # --------------------------------------------------------

    run.click(
        fn=generate,
        inputs=[
            text,
            provider,
            language,
            voice,
            rate,
            mode,

            background_mode,
            background_image,
            background_video,

            wave_style,
            vinyl_speed,
            background_color,
            image_fit,
            video_fit,

            vinyl_size,
            vinyl_x,
            vinyl_y,
            wave_color,
            wave_height,

            music_enabled,
            background_music,
            music_volume,
            music_loop,
            music_fade_in,
            music_fade_out,

            width,
            height,

            subtitle_font_size,
            subtitle_max_chars,
            subtitle_position,
            subtitle_outline,
        ],
        outputs=[
            audio_out,
            subtitle_out,
            video_out,
            files_out,
        ],
    )


# ============================================================
# 05. Start Application
# ============================================================

if __name__ == "__main__":
    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
    )
