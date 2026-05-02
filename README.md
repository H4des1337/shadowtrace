# 🕵️ ShadowTrace — Digital Footprint OSINT Tool

> *"Before someone hacks you, they Google you."*

ShadowTrace is a command-line OSINT (Open Source Intelligence) tool that aggregates publicly available information about a person across the internet — the same way a real attacker would perform reconnaissance before targeting someone.

Built as a cybersecurity portfolio project to demonstrate real-world recon methodology.

---

## 🎯 What It Does

Most people don't realize how much of their personal information is publicly accessible. ShadowTrace finds it — and shows you exactly what an attacker would see before targeting you.

| Module | What it uncovers |
|---|---|
| 🔍 **Username Scanner** | Which platforms you exist on (19+ sites) |
| 🐙 **GitHub Scraper** | Your location, email, employer, tech stack, activity |
| 💬 **Reddit Scraper** | Your interests, posting history, account age |
| 📧 **Email Breach Checker** | Whether your email appeared in known data breaches |
| 📱 **Phone Lookup** | Country, region, carrier hints from a phone number |
| 📷 **EXIF Extractor** | GPS coordinates and device info hidden inside photos |

---

## 🖥️ Demo

```
$ python shadowtrace.py -u johndoe -e john@gmail.com

[+] Checking username: johndoe
    ✓ GitHub          → https://github.com/johndoe
    ✓ Instagram       → https://www.instagram.com/johndoe
    ✓ Reddit          → https://www.reddit.com/user/johndoe
    ✓ HackerNews      → https://news.ycombinator.com/user?id=johndoe
    ✓ Keybase         → https://keybase.io/johndoe
    ...

[+] GitHub OSINT: johndoe
    ✓ Profile found
    Location    : Bangalore, India
    Email       : john@gmail.com
    Company     : @somecompany
    Language Fingerprint: Python (12), JavaScript (5), Go (2)
    Last Active : 2026-04-28

    [ OSINT OBSERVATIONS ]
    → Location hint: 'Bangalore, India'
    → Public email exposed: john@gmail.com
    → Primary languages: Python (12), JavaScript (5)

[+] Checking email: john@gmail.com
    ⚠  Found in 3 breach(es):
    ┌──────────────┬──────┬─────────────────────────┬──────────┐
    │ Breach Name  │ Year │ Data Exposed             │ Verified │
    ├──────────────┼──────┼─────────────────────────┼──────────┤
    │ LinkedIn     │ 2021 │ Emails, Passwords...     │ ✓        │
    │ Adobe        │ 2019 │ Emails, Usernames...     │ ✓        │
    │ Canva        │ 2019 │ Emails, Names...         │ ✓        │
    └──────────────┴──────┴─────────────────────────┴──────────┘

[+] Report saved to: reports/johndoe_20260502_120000.txt
```

---

## ⚙️ Installation

```bash
git clone https://github.com/YOURUSERNAME/shadowtrace.git
cd shadowtrace

python3 -m venv venv
source venv/bin/activate

pip install requests rich beautifulsoup4
```

**Requirements:** Python 3.8+, Linux/macOS/Windows

---

## 🚀 Usage

```bash
# Scan a username (auto-includes GitHub + Reddit intel)
python shadowtrace.py -u johndoe

# Check email for data breaches
python shadowtrace.py -e john@gmail.com --hibp-key YOUR_KEY

# Look up a phone number
python shadowtrace.py -p +12025551234

# Extract hidden metadata from an image
python shadowtrace.py -i photo.jpg
python shadowtrace.py -i https://example.com/photo.jpg

# Full scan — everything at once
python shadowtrace.py -u johndoe -e john@gmail.com -p +12025551234 -i photo.jpg

# Flags
python shadowtrace.py -u johndoe --no-github    # skip GitHub
python shadowtrace.py -u johndoe --no-reddit    # skip Reddit
python shadowtrace.py -u johndoe -o my_report   # custom report name
```

---

## 🔑 API Keys

The tool works without any API keys. Keys unlock more data:

| Key | What it unlocks | Where to get it |
|---|---|---|
| HaveIBeenPwned | Full email breach history | [haveibeenpwned.com/API/Key](https://haveibeenpwned.com/API/Key) |
| GitHub Token | 5000 req/hr instead of 60 | [github.com/settings/tokens](https://github.com/settings/tokens) |

Pass your HIBP key with `--hibp-key YOUR_KEY`. No config file needed.

---

## 🏗️ Project Structure

```
shadowtrace/
├── shadowtrace.py              # Main entry point, CLI argument handling
├── modules/
│   ├── username_checker.py     # Multi-platform username enumeration
│   ├── github_scraper.py       # GitHub API — profile + repo intelligence
│   ├── reddit_scraper.py       # Reddit API — activity + interest mapping
│   ├── email_checker.py        # HaveIBeenPwned API + domain exposure
│   ├── phone_lookup.py         # Phone number format analysis
│   └── exif_extractor.py       # JPEG EXIF parser (zero external deps)
├── reports/                    # Auto-generated scan reports (gitignored)
├── requirements.txt
└── README.md
```

---

## ⚠️ Known Limitations

- **TikTok, Twitch, Kaggle** — may produce false positives due to aggressive bot detection. Manual verification recommended.
- **Reddit** — occasionally rate-limits automated requests.
- **EXIF extraction** — only works on unstripped JPEGs. Most social media platforms strip EXIF metadata before serving images.
- **Email breach lookup** — requires a HaveIBeenPwned API key (~$3.50/month) for per-account results. Domain-level checks are free.

---

## ⚖️ Legal & Ethical Use

This tool only accesses **publicly available information** using public APIs and standard HTTP requests — the same information accessible to anyone with a browser.

- ✅ Use on yourself to audit your own digital footprint
- ✅ Use with explicit written consent of the target
- ✅ Use in CTF competitions and security research labs
- ❌ Do not use on individuals without their consent
- ❌ Unauthorized OSINT may violate privacy laws in your jurisdiction

---

## 🛠️ Built With

- **Python 3** — core language
- **requests** — HTTP requests and API calls
- **rich** — terminal UI and formatted output
- **GitHub API** — public, no key required for basic use
- **Reddit JSON API** — public endpoint
- **HaveIBeenPwned API v3** — breach database
- **Custom EXIF parser** — written from scratch using `struct`, zero external dependencies

---

## 👤 Author

**H4des1337**
Cybersecurity enthusiast | OSINT | Ethical Hacking

- GitHub: [@Rishabraju](https://github.com/h4des1337)
- LinkedIn: [Rishabraju](https://www.linkedin.com/in/rishab-raju-624160329/)

---

*Built for educational purposes and security awareness.*
