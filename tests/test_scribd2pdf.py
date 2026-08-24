from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import scribd2pdf as s


def demo():
    assert s.slug("BFP Manual | PDF") == "BFP-Manual"
    assert s.slug("///") == "documento"
    assert s.uniquify.__name__ == "uniquify"

    import tempfile
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "doc.pdf").write_text("x")
        assert s.uniquify(d / "doc.pdf").name == "doc-2.pdf"
        assert s.uniquify(d / "livre.pdf").name == "livre.pdf"

    try:
        s.preflight(no_ocr=False)
    except s.MissingDependency as exc:
        raise AssertionError(f"preflight falhou nesta máquina: {exc}")

    tessdata = ROOT / "tessdata"
    missing = [f for f in ("por", "eng") if not (tessdata / f"{f}.traineddata").exists()]
    assert not missing, f"traineddata ausentes no tessdata/: {missing}"

    print("demo OK")


def tui_smoke():
    """constantes e composição da TUI (exige `uv sync --extra tui`)"""
    try:
        import asyncio

        from textual.widgets import Input

        from interfaces.tui import DEFAULT_DEST, ScribdApp
    except ImportError:
        return print("tui_smoke: pulado (textual não instalado)")
    assert DEFAULT_DEST == Path.home() / "Downloads"

    async def check():
        app = ScribdApp()
        async with app.run_test() as pilot:
            assert app.query_one("#url", Input)
            assert app.query_one("#dest", Input).value == str(DEFAULT_DEST)
            assert app.query_one("#bar")
            assert app.query_one("#log")

    asyncio.run(check())
    print("tui_smoke OK")


def main():
    demo()
    tui_smoke()


if __name__ == "__main__":
    main()
