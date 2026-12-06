"""Ampliação e melhoria de imagens com Real-ESRGAN (x4plus).

Fluxo de `enhance`:
1. A IA amplia a imagem 4x, em blocos (tiles), para caber na memória.
2. O resultado é redimensionado (Lanczos) para a resolução pedida.
3. Mistura com uma ampliação clássica suave, controlada pela "intensidade",
   para a IA não inventar detalhes demais.
4. Um leve ajuste de nitidez finaliza.
"""

from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Callable, Optional

import numpy as np
import torch
from PIL import Image, ImageFilter, ImageOps

from .model import RRDBNet

WEIGHTS_URL = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth"
WEIGHTS_BYTES = 67_040_989
WEIGHTS_PATH = Path(__file__).resolve().parent.parent / "models" / "RealESRGAN_x4plus.pth"

MAX_OUTPUT_PIXELS = 120_000_000  # trava de segurança contra estouro de memória

ProgressFn = Callable[[float], None]


# ---------------------------------------------------------------- pesos do modelo
def weights_ready() -> bool:
    return WEIGHTS_PATH.exists() and WEIGHTS_PATH.stat().st_size == WEIGHTS_BYTES


def download_weights(progress: Optional[ProgressFn] = None) -> Path:
    """Baixa o modelo (~67 MB) para a pasta `models/`, só se ainda não existir."""
    if weights_ready():
        return WEIGHTS_PATH

    WEIGHTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = WEIGHTS_PATH.with_suffix(".part")
    request = urllib.request.Request(WEIGHTS_URL, headers={"User-Agent": "lummina"})

    with urllib.request.urlopen(request, timeout=60) as response, open(tmp, "wb") as out:
        total = int(response.headers.get("Content-Length") or WEIGHTS_BYTES)
        done = 0
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            if progress:
                progress(min(done / total, 1.0))

    if tmp.stat().st_size != WEIGHTS_BYTES:
        tmp.unlink(missing_ok=True)
        raise RuntimeError("O download do modelo veio incompleto. Tente novamente.")
    tmp.replace(WEIGHTS_PATH)
    return WEIGHTS_PATH


# ---------------------------------------------------------------- modelo
def pick_device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def device_label(device: torch.device) -> str:
    if device.type == "cuda":
        return f"GPU ({torch.cuda.get_device_name(0)})"
    return "CPU (sem GPU Nvidia detectada; é mais lento)"


def load_model(device: torch.device) -> RRDBNet:
    state = torch.load(WEIGHTS_PATH, map_location="cpu", weights_only=True)
    state = state.get("params_ema") or state.get("params") or state
    model = RRDBNet()
    model.load_state_dict(state, strict=True)
    return model.eval().to(device)


# ---------------------------------------------------------------- ampliação
@torch.inference_mode()
def _upscale_x4(
    model: RRDBNet,
    device: torch.device,
    rgb: Image.Image,
    progress: Optional[ProgressFn] = None,
) -> Image.Image:
    """Amplia 4x com a IA, processando em blocos com uma margem de contexto."""
    array = np.asarray(rgb, dtype=np.float32) / 255.0
    height, width, _ = array.shape
    source = torch.from_numpy(array.transpose(2, 0, 1)).unsqueeze(0)

    tile = 256 if device.type == "cuda" else 128
    pad = 16
    out = np.zeros((height * 4, width * 4, 3), dtype=np.uint8)

    rows = (height + tile - 1) // tile
    cols = (width + tile - 1) // tile
    done = 0

    for row in range(rows):
        for col in range(cols):
            y0, x0 = row * tile, col * tile
            y1, x1 = min(y0 + tile, height), min(x0 + tile, width)
            py0, px0 = max(y0 - pad, 0), max(x0 - pad, 0)
            py1, px1 = min(y1 + pad, height), min(x1 + pad, width)

            patch = source[:, :, py0:py1, px0:px1].to(device)
            result = model(patch).clamp_(0, 1).mul_(255).add_(0.5).byte()
            result = result.squeeze(0).permute(1, 2, 0).cpu().numpy()

            oy0, ox0 = (y0 - py0) * 4, (x0 - px0) * 4
            out[y0 * 4:y1 * 4, x0 * 4:x1 * 4] = result[
                oy0:oy0 + (y1 - y0) * 4, ox0:ox0 + (x1 - x0) * 4
            ]

            done += 1
            if progress:
                progress(done / (rows * cols))

    return Image.fromarray(out)


def enhance(
    image: Image.Image,
    target_size: int,
    strength: float,
    model: RRDBNet,
    device: torch.device,
    progress: Optional[ProgressFn] = None,
) -> Image.Image:
    """Melhora a imagem e a deixa com o lado maior igual a `target_size` pixels.

    strength: 0.0 a 1.0. Quanto da IA entra no resultado (1.0 = só IA).
    """
    image = ImageOps.exif_transpose(image)

    alpha = None
    if image.mode in ("RGBA", "LA") or "transparency" in image.info:
        rgba = image.convert("RGBA")
        alpha = rgba.getchannel("A")
        rgb = rgba.convert("RGB")
    else:
        rgb = image.convert("RGB")

    width, height = rgb.size
    scale = target_size / max(width, height)
    if scale <= 1:
        raise ValueError(
            f"A imagem já tem {max(width, height)} px no lado maior, "
            f"igual ou acima do destino ({target_size} px)."
        )

    out_size = (round(width * scale), round(height * scale))
    if out_size[0] * out_size[1] > MAX_OUTPUT_PIXELS:
        raise ValueError("O resultado ficaria grande demais. Escolha uma resolução menor.")

    result = _upscale_x4(model, device, rgb, progress).resize(out_size, Image.LANCZOS)

    if strength < 1.0:
        radius = max(0.3, min(1.0, scale / 10))
        classic = rgb.resize(out_size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(radius))
        result = Image.blend(classic, result, strength)

    result = result.filter(ImageFilter.UnsharpMask(radius=1.5, percent=30, threshold=3))

    if alpha is not None:
        result.putalpha(alpha.resize(out_size, Image.LANCZOS))
    return result
