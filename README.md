# scribd2pdf

Baixa documentos do Scribd e gera PDF com texto pesquisável (OCR) + arquivo `.txt`.
Duas interfaces sobre o mesmo pipeline: **TUI no terminal (Ubuntu)** e **janela
instalável no Windows**, ambas com etapa atual e barra de progresso em tempo real.

O Scribd bloqueia bots e o download oficial exige login, mas os documentos são
visualizáveis publicamente: o script renderiza cada página num Chrome headless,
captura em alta resolução, remove anúncios/overlays, monta o PDF e aplica OCR.

## Estrutura

| Caminho | Papel |
|---|---|
| `scribd2pdf/__init__.py` | pipeline (captura → PDF → OCR); `download()` é a API usada pelas duas interfaces |
| `scribd2pdf/tui.py` | app Ubuntu: TUI Textual (URL, destino, log, progresso) |
| `scribd2pdf/windows.py` | app Windows: janela tkinter (URL, pasta, lista, log, progresso) |
| `scribd2pdf/tessdata/` | dados de idioma do OCR (por + eng) |
| `build/windows/scribd2pdf.spec` | build PyInstaller do executável Windows |
| `build/windows/installer.iss` | instalador Inno Setup |
| `tests/test_scribd2pdf.py` | self-check (`python tests/test_scribd2pdf.py`) |
| `docs/PLANO_TUI.md` | plano da refatoração e decisão do framework |

## Qual versão usar

| | TUI (Ubuntu) | Instalador (Windows) |
|---|---|---|
| Como obter | `uv tool install --extra tui git+https://github.com/joaoVittorDevv/scribd2pdf` | baixar o `.exe` em Releases |
| Comando | `scribd2pdf-tui` | atalho do Menu Iniciar |
| Precisa de Python | sim | não |
| Onde roda | terminal Linux/macOS | Windows 10/11 |
| Tesseract | do sistema (`apt install tesseract-ocr`) | embutido no instalador |
| Navegador | Chrome/Chromium do sistema | Microsoft Edge já presente |
| Destino padrão | `~/Downloads` (editável na tela) | `~/Downloads` (editável na janela) |
| Progresso e log | sim | sim |
| Cancelar download | sim (`c`) | sim (botão) |

## Ubuntu TUI

### Instalar (usuário final)

```bash
uv tool install --extra tui git+https://github.com/joaoVittorDevv/scribd2pdf
scribd2pdf-tui
```

Requisitos de sistema: `uv` (ou pip/pipx), `tesseract-ocr` e um Chromium.
Atualizar depois: `uv tool upgrade scribd2pdf`. Desinstalar: `uv tool uninstall scribd2pdf`.

### Rodar a partir do clone (desenvolvimento)

```bash
git clone git@github.com:joaoVittorDevv/scribd2pdf.git
cd scribd2pdf
uv sync --extra tui
uv run python -m scribd2pdf.tui
```

A tela abre com o destino padrão `~/Downloads` já preenchido e editável. Cole a
URL, ajuste idiomas/OCR e pressione **Baixar**: a etapa atual, o log e a barra de
progresso são atualizados enquanto as páginas são capturadas.

| Tecla | Ação |
|---|---|
| `Enter` (no campo URL) | inicia o download |
| `c` | cancela o download em andamento |
| `q` | sai |

Para usar o pipeline sem interface (script ou automação), com o pacote instalado:

```bash
scribd2pdf <url-do-scribd> [saida.pdf-ou-pasta] [--lang por+eng] [--max-pages N] [--no-ocr]
# ou, no clone: uv run python -m scribd2pdf <url> [opções]
```

| Opção | Padrão | Descrição |
|---|---|---|
| `--lang` | `por+eng` | idiomas do OCR |
| `--max-pages N` | tudo | captura só as N primeiras páginas |
| `--no-ocr` | — | pula OCR (PDF só-imagem, mais rápido) |

## Windows GUI e instalador

A aplicação desktop possui interface gráfica (Tkinter) com campo para URL do documento, seletor da pasta de destino, lista dos PDFs baixados (com duplo clique para abrir), log de etapas e barra de progresso em tempo real.

### 📥 Download do Instalador Pronto (Windows)

Para quem deseja apenas usar o programa sem precisar instalar Python ou configurar ambiente:

[![Download](https://img.shields.io/badge/Download-scribd2pdf--setup.exe-blue)](https://github.com/joaoVittorDevv/scribd2pdf/releases/latest/download/scribd2pdf-setup.exe)

O link acima baixa sempre a versão mais recente. Todas as versões ficam na página de [Releases](https://github.com/joaoVittorDevv/scribd2pdf/releases). O instalador já inclui:

- O aplicativo executável (`scribd2pdf.exe`) com interface gráfica.
- O motor **Tesseract OCR embutido** com dados de idioma (`por` e `eng`).
- Integração nativa com o **Microsoft Edge** (já presente no Windows 10/11) para renderização headless das páginas.
- Atalhos no Menu Iniciar e na Área de Trabalho (opcional).

> O instalador não é assinado digitalmente; se o SmartScreen alertar "Editor desconhecido", clique em **Mais informações → Executar assim mesmo**.

---

### Gerar o instalador do zero no Windows (Desenvolvedores)

Releases são geradas automaticamente pelo GitHub Actions (`.github/workflows/windows-release.yml`): basta criar uma tag e enviá-la (`git tag v1.2.0 && git push origin v1.2.0`). Para build manual:

1. Instale [Python 3.11+](https://python.org), [uv](https://docs.astral.sh/uv/), [Inno Setup 6](https://jrsoftware.org/isinfo.php) e o [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) (instalado no sistema).
2. No PowerShell, dentro da pasta do projeto:

```powershell
uv sync --extra gui
Copy-Item "C:\Program Files\Tesseract-OCR" vendor\tesseract -Recurse
uv run pyinstaller --clean -y --workpath build/.pyinstaller build/windows/scribd2pdf.spec
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" build\windows\installer.iss
```

O instalador gerado ficará em `dist\scribd2pdf-setup.exe`.

O Microsoft Edge que já acompanha Windows 10/11 substitui o Chrome — não é necessário instalá-lo. O Tesseract OCR já vem embutido via `vendor/tesseract/`, mas se desejar usar uma versão do sistema, o aplicativo também reconhece `tesseract.exe` automaticamente através do `PATH`.

## Requisitos

- **uv** (desenvolvimento/Ubuntu): `uv sync --extra tui`
- **Google Chrome**, Chromium ou, no Windows, Microsoft Edge
- **tesseract** para OCR (`sudo apt install tesseract-ocr` no Ubuntu); os dados
  de idioma viajam no pacote, em `scribd2pdf/tessdata/`

## Idiomas do OCR

Os `traineddata` ficam em `scribd2pdf/tessdata/` (por + eng incluídos). Para adicionar:
baixe `<lang>.traineddata` de
[tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) para `scribd2pdf/tessdata/`
e use `--lang <lang>`.

## Limitações

- PDF é imagem OCRada (não é o arquivo original) — qualidade = a do viewer web
- Documentos que exigem login/assinatura **para ver** não funcionam (o script
  avisa)
- Páginas quase em branco podem gerar ruído de OCR; o script avisa quais páginas
  estão suspeitas de vazias

## Aviso legal

Ferramenta para uso pessoal em documentos de acesso público. Respeite os termos
de uso do Scribd e os direitos autorais de cada documento.

## Licença

MIT — veja [LICENSE](LICENSE).
