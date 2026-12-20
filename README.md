# Discord Sheets Sync

A **Python** automation bot that synchronizes **Discord** server member roles, nicknames, administrative ranks, and activity statuses with **Google Sheets** in real time.

---

## Key Features

- **Real-Time Role Sync:** Automatically finds the matching vacant row in Google Sheets when a role is assigned to a member and records their clean name, Discord `@username`, and join date.
- **Automatic Badge Nicknames:** Formats the member's Discord nickname as `Badge | Name` using the badge number from the sheet, and clears both the row and badge when the role is removed.
- **Admin Rank & Status Tracking:** Automatically updates administrative rank and status (`Active`, `Vacations`, `Unactive`, or `N/A`) columns based on Discord role updates.
- **Privacy-First Configuration:** All tokens, Google Service Account credentials, and Discord role IDs are kept in gitignored external files.

---

## Requirements

- **Python 3.10+**
- A Discord Bot with **Server Members Intent** enabled and **Manage Nicknames** permission
- A **Google Cloud Console** project with **Google Sheets API** and **Google Drive API** enabled, plus a **Service Account** JSON key

---

## Installation & Usage

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Google Service Account
1. Create a Service Account in Google Cloud Console and download the JSON key file.
2. Save it as `credentials.json` in the project root (see `credentials.example.json` for structure).
3. Share your target Google Sheet with the Service Account's `client_email` with **Editor** access.

### 3. Configure Environment & Role Mapping
```bash
cp .env.example .env
cp roles_config.example.json roles_config.json
```
- Edit `.env` with your `DISCORD_TOKEN`, `SHEET_NAME`, `WORKSHEET_NAME`, and column numbers.
- Edit `roles_config.json` with your server's Discord role IDs.

### 4. Run the Bot
```bash
python bot.py
```

---

## Privacy & Security

- **Never commit** `.env`, `credentials.json`, or `roles_config.json` (all excluded in `.gitignore`).
- Rotate your Discord token and Google Service Account key immediately if ever exposed.
