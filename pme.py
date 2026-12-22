import ctypes
import json
import os
import shutil
import subprocess

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
WHITE = "\033[97m"


def enable_ansi():
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x4)
    except Exception:
        pass


enable_ansi()

PME_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(PME_DIR, "pme_config.json")
HASH_LIST_FILE = os.path.join(PME_DIR, "PME_handshakes.txt")
WORD_LIST_FILE = os.path.join(PME_DIR, "PME_wordlists.txt")
SHOW_LIST_FILE = os.path.join(PME_DIR, "PME_show_handshakes.txt")
HASH_MODE = "22000"
ATTACK_MODE = "0"
SAFE_FLAGS = "--induction-dir=disable --outfile-check-timer=0"
SCP_FLAGS = "-r"
PWN_TARGET = "pi@10.12.194.1"
PWN_HANDSHAKES_DIR = "~/handshakes"
PWN_CONVERT_DIR = "/tmp/pme_hc22000"
PWN_CONFIG_FILE = "/etc/pwnagotchi/config.toml"


def quote(path):
    return '"' + path + '"'


def rule(width=70):
    print(f"  {DIM}{'-' * width}{RESET}")


def copy_to_clipboard(text):
    try:
        subprocess.run("clip", input=text, text=True, check=True)
        print(f"  {GREEN}Copied to clipboard.{RESET}")
    except (OSError, subprocess.CalledProcessError):
        print(f"  {YELLOW}Clipboard copy failed; select the command manually.{RESET}")


def show_menu(title, entries):
    print()
    print(f"  {BOLD}{CYAN}{title}{RESET}")
    print(f"  {DIM}{'-' * len(title)}{RESET}")
    width = max(len(label) for _, label, _ in entries)
    for key, label, detail in entries:
        suffix = f"  {DIM}{detail}{RESET}" if detail else ""
        print(f"  {GREEN}[{key}]{RESET}  {BOLD}{label:<{width}}{RESET}{suffix}")
    print()


def draw_menu(title, entries):
    clear_screen()
    banner()
    show_menu(title, entries)


def files_in(directory, extensions):
    if not directory:
        return []
    try:
        names = os.listdir(directory)
    except OSError:
        return []
    found = []
    for name in names:
        if os.path.splitext(name)[1].lower() not in extensions:
            continue
        path = os.path.join(directory, name)
        if os.path.isfile(path):
            found.append(path)
    return sorted(found)


def local_wordlists():
    return [path for path in files_in(WORDLISTS_DIR, {".txt", ".dic"})
            if not os.path.basename(path).startswith("PME_")]


def rules_dir():
    return RULES_DIR


def local_rulesets():
    return files_in(rules_dir(), {".rule"})


def ask(message):
    return input(message).strip()


def clear_screen():
    print("\033[2J\033[H", end="", flush=True)


def pause_for_menu():
    try:
        input(f"\n  {DIM}Press Enter to return to the menu...{RESET} ")
    except (KeyboardInterrupt, EOFError):
        pass


def confirm_run():
    try:
        answer = ask(f"  {BOLD}{YELLOW}Confirm run command?{RESET} [y/N]: ").lower()
    except (KeyboardInterrupt, EOFError):
        return False
    return answer in ("y", "yes")


def ask_convert_on_pi():
    try:
        answer = ask(f"  {BOLD}{CYAN}Convert to .hc22000 on the pi?{RESET} [y/N]: ").lower()
    except (KeyboardInterrupt, EOFError):
        return False
    return answer in ("y", "yes")


def run_command(command, cwd=None):
    print(f"  {DIM}Running...{RESET}")
    try:
        result = subprocess.run(command, shell=True, cwd=cwd)
        if result.returncode:
            print(f"  {YELLOW}Command exited with code {result.returncode}.{RESET}")
        else:
            print(f"  {GREEN}Command finished.{RESET}")
        return result.returncode
    except OSError as error:
        print(f"  {RED}Could not run command: {error}{RESET}")
        return 1


def emit(command, note=None, cwd=None, after=None):
    print()
    rule(66)
    print(f"  {BOLD}{GREEN} COMMAND{RESET}  {DIM}(copied to clipboard){RESET}")
    rule(66)
    print(f"  {WHITE}{command}{RESET}")
    if note:
        print(f"  {DIM}{note}{RESET}")
    copy_to_clipboard(command)
    if confirm_run():
        returncode = run_command(command, cwd=cwd)
        if returncode == 0 and after:
            after()
        return returncode
    return None


def load_config():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as source:
            data = json.load(source)
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {}


CONFIG = load_config()
LEGACY_WORK_DIR = CONFIG.get("work_dir", "")
HANDSHAKES_DIR = CONFIG.get("handshakes_dir") or LEGACY_WORK_DIR
WORDLISTS_DIR = CONFIG.get("wordlists_dir") or LEGACY_WORK_DIR
SYSTEM_DIR = CONFIG.get("system_dir", "")
HASHCAT_EXE = CONFIG.get("hashcat_exe", "")
RULES_DIR = CONFIG.get("rules_dir") or (os.path.join(os.path.dirname(HASHCAT_EXE), "rules") if HASHCAT_EXE else "")


def save_config():
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as output:
            json.dump(CONFIG, output, indent=2)
    except OSError as error:
        print(f"  {RED}Could not save config: {error}{RESET}")


def forget_legacy_work_dir():
    if CONFIG.get("handshakes_dir") and CONFIG.get("wordlists_dir"):
        CONFIG.pop("work_dir", None)


def needs_setup():
    return (not (CONFIG.get("handshakes_dir") or CONFIG.get("work_dir"))
            or not (CONFIG.get("wordlists_dir") or CONFIG.get("work_dir"))
            or not CONFIG.get("system_dir")
            or "hashcat_exe" not in CONFIG)


def ensure_dir(path):
    if not path:
        return
    try:
        os.makedirs(path, exist_ok=True)
    except OSError as error:
        print(f"  {YELLOW}Could not create {path}: {error}{RESET}")


def prompt_path(message, default="", allow_empty=False):
    if default:
        print(f"  {DIM}Default: {default}{RESET}")
    while True:
        value = ask(f"  {message}: ").strip().strip('"')
        if not value:
            if default:
                return default
            if allow_empty:
                return ""
            print(f"  {YELLOW}Enter a path.{RESET}")
            continue
        return os.path.abspath(os.path.expanduser(value))


def detect_hashcat():
    for name in ("hashcat.exe", "hashcat"):
        found = shutil.which(name)
        if found:
            return os.path.abspath(found)
    home = os.environ.get("USERPROFILE", "")
    candidates = [
        os.path.join(home, "hashcat", "hashcat.exe"),
        os.path.join(home, "Documents", "hashcat", "hashcat.exe"),
        os.path.join(PME_DIR, "hashcat", "hashcat.exe"),
    ]
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    return ""


def first_run_setup():
    global HANDSHAKES_DIR, WORDLISTS_DIR, SYSTEM_DIR, HASHCAT_EXE, RULES_DIR
    clear_screen()
    line = "-" * 68
    print(f"{CYAN}{BOLD}  +{line}+{RESET}")
    print(f"{CYAN}{BOLD}  |{'FIRST-TIME SETUP':^68}|{RESET}")
    print(f"{CYAN}{BOLD}  +{line}+{RESET}")
    print(f"  {DIM}Answer these once. They are saved in {CONFIG_FILE}{RESET}")
    print(f"  {DIM}Use absolute paths, or press Enter to accept a default.{RESET}")

    handshakes = prompt_path("Folder for .hc22000 handshakes", os.path.join(PME_DIR, "handshakes"))
    wordlists = prompt_path("Folder for wordlist .txt/.dic files", os.path.join(PME_DIR, "wordlists"))
    system = prompt_path("Folder for pi system files like config.toml", os.path.join(PME_DIR, "system"))
    detected = detect_hashcat()
    if detected:
        print(f"  {GREEN}Detected hashcat{RESET}: {detected}")
    exe = prompt_path("Full path to hashcat.exe (Enter to use detected)", detected, allow_empty=True)
    default_rules = os.path.join(os.path.dirname(exe), "rules") if exe else os.path.join(PME_DIR, "rules")
    rules = prompt_path("Folder for hashcat .rule files (Enter to use default)", default_rules, allow_empty=True)

    HANDSHAKES_DIR = handshakes
    WORDLISTS_DIR = wordlists
    SYSTEM_DIR = system
    HASHCAT_EXE = exe
    RULES_DIR = rules
    CONFIG.update({"handshakes_dir": HANDSHAKES_DIR, "wordlists_dir": WORDLISTS_DIR,
                   "system_dir": SYSTEM_DIR, "hashcat_exe": HASHCAT_EXE,
                   "rules_dir": RULES_DIR})
    forget_legacy_work_dir()
    save_config()
    ensure_dir(HANDSHAKES_DIR)
    ensure_dir(WORDLISTS_DIR)
    ensure_dir(SYSTEM_DIR)
    ensure_dir(RULES_DIR)
    print()
    print(f"  {GREEN}Setup saved.{RESET} Change it later with Hashcat -> Settings.")


def change_handshakes_dir():
    global HANDSHAKES_DIR
    print()
    print(f"  {CYAN}Current handshakes folder{RESET}: {HANDSHAKES_DIR or 'not set'}")
    new = prompt_path("New folder for .hc22000 handshakes (Enter to keep current)", HANDSHAKES_DIR, allow_empty=True)
    if not new or new == HANDSHAKES_DIR:
        return
    HANDSHAKES_DIR = new
    CONFIG["handshakes_dir"] = HANDSHAKES_DIR
    forget_legacy_work_dir()
    save_config()
    ensure_dir(HANDSHAKES_DIR)
    print(f"  {GREEN}Handshakes folder set to{RESET}: {HANDSHAKES_DIR}")


def change_wordlists_dir():
    global WORDLISTS_DIR
    print()
    print(f"  {CYAN}Current wordlists folder{RESET}: {WORDLISTS_DIR or 'not set'}")
    new = prompt_path("New folder for wordlist .txt/.dic files (Enter to keep current)", WORDLISTS_DIR, allow_empty=True)
    if not new or new == WORDLISTS_DIR:
        return
    WORDLISTS_DIR = new
    CONFIG["wordlists_dir"] = WORDLISTS_DIR
    forget_legacy_work_dir()
    save_config()
    ensure_dir(WORDLISTS_DIR)
    print(f"  {GREEN}Wordlists folder set to{RESET}: {WORDLISTS_DIR}")


def change_system_dir():
    global SYSTEM_DIR
    print()
    print(f"  {CYAN}Current system folder{RESET}: {SYSTEM_DIR or 'not set'}")
    new = prompt_path("New folder for pi system files (Enter to keep current)", SYSTEM_DIR, allow_empty=True)
    if not new or new == SYSTEM_DIR:
        return
    SYSTEM_DIR = new
    CONFIG["system_dir"] = SYSTEM_DIR
    save_config()
    ensure_dir(SYSTEM_DIR)
    print(f"  {GREEN}System folder set to{RESET}: {SYSTEM_DIR}")


def change_hashcat_exe():
    global HASHCAT_EXE
    print()
    print(f"  {CYAN}Current hashcat{RESET}: {HASHCAT_EXE or 'not set'}")
    new = prompt_path("Full path to hashcat.exe (Enter to keep current)", HASHCAT_EXE, allow_empty=True)
    if new == HASHCAT_EXE:
        return
    HASHCAT_EXE = new
    CONFIG["hashcat_exe"] = HASHCAT_EXE
    save_config()
    print(f"  {GREEN}hashcat path set to{RESET}: {HASHCAT_EXE or 'not set'}")


def change_rules_dir():
    global RULES_DIR
    print()
    print(f"  {CYAN}Current rules folder{RESET}: {RULES_DIR or 'not set'}")
    new = prompt_path("New folder for hashcat .rule files (Enter to keep current)", RULES_DIR, allow_empty=True)
    if not new or new == RULES_DIR:
        return
    RULES_DIR = new
    CONFIG["rules_dir"] = RULES_DIR
    save_config()
    ensure_dir(RULES_DIR)
    print(f"  {GREEN}Rules folder set to{RESET}: {RULES_DIR}")


def settings_menu():
    while True:
        draw_menu("SETTINGS", [
            ("1", "Handshakes folder", "Where .hc22000 files are saved"),
            ("2", "Wordlists folder", "Where .txt/.dic wordlists are read"),
            ("3", "System folder", "Pi files like config.toml"),
            ("4", "hashcat.exe", "Path to the hashcat binary"),
            ("5", "Rules folder", "Folder for .rule files"),
            ("b", "Back", "Return to Hashcat"),
        ])
        choice = ask("  Select: ").lower()
        if choice == "b":
            return
        if choice == "1":
            change_handshakes_dir()
        elif choice == "2":
            change_wordlists_dir()
        elif choice == "3":
            change_system_dir()
        elif choice == "4":
            change_hashcat_exe()
        elif choice == "5":
            change_rules_dir()
        else:
            print(f"  {YELLOW}Invalid selection.{RESET}")
        pause_for_menu()


def pick_many(paths, label):
    if not paths:
        folder = HANDSHAKES_DIR if label == "handshake" else WORDLISTS_DIR
        print(f"  {YELLOW}No {label} files found in {folder or 'the configured folder'}.{RESET}")
        if label == "handshake":
            print(f"  {DIM}Use Pwnagotchi -> SCP -> handshakes to pull them.{RESET}")
        return None
    title = "SELECT " + label.upper()
    print()
    print(f"  {BOLD}{CYAN}{title}{RESET}")
    print(f"  {DIM}{'-' * len(title)}{RESET}")
    for index, path in enumerate(paths, 1):
        print(f"  {GREEN}[{index}]{RESET} {os.path.basename(path)}")
    print(f"  {GREEN}[a]{RESET} All")
    print(f"  {GREEN}[b]{RESET} Back")
    while True:
        raw = ask(f"  Select {label}s (numbers separated by commas, or 'a'): ").lower()
        if raw == "b":
            return None
        if raw == "a":
            return list(paths)
        parts = [part.strip() for part in raw.split(",") if part.strip()]
        if parts and all(part.isdigit() for part in parts):
            indices = [int(part) - 1 for part in parts]
            if all(0 <= index < len(paths) for index in indices):
                return list(dict.fromkeys(paths[index] for index in indices))
        print(f"  {YELLOW}Invalid selection. Enter numbers like 1,3,5 or 'a'.{RESET}")


def pick_rule(paths):
    if not paths:
        print(f"  {YELLOW}No .rule files found in {rules_dir() or 'the hashcat rules folder'}.{RESET}")
        return None
    print()
    print(f"  {BOLD}{CYAN}SELECT RULESET{RESET}")
    print(f"  {DIM}{'-' * len('SELECT RULESET')}{RESET}")
    for index, path in enumerate(paths, 1):
        print(f"  {GREEN}[{index}]{RESET} {os.path.basename(path)}")
    print(f"  {GREEN}[n]{RESET} None")
    while True:
        raw = ask("  Select ruleset (number, or 'n' for none): ").lower()
        if raw in ("", "n", "none"):
            return None
        if raw.isdigit():
            index = int(raw) - 1
            if 0 <= index < len(paths):
                return paths[index]
        print(f"  {YELLOW}Invalid selection. Enter a number or 'n'.{RESET}")


def write_lines(path, lines):
    with open(path, "w", encoding="utf-8", newline="\n") as output:
        for line in lines:
            output.write(line + "\n")
    print(f"  {DIM}Wrote {path} ({len(lines)} lines){RESET}")


def potfile_path():
    return os.path.join(os.path.dirname(HASHCAT_EXE), "hashcat.potfile") if HASHCAT_EXE else ""


def ensure_show_outfiles_writable():
    if not HASHCAT_EXE:
        return False
    outfiles = os.path.join(os.path.dirname(HASHCAT_EXE), "show.outfiles")
    try:
        os.makedirs(outfiles, exist_ok=True)
        os.chmod(outfiles, 0o777)
        subprocess.run(["attrib", "-r", outfiles], capture_output=True)
        return True
    except OSError:
        return False


def count_hash_lines(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as source:
            return sum(1 for line in source if line.strip().startswith("WPA*"))
    except OSError:
        return 0


def shown_crack_count(path):
    if not HASHCAT_EXE or not os.path.isfile(HASHCAT_EXE):
        return 0
    ensure_show_outfiles_writable()
    try:
        result = subprocess.run(
            [HASHCAT_EXE, "-m", HASH_MODE, "--show", path],
            cwd=os.path.dirname(HASHCAT_EXE),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return 0
    count = 0
    for line in result.stdout.splitlines():
        stripped = line.strip()
        if not stripped or stripped.lower().startswith(("hashcat", "info", "warning", "error")):
            continue
        if ":" in stripped:
            count += 1
    return count


def filter_fully_cracked(hashes):
    remaining = []
    skipped = []
    for path in hashes:
        total = count_hash_lines(path)
        shown = shown_crack_count(path) if total else 0
        if total and shown >= total:
            skipped.append(os.path.basename(path))
        else:
            remaining.append(path)
    if skipped:
        print(f"  {GREEN}Skipped {len(skipped)} already cracked handshake(s): "
              f"{', '.join(skipped)}{RESET}")
    if not remaining:
        print(f"  {YELLOW}No uncracked handshakes left.{RESET}")
    return remaining


def build_hashcat_command():
    if not HASHCAT_EXE:
        print(f"  {YELLOW}hashcat.exe path is not set. Use Hashcat -> Settings.{RESET}")
        return False
    if not os.path.isfile(HASHCAT_EXE):
        print(f"  {YELLOW}hashcat.exe not found: {HASHCAT_EXE}{RESET}")
        return False

    hashes = pick_many(files_in(HANDSHAKES_DIR, {".hc22000"}), "handshake")
    if not hashes:
        return False
    hashes = filter_fully_cracked(hashes)
    if not hashes:
        return False
    wordlists = pick_many(local_wordlists(), "wordlist")
    if not wordlists:
        return False
    rule = pick_rule(local_rulesets())

    write_lines(HASH_LIST_FILE, hashes)
    write_lines(WORD_LIST_FILE, wordlists)

    parts = [quote(HASHCAT_EXE), "-m", HASH_MODE, "-a", ATTACK_MODE, "-O", "-w", "4"]
    parts.extend(SAFE_FLAGS.split())
    if rule:
        parts.extend(["-r", quote(rule)])
    command = (
        f'for /f "usebackq delims=" %H in ({quote(HASH_LIST_FILE)}) '
        f'do for /f "usebackq delims=" %W in ({quote(WORD_LIST_FILE)}) do '
        + " ".join(parts) + ' "%H" "%W"'
    )
    rule_note = f", with {os.path.basename(rule)}" if rule else ", no ruleset"
    note = (f"Runs in cmd.exe. "
            f"{len(hashes)} handshake(s) x {len(wordlists)} wordlist(s), one at a time{rule_note}.")
    emit(command, note, cwd=os.path.dirname(HASHCAT_EXE))
    return True


def show_cracked_passwords():
    if not HASHCAT_EXE:
        print(f"  {YELLOW}hashcat.exe path is not set. Use Hashcat -> Settings.{RESET}")
        return False
    if not os.path.isfile(HASHCAT_EXE):
        print(f"  {YELLOW}hashcat.exe not found: {HASHCAT_EXE}{RESET}")
        return False
    hashes = files_in(HANDSHAKES_DIR, {".hc22000"})
    if not hashes:
        print(f"  {YELLOW}No .hc22000 files found in {HANDSHAKES_DIR or 'the handshakes folder'}.{RESET}")
        return False
    write_lines(SHOW_LIST_FILE, hashes)
    ensure_show_outfiles_writable()
    outfiles = os.path.join(os.path.dirname(HASHCAT_EXE), "show.outfiles")
    command = (f'for /f "usebackq delims=" %H in ({quote(SHOW_LIST_FILE)}) '
               f'do @echo === %H === & attrib -r {quote(outfiles)} >nul 2>&1 & '
               f'{quote(HASHCAT_EXE)} -m {HASH_MODE} --show "%H"')
    note = ("Runs in cmd.exe. Shows each handshake file, its network (ESSID), "
            "and any cracked password from the potfile.")
    potfile = potfile_path()
    if not os.path.isfile(potfile):
        note += " No potfile found yet; cracked passwords appear after a successful run."
    emit(command, note, cwd=os.path.dirname(HASHCAT_EXE))
    return True


def install_converter_on_pi():
    command = (f'ssh {PWN_TARGET} "if command -v hcxpcapngtool >/dev/null; '
               f'then echo hcxtools already installed; '
               f'else sudo apt-get update && sudo apt-get install -y hcxtools; fi"')
    emit(command, "Installs hcxpcapngtool on the pi.")


def hashcat_menu():
    while True:
        draw_menu("HASHCAT", [
            ("1", "Build", "Select handshakes and wordlists, then run a command"),
            ("2", "Show cracked", "Show cracked passwords with their networks"),
            ("3", "Settings", "Change folders and the hashcat path"),
            ("b", "Back", "Return to the main menu"),
        ])
        choice = ask("  Select: ").lower()
        if choice == "b":
            return
        if choice == "1":
            build_hashcat_command()
            pause_for_menu()
            continue
        if choice == "2":
            show_cracked_passwords()
            pause_for_menu()
            continue
        if choice == "3":
            settings_menu()
            continue
        print(f"  {YELLOW}Invalid selection.{RESET}")
        pause_for_menu()


def pi_convert_command(path=None):
    if path:
        return (f"cd {PWN_HANDSHAKES_DIR} && command -v hcxpcapngtool >/dev/null && "
                f"tmp={PWN_CONVERT_DIR} && rm -rf \"\"$tmp\"\" && mkdir -p \"\"$tmp\"\" && "
                f"f=\"\"{path}\"\" && [ -f \"\"$f\"\" ] && "
                "out=\"\"$(basename \"\"$f\"\")\"\" && out=\"\"${out%.*}.hc22000\"\" && "
                "if hcxpcapngtool -o \"\"$tmp/$out\"\" \"\"$f\"\" && test -s \"\"$tmp/$out\"\"; "
                "then :; else sudo rm -f -- \"\"$f\"\"; fi && "
                "find \"\"$tmp\"\" -maxdepth 1 -type f -name '*.hc22000' -print -quit | grep -q .")
    return (f"cd {PWN_HANDSHAKES_DIR} && command -v hcxpcapngtool >/dev/null && "
            f"tmp={PWN_CONVERT_DIR} && rm -rf \"\"$tmp\"\" && mkdir -p \"\"$tmp\"\" && "
            "find . -type f "
            "\\( -iname '*.pcap' -o -iname '*.pcapng' -o -iname '*.cap' \\) "
            "-exec sh -c 'tmp=\"\"$1\"\"; shift; for f in \"\"$@\"\"; do "
            "out=\"\"$(basename \"\"$f\"\")\"\"; out=\"\"${out%.*}.hc22000\"\"; "
            "if hcxpcapngtool -o \"\"$tmp/$out\"\" \"\"$f\"\" && test -s \"\"$tmp/$out\"\"; "
            "then :; else sudo rm -f -- \"\"$f\"\"; fi; done' "
            "sh \"\"$tmp\"\" {} + && "
            "find \"\"$tmp\"\" -maxdepth 1 -type f -name '*.hc22000' -print -quit | grep -q .")


def pi_hc22000_cleanup_command():
    return f"rm -rf {PWN_CONVERT_DIR}"


def scp_keep_existing_command(remote):
    return f"scp {SCP_FLAGS} {remote} {quote(HANDSHAKES_DIR)}"


def snapshot_handshake_files():
    snapshot = {}
    try:
        for name in os.listdir(HANDSHAKES_DIR):
            path = os.path.join(HANDSHAKES_DIR, name)
            if os.path.isfile(path):
                with open(path, "rb") as source:
                    snapshot[name] = source.read()
    except OSError as error:
        print(f"  {YELLOW}Could not snapshot existing handshakes: {error}{RESET}")
    return snapshot


def restore_handshake_snapshot(snapshot):
    if not snapshot:
        return True
    try:
        for name, data in snapshot.items():
            path = os.path.join(HANDSHAKES_DIR, name)
            with open(path, "wb") as output:
                output.write(data)
    except OSError as error:
        print(f"  {RED}Could not restore existing handshakes: {error}{RESET}")
        return False
    print(f"  {GREEN}Kept {len(snapshot)} existing file(s).{RESET}")
    return True


def handshake_pull_menu():
    while True:
        draw_menu("HANDSHAKES ON PI", [
            ("1", "Specific", "Type a handshake path"),
            ("2", "All", "Extract every file from handshakes"),
            ("3", "List files", "Show exact filenames on the pi"),
            ("4", "Install tools", "Install hcxtools on the pi"),
            ("b", "Back", "Return to SCP"),
        ])
        choice = ask("  Select: ").lower()
        if choice == "b":
            return
        if choice == "3":
            emit(f'ssh {PWN_TARGET} "cd {PWN_HANDSHAKES_DIR} && pwd && ls -1"', "Shows exact filenames on the pi.")
            pause_for_menu()
            continue
        if choice == "4":
            install_converter_on_pi()
            pause_for_menu()
            continue
        if choice == "1":
            path = ask(f"  {CYAN}Path under{RESET} {PWN_HANDSHAKES_DIR} (e.g. handshake.pcap): ").strip().strip('"')
            if not path:
                print(f"  {YELLOW}Nothing entered.{RESET}")
                pause_for_menu()
                continue
            path = path.lstrip("/")
            marker = PWN_HANDSHAKES_DIR.strip("/") + "/"
            if marker in path:
                path = path.split(marker, 1)[1]
            remote = f"{PWN_TARGET}:{PWN_HANDSHAKES_DIR}/{path}"
        elif choice == "2":
            remote = f"{PWN_TARGET}:{PWN_HANDSHAKES_DIR}/*"
        else:
            print(f"  {YELLOW}Invalid selection.{RESET}")
            pause_for_menu()
            continue
        if not HANDSHAKES_DIR:
            print(f"  {YELLOW}Handshakes folder is not set. Use Hashcat -> Settings.{RESET}")
            pause_for_menu()
            continue

        snapshot = snapshot_handshake_files()
        if ask_convert_on_pi():
            convert_cmd = pi_convert_command(path if choice == "1" else None)
            transfer = scp_keep_existing_command(
                f"{PWN_TARGET}:{PWN_CONVERT_DIR}/*.hc22000")
            cleanup_cmd = pi_hc22000_cleanup_command()
            if choice == "1":
                note = (f"Converts {path} on the pi into {PWN_CONVERT_DIR}, copies its .hc22000 "
                        f"to {HANDSHAKES_DIR}, then deletes that temp folder on the pi. "
                        "If it does not convert, that capture is deleted. "
                        "PME keeps existing same-name files.")
            else:
                note = (f"Converts each capture on the pi into {PWN_CONVERT_DIR}, copies them to "
                        f"{HANDSHAKES_DIR}, then deletes that temp folder on the pi. "
                        "Captures that do not convert are deleted. "
                        "PME keeps existing same-name files.")
            command = (f'ssh {PWN_TARGET} "{convert_cmd}" && {transfer} && '
                       f'ssh {PWN_TARGET} "{cleanup_cmd}"')
        else:
            command = scp_keep_existing_command(remote)
            note = f"Copies to {HANDSHAKES_DIR}; PME keeps existing same-name files"

        emit(command, note, after=lambda: restore_handshake_snapshot(snapshot))
        pause_for_menu()
        continue


def scp_menu():
    while True:
        draw_menu("EXTRACT FROM PI", [
            ("1", "config.toml", "Copy the pwnagotchi config"),
            ("2", "handshakes", "Copy files from handshakes"),
            ("b", "Back", "Return to Pwnagotchi"),
        ])
        choice = ask("  Select: ").lower()
        if choice == "b":
            return
        if choice == "1":
            if not SYSTEM_DIR:
                print(f"  {YELLOW}System folder is not set. Use Hashcat -> Settings.{RESET}")
                pause_for_menu()
                continue
            remote = f"{PWN_TARGET}:{PWN_CONFIG_FILE}"
            emit(f"scp {SCP_FLAGS} {remote} {quote(SYSTEM_DIR)}", f"Saves to {SYSTEM_DIR}")
            pause_for_menu()
            continue
        if choice == "2":
            handshake_pull_menu()
            continue
        print(f"  {YELLOW}Invalid selection.{RESET}")
        pause_for_menu()


def pwnagotchi_menu():
    while True:
        draw_menu("Pwnagotchi", [
            ("1", "SSH", "Connect to pi@10.12.194.1"),
            ("2", "SCP", "Copy config.toml to system folder or handshakes to handshakes folder"),
            ("b", "Back", "Return to the main menu"),
        ])
        choice = ask("  Select: ").lower()
        if choice == "b":
            return
        if choice == "1":
            emit(f"ssh {PWN_TARGET}", "Interactive session; exit it to return here.")
            pause_for_menu()
            continue
        if choice == "2":
            scp_menu()
            continue
        print(f"  {YELLOW}Invalid selection.{RESET}")
        pause_for_menu()


def banner():
    hashes = files_in(HANDSHAKES_DIR, {".hc22000"})
    words = local_wordlists()
    rules = local_rulesets()
    rules_path = rules_dir()
    line = "-" * 68
    print(f"{CYAN}{BOLD}  +{line}+{RESET}")
    print(f"{CYAN}{BOLD}  |{'PWNAGOTCHI MADE EASY':^68}|{RESET}")
    print(f"{CYAN}{BOLD}  +{line}+{RESET}")
    print(f"  {CYAN}Handshakes{RESET}: {HANDSHAKES_DIR or 'not set'}")
    print(f"  {CYAN}Wordlists {RESET}: {WORDLISTS_DIR or 'not set'}")
    print(f"  {CYAN}System{RESET}: {SYSTEM_DIR or 'not set'}")
    print(f"  {CYAN}hashcat{RESET}: {HASHCAT_EXE or 'not set'}")
    print(f"  {CYAN}Rules {RESET}: {rules_path or 'not set'}")
    print(f"  {CYAN}Found {RESET}: {GREEN}{len(hashes)}{RESET} .hc22000, "
          f"{GREEN}{len(words)}{RESET} wordlist(s), {GREEN}{len(rules)}{RESET} rule(s)")
    rule()
    print(f"  {DIM}PME copies commands, then asks before running them.{RESET}")
    if not HANDSHAKES_DIR or not os.path.isdir(HANDSHAKES_DIR):
        print(f"  {YELLOW}Handshakes folder not found. Use Hashcat -> Settings.{RESET}")
    if not WORDLISTS_DIR or not os.path.isdir(WORDLISTS_DIR):
        print(f"  {YELLOW}Wordlists folder not found. Use Hashcat -> Settings.{RESET}")
    if not SYSTEM_DIR or not os.path.isdir(SYSTEM_DIR):
        print(f"  {YELLOW}System folder not found. Use Hashcat -> Settings.{RESET}")
    if not hashes:
        print(f"  {YELLOW}No .hc22000 files in the handshakes folder.{RESET}")
    if not words:
        print(f"  {YELLOW}No wordlist .txt files in the wordlists folder.{RESET}")
    if HASHCAT_EXE and not rules:
        print(f"  {YELLOW}No .rule files in the hashcat rules folder.{RESET}")
    if not HASHCAT_EXE:
        print(f"  {YELLOW}hashcat.exe path not set. Use Hashcat -> Settings.{RESET}")
    elif not os.path.isfile(HASHCAT_EXE):
        print(f"  {RED}hashcat.exe not found.{RESET}")


def main():
    while True:
        clear_screen()
        banner()
        show_menu("MAIN MENU", [
            ("1", "Hashcat", "Build and run a command to crack handshakes"),
            ("2", "Pwnagotchi", "SSH into the pi or copy files from it"),
            ("3", "Quit", "Exit PME"),
        ])
        try:
            choice = ask("  Select: ").lower()
            if choice in ("3", "q", "quit"):
                return
            if choice == "1":
                hashcat_menu()
            elif choice == "2":
                pwnagotchi_menu()
            else:
                print(f"  {YELLOW}Invalid selection.{RESET}")
                pause_for_menu()
        except (KeyboardInterrupt, EOFError):
            print()
            return


if __name__ == "__main__":
    try:
        if needs_setup():
            first_run_setup()
        main()
    except (KeyboardInterrupt, EOFError):
        print()
