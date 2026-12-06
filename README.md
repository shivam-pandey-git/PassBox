# 🔐 PassBox (`pbx`)

**PassBox** is a simple, secure, and polished terminal-based password generator and credential manager built with Python 3.11+.

## Features

- 🔑 **Master Password Authentication**: Secure initial setup & login protection powered by PBKDF2-HMAC-SHA256 hashing with unique 16-byte random salts and constant-time digest verification.
- 🎲 **Cryptographically Secure Password Generator**: Uses Python's standard `secrets` library to produce unpredictable passwords with customizable character categories and guaranteed category enforcement.
- 💪 **Password Strength Evaluation**: Analyze password complexity and receive actionable feedback.
- 📋 **Seamless Clipboard Integration**: Quickly copy generated passwords with automated fallback error handling.
- 📊 **Excel Storage (`passwords.xlsx`)**: Local encrypted-by-permission storage inside your operating system's standard application data folder (`platformdirs`).
- 🛡️ **Hardened Permissions**: Automatic file permission restriction (`0600`) and folder restriction (`0700`).
- 👁️ **Password Masking & Confirmation**: Credentials are never displayed in plaintext without explicit user confirmation.
- 💻 **Polished Terminal Interface**: Beautiful interactive menus using `rich` and `questionary`.

## Installation

```bash
pip install -e .
```

## Usage

### Interactive Menu
Simply run:
```bash
pbx
```

### CLI Subcommands
```bash
# Generate default 16-character password
pbx generate

# Generate custom length password
pbx generate --length 20

# View version
pbx --version
```

## Running Tests

```bash
pytest
```
