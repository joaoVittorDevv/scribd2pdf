from pathlib import Path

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

    tessdata = Path(__file__).parent / "tessdata"
    missing = [f for f in ("por", "eng") if not (tessdata / f"{f}.traineddata").exists()]
    assert not missing, f"traineddata ausentes no tessdata/: {missing}"

    print("demo OK")


if __name__ == "__main__":
    demo()
