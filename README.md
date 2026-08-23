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

A janela contém URL, seletor da pasta destino, lista dos PDFs baixados, log da
etapa atual e barra de progresso. Duplo clique abre um arquivo da lista.

### Gerar no Windows

1. Instale [Python 3.11+](https://python.org),
   [uv](https://docs.astral.sh/uv/) e
   [Inno Setup 6](https://jrsoftware.org/isinfo.php).
2. No PowerShell, dentro do projeto:

```powershell
uv sync --extra gui
uv run pyinstaller --clean scribd2pdf.spec
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
```

O instalador ficará em `Output\scribd2pdf-setup.exe`.

O Microsoft Edge que já acompanha Windows 10/11 substitui o Chrome — não é
necessário instalá-lo. Para OCR, há duas alternativas:

- **Instalado no sistema:** instale o build da
  [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki); o app encontra
  `tesseract.exe` pelo `PATH`.
- **Embutido no instalador:** antes do build, copie a pasta completa do
  Tesseract para `vendor\tesseract\`, de modo que exista
  `vendor\tesseract\tesseract.exe`. O arquivo `.spec` a inclui automaticamente.

Sem Tesseract o modo **sem OCR** continua funcionando; se o usuário selecionar
OCR, o aplicativo falha antes do download e mostra as instruções de instalação.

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
