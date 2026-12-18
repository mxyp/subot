# subot

A marketplace watcher for Subito.it, Vinted.it, and Wallapop that sends newly
discovered listings to ntfy, Telegram, or both, optionally filtering them with
an LLM.

The `search_urls` list accepts Subito.it, Vinted.it, and Wallapop search-result
URLs. Copy the filtered URL directly from the marketplace.

On Subito, choose a specific category because searches across all categories
can ignore price filters (`ps` and `pe`).

Wallapop's web interface does not carry price filters in the URL, so
Wallapop search URLs additionally accept the optional `priceMin` and
`priceMax` parameters (mapped
to the marketplace's own API filters; plain numbers with a decimal point or a
comma, no thousands separators). Wallapop serves only the first result page
(~11-12 items), so prefer `order_by=newest` in Wallapop URLs: with the
default relevance ordering a new listing may never reach the polled page.

## Notifications

In `config.json`, select `ntfy`, `telegram`, or both in
`notification_channels`, then fill in the selected channel's settings.

## Setup

Create and edit the configuration:

```bash
cp config.example.json config.json
chmod 600 config.json
```

Create your local notification rules, then edit the new file to set the
listings you want to receive:

```bash
cp prompts/rules.example.md prompts/rules.md
```

[`prompts/system.md`](prompts/system.md) contains the fixed model behavior and
safety policy.

Create a virtual environment and install the dependencies:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install .
```

Test the configuration without sending notifications:

```bash
python subot.py --once --dry-run
```

Run the bot continuously:

```bash
python subot.py
```

## Optional: user-level systemd service

Copy the user-service template (no root required):

```bash
mkdir -p ~/.config/systemd/user
cp systemd/subot.service ~/.config/systemd/user/subot.service
```

Replace `/absolute/path/to/subot` in the copied file, then enable it:

```bash
systemctl --user daemon-reload
systemctl --user enable --now subot.service
```

Keep the service running after logout. Enabling lingering normally requires
administrator privileges:

```bash
sudo loginctl enable-linger "$USER"
```

Check its status:

```bash
systemctl --user status subot.service
```

View the service logs:

```bash
journalctl --user -u subot.service --no-pager
```

## Optional local dashboard

From the same checkout and virtual environment as the bot, run this in a
second terminal (on Windows, use `.venv\Scripts\python.exe -m dashboard`):

```bash
python -m dashboard
```

Open [Subot](http://127.0.0.1:8765/). Use `--port 8766` to change the port.
The server listens on IPv4 loopback only. It has no login and can edit your
configuration, so use it on a trusted machine and do not expose it publicly.
For a remote installation, forward the port from your own machine with
`ssh -N -L 8765:127.0.0.1:8765 user@host`.

- Opening the dashboard leaves the watcher unchanged. **Avvia bot** starts
  `subot.py` in the background using the dashboard's Python environment.
  Logs go to `subot.log`. Closing the dashboard leaves the bot running.
  **Ferma bot** requests a coordinated shutdown and preserves queued work.
  The process indicator checks the local supervisor lock every three seconds.
  The overview refreshes every 30 seconds. Dry runs do not populate the database.
  If you use systemd, start the bot through systemd to retain service supervision.
- Totals cover the entire database by current status and marketplace.
  Only the seven-day chart uses local discovery dates. The initial snapshot of each search is
  included in discovery totals and marked separately. A recent poll
  indicates activity, not a process health check.
- Listing previews use HTTPS marketplace links when available. The browser
  requests images directly. Older rows and expired links show a placeholder.
  The AI stores a yes/no decision only.
- Searches and settings update `config.json`. Paused URLs are kept in
  `paused_search_urls` and names in `search_names`. Keep at least one active
  search. **Impostazioni** also edits Telegram, ntfy and OpenRouter settings.
  Tokens, the ntfy topic and the API key are write-only: the page shows only
  whether they are set, and leaving a field empty keeps the saved value. The
  **Regole AI** page saves `prompts/rules.md` separately. After saving, click **Riavvia bot** to reload
  the saved configuration and restart both workers, or **Avvia bot** if stopped.
  Restart and stop require a continuous supervisor using the same database.
  For code updates, restart
  the processes themselves (e.g. `systemctl --user restart subot.service`).
