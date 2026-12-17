#!/usr/bin/env python3
"""
Server Cloner - copies the STRUCTURE of a Discord server with an official BOT token.

Copies : roles (+ permissions, colour, hoist, mentionable, order), categories,
         text / voice / stage / forum / announcement channels, role permission
         overwrites on every channel, basic server settings, and (optionally)
         the server name, icon and custom emojis.
Skips  : messages, members, member-specific overwrites, bots/integrations,
         webhooks, stickers, scheduled events.

Usage:
    python server_cloner.py backup  --source SRC_ID --out backup.json [--emojis]
    python server_cloner.py restore --target DST_ID --file backup.json [--copy-name-icon] [--emojis] [--yes]
    python server_cloner.py clone   --source SRC_ID --target DST_ID [--copy-name-icon] [--emojis] [--yes]

Token: set DISCORD_BOT_TOKEN, or type it when asked (hidden).
"""

import sys

if sys.version_info < (3, 8):
    sys.exit("Python 3.8 or newer is required.")

import argparse
import asyncio
import base64
import json
import os
import shutil
import threading
from getpass import getpass

# A channel/role name with an emoji must never crash a legacy Windows console.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")
    except Exception:
        pass

# --------------------------------------------------------------------------- #
# Banner
# --------------------------------------------------------------------------- #
BANNER_WIDE = (
    "░█████╗░██╗░░██╗░█████╗░██╗░░░░░██╗░█████╗░░░░░░░██╗░░░░░░█████╗░██████╗░██╗███████╗",
    "██╔══██╗╚██╗██╔╝██╔══██╗██║░░░░░██║██╔══██╗░░░░░░██║░░░░░██╔══██╗██╔══██╗╚█║██╔════╝",
    "██║░░██║░╚███╔╝░███████║██║░░░░░██║██║░░╚═╝░░░░░░██║░░░░░███████║██████╦╝░╚╝███████╗",
    "██║░░██║░██╔██╗░██╔══██║██║░░░░░██║██║░░██╗░░░░░░██║░░░░░██╔══██║██╔══██╗░░░╚════██║",
    "╚█████╔╝██╔╝░██╗██║░░██║███████╗██║╚█████╔╝░░░░░░███████╗██║░░██║██████╦╝░░░███████║",
    "░╚════╝░╚═╝░░╚═╝╚═╝░░╚═╝╚══════╝╚═╝░╚════╝░░░░░░░╚══════╝╚═╝░░╚═╝╚═════╝░░░░╚══════╝",
)

BANNER_TOP = (
    "░█████╗░██╗░░██╗░█████╗░██╗░░░░░██╗░█████╗░",
    "██╔══██╗╚██╗██╔╝██╔══██╗██║░░░░░██║██╔══██╗",
    "██║░░██║░╚███╔╝░███████║██║░░░░░██║██║░░╚═╝",
    "██║░░██║░██╔██╗░██╔══██║██║░░░░░██║██║░░██╗",
    "╚█████╔╝██╔╝░██╗██║░░██║███████╗██║╚█████╔╝",
    "░╚════╝░╚═╝░░╚═╝╚═╝░░╚═╝╚══════╝╚═╝░╚════╝░",
)

BANNER_BOTTOM = (
    "██╗░░░░░░█████╗░██████╗░██╗███████╗",
    "██║░░░░░██╔══██╗██╔══██╗╚█║██╔════╝",
    "██║░░░░░███████║██████╦╝░╚╝███████╗",
    "██║░░░░░██╔══██║██╔══██╗░░░╚════██║",
    "███████╗██║░░██║██████╦╝░░░███████║",
    "╚══════╝╚═╝░░╚═╝╚═════╝░░░░╚══════╝",
)

BANNER_TAGLINE = "Discord Server Cloner  |  \u00a9 Oxalic Lab's 2026"
_banner_shown = False


def _enable_ansi():
    """True if the terminal can show colours (also switches colours on in the Windows console)."""
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return False
    if sys.platform == "win32":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
            mode = ctypes.c_ulong()
            if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                return False
            return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))  # VT processing
        except Exception:
            return False
    return os.environ.get("TERM", "") != "dumb"


def _printable(text):
    try:
        text.encode(getattr(sys.stdout, "encoding", None) or "ascii")
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def print_banner():
    """Big 'Oxalic Lab's' banner. Picks one line or two lines to fit the terminal width."""
    global _banner_shown
    if _banner_shown:
        return
    _banner_shown = True

    width = shutil.get_terminal_size((100, 24)).columns
    if width >= len(BANNER_WIDE[0]) + 2:
        art = list(BANNER_WIDE)
    elif width >= len(BANNER_TOP[0]) + 2:
        art = list(BANNER_TOP) + [""] + list(BANNER_BOTTOM)
    else:
        art = []

    text = "\n".join(art + ([""] if art else []) + [BANNER_TAGLINE])
    if not art or not _printable(text):  # tiny terminal or a console that cannot show the block letters
        text = "OXALIC LAB'S\nDiscord Server Cloner  |  (c) Oxalic Lab's 2026"

    colour, reset = ("\033[1;35m", "\033[0m") if _enable_ansi() else ("", "")
    print(f"\n{colour}{text}{reset}\n", flush=True)


try:
    import discord
except ImportError:
    print_banner()
    sys.exit(
        "The 'discord.py' library is not installed.\n"
        "Run:  pip install -r requirements.txt"
    )

if getattr(discord, "version_info", None) is None or discord.version_info.major < 2:
    print_banner()
    sys.exit(
        f"discord.py 2.x is required (found {getattr(discord, '__version__', 'unknown')}).\n"
        'Run:  pip install -U "discord.py>=2.4.0"'
    )

# Avoids the noisy "Event loop is closed" message on Windows with older Python.
if sys.platform == "win32" and sys.version_info < (3, 10):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

FORMAT_VERSION = 1
REASON = "Server Cloner"
EMOJI_LIMIT_ERROR = 30008  # "Maximum number of emojis reached"


class CloneError(Exception):
    """A readable error that is shown to the user."""


# --------------------------------------------------------------------------- #
# Backup (read a server into a dict)
# --------------------------------------------------------------------------- #
def channel_kind(ch):
    if isinstance(ch, discord.CategoryChannel):
        return "category"
    if isinstance(ch, discord.ForumChannel):
        return "forum"
    if isinstance(ch, discord.StageChannel):
        return "stage"
    if isinstance(ch, discord.VoiceChannel):
        return "voice"
    if isinstance(ch, discord.TextChannel):
        return "news" if ch.is_news() else "text"
    return None


def serialize_overwrites(ch):
    """Only role overwrites are copied (members do not exist in the new server)."""
    out = []
    for target, ow in ch.overwrites.items():
        if isinstance(target, discord.Role):
            allow, deny = ow.pair()
            out.append(
                {
                    "role_id": target.id,
                    "everyone": target.is_default(),
                    "allow": allow.value,
                    "deny": deny.value,
                }
            )
    return out


def serialize_channel(ch):
    kind = channel_kind(ch)
    if kind is None:
        return None
    d = {
        "id": ch.id,
        "kind": kind,
        "name": ch.name,
        "overwrites": serialize_overwrites(ch),
    }
    if kind in ("text", "news", "forum"):
        d.update(topic=ch.topic, nsfw=ch.nsfw, slowmode=ch.slowmode_delay)
    elif kind == "voice":
        d.update(bitrate=ch.bitrate, user_limit=ch.user_limit)
    elif kind == "stage":
        d.update(topic=getattr(ch, "topic", None))
    return d


async def build_backup(guild, with_emojis):
    roles = []
    for r in sorted(guild.roles, key=lambda r: r.position):
        if r.is_default() or r.managed:  # @everyone is handled separately, managed = bot roles
            continue
        roles.append(
            {
                "id": r.id,
                "name": r.name,
                "color": r.colour.value,
                "hoist": r.hoist,
                "mentionable": r.mentionable,
                "permissions": r.permissions.value,
                "position": r.position,
            }
        )

    uncategorized = []
    for ch in sorted(
        (c for c in guild.channels if c.category is None and not isinstance(c, discord.CategoryChannel)),
        key=lambda c: c.position,
    ):
        d = serialize_channel(ch)
        if d:
            uncategorized.append(d)

    categories = []
    for cat in sorted(guild.categories, key=lambda c: c.position):
        d = serialize_channel(cat)
        d["channels"] = [
            x for x in (serialize_channel(c) for c in sorted(cat.channels, key=lambda c: c.position)) if x
        ]
        categories.append(d)

    icon_b64 = None
    if guild.icon:
        try:
            icon_b64 = base64.b64encode(await guild.icon.read()).decode()
        except discord.HTTPException:
            print("  ! could not download the server icon")

    emojis = []
    if with_emojis:
        for e in guild.emojis:
            try:
                emojis.append(
                    {
                        "name": e.name,
                        "animated": bool(e.animated),
                        "image": base64.b64encode(await e.read()).decode(),
                    }
                )
            except discord.HTTPException:
                print(f"  ! could not download emoji :{e.name}:")

    return {
        "format_version": FORMAT_VERSION,
        "name": guild.name,
        "icon_b64": icon_b64,
        "settings": {
            "verification_level": guild.verification_level.value,
            "default_notifications": guild.default_notifications.value,
            "explicit_content_filter": guild.explicit_content_filter.value,
            "afk_timeout": guild.afk_timeout,
            "afk_channel_id": guild.afk_channel.id if guild.afk_channel else None,
            "system_channel_id": guild.system_channel.id if guild.system_channel else None,
        },
        "everyone_permissions": guild.default_role.permissions.value,
        "roles": roles,
        "uncategorized": uncategorized,
        "categories": categories,
        "emojis": emojis,
    }


# --------------------------------------------------------------------------- #
# Restore (build a server from a dict)
# --------------------------------------------------------------------------- #
REQUIRED_KEYS = (
    "format_version", "name", "settings", "everyone_permissions",
    "roles", "uncategorized", "categories",
)


def validate_backup(data):
    if not isinstance(data, dict):
        raise CloneError("The backup file is not a valid Server Cloner backup.")
    missing = [k for k in REQUIRED_KEYS if k not in data]
    if missing:
        raise CloneError(f"The backup file is incomplete (missing: {', '.join(missing)}).")
    if data["format_version"] != FORMAT_VERSION:
        raise CloneError("Unsupported backup file version.")


def build_overwrites(guild, role_map, items):
    result = {}
    for o in items:
        target = guild.default_role if o["everyone"] else role_map.get(o["role_id"])
        if target is None:
            continue
        result[target] = discord.PermissionOverwrite.from_pair(
            discord.Permissions(o["allow"]), discord.Permissions(o["deny"])
        )
    return result


async def create_channel(guild, role_map, d, category=None):
    kind = d["kind"]
    common = {"overwrites": build_overwrites(guild, role_map, d["overwrites"]), "reason": REASON}
    if category is not None:
        common["category"] = category

    if kind == "category":
        return await guild.create_category(d["name"], **common)

    if kind in ("text", "news"):
        extra = {"nsfw": bool(d.get("nsfw")), "slowmode_delay": d.get("slowmode") or 0}
        if d.get("topic"):
            extra["topic"] = d["topic"]
        if kind == "news":
            try:
                return await guild.create_text_channel(d["name"], news=True, **extra, **common)
            except (discord.HTTPException, TypeError):
                print(f"  ! '{d['name']}': announcement channels need Community enabled, made a normal text channel")
        return await guild.create_text_channel(d["name"], **extra, **common)

    if kind == "voice":
        bitrate = max(8000, min(int(d.get("bitrate") or 64000), int(guild.bitrate_limit)))
        return await guild.create_voice_channel(
            d["name"], bitrate=bitrate, user_limit=d.get("user_limit") or 0, **common
        )

    if kind == "stage":
        return await guild.create_stage_channel(d["name"], topic=d.get("topic") or "Stage", **common)

    if kind == "forum":
        extra = {"nsfw": bool(d.get("nsfw")), "slowmode_delay": d.get("slowmode") or 0}
        if d.get("topic"):
            extra["topic"] = d["topic"]
        return await guild.create_forum(d["name"], **extra, **common)

    return None


async def safe_create_channel(guild, role_map, d, stats, category=None):
    """Create one channel; on failure print why and carry on with the rest."""
    try:
        new = await create_channel(guild, role_map, d, category)
    except Exception as e:  # one bad channel must not stop the whole copy
        print(f"  ! skipped '{d['name']}' ({d['kind']}): {e}")
        stats["channels_skipped"] += 1
        return None
    if new is not None and d["kind"] != "category":
        stats["channels"] += 1
    return new


async def order_roles(guild, role_map, roles):
    order = sorted(roles, key=lambda r: r["position"])
    positions = {role_map[r["id"]]: i for i, r in enumerate(order, start=1) if r["id"] in role_map}
    if len(positions) < 2:
        return
    try:
        if hasattr(guild, "edit_role_positions"):
            await guild.edit_role_positions(positions, reason=REASON)
        else:  # older discord.py 2.x
            for role, pos in positions.items():
                await role.edit(position=pos, reason=REASON)
    except discord.HTTPException as e:
        print(
            f"  ! could not reorder roles ({e}).\n"
            "    Drag the bot's role to the very top in the target server and try again."
        )


async def restore_backup(guild, data, copy_name_icon, with_emojis):
    validate_backup(data)
    stats = {"roles": 0, "roles_skipped": 0, "channels": 0, "channels_skipped": 0}

    # 1) @everyone permissions + roles
    await guild.default_role.edit(
        permissions=discord.Permissions(data["everyone_permissions"]), reason=REASON
    )
    role_map = {}
    print(f"Creating {len(data['roles'])} roles...")
    for r in data["roles"]:
        try:
            role_map[r["id"]] = await guild.create_role(
                name=r["name"],
                permissions=discord.Permissions(r["permissions"]),
                colour=discord.Colour(r["color"]),
                hoist=r["hoist"],
                mentionable=r["mentionable"],
                reason=REASON,
            )
            stats["roles"] += 1
        except discord.HTTPException as e:
            print(f"  ! skipped role '{r['name']}': {e}")
            stats["roles_skipped"] += 1
    await order_roles(guild, role_map, data["roles"])

    # 2) channels
    channel_map = {}
    print("Creating channels...")
    for d in data["uncategorized"]:
        new = await safe_create_channel(guild, role_map, d, stats)
        if new:
            channel_map[d["id"]] = new
    for cat in data["categories"]:
        new_cat = await safe_create_channel(guild, role_map, cat, stats)
        if new_cat:
            channel_map[cat["id"]] = new_cat
        for d in cat["channels"]:
            # if the category could not be made, the channel is still created (without a category)
            new = await safe_create_channel(guild, role_map, d, stats, category=new_cat)
            if new:
                channel_map[d["id"]] = new

    # 3) server settings (separate calls so one failure does not drop the rest)
    s = data["settings"]
    edit = {
        "verification_level": discord.VerificationLevel(s["verification_level"]),
        "default_notifications": discord.NotificationLevel(s["default_notifications"]),
        "explicit_content_filter": discord.ContentFilter(s["explicit_content_filter"]),
        "afk_timeout": s["afk_timeout"],
    }
    if s.get("afk_channel_id") in channel_map:
        edit["afk_channel"] = channel_map[s["afk_channel_id"]]
    if s.get("system_channel_id") in channel_map:
        edit["system_channel"] = channel_map[s["system_channel_id"]]
    try:
        await guild.edit(reason=REASON, **edit)
    except discord.HTTPException as e:
        print(f"  ! could not apply some server settings: {e}")

    if copy_name_icon:
        try:
            await guild.edit(name=data["name"], reason=REASON)
        except discord.HTTPException as e:
            print(f"  ! could not copy the server name: {e}")
        if data.get("icon_b64"):
            try:
                await guild.edit(icon=base64.b64decode(data["icon_b64"]), reason=REASON)
            except (discord.HTTPException, ValueError) as e:
                print(f"  ! could not copy the server icon: {e}")

    # 4) emojis (optional)
    if with_emojis and data.get("emojis"):
        print(f"Uploading {len(data['emojis'])} emojis...")
        full = set()  # static and animated emojis have separate slot limits
        added = 0
        for e in data["emojis"]:
            kind = bool(e.get("animated"))
            if kind in full:
                continue
            try:
                await guild.create_custom_emoji(
                    name=e["name"], image=base64.b64decode(e["image"]), reason=REASON
                )
                added += 1
            except discord.HTTPException as err:
                if getattr(err, "code", None) == EMOJI_LIMIT_ERROR:
                    full.add(kind)
                    print(f"  ! no free {'animated' if kind else 'static'} emoji slots left")
                else:
                    print(f"  ! emoji :{e['name']}: skipped ({err})")
        print(f"  {added} emojis added")

    print(
        f"\nDone. {stats['roles']} roles and {stats['channels']} channels created"
        f" ({stats['roles_skipped']} roles / {stats['channels_skipped']} channels skipped)."
    )
    print("Tip: a new server comes with default channels (general etc.). Delete them if you do not want them.")
    return stats["roles_skipped"] == 0 and stats["channels_skipped"] == 0


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def get_guild(client, guild_id, what):
    guild = client.get_guild(guild_id)
    if guild is None:
        raise CloneError(
            f"The bot is not in the {what} server ({guild_id}). Invite the bot there first."
        )
    return guild


async def ask_yes(prompt):
    """input() without freezing the Discord connection (a frozen loop = dropped connection)."""
    loop = asyncio.get_running_loop()
    fut = loop.create_future()

    def worker():
        try:
            answer = input(prompt)
        except (EOFError, KeyboardInterrupt):
            answer = ""
        try:
            loop.call_soon_threadsafe(fut.set_result, answer)
        except RuntimeError:  # loop already closed (Ctrl+C)
            pass

    threading.Thread(target=worker, daemon=True).start()
    return (await fut).strip().lower() in ("yes", "y")


async def confirm_target(guild, skip):
    me = guild.me
    if me is not None and not me.guild_permissions.administrator:
        raise CloneError(
            f"The bot needs the Administrator permission in '{guild.name}'. "
            "Give its role Administrator and try again."
        )
    if skip:
        return
    print(f"\nTarget server: {guild.name} ({guild.id})")
    print(f"It currently has {len(guild.channels)} channels and {len(guild.roles) - 1} roles.")
    print("Roles and channels will be ADDED to it. Use a new/empty server for a clean copy.")
    if not await ask_yes("Type 'yes' to continue: "):
        raise CloneError("Cancelled.")


async def run_task(client, args):
    """Returns True on full success."""
    if args.command == "backup":
        guild = get_guild(client, args.source, "source")
        print(f"Reading '{guild.name}'...")
        data = await build_backup(guild, args.emojis)
        try:
            with open(args.out, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except OSError as e:
            raise CloneError(f"Could not write '{args.out}': {e}")
        channels = sum(len(c["channels"]) for c in data["categories"]) + len(data["uncategorized"])
        print(
            f"Saved {len(data['roles'])} roles, {channels} channels and "
            f"{len(data['categories'])} categories to {args.out}"
        )
        return True

    if args.command == "restore":
        guild = get_guild(client, args.target, "target")
        try:
            with open(args.file, encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            raise CloneError(f"Backup file '{args.file}' was not found.")
        except (OSError, ValueError) as e:
            raise CloneError(f"Could not read backup file: {e}")
        validate_backup(data)
        await confirm_target(guild, args.yes)
        return await restore_backup(guild, data, args.copy_name_icon, args.emojis)

    if args.command == "clone":
        if args.source == args.target:
            raise CloneError("Source and target are the same server. Use a different target.")
        src = get_guild(client, args.source, "source")
        dst = get_guild(client, args.target, "target")
        await confirm_target(dst, args.yes)
        print(f"Reading '{src.name}'...")
        data = await build_backup(src, args.emojis)
        return await restore_backup(dst, data, args.copy_name_icon, args.emojis)

    return False


def clean_token(raw):
    token = (raw or "").strip().strip('"').strip("'").strip()
    if token.lower().startswith("bot "):
        token = token[4:].strip()
    return token


async def amain(args):
    token = clean_token(os.environ.get("DISCORD_BOT_TOKEN"))
    if not token:
        try:
            token = clean_token(getpass("Bot token (hidden, just paste and press Enter): "))
        except (EOFError, KeyboardInterrupt):
            return 1
    if not token:
        print("No token given.")
        return 1

    client = discord.Client(intents=discord.Intents.default())
    outcome = {"ok": False, "started": False}

    @client.event
    async def on_ready():
        if outcome["started"]:  # on_ready can fire again after a reconnect
            return
        outcome["started"] = True
        try:
            outcome["ok"] = bool(await run_task(client, args))
        except CloneError as e:
            print(f"Error: {e}")
        except discord.Forbidden as e:
            print(f"Error: missing permission ({e}).\nMake sure the bot has Administrator in the target server.")
        except Exception as e:  # keep the message readable
            print(f"Unexpected error: {type(e).__name__}: {e}")
        finally:
            await client.close()

    try:
        await client.start(token)
    except discord.LoginFailure:
        print(
            "Invalid bot token.\n"
            "Copy it from Developer Portal -> your app -> Bot -> Reset Token\n"
            "(not the Client Secret and not the Application ID)."
        )
        return 1
    except discord.PrivilegedIntentsRequired:
        print("Error: a privileged intent is required. Enable it in the Developer Portal (Bot tab).")
        return 1
    except Exception as e:  # no internet, firewall, DNS, SSL ...
        print(f"Could not connect to Discord: {type(e).__name__}: {e}")
        print("Check your internet connection, VPN/firewall and the date/time of your PC.")
        return 1
    return 0 if outcome["ok"] else 1


def snowflake(value):
    v = value.strip().strip("<>")
    if not v.isdigit() or not 15 <= len(v) <= 20:
        raise argparse.ArgumentTypeError(
            f"'{value}' is not a valid server ID. It must be a long number like 123456789012345678 "
            "(Discord -> Developer Mode on -> right-click the server -> Copy Server ID)."
        )
    return int(v)


def parse_args():
    p = argparse.ArgumentParser(description="Copy the structure of a Discord server.")
    sub = p.add_subparsers(dest="command", required=True)

    b = sub.add_parser("backup", help="save a server to a JSON file")
    b.add_argument("--source", required=True, type=snowflake, help="source server ID")
    b.add_argument("--out", default="backup.json")
    b.add_argument("--emojis", action="store_true", help="include custom emojis")

    r = sub.add_parser("restore", help="build a server from a JSON file")
    r.add_argument("--target", required=True, type=snowflake, help="target server ID")
    r.add_argument("--file", default="backup.json")
    r.add_argument("--copy-name-icon", action="store_true")
    r.add_argument("--emojis", action="store_true")
    r.add_argument("--yes", action="store_true", help="skip the confirmation")

    c = sub.add_parser("clone", help="copy one server straight into another")
    c.add_argument("--source", required=True, type=snowflake)
    c.add_argument("--target", required=True, type=snowflake)
    c.add_argument("--copy-name-icon", action="store_true")
    c.add_argument("--emojis", action="store_true")
    c.add_argument("--yes", action="store_true")
    return p.parse_args()


def main():
    print_banner()
    args = parse_args()
    try:
        code = asyncio.run(amain(args))
    except KeyboardInterrupt:
        print("\nCancelled.")
        code = 130
    sys.exit(code)


if __name__ == "__main__":
    main()


"""
@Owner: Baldeep Singh
@Author: Jasprit Singh
    + Discord:`ishowpunjab`, `__void.py__`respectively.
    + Community:`https://discord.gg/AsgewsVDFJ`
    + for any queries reach out Community or DM us.
"""
