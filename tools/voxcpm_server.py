
import io
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import soundfile as sf
import torch
from voxcpm import VoxCPM


# ============================================================
# VoxCPM Local Service
# Only listens on 127.0.0.1. Never expose this service publicly.
# ============================================================

HOST = "127.0.0.1"
PORT = 8765

PROFILES_DIR = (
    Path.home() / "Desktop" / "voice_profiles"
).resolve()

MODEL_ID = "openbmb/VoxCPM1.5"

MAX_TEXT_LENGTH = 5000

model = None
generation_lock = threading.Lock()


def load_model():
    """Load VoxCPM once when the service starts."""
    global model

    print("\n========== VoxCPM 服务启动 ==========", flush=True)
    print(f"声音档案目录：{PROFILES_DIR}", flush=True)
    print(f"模型：{MODEL_ID}", flush=True)

    if not PROFILES_DIR.is_dir():
        raise RuntimeError(
            f"声音档案目录不存在：{PROFILES_DIR}"
        )

    torch.set_num_threads(2)

    print("\n正在加载 VoxCPM1.5，请耐心等待……", flush=True)

    model = VoxCPM.from_pretrained(
        MODEL_ID,
        load_denoiser=False,
    )

    print("\nVoxCPM1.5 加载成功！", flush=True)
    print(f"服务地址：http://{HOST}:{PORT}", flush=True)
    print("====================================\n", flush=True)


def read_profile(profile_id):
    """Read and validate one voice profile."""
    if not profile_id or not profile_id.replace("_", "").isalnum():
        raise ValueError("无效的声音档案 ID")

    profile_dir = (PROFILES_DIR / profile_id).resolve()

    if profile_dir.parent != PROFILES_DIR:
        raise ValueError("无效的声音档案路径")

    profile_file = profile_dir / "profile.json"

    if not profile_file.is_file():
        raise ValueError(
            f"找不到声音档案：{profile_id}"
        )

    with profile_file.open("r", encoding="utf-8") as f:
        profile = json.load(f)

    return profile, profile_dir


def get_profile_list():
    """Return available profiles and supported languages."""
    result = []

    if not PROFILES_DIR.is_dir():
        return result

    for profile_file in sorted(PROFILES_DIR.glob("*/profile.json")):
        try:
            with profile_file.open("r", encoding="utf-8") as f:
                profile = json.load(f)

            profile_id = profile.get("id", "")
            profile_dir = profile_file.parent
            available_languages = []

            for language in ("zh", "en"):
                settings = profile.get("languages", {}).get(
                    language, {}
                )

                audio_name = settings.get("reference_audio")
                text_name = settings.get("reference_text")
                status = settings.get("status")

                if status not in ("passed", "accepted"):
                    continue

                if not audio_name or not text_name:
                    continue

                audio_path = (profile_dir / audio_name).resolve()
                text_path = (profile_dir / text_name).resolve()

                if audio_path.parent != profile_dir.resolve():
                    continue

                if text_path.parent != profile_dir.resolve():
                    continue

                if audio_path.is_file() and text_path.is_file():
                    available_languages.append(language)

            if profile_id and available_languages:
                result.append({
                    "id": profile_id,
                    "name": profile.get("name", profile_id),
                    "type": profile.get("type", ""),
                    "gender": profile.get("gender", ""),
                    "languages": available_languages,
                })

        except Exception as exc:
            print(
                f"跳过异常档案 {profile_file}: {exc}",
                flush=True,
            )

    return result


class VoxCPMHandler(BaseHTTPRequestHandler):

    def log_message(self, format_string, *args):
        print(
            f"[HTTP] {self.address_string()} - {format_string % args}",
            flush=True,
        )

    def send_json(self, status, data):
        body = json.dumps(
            data,
            ensure_ascii=False,
        ).encode("utf-8")

        self.send_response(status)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8",
        )
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {
                "status": "ok" if model is not None else "loading",
                "model": MODEL_ID,
            })
            return

        if self.path == "/profiles":
            self.send_json(200, {
                "profiles": get_profile_list(),
            })
            return

        self.send_json(404, {
            "error": "接口不存在",
        })

    def do_POST(self):
        if self.path != "/synthesize":
            self.send_json(404, {
                "error": "接口不存在",
            })
            return

        if model is None:
            self.send_json(503, {
                "error": "VoxCPM 模型尚未加载完成",
            })
            return

        try:
            content_length = int(
                self.headers.get("Content-Length", "0")
            )

            if content_length <= 0 or content_length > 1024 * 1024:
                raise ValueError("请求数据大小不正确")

            raw_body = self.rfile.read(content_length)
            request_data = json.loads(
                raw_body.decode("utf-8")
            )

            text = str(request_data.get("text", "")).strip()
            profile_id = str(
                request_data.get("profile_id", "")
            ).strip()
            language = str(
                request_data.get("language", "zh")
            ).strip()

            if not text:
                raise ValueError("合成文本不能为空")

            if len(text) > MAX_TEXT_LENGTH:
                raise ValueError(
                    f"文本过长，最多支持 {MAX_TEXT_LENGTH} 个字符"
                )

            if language not in ("zh", "en"):
                raise ValueError("语言只能是 zh 或 en")

            profile, profile_dir = read_profile(profile_id)

            language_settings = profile.get(
                "languages", {}
            ).get(language, {})

            status = language_settings.get("status")

            if status not in ("passed", "accepted"):
                raise ValueError(
                    f"声音档案 {profile_id} 暂不支持 {language}"
                )

            audio_name = language_settings.get(
                "reference_audio"
            )
            text_name = language_settings.get(
                "reference_text"
            )

            if not audio_name or not text_name:
                raise ValueError("缺少参考音频或参考文字")

            prompt_audio = (
                profile_dir / audio_name
            ).resolve()

            prompt_text_file = (
                profile_dir / text_name
            ).resolve()

            if prompt_audio.parent != profile_dir:
                raise ValueError("参考音频路径无效")

            if prompt_text_file.parent != profile_dir:
                raise ValueError("参考文字路径无效")

            if not prompt_audio.is_file():
                raise FileNotFoundError(
                    f"参考音频不存在：{prompt_audio.name}"
                )

            if not prompt_text_file.is_file():
                raise FileNotFoundError(
                    f"参考文字不存在：{prompt_text_file.name}"
                )

            prompt_text = prompt_text_file.read_text(
                encoding="utf-8"
            ).strip()

            if not prompt_text:
                raise ValueError("参考文字内容为空")

            generation = profile.get("generation", {})

            cfg_value = float(
                generation.get("cfg_value", 2.0)
            )

            inference_timesteps = int(
                generation.get("inference_timesteps", 4)
            )

            print("\n========== 开始语音合成 ==========", flush=True)
            print(f"档案：{profile.get('name', profile_id)}", flush=True)
            print(f"语言：{language}", flush=True)
            print(f"文本长度：{len(text)}", flush=True)

            # The model is shared by all profiles.
            # Lock prevents simultaneous CPU generation.
            with generation_lock:
                wav = model.generate(
    text=text,
    prompt_wav_path=str(prompt_audio),
    prompt_text=prompt_text,
    cfg_value=cfg_value,
    inference_timesteps=inference_timesteps,
    retry_badcase=True,
    retry_badcase_max_times=1,
    retry_badcase_ratio_threshold=6.0,
)

            audio_buffer = io.BytesIO()

            sf.write(
                audio_buffer,
                wav,
                model.tts_model.sample_rate,
                format="WAV",
            )

            audio_bytes = audio_buffer.getvalue()

            self.send_response(200)
            self.send_header(
                "Content-Type",
                "audio/wav",
            )
            self.send_header(
                "Content-Length",
                str(len(audio_bytes)),
            )
            self.send_header(
                "X-Audio-Sample-Rate",
                str(model.tts_model.sample_rate),
            )
            self.end_headers()
            self.wfile.write(audio_bytes)

            print(
                f"合成完成，WAV 大小：{len(audio_bytes) / 1024:.1f} KB",
                flush=True,
            )

        except Exception as exc:
            print(f"\n合成失败：{exc}", flush=True)

            try:
                self.send_json(400, {
                    "error": str(exc),
                })
            except Exception:
                pass


def main():
    load_model()

    server = ThreadingHTTPServer(
        (HOST, PORT),
        VoxCPMHandler,
    )

    print("服务已就绪，可以接受 Text2Media 请求。", flush=True)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n正在关闭 VoxCPM 服务……", flush=True)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
