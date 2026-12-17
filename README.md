# Discord Server Cloner

Copy the **structure** of a Discord server into another one: roles, categories, channels and **all permissions** (role permissions and per-channel overwrites). It uses an **official bot token**, so there is no self-botting and no user token.

> Created by **Jasprit Singh Chopra** (`@__void.py__`)

```
Source server ──► backup.json ──► Target server
 roles, categories,                roles, categories,
 channels, perms                   channels, perms
```

Works on **Windows, Linux and macOS**.

---

## What gets copied

| Copied                                                       | Not copied                                |
| ------------------------------------------------------------ | ----------------------------------------- |
| Roles (name, colour, hoist, mentionable, permissions, order) | Messages and message history              |
| `@everyone` permissions                                      | Members and their roles                   |
| Categories                                                   | Member-specific permission overwrites     |
| Text, voice, stage, forum and announcement channels          | Bots and integrations                     |
| Channel topic, NSFW flag, slowmode, bitrate, user limit      | Webhooks, stickers, scheduled events      |
| Role permission overwrites on every channel and category     | Server banner, boosts, community settings |
| Verification level, notification and content filter settings |                                           |
| Optional: server name, icon and custom emojis                |                                           |

---

## Requirements

- Python **3.8 or newer** ([python.org](https://python.org), on Windows tick **Add Python to PATH**)
- An internet connection
- A Discord **bot** (free, takes two minutes) that is **inside both servers**

---

## Setup (one time)

### 1. Create a bot

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**.
2. Open the **Bot** tab, click **Reset Token** and copy the token. Keep it secret.

### 2. Invite the bot

1. Go to **OAuth2 → URL Generator**.
2. Tick the scope `bot` and the permission **Administrator**.
3. Open the generated link and add the bot to:
   - the **target server** (you need _Manage Server_ there), and
   - the **source server** (the owner or an admin has to approve this).

### 3. Prepare the target server

- Use a **new, empty server** for a clean copy. The tool only adds roles and channels and never deletes anything. A new server already has a few default channels, delete them by hand afterwards if you want.
- In the target server, drag the **bot's role to the top** of _Server Settings → Roles_.

### 4. Get the server IDs

Discord **Settings → Advanced → Developer Mode** ON, then right-click (long-press on mobile) the server icon → **Copy Server ID**. It is a long number like `123456789012345678`.

---

## Run it

The launchers `run.bat` (Windows) and `run.sh` (Linux / macOS) create a private Python environment, install everything on the first run and then start the tool. You do not need to install anything by hand.

### Windows

Open the project folder in **PowerShell**, **CMD** or the VS Code terminal and run:

```bat
run.bat clone --source 111111111111111111 --target 222222222222222222
```

### Linux / macOS

```bash
bash run.sh clone --source 111111111111111111 --target 222222222222222222
```

The tool asks for the **bot token** (hidden, just paste it and press Enter) and then asks you to type `yes`.

> Replace the two numbers with your real server IDs. Do not type the words `SOURCE_ID` or `TARGET_ID`.

### Other commands

```bash
# 1) save a server to a file
run.bat backup  --source 111111111111111111 --out backup.json
# 2) build a server from that file later
run.bat restore --target 222222222222222222 --file backup.json
```

On Linux / macOS use `bash run.sh` instead of `run.bat`.

| Option             | What it does                                                     |
| ------------------ | ---------------------------------------------------------------- |
| `--copy-name-icon` | Also copies the server name and icon                             |
| `--emojis`         | Also copies custom emojis (needs free emoji slots in the target) |
| `--yes`            | Skips the "type yes" question                                    |
| `--out` / `--file` | Backup file name (default `backup.json`)                         |

### Typing the token only once (optional)

Instead of pasting the token every time you can set it for the current terminal window:

```powershell
# Windows PowerShell
$env:DISCORD_BOT_TOKEN = "your_bot_token"
```

```bat
:: Windows CMD
set DISCORD_BOT_TOKEN=your_bot_token
```

```bash
# Linux / macOS
export DISCORD_BOT_TOKEN="your_bot_token"
```

### Manual way (without the launchers)

```bash
python -m venv .venv
# Windows PowerShell:  .venv\Scripts\Activate.ps1      Windows CMD:  .venv\Scripts\activate.bat
# Linux / macOS:       source .venv/bin/activate
pip install -r requirements.txt
python server_cloner.py clone --source 111111111111111111 --target 222222222222222222
```

---

## Troubleshooting

| Problem                                                    | Fix                                                                                                                         |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `python` is not recognized (Windows)                       | Reinstall Python and tick **Add Python to PATH**, or open a new terminal. `run.bat` also tries the `py` launcher by itself. |
| `error: externally-managed-environment` (Linux / macOS)    | Do not use plain `pip install`. Use `bash run.sh ...` or the manual way above, both use a virtual environment.              |
| `ensurepip is not available` / venv fails (Debian, Ubuntu) | `sudo apt install python3-venv python3-pip`                                                                                 |
| PowerShell: _running scripts is disabled_                  | Use `run.bat` or CMD instead, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.                            |
| `'... is not a valid server ID'`                           | You typed a placeholder or a wrong value. Copy the real server ID (step 4).                                                 |
| `The bot is not in the source/target server`               | Invite the bot to that server (step 2).                                                                                     |
| `needs the Administrator permission`                       | Give the bot's role Administrator in the target server.                                                                     |
| `could not reorder roles`                                  | Drag the bot's role to the very top of the target server's roles and run again on a fresh server.                           |
| `Invalid bot token`                                        | Copy it again from Developer Portal → **Bot** → **Reset Token** (not the Client Secret or Application ID).                  |
| `Could not connect to Discord`                             | Check internet, VPN and firewall. Also make sure your PC's date and time are correct.                                       |
| `discord.py 2.x is required`                               | Run the tool through `run.bat` / `run.sh`, or `pip install -U "discord.py>=2.4.0"`.                                         |
| Announcement channel became a normal text channel          | Announcement and forum channels need **Community** enabled in the target server.                                            |
| `no free emoji slots left`                                 | The target server reached its emoji limit.                                                                                  |
| Everything appeared twice                                  | The tool was run twice on the same target. It only adds, so delete the extras by hand or use a fresh server.                |
| Rate limit messages                                        | Normal for big servers. The tool waits automatically, just let it finish.                                                   |

---

## Easier official option

If you own the source server, Discord can already do a basic copy: **Server Settings → Server Template → Generate template link**, then open the link and choose **Create Server**. This tool is for when you need more control: backup files, restoring into an existing server, emojis, and keeping the original role order.

---

## Safety and fair use

- **Never share your bot token** and never commit it to GitHub (`.gitignore` already skips `.env` and `backup*.json`).
- If a token leaks, click **Reset Token** in the Developer Portal right away.
- Use this on **your own servers or with the owner's permission**. Do not use it to impersonate or imitate another community.
- Only a real bot token is used. User tokens and self-bots are not supported.

---

## Project structure

```
ServerCloner/
├── server_cloner.py   # the tool
├── run.bat            # Windows launcher
├── run.sh             # Linux / macOS launcher
├── requirements.txt
├── .gitignore
├── .gitattributes
├── LICENSE
└── README.md
```

---

## Author

Created by **Jasprit Singh Chopra**.

- **Discord:** `@__void.py__`

- **Discord server:** https://discord.gg/4puuEMfU3m

- **Developed with the approval of the owner** `ishowpunjab`

## License

Released under the [MIT License](LICENSE).

## Disclaimer

This project is not affiliated with or endorsed by Discord Inc. Use it at your own risk and in line with the [Discord Terms of Service](https://discord.com/terms).
