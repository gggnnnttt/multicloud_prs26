import hashlib
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from tkinterdnd2 import DND_FILES, TkinterDnD

from encrypt import decrypt, encrypt

PLAIN = "uploads/"  # old files, uploaded before encryption
ENCRYPTED = "encrypted/"  # new files: content and name encrypted


class App:
    def __init__(self, providers):
        self.providers = providers
        self.backends = {}
        self.files = {}
        self.names = {}
        self.results = queue.Queue()

        self.root = TkinterDnD.Tk()
        self.root.title("multicloud_prs26")
        self.root.geometry("800x600")

        top = tk.Frame(self.root)
        top.pack(fill="x", padx=10, pady=10)
        self.status = {}
        for row, provider in enumerate(providers):
            tk.Label(top, text=provider.name, width=22, anchor="w").grid(row=row, column=0)
            self.status[provider.name] = tk.Label(top, text="connecting...", anchor="w")
            self.status[provider.name].grid(row=row, column=1, sticky="w")
        tk.Button(top, text="Refresh", command=self.refresh).grid(row=0, column=2, rowspan=len(providers), padx=20)
        top.columnconfigure(1, weight=1)

        drop = tk.Label(self.root, text="Drop a file here", relief="groove", height=5, bg="white")
        drop.pack(fill="x", padx=10)
        drop.drop_target_register(DND_FILES)
        drop.dnd_bind("<<Drop>>", self.on_drop)

        names = [provider.name for provider in providers]
        self.table = ttk.Treeview(self.root, columns=names, height=8)
        self.table.heading("#0", text="file")
        for name in names:
            self.table.heading(name, text=name)
            self.table.column(name, width=170, anchor="center")
        self.table.pack(fill="both", expand=True, padx=10, pady=10)
        self.table.bind("<Double-1>", self.on_double_click)

        self.log = tk.Text(self.root, height=10)
        self.log.pack(fill="both", padx=10, pady=(0, 10))

        self.root.after(100, self.poll)
        self.refresh()

    def run(self):
        self.root.mainloop()

    def background(self, work, done):
        def target():
            try:
                result = work()
            except Exception as e:
                result = e
            self.results.put((done, result))

        threading.Thread(target=target, daemon=True).start()

    def poll(self):
        while not self.results.empty():
            done, result = self.results.get()
            done(result)
        self.root.after(100, self.poll)

    def write(self, text):
        self.log.insert("end", text + "\n")
        self.log.see("end")

    def connect(self, provider):
        if provider.name not in self.backends:
            self.backends[provider.name] = provider()
        return self.backends[provider.name]

    def refresh(self):
        for provider in self.providers:
            self.background(
                lambda p=provider: self.list_files(p),
                lambda result, p=provider: self.listed(p.name, result),
            )

    def list_files(self, provider):
        backend = self.connect(provider)
        files = {key: key.removeprefix(PLAIN) for key in backend.keys(PLAIN)}
        for key in backend.keys(ENCRYPTED):
            files[key] = decrypt(bytes.fromhex(key.removeprefix(ENCRYPTED))).decode()
        return files

    def listed(self, name, result):
        if isinstance(result, Exception):
            self.status[name].config(text=f"FAILED: {type(result).__name__}", fg="red")
            self.write(f"{name}: connection failed: {result}")
            self.files[name] = set()
        else:
            bucket = self.backends[name].bucket
            self.status[name].config(text=f"connected to '{bucket}', {len(result)} files", fg="green")
            self.names.update(result)
            self.files[name] = set(result)
        self.redraw()

    def redraw(self):
        self.table.delete(*self.table.get_children())
        for key in sorted(set().union(*self.files.values()), key=lambda k: (k.startswith(ENCRYPTED), self.names[k])):
            kind = "encrypted" if key.startswith(ENCRYPTED) else "plain"
            marks = [kind if key in self.files.get(p.name, ()) else "-" for p in self.providers]
            self.table.insert("", "end", iid=key, text=self.names[key], values=marks)

    def on_drop(self, event):
        for path in map(Path, self.root.tk.splitlist(event.data)):
            if path.is_file():
                self.upload(path)
            else:
                self.write(f"skipped {path}: not a file")

    def upload(self, path):
        key = ENCRYPTED + encrypt(path.name.encode()).hex()
        data = encrypt(path.read_bytes())
        digest = hashlib.sha256(data).hexdigest()
        self.names[key] = path.name
        self.write(f"{path.name}: encrypted, stored as {key}")
        for provider in self.providers:
            self.background(
                lambda p=provider: self.roundtrip(p, key, data),
                lambda result, p=provider: self.uploaded(p.name, key, digest, result),
            )

    def roundtrip(self, provider, key, data):
        backend = self.connect(provider)
        backend.put(key, data)
        return hashlib.sha256(backend.get(key)).hexdigest()

    def uploaded(self, name, key, digest, result):
        filename = self.names[key]
        if isinstance(result, Exception):
            self.write(f"{name}: upload of {filename} FAILED: {result}")
            return
        if result != digest:
            self.write(f"{name}: {filename} read back with WRONG hash {result[:16]}")
            return
        self.write(f"  -> {name}: uploaded, read back, hash matches")
        self.files.setdefault(name, set()).add(key)
        self.redraw()

    def on_double_click(self, event):
        item = self.table.identify_row(event.y)
        if not item:
            return
        self.write(f"downloading {self.names[item]}...")
        self.background(lambda: self.fetch(item), lambda result: self.downloaded(self.names[item], result))

    def fetch(self, key):
        errors = []
        for provider in self.providers:
            if key in self.files.get(provider.name, ()):
                try:
                    data = self.connect(provider).get(key)
                    return (decrypt(data) if key.startswith(ENCRYPTED) else data), provider.name
                except Exception as e:
                    errors.append(f"{provider.name}: {e}")
        raise RuntimeError("no cloud could deliver the file; " + "; ".join(errors))

    def downloaded(self, filename, result):
        if isinstance(result, Exception):
            self.write(f"download of {filename} FAILED: {type(result).__name__}: {result}")
            return
        data, source = result
        self.write(f"{filename} downloaded from {source}: {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()[:16]}")
        target = filedialog.asksaveasfilename(initialfile=filename)
        if target:
            Path(target).write_bytes(data)
            self.write(f"saved to {target}")
