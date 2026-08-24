# scribd2pdf

Baixa documentos do Scribd e gera PDF com texto pesquisável (OCR) + arquivo `.txt`.
Duas interfaces sobre o mesmo pipeline: **CLI no Ubuntu** e **janela instalável no
Windows**, ambas com etapa atual e barra de progresso em tempo real.

O Scribd bloqueia bots e o download oficial exige login, mas os documentos são
visualizáveis publicamente: o script renderiza cada página num Chrome headless,
captura em alta resolução, remove anúncios/overlays, monta o PDF e aplica OCR.

## Estrutura

| Arquivo | Papel |
|---|---|
| `scribd2pdf.py` | pipeline (captura → PDF → OCR) e CLI básica; `download()` é a API usada pelas duas apps |
| `cli.py` | app Ubuntu: barra de progresso no terminal e `--list` |
| `gui.py` | app Windows: janela tkinter (URL, pasta, lista, log, progresso) |
| `scribd2pdf.spec` | build PyInstaller do executável Windows |
| `installer.iss` | instalador Inno Setup |
| `test_scribd2pdf.py` | self-check da lógica (`python test_scribd2pdf.py`) |
| `tessdata/` | dados de idioma do OCR (por + eng) |

## Ubuntu CLI

```bash
git clone git@github.com:joaoVittorDevv/scribd2pdf.git
cd scribd2pdf
uv sync
uv run cli.py "https://www.scribd.com/document/465203268/BFP-Manual" ~/Downloads
uv run cli.py --list ~/Downloads
```

A CLI mostra continuamente a etapa, a barra de progresso baseada nas páginas
capturadas e, ao final, os caminhos do PDF e TXT. Também é possível usar o
pipeline diretamente:

```bash
uv run scribd2pdf.py <url-do-scribd> [saida.pdf-ou-pasta] [opções]
```

Para executar sem `uv`, após `uv sync`: `.venv/bin/python cli.py ...`.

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
uv run pyinstaller --clean -y scribd2pdf.spec
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
```

O instalador gerado ficará em `dist\scribd2pdf-setup.exe`.

O Microsoft Edge que já acompanha Windows 10/11 substitui o Chrome — não é necessário instalá-lo. O Tesseract OCR já vem embutido via `vendor/tesseract/`, mas se desejar usar uma versão do sistema, o aplicativo também reconhece `tesseract.exe` automaticamente através do `PATH`.

## Requisitos

- **uv** (desenvolvimento/Ubuntu): `uv sync`
- **Google Chrome**, Chromium ou, no Windows, Microsoft Edge
- **tesseract** para OCR (`sudo apt install tesseract-ocr` no Ubuntu); os dados
  de idioma ficam no projeto em `tessdata/`

## Idiomas do OCR

Os `traineddata` ficam em `tessdata/` (por + eng incluídos). Para adicionar:
baixe `<lang>.traineddata` de
[tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) para `tessdata/`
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
