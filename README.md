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
