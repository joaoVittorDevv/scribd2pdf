#!/usr/bin/env python3
"""scribd2pdf — baixa documentos do Scribd e gera PDF com texto pesquisável (OCR).

Uso (dentro do projeto):
    uv run scribd2pdf.py <url-do-scribd> [saida.pdf] [--lang por+eng] [--max-pages N] [--no-ocr]

Como funciona: o Scribd bloqueia curl/bots e o download oficial exige login,
mas os documentos são visualizáveis publicamente. O script renderiza cada
página num Chrome headless (executável do sistema), captura em alta resolução,
monta o PDF (img2pdf) e aplica OCR (ocrmypdf + tesseract), gerando também um
arquivo .txt com todo o texto.

Idiomas: os dados ficam em ./tessdata — para adicionar outros idiomas, baixe o
arquivo <lang>.traineddata de https://github.com/tesseract-ocr/tessdata_fast
"""
import argparse
import os
import re
import shutil
import sys
import tempfile
import threading
from pathlib import Path

from PIL import Image, ImageStat
from playwright.sync_api import sync_playwright

# navegadores aceitos: no Windows o Edge serve (é Chromium e já vem instalado)
CHROME_CANDIDATES = [
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/snap/bin/chromium",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
# quando congelado pelo PyInstaller os dados ficam na pasta temporária de extração
BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
TESSDATA = BASE / "tessdata"

CANCEL = threading.Event()  # a GUI seta isto para abortar entre páginas


def report(msg, frac=None):
    """feedback de etapa/progresso; a GUI substitui esta função (scribd2pdf.report = ...)"""
    print(f"[{frac * 100:3.0f}%] {msg}" if frac is not None else msg, flush=True)


class MissingDependency(RuntimeError):
    pass


def find_chrome():
    for c in CHROME_CANDIDATES:
        if Path(c).exists():
            return c
    raise MissingDependency(
        "Navegador Chromium não encontrado.\n"
        "  Ubuntu: sudo apt install chromium-browser  (ou instale o Google Chrome)\n"
        "  Windows: instale o Google Chrome (https://google.com/chrome) — "
        "o Microsoft Edge também serve e já vem no sistema.")


def find_tesseract():
    """tesseract embutido em vendor/ (se o build incluiu) ou instalado no sistema"""
    for exe in (BASE / "vendor" / "tesseract" / "tesseract.exe",
                BASE / "vendor" / "tesseract" / "tesseract"):
        if exe.exists():
            os.environ["PATH"] = str(exe.parent) + os.pathsep + os.environ["PATH"]
            return str(exe)
    found = shutil.which("tesseract")
    if found:
        return found
    raise MissingDependency(
        "tesseract não encontrado (necessário para o OCR; use --no-ocr para pular).\n"
        "  Ubuntu: sudo apt install tesseract-ocr\n"
        "  Windows: https://github.com/UB-Mannheim/tesseract/wiki")


def preflight(no_ocr=False):
    """falha cedo e com instrução clara, em vez de estourar no meio do processo"""
    find_chrome()
    if not no_ocr:
        find_tesseract()


def pass_challenge(page, url):
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    for _ in range(45):
        if "Client Challenge" not in page.title():
            return page.title()
        import time; time.sleep(2)
    raise RuntimeError("não passou do anti-bot (client challenge)")


def slug(s):
    s = re.sub(r"[\s/|-]+", "-", s.replace("| PDF", "").replace("PDF", "").strip())
    return re.sub(r"[^A-Za-z0-9._-]", "", s).strip("-")[:80] or "documento"


def dismiss_banner(page):
    """fecha o modal de consentimento de cookies, senão ele vira parte da captura"""
    for sel in ["button#onetrust-accept-btn-handler",
                "button:has-text('Aceitar')", "button:has-text('Accept all')",
                "button:has-text('Accept')", "button:has-text('Concordo')"]:
        try:
            btn = page.locator(sel).first
            if btn.is_visible(timeout=1500):
                btn.click()
                page.wait_for_timeout(1500)
                return
        except Exception:
            continue


def safe_eval(page, js, arg=None):
    """evaluate tolerante a navegações transitórias (challenge periódico do Scribd)"""
    for _ in range(3):
        try:
            return page.evaluate(js, arg)
        except Exception:
            page.wait_for_load_state("domcontentloaded", timeout=15000)
            if "Client Challenge" in page.title():
                pass_challenge(page, page.url)
    raise RuntimeError("página navegou para longe do documento")


CONTENT_READY = """pid => {
    const n = document.getElementById(pid);
    if (!n || n.classList.contains('not_visible')) return false;
    const imgs = [...n.querySelectorAll('img')];
    if (imgs.length) return imgs.every(i => i.complete && i.naturalWidth > 50);
    return n.querySelectorAll('.newpage > *').length > 0;  // páginas vetoriais
}"""

CLEAN_PAGE = """pid => {
    // remove anúncios/overlays injetados dentro da página (só camadas legítimas ficam)
    document.querySelectorAll('.outer_page').forEach(pg =>
        pg.querySelectorAll(':scope > *:not(.text_layer):not(.image_layer):not(.newpage):not(.page_spacer):not(.missing_page):not([class^=b_])')
        .forEach(e => e.remove()));
    // remove o que cobrir as bordas da página (header/CTA do site) — varredura por pontos
    const pg = document.getElementById(pid);
    if (pg) {
        const r = pg.getBoundingClientRect();
        const pts = [];
        const FR = [1, 2, 3, 4, 5, 7, 10, 15, 25, 50, 75, 85, 90, 93, 95, 96, 97, 98, 99];
        for (const k of FR) pts.push([r.left + (r.width * k) / 100, r.top + 6]);    // topo
        for (const k of FR) pts.push([r.left + 6, r.top + (r.height * k) / 100]);   // esquerda
        for (const k of FR) pts.push([r.right - 6, r.top + (r.height * k) / 100]);  // direita
        for (const k of FR) pts.push([r.left + (r.width * k) / 100, r.bottom - 6]); // base
        for (const [x, y] of pts) {
            for (const e of document.elementsFromPoint(x, y)) {
                if (e.closest('.outer_page') || e.tagName === 'HTML' || e.tagName === 'BODY') break;
                if (e.querySelector('.outer_page')) break;  // ancestral do viewer
                e.remove();
                break;
            }
        }
    }
}"""


CLICK_LOAD = """() => {
    const col = document.querySelector('.outer_page')?.parentElement;
    if (!col) return false;
    const b = [...col.querySelectorAll('button, a')].find(b =>
        /carregar|load|mostrar mais|show more/i.test((b.textContent || '').trim()) && b.offsetParent);
    if (b) { b.click(); return true; }
    return false;
}"""


def capture(url, outdir, max_pages):
    import time
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True, executable_path=find_chrome(),
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"])
        ctx = browser.new_context(user_agent=UA, locale="pt-BR",
                                  viewport={"width": 1272, "height": 1400},
                                  device_scale_factor=2)
        page = ctx.new_page()
        title = pass_challenge(page, url)
        page.wait_for_selector(".outer_page", timeout=60000)
        time.sleep(4)
        dismiss_banner(page)

        # só páginas reais: o Scribd também injeta slots de anúncio com classe .outer_page,
        # mas as páginas genuínas do documento têm id="page<N>"
        pages = page.query_selector_all(".outer_page")
        ids = sorted((e.get_attribute("id") for e in pages
                      if re.fullmatch(r"(outer_)?page_?\d+", e.get_attribute("id") or "")),
                     key=lambda i: int(re.search(r"\d+", i).group()))
        if not ids:
            raise RuntimeError("nenhuma página encontrada — o documento "
                               "exige login/pagamento ou a URL mudou?")
        total = min(len(ids), max_pages) if max_pages else len(ids)
        report(f"{total} páginas (de {len(ids)}) | título: {title}", 0.05)

        # rola tudo uma vez via JS: o viewer é virtualizado e desanexa páginas
        # distantes do viewport, então nunca seguramos ElementHandles
        for pid in ids[:total]:
            safe_eval(page, "id => document.getElementById(id)?.scrollIntoView()", pid)
            time.sleep(0.3)

        # alguns viewers (ex.: uploads DOCX) só renderizam após clicar em "Carregar"
        for _ in range(8):
            if not safe_eval(page, CLICK_LOAD):
                break
            time.sleep(2)
            for pid in ids[:total]:
                safe_eval(page, "id => document.getElementById(id)?.scrollIntoView()", pid)
                time.sleep(0.15)

        files, dpi = [], 200
        for i, pid in enumerate(ids[:total], 1):
            if CANCEL.is_set():
                raise RuntimeError("download cancelado")
            loc = page.locator(f"#{pid}")
            safe_eval(page, "id => document.getElementById(id)?.scrollIntoView()", pid)
            safe_eval(page, CLICK_LOAD)
            try:  # espera conteúdo real: página visível + imagem carregada (ou vetor)
                page.wait_for_function(CONTENT_READY, arg=pid, timeout=20000)
            except Exception:
                report(f"página {i}: timeout, capturando mesmo assim")
            time.sleep(0.9)  # fontes/blur assentarem
            page.evaluate(CLEAN_PAGE, pid)  # remove anúncios/overlays que cobrem a página
            # ponytail: se o anúncio sobreviver dentro de text_layer, remover por conteúdo textual
            f = outdir / f"page_{i:03d}.jpg"
            try:
                loc.screenshot(path=str(f), type="jpeg", quality=88, timeout=15000)
            except Exception as e:
                report(f"página {i}: FALHOU na captura ({e.__class__.__name__}), pulando")
                continue
            files.append(f)
            if len(files) == 1:  # dpi real = px da imagem / largura física em polegadas
                w_css = loc.bounding_box()["width"]
                dpi = round(Image.open(f).width / (w_css / 96))
                report(f"dpi calculado: {dpi}")
            report(f"capturando páginas: {i}/{total}", 0.05 + 0.75 * i / total)
        browser.close()
        return title, files, dpi


def check(files):
    """páginas em branco/falhas: tamanho minúsculo ou variância quase nula"""
    bad = [f.name for f in files
           if f.stat().st_size < 3072
           or ImageStat.Stat(Image.open(f).convert("L")).stddev[0] < 8]
    if bad:
        report(f"AVISO: páginas possivelmente vazias: {', '.join(bad)}")


def uniquify(dest: Path) -> Path:
    """nunca sobrescreve um download anterior: doc.pdf -> doc-2.pdf"""
    n, stem = 2, dest.stem
    while dest.exists():
        dest = dest.with_name(f"{stem}-{n}{dest.suffix}")
        n += 1
    return dest


def build_pdf(files, dest, dpi):
    import img2pdf
    layout = img2pdf.get_fixed_dpi_layout_fun((dpi, dpi))
    dest.write_bytes(img2pdf.convert([str(f) for f in files], layout_fun=layout))


def run_ocr(src: Path, dest: Path, lang: str):
    find_tesseract()
    missing = [l for l in lang.split("+") if not (TESSDATA / f"{l}.traineddata").exists()]
    if missing:
        raise MissingDependency(
            f"idioma(s) {missing} sem traineddata em {TESSDATA}. "
            "Baixe em https://github.com/tesseract-ocr/tessdata_fast")
    os.environ["TESSDATA_PREFIX"] = str(TESSDATA)
    import ocrmypdf
    ocrmypdf.ocr(str(src), str(dest), language=lang, tessdata_dir=str(TESSDATA),
                 sidecar=str(dest.with_suffix(".txt")),
                 output_type="pdf", optimize=1, progress_bar=False)


def download(url, destination=".", lang="por+eng", max_pages=0, no_ocr=False):
    """Pipeline compartilhado pela CLI e GUI. Retorna o PDF criado."""
    if not re.match(r"^https?://([^/]+\.)?scribd\.com/", url, re.I):
        raise ValueError("isso não parece uma URL do scribd.com")
    preflight(no_ocr)
    CANCEL.clear()
    folder = Path(destination).expanduser()
    explicit = folder.suffix.lower() == ".pdf"
    if not explicit:
        folder.mkdir(parents=True, exist_ok=True)
    elif not folder.parent.is_dir():
        raise ValueError(f"pasta de destino não existe: {folder.parent}")

    report("abrindo o documento no navegador...", 0)
    with tempfile.TemporaryDirectory() as tmp:
        outdir = Path(tmp)
        title, files, dpi = capture(url, outdir, max_pages)
        if not files:
            raise RuntimeError("nenhuma página pôde ser capturada")
        check(files)
        report("montando o PDF...", 0.82)
        raw = outdir / "raw.pdf"
        build_pdf(files, raw, dpi)
        dest = folder if explicit else folder / f"{slug(title)}.pdf"
        dest = uniquify(dest)
        if no_ocr:
            shutil.move(raw, dest)
        else:
            report(f"executando OCR ({lang})...", 0.88)
            run_ocr(raw, dest, lang)
        report(f"concluído: {dest}", 1)
        return dest


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("url", help="URL do documento no scribd.com")
    ap.add_argument("saida", nargs="?", default=".",
                    help="PDF de saída (ou pasta; nome vem do título)")
    ap.add_argument("--lang", default="por+eng", help="idiomas do OCR (default: por+eng)")
    ap.add_argument("--max-pages", type=int, default=0, help="capturar só N primeiras páginas")
    ap.add_argument("--no-ocr", action="store_true", help="pular OCR (PDF só-imagem)")
    args = ap.parse_args()
    try:
        download(args.url, args.saida, args.lang, args.max_pages, args.no_ocr)
    except (ValueError, MissingDependency, RuntimeError) as exc:
        sys.exit(f"ERRO: {exc}")


if __name__ == "__main__":
    main()
