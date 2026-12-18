# subot

Polls **Subito.it**, **Vinted.it** and **Wallapop** searches, then selects and sends new listings to
ntfy and/or Telegram. An LLM can optionally filter them first.

<p align="center">
  <a href="assets/dashboard.png"><img src="assets/dashboard.png" alt="The subot dashboard" width="320"></a>
</p>

You can set it up and run it in two ways:

- **[Dashboard](#dashboard)**: a local web page where you add searches, fill
  in the settings and start or stop the bot. The easiest way.
- **[Command line](#command-line)**: edit the config files by hand and run
  `subot.py` directly.

Either way, on Linux you can then let systemd keep the bot running: see
[Run as a systemd service](#run-as-a-systemd-service-linux).

## Install

On Windows, activate the environment with `.venv\Scripts\activate` and use
`copy` instead of `cp`.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install .

cp config.example.json config.json
chmod 600 config.json
cp prompts/rules.example.md prompts/rules.md
```

## Dashboard

From the same folder and environment:

```bash
python -m dashboard
```

Open <http://127.0.0.1:8765/> (change the port with `--port`). Add your
searches in **Searches**, the notification and AI settings in
**Settings** and the listings you want in **AI rules**, then click
**Start bot**. The menu in the top right switches the dashboard to Italian.

**Start bot** starts `subot.py` in the background and writes its log to
`subot.log`. The bot keeps running if you close the dashboard. **Stop bot**
requests a graceful shutdown. Pending listings stay in the database and
processing resumes on the next start. **Restart bot** reloads the settings.
After updating subot, restart the process itself to load the new code.

If the bot runs as a [systemd service](#run-as-a-systemd-service-linux), let
systemd start it and use the dashboard only to restart or stop it.

## Command line

Edit `config.json`: add your `search_urls`, pick the channels in
`notification_channels` and fill in their settings. Write the listings you
want in `prompts/rules.md`. The model's fixed instructions are in
[`prompts/system.md`](prompts/system.md).

Do a test run without sending notifications, then start the bot:

```bash
python subot.py --once --dry-run
python subot.py
```

## Search URLs

Copy the search URL from the marketplace after setting the filters.

On Subito, pick a category. Searches across all categories may ignore the
price filters (`ps`, `pe`).

Wallapop's web interface does not carry price filters in the URL, so
Wallapop search URLs additionally accept the optional `priceMin` and
`priceMax` parameters (mapped to the marketplace's own API filters; plain
numbers with a decimal point or a comma, no thousands separators). Wallapop
serves only the first result page (~11-12 items), so prefer `order_by=newest`
in Wallapop URLs: with the default relevance ordering a new listing may never
reach the polled page.

## Run as a systemd service (Linux)

A user-level service starts the bot for you, restarts it if it crashes and
keeps its log in the journal. Set up subot first with the dashboard or the
command line, then copy the service template (no root required):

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

From now on systemd starts the bot. Do not also start it with **Start bot**
or `python subot.py`: that runs a second copy outside the service, without
automatic restart and without logging to the journal.

Manage it from the terminal or from the dashboard, which also sees the bot
started by systemd:

| To                | Terminal                                  | Dashboard         |
| ----------------- | ----------------------------------------- | ----------------- |
| Reload settings   | `systemctl --user restart subot.service`  | **Restart bot**   |
| Stop              | `systemctl --user stop subot.service`     | **Stop bot**      |
| Start again       | `systemctl --user start subot.service`    | not available     |
| Load updated code | `systemctl --user restart subot.service`  | not available     |

Check its status and logs:

```bash
systemctl --user status subot.service
journalctl --user -u subot.service --no-pager
```
