# Tech Digest — Automated Setup

> A zero-infrastructure tech news digest. Pulls the latest stories from major tech outlets via RSS, compiles them into a clean HTML/plaintext email, and delivers it to your inbox every morning and evening — fully automated through GitHub Actions, so nothing needs to run on your own machine.

Sends you a tech news digest twice a day (7am and 7pm, Kampala time) via
GitHub Actions — no computer of yours needs to stay on.

## Files

- `tech_digest.py` — the script that fetches RSS feeds and sends the email
- `requirements.txt` — Python dependencies
- `.github/workflows/tech_digest.yml` — the schedule that runs it automatically

## Setup steps

1. **Create a repo** (or use an existing one) and push these three files/folders
   into it, keeping the folder structure exactly as-is — `.github/workflows/`
   must stay at the repo root.

2. **Get a Gmail app password** (recommended, works even with regular Gmail
   accounts that have 2FA on):
   - Go to https://myaccount.google.com/apppasswords
   - Generate a new app password for "Mail"
   - Copy the 16-character password it gives you

   (If you use a different email provider, use its SMTP host/port instead —
   e.g. Outlook is `smtp.office365.com`, port `587`.)

3. **Add repo secrets**: In your GitHub repo, go to
   `Settings -> Secrets and variables -> Actions -> New repository secret`
   and add each of these:

   | Secret name     | Value                                      |
   |------------------|--------------------------------------------|
   | `SMTP_HOST`      | `smtp.gmail.com` (or your provider's host)  |
   | `SMTP_PORT`      | `587`                                       |
   | `SMTP_USER`      | your full email address                     |
   | `SMTP_PASSWORD`  | the app password from step 2                |
   | `EMAIL_TO`       | where the digest should be sent (comma-separated for multiple recipients) |

4. **Done.** The workflow will automatically run at 4:00 UTC and 16:00 UTC
   every day — 7:00 AM and 7:00 PM in Kampala (EAT, UTC+3).

## Testing it before waiting for the schedule

Go to the **Actions** tab in your repo -> select **Daily Tech Digest** on the
left -> click **Run workflow** to trigger it manually and confirm the email
arrives.

## Changing the schedule or sources

- Times: edit the two `cron:` lines in `.github/workflows/tech_digest.yml`.
  Cron times are always in UTC — adjust for daylight saving if your local
  time zone observes it (Kampala/EAT does not, so this shouldn't be an issue
  for you).
- Sources: edit the `FEEDS` dictionary near the top of `tech_digest.py` to
  add or remove RSS feeds.
- Lookback window: `LOOKBACK_HOURS` in `tech_digest.py` controls how far back
  each run looks for "new" articles. Since you're now running twice a day,
  you may want to lower this from 24 to 12 so the evening digest doesn't
  repeat the morning's stories.

## Running it locally instead (optional)

```bash
pip install -r requirements.txt
export SMTP_HOST=smtp.gmail.com
export SMTP_PORT=587
export SMTP_USER=you@gmail.com
export SMTP_PASSWORD=your_app_password
export EMAIL_TO=you@gmail.com
python tech_digest.py
```