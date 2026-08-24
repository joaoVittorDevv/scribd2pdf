#!/usr/bin/env python3
"""scribd2pdf-gui — janela mínima (tkinter) para baixar documentos do Scribd.

Mesma base do scribd2pdf.py: campo de URL, pasta de destino configurável,
lista dos arquivos já baixados, log de etapas e barra de progresso real
(páginas capturadas / total). Sem login, sem firula visual.
"""
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

# execução direta a partir da raiz do repositório (build congelado resolve via pathex)
if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import scribd2pdf


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("scribd2pdf")
        self.queue = queue.Queue()
        self.worker = None

        frm = ttk.Frame(self, padding=8)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="URL do Scribd:").grid(row=0, column=0, sticky="w")
        self.url = ttk.Entry(frm, width=60)
        self.url.grid(row=0, column=1, columnspan=3, sticky="ew", padx=4)

        ttk.Label(frm, text="Pasta de destino:").grid(row=1, column=0, sticky="w")
        self.dest = ttk.Entry(frm, width=48)
        self.dest.insert(0, str(Path.home() / "Downloads"))
        self.dest.grid(row=1, column=1, sticky="ew", padx=4)
        ttk.Button(frm, text="Procurar...", command=self.pick_folder).grid(row=1, column=2)
        ttk.Button(frm, text="Atualizar lista", command=self.refresh_files).grid(row=1, column=3)

        ttk.Label(frm, text="Idiomas OCR:").grid(row=2, column=0, sticky="w")
        self.lang = ttk.Entry(frm, width=12)
        self.lang.insert(0, "por+eng")
        self.lang.grid(row=2, column=1, sticky="w", padx=4)
        self.no_ocr = tk.BooleanVar()
        ttk.Checkbutton(frm, text="sem OCR (mais rápido, PDF só-imagem)",
                        variable=self.no_ocr).grid(row=2, column=2, columnspan=2, sticky="w")

        self.go = ttk.Button(frm, text="Baixar", command=self.start)
        self.go.grid(row=3, column=1, sticky="w", padx=4, pady=4)
        self.stop = ttk.Button(frm, text="Cancelar", command=scribd2pdf.CANCEL.set,
                               state="disabled")
        self.stop.grid(row=3, column=1, sticky="e", padx=4)

        self.status = ttk.Label(frm, text="pronto")
        self.status.grid(row=4, column=0, columnspan=4, sticky="w")
        self.bar = ttk.Progressbar(frm, maximum=100)
        self.bar.grid(row=5, column=0, columnspan=4, sticky="ew", pady=4)

        self.log = scrolledtext.ScrolledText(frm, height=12, state="disabled")
        self.log.grid(row=6, column=0, columnspan=4, sticky="nsew")

        ttk.Label(frm, text="Arquivos na pasta:").grid(row=7, column=0, sticky="w", pady=(8, 0))
        self.files = tk.Listbox(frm, height=6)
        self.files.grid(row=8, column=0, columnspan=4, sticky="nsew")
        self.files.bind("<Double-Button-1>", self.open_file)

        frm.columnconfigure(1, weight=1)
        frm.rowconfigure(6, weight=1)
        self.refresh_files()
        self.after(100, self.poll)

    def pick_folder(self):
        d = filedialog.askdirectory(initialdir=self.dest.get())
        if d:
            self.dest.delete(0, "end")
            self.dest.insert(0, d)
            self.refresh_files()

    def refresh_files(self):
        self.files.delete(0, "end")
        folder = Path(self.dest.get()).expanduser()
        if folder.is_dir():
            for p in sorted(folder.glob("*.pdf*"), key=lambda p: p.stat().st_mtime, reverse=True):
                self.files.insert("end", f"{p.name}  ({p.stat().st_size // 1024} KB)")

    def open_file(self, _event):
        import os
        sel = self.files.curselection()
        if sel:
            name = self.files.get(sel[0]).rsplit("  (", 1)[0]
            os.startfile(Path(self.dest.get()) / name)  # Windows; app GUI só roda lá

    def start(self):
        url, dest = self.url.get().strip(), self.dest.get().strip()
        if not url:
            messagebox.showwarning("scribd2pdf", "cole a URL do documento")
            return
        self.go.config(state="disabled")
        self.stop.config(state="normal")
        scribd2pdf.report = lambda msg, frac=None: self.queue.put(("progress", msg, frac))
        args = dict(destination=dest, lang=self.lang.get().strip() or "por+eng",
                    no_ocr=self.no_ocr.get())
        self.worker = threading.Thread(target=self.run, args=(url, args), daemon=True)
        self.worker.start()

    def run(self, url, args):
        try:
            path = scribd2pdf.download(url, **args)
            self.queue.put(("done", f"OK: {path}", None))
        except Exception as exc:
            self.queue.put(("error", str(exc), None))

    def poll(self):
        try:
            while True:
                kind, msg, frac = self.queue.get_nowait()
                self.status.config(text=msg)
                self.append_log(msg)
                if frac is not None:
                    self.bar["value"] = frac * 100
                if kind in ("done", "error"):
                    if kind == "error":
                        messagebox.showerror("scribd2pdf", msg)
                    self.go.config(state="normal")
                    self.stop.config(state="disabled")
                    self.refresh_files()
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def append_log(self, msg):
        self.log.config(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.config(state="disabled")


if __name__ == "__main__":
    App().mainloop()
