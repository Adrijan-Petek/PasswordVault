#!/usr/bin/env python3
import argparse, getpass, sys, time, threading
from pathlib import Path
from vault import Vault, VaultError
from rich.console import Console
from rich.table import Table
import pyperclip

console = Console()

def clear_clipboard_after(delay):
    def _clear():
        time.sleep(delay)
        try:
            pyperclip.copy("")
        except Exception:
            pass
    threading.Thread(target=_clear, daemon=True).start()

def cmd_init(args):
    p = Path(args.vault)
    if p.exists() and not args.force:
        console.print("[red]Vault already exists. Use --force to overwrite.[/red]")
        sys.exit(1)
    pwd = getpass.getpass("Create master password: ")
    confirm = getpass.getpass("Confirm master password: ")
    if pwd != confirm:
        console.print("[red]Passwords do not match[/red]")
        sys.exit(1)
    v = Vault(p)
    v.create(pwd)
    console.print("[green]Vault created at[/green]", str(p))

def cmd_add(args):
    p = Path(args.vault)
    v = Vault(p)
    pwd = getpass.getpass("Master password: ")
    try:
        v.load(pwd)
    except VaultError as e:
        console.print(f"[red]{e}[/red]"); sys.exit(1)
    name = args.name or input("Name (e.g. example.com): ").strip()
    username = args.username or input("Username: ").strip()
    password = args.password or getpass.getpass("Password (leave blank to generate): ")
    if not password:
        password = Vault.generate_password(length=args.length or 18, use_symbols=not args.no_symbols)
    notes = args.notes or input("Notes (optional): ").strip()
    v.add_entry(name, username, password, notes)
    console.print(f"[green]Added entry:[/green] {name}")

def cmd_list(args):
    p = Path(args.vault)
    v = Vault(p)
    pwd = getpass.getpass("Master password: ")
    try:
        v.load(pwd)
    except VaultError as e:
        console.print(f"[red]{e}[/red]"); sys.exit(1)
    names = v.list_entries()
    t = Table(title="Vault Entries")
    t.add_column("Name")
    for n in names:
        t.add_row(n)
    console.print(t)

def cmd_get(args):
    p = Path(args.vault)
    v = Vault(p)
    pwd = getpass.getpass("Master password: ")
    try:
        v.load(pwd)
    except VaultError as e:
        console.print(f"[red]{e}[/red]"); sys.exit(1)
    try:
        entry = v.get_entry(args.name)
    except VaultError as e:
        console.print(f"[red]{e}[/red]"); sys.exit(1)
    console.print(f"[cyan]Name:[/cyan] {args.name}")
    console.print(f"[cyan]Username:[/cyan] {entry['username']}")
    console.print(f"[cyan]Password:[/cyan] {entry['password']}")
    if args.copy:
        try:
            pyperclip.copy(entry['password'])
            clear_clipboard_after(10)
            console.print("[green]Password copied to clipboard for 10 seconds[/green]")
        except Exception as e:
            console.print(f"[red]Failed to copy to clipboard: {e}[/red]")

def cmd_delete(args):
    p = Path(args.vault)
    v = Vault(p)
    pwd = getpass.getpass("Master password: ")
    try:
        v.load(pwd)
    except VaultError as e:
        console.print(f"[red]{e}[/red]"); sys.exit(1)
    try:
        v.delete_entry(args.name)
    except VaultError as e:
        console.print(f"[red]{e}[/red]"); sys.exit(1)
    console.print(f"[green]Deleted entry:[/green] {args.name}")

def cmd_export(args):
    p = Path(args.vault)
    v = Vault(p)
    pwd = getpass.getpass("Master password: ")
    try:
        v.load(pwd)
    except VaultError as e:
        console.print(f"[red]{e}[/red]"); sys.exit(1)
    out = Path(args.out)
    v.export_raw_encrypted(out)
    console.print(f"[green]Exported encrypted vault to[/green] {out}")

def cmd_import(args):
    p = Path(args.vault)
    v = Vault(p)
    inc = Path(args.infile)
    v.import_raw_encrypted(inc)
    console.print(f"[green]Imported vault file to[/green] {p} (you will need the master password of imported vault to unlock)")

def cmd_generate(args):
    pwd = Vault.generate_password(length=args.length or 18, use_symbols=not args.no_symbols)
    console.print(f"[green]{pwd}[/green]")
    if args.copy:
        try:
            pyperclip.copy(pwd)
            clear_clipboard_after(10)
            console.print("[green]Password copied to clipboard for 10 seconds[/green]")
        except Exception as e:
            console.print(f"[red]Failed to copy to clipboard: {e}[/red]")

def main():
    parser = argparse.ArgumentParser(description="Password Vault — secure local password manager")
    parser.add_argument("--vault", type=str, default="vault.json", help="Path to vault file (default: vault.json)")
    sub = parser.add_subparsers(dest="cmd")

    p_init = sub.add_parser("init")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing vault")

    p_add = sub.add_parser("add")
    p_add.add_argument("--name", type=str)
    p_add.add_argument("--username", type=str)
    p_add.add_argument("--password", type=str)
    p_add.add_argument("--length", type=int, help="If generating password, length")
    p_add.add_argument("--no-symbols", action="store_true", help="Do not use symbols in generated password")
    p_add.add_argument("--notes", type=str)

    p_list = sub.add_parser("list")

    p_get = sub.add_parser("get")
    p_get.add_argument("name", type=str)
    p_get.add_argument("--copy", action="store_true", help="Copy password to clipboard for short time")

    p_del = sub.add_parser("delete")
    p_del.add_argument("name", type=str)

    p_exp = sub.add_parser("export")
    p_exp.add_argument("out", type=str)

    p_imp = sub.add_parser("import")
    p_imp.add_argument("infile", type=str)

    p_gen = sub.add_parser("generate")
    p_gen.add_argument("--length", type=int, default=18)
    p_gen.add_argument("--no-symbols", action="store_true")
    p_gen.add_argument("--copy", action="store_true")

    args = parser.parse_args()
    if args.cmd == "init":
        cmd_init(args)
    elif args.cmd == "add":
        cmd_add(args)
    elif args.cmd == "list":
        cmd_list(args)
    elif args.cmd == "get":
        cmd_get(args)
    elif args.cmd == "delete":
        cmd_delete(args)
    elif args.cmd == "export":
        cmd_export(args)
    elif args.cmd == "import":
        cmd_import(args)
    elif args.cmd == "generate":
        cmd_generate(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
