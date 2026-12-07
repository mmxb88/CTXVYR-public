"""Tk front end for the trusted R192 preparation assistant; never installs."""
import argparse
import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

STAGES = ('diagnostics', 'paths', 'archive_verification', 'extraction',
          'layout', 'dependency_preparation', 'final_inventory')


FR = {
    "Select absolute paths and a valid preparation mode.": "Sélectionnez des chemins absolus et un mode de préparation valide.",
    "Select the verified archive and a fresh workspace.": "Sélectionnez l’archive vérifiée et un nouvel espace de travail.",
    "CTXVYR R192 — Preparation only": "CTXVYR R192 — Préparation uniquement",
    "Archive ZIP": "Archive ZIP",
    "New workspace": "Nouvel espace de travail",
    "Wheel cache": "Cache des dépendances",
    "Browse ZIP": "Parcourir",
    "Exact offline cache": "Cache local exact",
    "Official PyPI (network)": "PyPI officiel (réseau)",
    "Prepare kit": "Préparer le kit",
    "ZIP archives": "Archives ZIP",
    "Network permission": "Autorisation réseau",
    "Download the pinned wheels from official PyPI?": "Télécharger les dépendances épinglées depuis PyPI officiel ?",
    "Download declined. Nothing started.": "Téléchargement refusé. Aucune opération lancée.",
    "Preparation running. Completed stages will appear when it finishes.": "Préparation en cours. Les étapes terminées apparaîtront à la fin.",
    "Kit prepared; installation NOT performed.": "Kit préparé ; installation NON effectuée.",
    "Preparation not verified. Inspect and discard incomplete output before retrying.": "Préparation non vérifiée. Inspectez et écartez les fichiers incomplets avant de réessayer.",
    "Preparation running. Wait for the result before closing.": "Préparation en cours. Attendez le résultat avant de fermer.",
    "Unprivileged Linux required.": "Linux sans privilèges administrateur requis."
}


def translate(language, message):
    return FR.get(message, message) if language == 'fr' else message


def command(archive, workspace, mode, cache, helper):
    values = [archive, workspace] + ([cache] if mode == 'cache' else [])
    if mode not in ('cache', 'download') or any(not p or not Path(p).is_absolute() for p in values):
        raise ValueError('Select absolute paths and a valid preparation mode.')
    return [sys.executable, '-E', '-s', '-B', str(helper), archive, workspace,
            *(['--cache', cache] if mode == 'cache' else ['--download'])]


def outcome(code, stderr):
    try:
        report = json.loads(stderr.strip().splitlines()[-1])
        if not isinstance(report, dict):
            raise ValueError
        stages = report.get('completed')
        if not isinstance(stages, list) or stages != list(STAGES[:len(stages)]):
            raise ValueError
        ready = (code == 0 and stages == list(STAGES)
                 and report.get('preparation_verified') is True
                 and report.get('installation_verified') is False
                 and report.get('verified_files') == 114
                 and report.get('failed_stage') is None)
        return {'ready': ready, 'completed': stages,
                'failed_stage': report.get('failed_stage') if report.get('failed_stage') in STAGES else None,
                'exit_code': code, 'installation_verified': False}
    except (ValueError, IndexError, TypeError):
        return {'ready': False, 'completed': [], 'failed_stage': None,
                'exit_code': code, 'installation_verified': False}


def execute(args):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE, text=True, errors='replace', check=False)
    return outcome(result.returncode, result.stderr)


class App:
    def __init__(self, root, runner=execute, confirm=messagebox.askyesno, language="en"):
        self.language = language
        self.tr = lambda message: translate(language, message)
        self.root, self.runner, self.confirm = root, runner, confirm
        self.busy = False
        self.results = queue.Queue()
        self.archive, self.workspace, self.cache = (tk.StringVar(root) for _ in range(3))
        self.mode = tk.StringVar(root, 'cache')
        self.status = tk.StringVar(root, self.tr('Select the verified archive and a fresh workspace.'))
        root.title(self.tr('CTXVYR R192 — Preparation only'))
        root.columnconfigure(1, weight=1)
        for i, (label, var) in enumerate(((self.tr('Archive ZIP'), self.archive), (self.tr('New workspace'), self.workspace), (self.tr('Wheel cache'), self.cache))):
            ttk.Label(root, text=label).grid(row=i, column=0, padx=8, pady=5, sticky='w')
            ttk.Entry(root, textvariable=var, width=55).grid(row=i, column=1, padx=8, sticky='ew')
        ttk.Button(root, text=self.tr('Browse ZIP'), command=self.browse).grid(row=0, column=2, padx=8)
        ttk.Radiobutton(root, text=self.tr('Exact offline cache'), variable=self.mode, value='cache').grid(row=3, column=0, sticky='w')
        ttk.Radiobutton(root, text=self.tr('Official PyPI (network)'), variable=self.mode, value='download').grid(row=3, column=1, sticky='w')
        self.start = ttk.Button(root, text=self.tr('Prepare kit'), command=self.launch)
        self.start.grid(row=4, column=0, padx=8, pady=8)
        self.progress = ttk.Progressbar(root, mode='indeterminate')
        self.progress.grid(row=4, column=1, sticky='ew', padx=8)
        ttk.Label(root, textvariable=self.status, wraplength=560).grid(row=5, column=0, columnspan=3, sticky='w', padx=8)
        self.report = tk.Text(root, height=13, width=70, state='disabled')
        self.report.grid(row=6, column=0, columnspan=3, sticky='nsew', padx=8, pady=8)
        root.rowconfigure(6, weight=1)
        root.protocol('WM_DELETE_WINDOW', self.close)

    def browse(self):
        path = filedialog.askopenfilename(filetypes=[(self.tr('ZIP archives'), '*.zip')])
        if path:
            self.archive.set(path)

    def launch(self):
        if self.busy:
            return
        try:
            args = command(self.archive.get(), self.workspace.get(), self.mode.get(), self.cache.get(),
                           Path(__file__).resolve().with_name('prepare_assistant_r192.py'))
        except ValueError as exc:
            self.status.set(self.tr(str(exc)))
            return
        if self.mode.get() == 'download' and not self.confirm(self.tr('Network permission'), self.tr('Download the pinned wheels from official PyPI?')):
            self.status.set(self.tr('Download declined. Nothing started.'))
            return
        self.busy = True
        self.start.state(['disabled'])
        self.progress.start(100)
        self.status.set(self.tr('Preparation running. Completed stages will appear when it finishes.'))
        self.show({})
        threading.Thread(target=self.work, args=(args,), daemon=True).start()
        self.root.after(50, self.poll)

    def work(self, args):
        try:
            self.results.put(self.runner(args))
        except Exception:
            self.results.put(outcome(2, ''))

    def poll(self):
        try:
            result = self.results.get_nowait()
        except queue.Empty:
            self.root.after(50, self.poll)
            return
        self.busy = False
        self.progress.stop()
        self.start.state(['!disabled'])
        self.show(result)
        self.status.set(self.tr('Kit prepared; installation NOT performed.') if result['ready'] else
                        self.tr('Preparation not verified. Inspect and discard incomplete output before retrying.'))

    def show(self, report):
        self.report.configure(state='normal')
        self.report.delete('1.0', 'end')
        self.report.insert('1.0', json.dumps(report, indent=2))
        self.report.configure(state='disabled')

    def close(self):
        if self.busy:
            self.status.set(self.tr('Preparation running. Wait for the result before closing.'))
        else:
            self.root.destroy()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=("en", "fr"), default="en")
    args = parser.parse_args(argv)
    if sys.platform != 'linux' or os.geteuid() == 0:
        print(translate(args.lang, 'Unprivileged Linux required.'), file=sys.stderr)
        return 3
    root = tk.Tk()
    App(root, language=args.lang)
    root.mainloop()
    return 0


if __name__ == '__main__':
    sys.exit(main())
