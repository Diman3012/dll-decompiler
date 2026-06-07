import os
import shutil
import subprocess
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext


def find_ilspycmd():
    # Пытаемся найти ilspycmd в PATH и стандартных местах для dotnet global tools
    for name in ("ilspycmd", "ilspycmd.exe"):
        path = shutil.which(name)
        if path and os.path.isfile(path):
            return path

    possible_paths = [
        os.path.expanduser(r"~\.dotnet\tools\ilspycmd.exe"),
        os.path.expanduser(r"~/.dotnet/tools/ilspycmd.exe"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "ilspycmd.exe"),
    ]

    for path in possible_paths:
        if path and os.path.isfile(path):
            return path

    return None


def run_ilspycmd(ilspycmd_path, dll_path):
    if not os.path.exists(dll_path):
        raise FileNotFoundError("Файл DLL не найден")

    # Обычный вывод в stdout работает без необходимости задавать outputdir.
    cmd = [ilspycmd_path, dll_path]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as error:
        if error.stdout:
            output = error.stdout.strip()
        else:
            output = error.stderr.strip() or "Не удалось декомпилировать файл с помощью ilspycmd."

        if "Usage:" in output or "Invalid option" in output:
            raise RuntimeError(
                "Команда ilspycmd не поддерживает параметр -p. Попробуйте обновить ILSpy или используйте правильную версию CLI."
            )
        raise RuntimeError(output)
    except FileNotFoundError:
        raise FileNotFoundError(
            "Не найден ilspycmd. Убедитесь, что он установлен и доступен в PATH, или укажите путь вручную."
        )


class DecompilerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DLL Decompiler")
        self.geometry("900x600")
        self.resizable(True, True)

        self.dll_path = tk.StringVar()
        self.ilspycmd_path = tk.StringVar(value=find_ilspycmd() or "")

        self._create_widgets()

    def _create_widgets(self):
        frame = tk.Frame(self, padx=10, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(frame, text="Путь к DLL:").grid(row=0, column=0, sticky="w")
        tk.Entry(frame, textvariable=self.dll_path, width=80).grid(row=0, column=1, sticky="ew", padx=5)
        tk.Button(frame, text="Выбрать DLL", command=self.select_dll).grid(row=0, column=2, padx=5)

        tk.Label(frame, text="Путь к ilspycmd (если не найден в PATH):").grid(row=1, column=0, sticky="w", pady=(10, 0))
        tk.Entry(frame, textvariable=self.ilspycmd_path, width=80).grid(row=1, column=1, sticky="ew", padx=5, pady=(10, 0))
        tk.Button(frame, text="Указать путь", command=self.select_ilspycmd).grid(row=1, column=2, padx=5, pady=(10, 0))

        button_frame = tk.Frame(frame)
        button_frame.grid(row=2, column=0, columnspan=3, sticky="ew", pady=10)
        tk.Button(button_frame, text="Декомпилировать", command=self.decompile_dll, width=20).pack(side=tk.LEFT, padx=(0, 5))
        tk.Button(button_frame, text="Сохранить результат", command=self.save_result, width=20).pack(side=tk.LEFT, padx=(0, 5))
        tk.Button(button_frame, text="Очистить", command=self.clear_output, width=15).pack(side=tk.LEFT)

        self.output_text = scrolledtext.ScrolledText(frame, wrap=tk.NONE, font=("Consolas", 11))
        self.output_text.grid(row=3, column=0, columnspan=3, sticky="nsew")

        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(3, weight=1)

    def select_dll(self):
        path = filedialog.askopenfilename(
            filetypes=[("DLL files", "*.dll"), ("All files", "*")],
            title="Выберите DLL файл"
        )
        if path:
            self.dll_path.set(path)

    def select_ilspycmd(self):
        path = filedialog.askopenfilename(
            filetypes=[("Executable files", "*.exe"), ("All files", "*")],
            title="Выберите ilspycmd.exe"
        )
        if path:
            self.ilspycmd_path.set(path)

    def decompile_dll(self):
        dll_path = self.dll_path.get().strip()
        ilspycmd_path = self.ilspycmd_path.get().strip() or find_ilspycmd()

        if not dll_path:
            messagebox.showwarning("Ошибка", "Укажите путь к DLL файлу.")
            return

        if not ilspycmd_path:
            messagebox.showwarning(
                "Ошибка",
                "Не найден ilspycmd. Установите ILSpy CLI и укажите путь к ilspycmd.exe или добавьте его в PATH."
            )
            return

        try:
            self.output_text.delete("1.0", tk.END)
            self.output_text.insert(tk.END, "Декомпиляция... Пожалуйста, подождите.\n")
            self.update_idletasks()

            code = run_ilspycmd(ilspycmd_path, dll_path)
            self.output_text.delete("1.0", tk.END)
            self.output_text.insert(tk.END, code)

        except Exception as exc:
            self.output_text.delete("1.0", tk.END)
            self.output_text.insert(tk.END, f"Ошибка: {exc}\n")
            messagebox.showerror("Ошибка", str(exc))

    def save_result(self):
        content = self.output_text.get("1.0", tk.END).strip()
        if not content:
            messagebox.showwarning("Внимание", "Нет результата для сохранения.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".cs",
            filetypes=[("C# files", "*.cs"), ("Text files", "*.txt"), ("All files", "*")],
            title="Сохранить декомпилированный код"
        )
        if file_path:
            with open(file_path, "w", encoding="utf-8") as file:
                file.write(content)
            messagebox.showinfo("Сохранено", f"Результат сохранён в:\n{file_path}")

    def clear_output(self):
        self.output_text.delete("1.0", tk.END)


if __name__ == "__main__":
    app = DecompilerApp()
    app.mainloop()
