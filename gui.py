import tkinter as tk
from tkinter import ttk, simpledialog, messagebox, filedialog
import ttkbootstrap as tb
from vault import Vault, VaultError
import pyperclip
import getpass

class LoginDialog(simpledialog.Dialog):
    def body(self, master):
        ttk.Label(master, text="Vault file:").grid(row=0, column=0, sticky="w")
        self.vault_entry = ttk.Entry(master, width=40)
        self.vault_entry.grid(row=0, column=1)
        self.vault_entry.insert(0, "vault.json")
        ttk.Label(master, text="Master password:").grid(row=1, column=0, sticky="w")
        self.pw_entry = ttk.Entry(master, show="*")
        self.pw_entry.grid(row=1, column=1)
        return self.pw_entry
    def apply(self):
        self.vault = self.vault_entry.get().strip()
        self.password = self.pw_entry.get()

class VaultApp(tb.Window):
    def __init__(self):
        super().__init__(themename="solar")
        self.title("🔐 Password Vault")
        self.geometry("800x500")

        # Login first
        dlg = LoginDialog(self, title="Open Vault")
        if not getattr(dlg, "vault", None):
            self.destroy(); return
        self.vault_path = dlg.vault
        self.master_password = dlg.password

        self.v = Vault(self.vault_path)
        try:
            if not PathExists(self.vault_path):
                # Create new vault if not exists
                self.v.create(self.master_password)
            self.v.load(self.master_password)
        except VaultError as e:
            messagebox.showerror("Error", str(e))
            self.destroy(); return

        # UI layout
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Button(top, text="Add", command=self.add_entry).pack(side="left", padx=4)
        ttk.Button(top, text="Delete", command=self.delete_entry).pack(side="left", padx=4)
        ttk.Button(top, text="Export", command=self.export_vault).pack(side="left", padx=4)
        ttk.Button(top, text="Import", command=self.import_vault).pack(side="left", padx=4)
        ttk.Button(top, text="Generate", command=self.generate_password).pack(side="left", padx=4)
        ttk.Button(top, text="Copy", command=self.copy_password).pack(side="left", padx=4)

        self.tree = ttk.Treeview(self, columns=("username","notes"), show="headings")
        self.tree.heading("username", text="Username")
        self.tree.heading("notes", text="Notes")
        self.tree.pack(fill="both", expand=True, padx=8, pady=8)
        self.populate()

    def populate(self):
        for row in self.tree.get_children(): self.tree.delete(row)
        for name in self.v.list_entries():
            entry = self.v.get_entry(name)
            self.tree.insert("", "end", iid=name, values=(entry.get("username",""), entry.get("notes","")))

    def add_entry(self):
        name = simpledialog.askstring("Name", "Entry name (e.g. example.com):", parent=self)
        if not name: return
        username = simpledialog.askstring("Username", "Username:", parent=self) or ""
        password = simpledialog.askstring("Password", "Password (leave blank to generate):", parent=self)
        if not password:
            password = Vault.generate_password(18, True)
        notes = simpledialog.askstring("Notes", "Notes (optional):", parent=self) or ""
        self.v.add_entry(name, username, password, notes)
        self.populate()

    def delete_entry(self):
        sel = self.tree.selection()
        if not sel: return
        name = sel[0]
        if messagebox.askyesno("Confirm", f"Delete entry {name}?"):
            self.v.delete_entry(name)
            self.populate()

    def export_vault(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Vault","*.json")])
        if path:
            try:
                self.v.export_raw_encrypted(Path(path))
                messagebox.showinfo("Exported", f"Vault exported to {path}")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def import_vault(self):
        path = filedialog.askopenfilename(filetypes=[("Vault","*.json")])
        if path:
            try:
                self.v.import_raw_encrypted(Path(path))
                # reload requires master password of imported vault; inform user
                messagebox.showinfo("Imported", f"Imported vault file to {self.v.path}. To open it you will need its master password next time.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def generate_password(self):
        pwd = Vault.generate_password(18, True)
        messagebox.showinfo("Generated Password", pwd)

    def copy_password(self):
        sel = self.tree.selection()
        if not sel: return
        name = sel[0]
        entry = self.v.get_entry(name)
        try:
            pyperclip.copy(entry["password"])
            messagebox.showinfo("Copied", "Password copied to clipboard for 10 seconds")
            # clear after 10s
            self.after(10000, lambda: pyperclip.copy(""))
        except Exception as e:
            messagebox.showerror("Error", str(e))

def PathExists(p):
    from pathlib import Path
    return Path(p).exists()

if __name__ == "__main__":
    app = VaultApp()
    app.mainloop()
