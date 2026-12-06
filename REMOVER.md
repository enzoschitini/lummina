# Como remover a Lummina por completo

Este guia apaga tudo o que a Lummina instalou ou criou, sem deixar resquícios.
Conferido contra o que a instalação realmente cria.

## Onde estão as coisas

| O que | Onde | Tamanho aprox. | Apagar? |
|---|---|---|---|
| Ambiente Python com PyTorch, Streamlit, Pillow, NumPy | `.venv\` (dentro da pasta do projeto) | ~1,1 GB | Sim |
| Modelo de IA Real-ESRGAN | `models\` (dentro da pasta do projeto) | ~64 MB | Sim |
| Cache de bytecode | `__pycache__\` (dentro da pasta do projeto) | poucos KB | Sim |
| Código e documentação | a pasta do projeto | poucos KB | Sim |
| Configuração do Streamlit | `C:\Users\<você>\.streamlit\` | ~0 MB | Sim, se você não usa Streamlit em outro projeto |
| Cache de downloads do pip | `%LOCALAPPDATA%\pip\Cache` | ~440 MB | Opcional (veja abaixo) |

Tudo o que pesa (PyTorch, o modelo) fica **dentro da pasta do projeto**. Não há nada no registro do Windows,
nenhum serviço, nenhuma tarefa agendada e nenhuma variável de ambiente permanente.
O launcher `iniciar.bat` só define variáveis durante a execução dele.

O Python em si (instalado em `C:\Users\<você>\AppData\Local\Python`) **não** foi instalado pela Lummina.
Não é preciso removê-lo.

## Passo a passo

### 1. Feche a aplicação

Se a janela do `iniciar.bat` estiver aberta, pressione `Ctrl+C` e feche-a. Se o navegador
estiver em `localhost:8501`, pode fechar também. Se algo ainda segurar arquivos, confira no PowerShell:

```powershell
Get-Process python -ErrorAction SilentlyContinue
```

Se aparecer algum processo que veio da pasta da Lummina, encerre com `Stop-Process -Name python`.
(Cuidado: isso encerra qualquer Python em execução.)

### 2. Apague a pasta do projeto

Isso remove de uma vez o `.venv`, o modelo e o código. Rode **de fora** da pasta (não com o terminal dentro dela):

```powershell
cd $env:USERPROFILE
Remove-Item -Recurse -Force "C:\CAMINHO\DA\PASTA\lummina"   # troque pelo caminho real da pasta
```

Se der erro de "arquivo em uso", feche o terminal, o VS Code e o navegador que estavam apontando para a pasta e tente de novo.

### 3. Apague a configuração do Streamlit

O Streamlit cria dois arquivos pequenos fora da pasta do projeto na primeira execução:

```powershell
Remove-Item -Recurse -Force "$env:USERPROFILE\.streamlit"
```

Pule este passo se você usa Streamlit em outros projetos.

### 4. (Opcional) Limpe o cache do pip

O pip guarda uma cópia dos pacotes baixados (inclusive o PyTorch) para acelerar instalações futuras.
Esse cache é compartilhado com todos os seus projetos Python e não é usado pela Lummina depois de instalada.
Apagá-lo é seguro: só faz o próximo `pip install` baixar de novo.

```powershell
python -m pip cache purge
```

Ou, se o Python já não estiver disponível: `Remove-Item -Recurse -Force "$env:LOCALAPPDATA\pip\Cache"`.

### 5. Esvazie a Lixeira

`Remove-Item` do PowerShell apaga direto, sem passar pela Lixeira. Se você apagou pelo Explorer,
esvazie a Lixeira para recuperar o espaço.

## Verificação

Rode o comando abaixo. Todas as linhas devem dizer `removido`:

```powershell
$itens = @(
  "C:\CAMINHO\DA\PASTA\lummina",   # troque pelo caminho real da pasta
  "$env:USERPROFILE\.streamlit"
)
foreach ($i in $itens) { "{0}  ->  {1}" -f $i, $(if (Test-Path $i) { "AINDA EXISTE" } else { "removido" }) }
```

Para ter certeza de que nada ficou rodando na porta da aplicação:

```powershell
Get-NetTCPConnection -LocalPort 8501 -ErrorAction SilentlyContinue
```

Sem saída = porta livre.

## Se você mudou algo depois de instalar

- **Instalou o PyTorch com CUDA (GPU Nvidia)?** Ele também fica dentro de `.venv\`, então o passo 2 já cobre.
- **Moveu o modelo ou usou outra pasta?** Procure por `RealESRGAN_x4plus.pth` e apague:
  `Get-ChildItem $env:USERPROFILE -Recurse -Filter RealESRGAN_x4plus.pth -ErrorAction SilentlyContinue`
- **Criou atalhos** para o `iniciar.bat` (Área de Trabalho, Menu Iniciar)? Apague-os manualmente.
- **Imagens melhoradas:** a Lummina não grava nada em disco. Os PNGs só existem onde você os baixou pelo navegador
  (normalmente a pasta Downloads). Essas você apaga se quiser.
