#!/usr/bin/env python3
"""scribd2pdf TUI (Ubuntu) — interface de terminal com progresso em tempo real.

Uso (instalado):    scribd2pdf-tui
Uso (no repositório): uv run python -m scribd2pdf.tui
"""
from pathlib import Path

import scribd2pdf
from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.widgets import (Button, Checkbox, Footer, Header, Input, Label,
                             Log, ProgressBar)

DEFAULT_DEST = Path.home() / "Downloads"  # local padrão dos downloads


class ScribdApp(App):
    """Baixa documentos do Scribd direto do terminal, com log e progresso."""

    TITLE = "scribd2pdf"
    CSS = """
    Label { margin: 0 0 0 1; }
    #buttons { margin: 1; height: 3; }
    #status { color: $text-muted; }
    Log { border: round $primary; margin: 0 1; }
    """
    BINDINGS = [("q", "quit", "Sair"), ("c", "cancel", "Cancelar download")]

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label("URL do documento Scribd")
        yield Input(placeholder="https://www.scribd.com/document/...", id="url")
        yield Label(f"Pasta de destino (padrão: {DEFAULT_DEST})")
        yield Input(value=str(DEFAULT_DEST), id="dest")
        yield Label("Idiomas do OCR")
        yield Input(value="por+eng", id="lang")
        yield Checkbox("Sem OCR (PDF só-imagem, mais rápido)", id="no_ocr")
        with Horizontal(id="buttons"):
            yield Button("Baixar", id="go", variant="primary")
            yield Button("Cancelar", id="cancel", disabled=True)
        yield Label("pronto", id="status")
        yield ProgressBar(total=100, show_eta=False, id="bar")
        yield Log(id="log")
        yield Footer()

    # ---- eventos -------------------------------------------------------
    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "url":
            self.start_download()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.start_download() if event.button.id == "go" else self.action_cancel()

    def action_cancel(self) -> None:
        if not self.query_one("#cancel", Button).disabled:
            scribd2pdf.CANCEL.set()
            self._status("cancelando...")

    # ---- download ------------------------------------------------------
    def start_download(self) -> None:
        url = self.query_one("#url", Input).value.strip()
        if not url:
            self.notify("cole a URL do documento", severity="warning")
            return
        self.query_one("#go", Button).disabled = True
        self.query_one("#cancel", Button).disabled = False
        self._run(
            url,
            self.query_one("#dest", Input).value.strip() or str(DEFAULT_DEST),
            self.query_one("#lang", Input).value.strip() or "por+eng",
            self.query_one("#no_ocr", Checkbox).value,
        )

    @work(thread=True, exclusive=True)
    def _run(self, url: str, destination: str, lang: str, no_ocr: bool) -> None:
        scribd2pdf.report = lambda msg, frac=None: self.call_from_thread(
            self._progress, msg, frac)
        try:
            dest = scribd2pdf.download(
                url, destination=destination, lang=lang, no_ocr=no_ocr
            )
            self.call_from_thread(self._finish, f"OK: {dest}", None)
        except Exception as exc:
            self.call_from_thread(self._finish, f"ERRO: {exc}", exc)

    # ---- atualização de UI (chamado via call_from_thread) ---------------
    def _progress(self, msg: str, frac: float | None) -> None:
        self.query_one("#log", Log).write_line(msg)
        self._status(msg)
        if frac is not None:
            self.query_one("#bar", ProgressBar).update(progress=frac * 100)

    def _finish(self, msg: str, exc: Exception | None) -> None:
        self.query_one("#log", Log).write_line(msg)
        self._status(msg)
        self.query_one("#go", Button).disabled = False
        self.query_one("#cancel", Button).disabled = True
        if exc is not None:
            self.notify(msg, title="Falha no download", severity="error")

    def _status(self, msg: str) -> None:
        self.query_one("#status", Label).update(msg)


def main() -> None:
    """Entry point do comando `scribd2pdf-tui`."""
    ScribdApp().run()


if __name__ == "__main__":
    main()
