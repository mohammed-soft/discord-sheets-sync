# ============================================================
#  Discord <-> Google Sheets Roster Sync Bot
#  Syncs Discord member roles, nicknames, ranks, and statuses
#  with a Google Sheets worksheet in real time.
# ============================================================

import json
import os
from datetime import timezone
from pathlib import Path

import discord
import gspread
from dotenv import load_dotenv
from oauth2client.service_account import ServiceAccountCredentials

# -- Load environment variables from .env --------------------
load_dotenv()
BOT_TOKEN        = os.getenv("DISCORD_TOKEN", "").strip()
SHEET_NAME       = os.getenv("SHEET_NAME", "").strip()
WORKSHEET_NAME   = os.getenv("WORKSHEET_NAME", "Sheet1").strip()
CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json").strip()
ROLES_CONFIG     = os.getenv("ROLES_CONFIG_FILE", "roles_config.json").strip()

ROLE_COL   = int(os.getenv("ROLE_COL", "1"))
NAME_COL   = int(os.getenv("NAME_COL", "2"))
BADGE_COL  = int(os.getenv("BADGE_COL", "2"))
ADMIN_COL  = int(os.getenv("ADMIN_COL", "7"))
STATUS_COL = int(os.getenv("STATUS_COL", "8"))
USER_COL   = int(os.getenv("USER_COL", "12"))
DATE_COL   = int(os.getenv("DATE_COL", "13"))

if not BOT_TOKEN or not SHEET_NAME:
    raise RuntimeError(
        "Missing required environment variables. Please set DISCORD_TOKEN and SHEET_NAME in .env."
    )

if not Path(CREDENTIALS_FILE).exists():
    raise FileNotFoundError(
        f"Google credentials file '{CREDENTIALS_FILE}' not found. "
        "Download your Service Account JSON key from Google Cloud Console."
    )


def load_roles_config(path: str) -> tuple[dict[int, str], dict[int, str]]:
    """Load admin and status role mappings from roles_config.json (skips non-numeric placeholders)."""
    cfg_path = Path(path)
    if not cfg_path.exists():
        print(f"[WARN] '{path}' not found; running without custom admin/status role mappings.")
        return {}, {}
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    admin_roles = {
        int(k): v for k, v in data.get("admin_roles", {}).items() if str(k).isdigit()
    }
    status_roles = {
        int(k): v for k, v in data.get("status_roles", {}).items() if str(k).isdigit()
    }
    return admin_roles, status_roles


ADMIN_ROLES, STATUS_ROLES = load_roles_config(ROLES_CONFIG)

# -- Connect to Google Sheets --------------------------------
SCOPES = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive",
]
creds       = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE, SCOPES)
gc          = gspread.authorize(creds)
spreadsheet = gc.open(SHEET_NAME)
worksheet   = spreadsheet.worksheet(WORKSHEET_NAME)

# -- Configure Discord Client --------------------------------
intents = discord.Intents.default()
intents.members = True
client  = discord.Client(intents=intents)


def get_clean_name(display_name: str) -> str:
    """Strip any badge prefix (e.g. '101 | Name') and return the clean name."""
    return display_name.split("|")[-1].strip()


def format_date(dt) -> str:
    """Format a datetime object as DD-Mon-YYYY."""
    return dt.strftime("%d-%b-%Y").lstrip("0") if hasattr(dt, "strftime") else ""


def find_member_row(clean_name: str) -> int | None:
    """Find a member's 1-indexed row number in the sheet by name."""
    all_names = worksheet.col_values(NAME_COL)
    for index, name in enumerate(all_names):
        if name and name.strip().lower() == clean_name.strip().lower():
            return index + 1
    return None


def update_admin_rank(member: discord.Member, row: int):
    """Update the Administrative Rank column for the given row."""
    admin_rank = "N/A"
    for role in member.roles:
        if role.id in ADMIN_ROLES:
            admin_rank = ADMIN_ROLES[role.id]
            break
    worksheet.update_cell(row, ADMIN_COL, admin_rank)
    print(f"[OK] Administrative Rank: '{admin_rank}' (row {row})")


def update_status(member: discord.Member, row: int):
    """Update the Status column (Vacations / Unactive / Active / N/A)."""
    for role in member.roles:
        if role.id in STATUS_ROLES:
            status = STATUS_ROLES[role.id]
            worksheet.update_cell(row, STATUS_COL, status)
            print(f"[OK] Status: '{status}' (row {row})")
            return

    name_in_sheet = worksheet.cell(row, NAME_COL).value or ""
    status = "Active" if name_in_sheet.strip() else "N/A"
    worksheet.update_cell(row, STATUS_COL, status)
    print(f"[OK] Status: '{status}' (row {row})")


async def update_name_in_sheet(role_name: str, member: discord.Member) -> bool:
    """Write member details to the first vacant matching role row and set badge nickname."""
    all_roles = worksheet.col_values(ROLE_COL)

    for i, r in enumerate(all_roles):
        if r.strip().lower() == role_name.strip().lower():
            badge      = worksheet.cell(i + 1, BADGE_COL).value
            cell_value = worksheet.cell(i + 1, NAME_COL).value
            if not cell_value and badge:
                clean_name = get_clean_name(member.display_name)
                joined_at  = member.joined_at.astimezone(timezone.utc)
                date_str   = format_date(joined_at)
                username   = member.name

                worksheet.update_cell(i + 1, NAME_COL, clean_name)
                worksheet.update_cell(i + 1, USER_COL, username)
                worksheet.update_cell(i + 1, DATE_COL, date_str)

                update_admin_rank(member, i + 1)
                update_status(member, i + 1)

                print(f"[OK] Updated: '{role_name}' -> '{clean_name}' | @{username} | {date_str} (row {i + 1})")

                new_nickname = f"{badge} | {clean_name}"
                try:
                    await member.edit(nick=new_nickname)
                    print(f"[OK] Nickname updated: '{new_nickname}'")
                except Exception as e:
                    print(f"[ERROR] Failed to update nickname: {e}")

                return True

    print(f"[WARN] No vacant slot found for role '{role_name}', or role not listed in sheet.")
    return False


async def clear_old_role(role_name: str, member: discord.Member):
    """Clear a member's row when a role is removed and strip their badge prefix."""
    clean_name = get_clean_name(member.display_name)
    all_roles  = worksheet.col_values(ROLE_COL)

    for i, r in enumerate(all_roles):
        if r.strip().lower() == role_name.strip().lower():
            cell_value = worksheet.cell(i + 1, NAME_COL).value or ""
            if cell_value.strip() == clean_name.strip():
                worksheet.update_cell(i + 1, NAME_COL, "")
                worksheet.update_cell(i + 1, USER_COL, "")
                worksheet.update_cell(i + 1, DATE_COL, "")
                worksheet.update_cell(i + 1, ADMIN_COL, "")
                worksheet.update_cell(i + 1, STATUS_COL, "N/A")
                print(f"[OK] Cleared '{clean_name}' from '{role_name}' (row {i + 1})")
                try:
                    await member.edit(nick=clean_name)
                    print(f"[OK] Badge removed: '{clean_name}'")
                except Exception as e:
                    print(f"[ERROR] Failed to remove badge: {e}")
                return


@client.event
async def on_ready():
    print(f"[OK] Bot is online: {client.user}")
    print(f"[OK] Connected to Google Sheets: '{SHEET_NAME}' / '{WORKSHEET_NAME}'")


@client.event
async def on_member_update(before: discord.Member, after: discord.Member):
    # 1) Sync display name changes
    if before.display_name != after.display_name:
        try:
            old_clean = get_clean_name(before.display_name)
            new_clean = get_clean_name(after.display_name)
            row = find_member_row(old_clean)
            if row:
                worksheet.update_cell(row, NAME_COL, new_clean)
                print(f"[OK] Name updated (row {row})")
        except Exception as e:
            print(f"[ERROR] Failed to update name: {e}")

    # 2) Detect role additions and removals
    added_roles   = set(after.roles)  - set(before.roles)
    removed_roles = set(before.roles) - set(after.roles)

    # 3) Sync Administrative Rank changes
    before_admin = {r.id for r in before.roles if r.id in ADMIN_ROLES}
    after_admin  = {r.id for r in after.roles  if r.id in ADMIN_ROLES}
    if before_admin != after_admin:
        row = find_member_row(get_clean_name(after.display_name))
        if row:
            update_admin_rank(after, row)

    # 4) Sync Status changes (Vacations / Unactive)
    before_status = {r.id for r in before.roles if r.id in STATUS_ROLES}
    after_status  = {r.id for r in after.roles  if r.id in STATUS_ROLES}
    if before_status != after_status:
        row = find_member_row(get_clean_name(after.display_name))
        if row:
            update_status(after, row)

    # 5) Clear removed roles and register newly added roles
    for role in removed_roles:
        if role.name != "@everyone":
            await clear_old_role(role.name, after)

    for role in added_roles:
        if role.name != "@everyone":
            await update_name_in_sheet(role.name, after)


client.run(BOT_TOKEN)
