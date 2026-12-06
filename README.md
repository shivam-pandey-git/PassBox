# 🔐 PassBox (`pbx`)

**PassBox** is a terminal password generator and local password manager built with Python 3.11+.

> [!NOTE]
> **Learning / Showcase Project**: PassBox uses a hashed master password (PBKDF2-HMAC-SHA256) to lock the app, while saved passwords in `passwords.xlsx` and exported backups are stored locally in plain text with OS file permissions (`0600`). Do not use it as a production password manager.

## Features

- 🔑 **Master Password Login**: Locks the app with PBKDF2-HMAC-SHA256, a random salt, and constant-time checks.
- 🎲 **Password Generator**: Uses Python's `secrets` module with presets (Social Media, Banking, Work & Email, PIN, Device, and Custom).
- 💪 **Strength Checker**: Gives a score, bit entropy, character counts, and improvement tips.
- 🛡️ **Vault Security Audit**: Finds weak, missing, and reused passwords.
- 📋 **Copy to Clipboard**: Quickly copies generated or saved passwords.
- 📊 **Local Vault & Backup**: Saves entries in `passwords.xlsx` in your OS app-data folder (`platformdirs`) with JSON/CSV export and import.
- 💻 **Terminal UI**: Full-screen keyboard menu built with `prompt_toolkit` and `rich`.

---

## One-Time Setup

Make sure **Python 3.11+** is installed on your computer.

### 1. Download or clone this repository
Open a terminal inside the downloaded/cloned folder (the folder that has `setup_once.py`).

### 2. Run the one-time setup script
Copy and run this command once:

**Windows:**
```powershell
python setup_once.py
```

**macOS / Linux:**
```bash
python3 setup_once.py
```

This single command automatically creates the `.venv` virtual folder, installs all required and optional dependencies, and installs `pbx`. You only need to run it once.

---

## How to Run PassBox

After setup is done, activate `.venv` and run `pbx` from the root folder:

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\Activate.ps1
pbx
```

**Windows (CMD):**
```bat
.\.venv\Scripts\activate.bat
pbx
```

**macOS / Linux:**
```bash
source .venv/bin/activate
pbx
```

On first launch, you will create a master password (at least 8 characters).

### Quick CLI Commands
```bash
pbx generate               # Generate a 16-character password
pbx generate --length 20   # Generate a 20-character password
pbx generate --copy        # Generate and copy to clipboard
pbx --version              # Show app version
```

### Run Tests
With `.venv` active:
```bash
pytest
```

---

## Repository Layout

```text
├── setup_once.py              # One-time setup script
├── README.md                  # Project guide
├── LICENSE                    # MIT License
├── .gitignore                 # Git ignore rules
└── passbox/
    ├── src/passbox/           # Source code & terminal UI
    ├── tests/                 # Pytest test suite
    ├── pyproject.toml         # Package config (`pbx`)
    ├── requirements.txt       # App dependencies
    └── requirements-dev.txt   # Dev & test dependencies
```

## License

MIT — see [LICENSE](LICENSE).
