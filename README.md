# Lummina

Aplicação local para ampliar e melhorar a qualidade de imagens com IA (Real-ESRGAN).
Você envia uma ou mais imagens, escolhe a resolução (2K, 4K, 8K ou personalizada) e baixa o resultado em PNG.

Tudo roda no seu computador. Nenhuma imagem é enviada para a internet.

## Requisitos

- Python 3.10 ou superior
- Cerca de 3 GB livres (o PyTorch é grande) e conexão para a instalação e o primeiro uso

## Atalho (um comando só)

```powershell
.\iniciar.bat
```

Na primeira vez ele cria o ambiente e instala tudo (PyTorch na versão CPU, bem menor); depois só abre a aplicação.
Para desinstalar tudo sem deixar resquícios, veja [REMOVER.md](REMOVER.md).

## Como executar (passo a passo manual)

Na pasta do projeto, no PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

O navegador abre em `http://localhost:8501`.

Nas próximas vezes, basta:

```powershell
.venv\Scripts\activate
streamlit run app.py
```

## Como usar

1. Envie uma ou mais imagens (PNG, JPG, WEBP, BMP ou TIFF).
2. Escolha a resolução final na barra lateral. Ela vale para o lado maior da imagem.
3. Ajuste a **Intensidade da IA** se quiser (70 é um bom ponto de partida).
4. Clique em **Melhorar imagens** e depois em **Baixar imagem melhorada**.

## Observações

- **Primeiro uso:** o modelo (~67 MB) é baixado automaticamente para a pasta `models/`. Isso acontece uma única vez.
- **Velocidade:** sem placa de vídeo Nvidia, roda na CPU e demora (de segundos a vários minutos, conforme o tamanho da imagem). Com GPU Nvidia, é muito mais rápido: instale a versão do PyTorch com CUDA seguindo [pytorch.org/get-started/locally](https://pytorch.org/get-started/locally/) e a Lummina passa a usá-la sozinha.
- **Fidelidade:** a IA reconstrói detalhes que não existiam na imagem pequena, então janelas, folhas e texturas finas podem ficar um pouco diferentes do original. Diminua a intensidade para ficar mais fiel.
- Se a imagem já tiver o tamanho pedido ou maior, ela é ignorada com um aviso.

## Estrutura

```
app.py               interface Streamlit
lummina/model.py     arquitetura da rede (RRDBNet)
lummina/upscaler.py  download do modelo e lógica de ampliação
models/              pesos do modelo (criada automaticamente)
requirements.txt     dependências
```
