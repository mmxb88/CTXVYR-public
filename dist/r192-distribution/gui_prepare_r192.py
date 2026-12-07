"""Tk front end for the trusted R192 preparation assistant; never installs."""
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
    def __init__(self, root, runner=execute, confirm=messagebox.askyesno):
        self.root, self.runner, self.confirm = root, runner, confirm
        self.busy = False
        self.results = queue.Queue()
        self.archive, self.workspace, self.cache = (tk.StringVar(root) for _ in range(3))
        self.mode = tk.StringVar(root, 'cache')
        self.status = tk.StringVar(root, 'Select the verified archive and a fresh workspace.')
        root.title('CTXVYR R192 — Preparation only')
        root.columnconfigure(1, weight=1)
        for i, (label, var) in enumerate((('Archive ZIP', self.archive), ('New workspace', self.workspace), ('Wheel cache', self.cache))):
            ttk.Label(root, text=label).grid(row=i, column=0, padx=8, pady=5, sticky='w')
            ttk.Entry(root, textvariable=var, width=55).grid(row=i, column=1, padx=8, sticky='ew')
        ttk.Button(root, text='Browse ZIP', command=self.browse).grid(row=0, column=2, padx=8)
        ttk.Radiobutton(root, text='Exact offline cache', variable=self.mode, value='cache').grid(row=3, column=0, sticky='w')
        ttk.Radiobutton(root, text='Official PyPI (network)', variable=self.mode, value='download').grid(row=3, column=1, sticky='w')
        self.start = ttk.Button(root, text='Prepare kit', command=self.launch)
        self.start.grid(row=4, column=0, padx=8, pady=8)
        self.progress = ttk.Progressbar(root, mode='indeterminate')
        self.progress.grid(row=4, column=1, sticky='ew', padx=8)
        ttk.Label(root, textvariable=self.status, wraplength=560).grid(row=5, column=0, columnspan=3, sticky='w', padx=8)
        self.report = tk.Text(root, height=13, width=70, state='disabled')
        self.report.grid(row=6, column=0, columnspan=3, sticky='nsew', padx=8, pady=8)
        root.rowconfigure(6, weight=1)
        root.protocol('WM_DELETE_WINDOW', self.close)

    def browse(self):
        path = filedialog.askopenfilename(filetypes=[('ZIP archives', '*.zip')])
        if path:
            self.archive.set(path)

    def launch(self):
        if self.busy:
            return
        try:
            args = command(self.archive.get(), self.workspace.get(), self.mode.get(), self.cache.get(),
                           Path(__file__).resolve().with_name('prepare_assistant_r192.py'))
        except ValueError as exc:
            self.status.set(str(exc))
            return
        if self.mode.get() == 'download' and not self.confirm('Network permission', 'Download the pinned wheels from official PyPI?'):
            self.status.set('Download declined. Nothing started.')
            return
        self.busy = True
        self.start.state(['disabled'])
        self.progress.start(100)
        self.status.set('Preparation running. Completed stages will appear when it finishes.')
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
        self.status.set('Kit prepared; installation NOT performed.' if result['ready'] else
                        'Preparation not verified. Inspect and discard incomplete output before retrying.')

    def show(self, report):
        self.report.configure(state='normal')
        self.report.delete('1.0', 'end')
        self.report.insert('1.0', json.dumps(report, indent=2))
        self.report.configure(state='disabled')

    def close(self):
        if self.busy:
            self.status.set('Preparation running. Wait for the result before closing.')
        else:
            self.root.destroy()


def main():
    if sys.platform != 'linux' or os.geteuid() == 0:
        print('Unprivileged Linux required.', file=sys.stderr)
        return 3
    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0


if __name__ == '__main__':
    sys.exit(main())
