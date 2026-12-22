# Pwnagotchi Made Easy (PME)

PME builds, copies, and runs hashcat/pwnagotchi commands on Windows after you confirm. No pip installs needed.

## Requirements

- Python 3, hashcat, OpenSSH, a pwnagotchi at `pi@10.12.194.1`, and `hcxtools` installed on the pi for conversion
- If yours differs, edit `PWN_TARGET`, `PWN_HANDSHAKES_DIR`, and `PWN_CONFIG_FILE` in `pme.py`.

## First run

```cmd
python pme.py
```

It asks five times and saves to `pme_config.json`:

- **Handshakes folder**: `.hc22000` files from the pi and for cracking
- **Wordlists folder**: `.txt`/`.dic` wordlists for cracking
- **System folder**: `config.toml` from the pi
- **hashcat.exe path**: full path to the binary
- **Rules folder**: where PME looks for `.rule` files; defaults to `rules` beside hashcat.exe

Change them later with **Hashcat -> Settings**. Existing configs using one work folder still work; both folders fall back to that old folder until you set them separately.

## Menus

- **Hashcat -> Build**: pick `.hc22000` files (`1,3` or `a`); handshakes whose hash lines are all already in the potfile are skipped, then pick wordlists, optionally pick one `.rule` ruleset, and build one cmd.exe command using optimized kernels (`-O`) and workload profile `-w 4`.
- **Hashcat -> Show cracked**: runs hashcat `--show` over every `.hc22000` file in the handshakes folder, grouped by handshake file, showing the network (ESSID) and any cracked password from the potfile.
- **Hashcat -> Settings**: change the handshakes folder, wordlists folder, system folder, hashcat path, and rules folder separately.
- **Pwnagotchi -> SSH**: runs `ssh pi@10.12.194.1`.
- **Pwnagotchi -> SCP -> handshakes**: copy a specific file or all files from `~/handshakes` directly into the handshakes folder; answer yes to convert each `.pcap`/`.pcapng`/`.cap` on the pi into its own `.hc22000` in `/tmp/pme_hc22000`, keeping the original basename and replacing only the extension, then copy from there and delete that temp folder on the pi. Captures that fail to produce a non-empty `.hc22000` are deleted from `~/handshakes`; successful captures are left there.
 PME remembers existing same-name files and restores them after the copy so they stay unchanged.
 `Install tools` runs `apt-get install -y hcxtools` there.

Every command is copied to the clipboard, then PME asks `Confirm run command? [y/N]`. PME runs commands in `cmd.exe`; if you paste one manually, use `cmd.exe`, not PowerShell. Enter after a command returns to the same submenu. `[b]` goes up one level.

## Rulesets

hashcat ships rules in `<hashcat folder>\rules`, which PME uses as the default rules folder. This install already has `best66.rule`, `rockyou-30000.rule`, `dive.rule`, and more. Choose a different rules folder during setup or in **Hashcat -> Settings**; put any `.rule` file there and PME will list it. `best64.rule` is not bundled with this hashcat version, but `best66.rule` is the closest built-in equivalent.

## Run from anywhere

Add the PME folder to your **user** `Path` with the GUI:

1. `Win+R` -> `sysdm.cpl` -> Advanced -> Environment Variables
2. Under **User variables**, select `Path` -> Edit -> New
3. Paste `C:\path\to\PME` -> OK -> OK
4. Open a new terminal and run `pme`

`pme.bat` calls `python "%~dp0pme.py" %*`.

Do not use `setx PATH "%PATH%;..."`; it can truncate your Path at 1024 characters.
