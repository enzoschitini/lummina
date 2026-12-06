"""Lummina: interface Streamlit para ampliar e melhorar imagens com IA."""

import io
import time
from pathlib import Path

import streamlit as st
from PIL import Image, ImageOps

from lummina.upscaler import (
    device_label,
    download_weights,
    enhance,
    load_model,
    pick_device,
    weights_ready,
)

st.set_page_config(page_title="Lummina", layout="wide")

RESOLUTIONS = {
    "2K (2560 px)": 2560,
    "4K (3840 px)": 3840,
    "5K (5120 px)": 5120,
    "8K (7680 px)": 7680,
    "Personalizada": None,
}
EXTENSIONS = ["png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff"]


@st.cache_resource(show_spinner=False)
def get_model():
    device = pick_device()
    return load_model(device), device


def ensure_model():
    """Baixa o modelo na primeira vez e o carrega na memória."""
    if not weights_ready():
        bar = st.progress(0.0, text="Baixando o modelo de IA (só na primeira vez, ~67 MB)...")
        download_weights(lambda p: bar.progress(p, text=f"Baixando o modelo de IA... {p:.0%}"))
        bar.empty()
    with st.spinner("Carregando o modelo..."):
        return get_model()


def open_image(uploaded) -> Image.Image:
    return ImageOps.exif_transpose(Image.open(io.BytesIO(uploaded.getvalue())))


def result_key(uploaded, target: int, strength: int) -> str:
    return f"{uploaded.name}|{uploaded.size}|{target}|{strength}"


def process(files, target: int, strength: int):
    model, device = ensure_model()
    results = st.session_state.setdefault("results", {})

    pending = [f for f in files if result_key(f, target, strength) not in results]
    for index, uploaded in enumerate(pending, start=1):
        label = f"Imagem {index}/{len(pending)}: {uploaded.name}"
        bar = st.progress(0.0, text=label)
        started = time.time()
        try:
            improved = enhance(
                open_image(uploaded),
                target,
                strength / 100,
                model,
                device,
                progress=lambda p: bar.progress(p, text=f"{label} ({p:.0%})"),
            )
        except ValueError as error:
            bar.empty()
            st.warning(f"{uploaded.name}: {error}")
            continue

        png = io.BytesIO()
        improved.save(png, format="PNG", optimize=False)
        preview = improved.convert("RGB")
        preview.thumbnail((1600, 1600))

        results[result_key(uploaded, target, strength)] = {
            "png": png.getvalue(),
            "preview": preview,
            "size": improved.size,
            "seconds": time.time() - started,
        }
        bar.empty()


def show_results(files, target: int, strength: int):
    results = st.session_state.get("results", {})
    for uploaded in files:
        item = results.get(result_key(uploaded, target, strength))
        if item is None:
            continue

        original = open_image(uploaded)
        st.subheader(uploaded.name)
        left, right = st.columns(2)
        with left:
            st.image(original, caption=f"Original: {original.width} x {original.height} px")
        with right:
            width, height = item["size"]
            st.image(item["preview"], caption=f"Melhorada: {width} x {height} px")

        st.download_button(
            "Baixar imagem melhorada (PNG)",
            data=item["png"],
            file_name=f"{Path(uploaded.name).stem}_{max(width, height)}px.png",
            mime="image/png",
            key=f"download|{result_key(uploaded, target, strength)}",
        )
        st.caption(f"Processada em {item['seconds']:.0f} s.")
        st.divider()


# ------------------------------------------------------------------ interface
st.title("Lummina")
st.caption("Amplie e melhore a qualidade das suas imagens com IA, tudo no seu computador.")

with st.sidebar:
    st.header("Opções")
    choice = st.selectbox("Resolução final (lado maior)", list(RESOLUTIONS), index=1)
    target = RESOLUTIONS[choice]
    if target is None:
        target = st.number_input("Lado maior, em pixels", 512, 12000, 3840, step=128)
    strength = st.slider(
        "Intensidade da IA",
        0,
        100,
        70,
        help=(
            "Quanto da IA entra no resultado. Valores altos dão mais nitidez, mas a IA pode "
            "inventar detalhes. Valores baixos ficam mais fiéis à imagem original."
        ),
    )
    st.caption(f"Processando em: {device_label(pick_device())}")

files = st.file_uploader(
    "Envie uma ou mais imagens",
    type=EXTENSIONS,
    accept_multiple_files=True,
)

if st.button("Melhorar imagens", type="primary", disabled=not files):
    process(files, int(target), int(strength))

if files:
    show_results(files, int(target), int(strength))
