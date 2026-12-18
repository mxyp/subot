"""Local-only HTTP interface. Never serialize the raw bot configuration."""

import hashlib
import json
import os
import sqlite3
import tempfile
import threading
from datetime import date, datetime, time, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from subot_core import config, runtime, wallapop
from . import control
from subot_core.cli import CONFIG_PATH, STATE_PATH
from subot_core.images import allowed_url
from subot_core.prompts import RULES_PATH
from subot_core.runner import source_for_url
from subot_core.state import StateStore, search_key

ROOT = Path(__file__).parent
LOCK = threading.Lock()
MARKETS = ("subito", "vinted", "wallapop")
STATUSES = ("notified", "rejected", "queued", "claimed", "failed", "baseline")
PAGE_SIZE = 30
# Write-only values: the browser only learns whether they are set.
SECRETS = ("ntfy_topic", "ntfy_token", "telegram_bot_token", "openrouter_api_key")
# Plain values shown and edited as-is.
TEXTS = ("ntfy_server", "telegram_chat_id", "openrouter_model")
NUMBERS = config.OPENROUTER_INTEGER_SETTINGS
SALT = os.urandom(16)


class Invalid(ValueError):
    pass


def read_settings():
    cfg = config.load_config(CONFIG_PATH)
    rules = RULES_PATH.read_text(encoding="utf-8") if RULES_PATH.exists() else ""
    names = cfg.get("search_names", {})
    active = config.get_search_urls(cfg)
    searches = [
        {"url": url, "name": names.get(url, ""), "active": enabled}
        for enabled, urls in [(True, active), (False, cfg.get("paused_search_urls", []))]
        for url in urls
    ]
    lo, hi = config.poll_interval_bounds(cfg)
    options = {name: "" if cfg.get(name) is None else str(cfg[name]) for name in TEXTS}
    if not config.configured_text("openrouter_model", options["openrouter_model"]):
        options["openrouter_model"] = ""
    options.update({name: cfg.get(name) for name in NUMBERS})
    options["llm_reasoning_effort"] = cfg.get("llm_reasoning_effort")
    public = dict(searches=searches, rules=rules, ai=config.llm_enabled(cfg),
                  channels=config.get_notification_channels(cfg), minimum=lo, maximum=hi,
                  options=options, stored={name: config.configured_text(name, cfg.get(name)) for name in SECRETS})
    # Salted so the revision cannot be used to guess the hidden values it covers.
    digest = hashlib.sha256(SALT + json.dumps([public, cfg], sort_keys=True).encode())
    public["revision"] = digest.hexdigest()
    return cfg, public


def apply_options(cfg, body):
    """Copy connection and AI options from the form; empty secrets keep their value."""

    for name in SECRETS:
        value = body.get("secrets", {}).get(name)
        if value is None or value == "":
            continue
        if not isinstance(value, str):
            raise Invalid("Credenziale non valida.")
        cfg[name] = value.strip()
    for name in body.get("clear", []):
        if name not in ("ntfy_token",):
            raise Invalid("Solo il token ntfy è facoltativo.")
        cfg.pop(name, None)
    options = body.get("options")
    if options is None:
        return
    for name in TEXTS:
        value = options[name]
        if not isinstance(value, str):
            raise Invalid("Valore non valido.")
        value = value.strip()
        if name == "telegram_chat_id" and str(cfg.get(name, "")) == value:
            continue  # Keep a numeric chat id numeric.
        if value:
            cfg[name] = value
        else:
            cfg.pop(name, None)
    for name in NUMBERS:
        value = options[name]
        if value is None:
            if cfg.get(name) is not None:
                raise Invalid("I limiti già impostati non possono essere vuoti.")
            cfg.pop(name, None)
        elif isinstance(value, bool) or not isinstance(value, int):
            raise Invalid("I limiti del filtro AI devono essere numeri interi.")
        else:
            cfg[name] = value
    effort = options["llm_reasoning_effort"]
    if effort is not None and effort not in config.REASONING_EFFORTS:
        raise Invalid("Livello di ragionamento non valido.")
    cfg["llm_reasoning_effort"] = effort
    server = cfg.get("ntfy_server")
    origin = config.url_origin(server) if server is not None else ""
    if origin == "invalid" or server and not origin.startswith(("https://", "http://")):
        raise Invalid("Il server ntfy deve essere un URL http(s) valido.")


def replace_file(path, text):
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
    try:
        name.write_text(text, encoding="utf-8")
        os.replace(name, path)
    finally:
        name.unlink(missing_ok=True)


def save(body):
    cfg, public = read_settings()
    if body.get("revision") != public["revision"]:
        raise Invalid("Configurazione cambiata. Ricarica la pagina.")
    if body["kind"] == "rules":
        rules = body["rules"]
        if not isinstance(rules, str) or not rules.strip():
            raise Invalid("Inserisci almeno una regola.")
        replace_file(RULES_PATH, rules)
        return
    if body["kind"] == "searches":
        active, paused, names = [], [], {}
        existing = {row["url"] for row in public["searches"]}
        for row in body["searches"]:
            url, name = row["url"], row["name"]
            if not isinstance(name, str) or not isinstance(row["active"], bool):
                raise Invalid("Ricerca non valida.")
            if url in names:
                raise Invalid("Ricerca già presente.")
            try:
                source = source_for_url(url)
                if url not in existing and not allowed_url(url, ("subito.it", "vinted.it", "wallapop.com")):
                    raise ValueError
            except ValueError:
                raise Invalid("Inserisci un URL HTTPS di ricerca supportato.") from None
            if source is wallapop and (row["active"] or url not in existing):
                try:
                    wallapop._search_params(url)
                except ValueError:
                    raise Invalid("Verifica le parole chiave e i prezzi della ricerca Wallapop.") from None
            names[url] = name.strip()
            (active if row["active"] else paused).append(url)
        if not active:
            raise Invalid("Subot richiede almeno una ricerca attiva.")
        cfg.update(search_urls=active, paused_search_urls=paused, search_names=names)
    elif body["kind"] == "settings":
        cfg.update(use_llm=body["ai"], notification_channels=body["channels"],
                   poll_interval_min=body["minimum"], poll_interval_max=body["maximum"])
        apply_options(cfg, body)
        try:
            config.validate_notification_settings(cfg)
        except ValueError:
            raise Invalid("Seleziona almeno un canale con credenziali configurate.") from None
        config.poll_interval_bounds(cfg)
        if body.get("options") is not None:
            try:
                config.openrouter_limits(cfg, partial=not config.llm_enabled(cfg))
            except ValueError:
                raise Invalid("Limiti del filtro AI non validi: tentativi 0–3, risultati di ricerca 1–25 "
                              "e totale risultati non inferiore ai risultati per ricerca.") from None
        if config.llm_enabled(cfg):
            try:
                config.get_openrouter_settings(cfg)
                if not public["rules"].strip():
                    raise ValueError
            except ValueError:
                raise Invalid("Configura OpenRouter e salva le regole prima di attivare il filtro.") from None
    else:
        raise Invalid("Operazione sconosciuta.")
    replace_file(CONFIG_PATH, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


def listing(row):
    payload = json.loads(row["payload"])
    market = row["listing_id"].split(":")[0]
    url, image = payload.get("url"), payload.get("image_url")
    return dict(title=payload.get("subject") or "Senza titolo", price=payload.get("price"),
                place=" · ".join(filter(None, (payload.get("town"), payload.get("city")))),
                market=market, status=row["status"], created=row["created_at"],
                url=url if allowed_url(url, ("subito.it", "vinted.it", "wallapop.com")) else "",
                image=image if allowed_url(image) else "", attempts=row["attempts"])


def listings(db, params, today):
    clauses, values = [], []
    status, market = params.get("status"), params.get("market")
    if status == "pending":
        clauses.append("status IN ('queued', 'claimed')")
    elif status in STATUSES:
        clauses.append("status = ?")
        values.append(status)
    if market in MARKETS:
        clauses.append("listing_id LIKE ?")
        values.append(market + ":%")
    if params.get("today"):
        clauses.append("created_at >= ?")
        values.append(today)
    if params.get("q"):
        db.create_function("fold", 1, lambda s: str(s or "").casefold())
        clauses.append("instr(fold(json_extract(payload, '$.subject')), ?) > 0")
        values.append(params["q"].casefold())
    where = " AND ".join(clauses) or "1"
    offset = max(0, int(params.get("offset", 0)))
    rows = db.execute(
        f"SELECT * FROM listings WHERE {where} ORDER BY created_at DESC, rowid DESC LIMIT ? OFFSET ?",
        [*values, PAGE_SIZE + 1, offset],
    ).fetchall()
    return dict(items=[listing(row) for row in rows[:PAGE_SIZE]], more=len(rows) > PAGE_SIZE,
                size=PAGE_SIZE)


def snapshot(params=None):
    days = [date.today() - timedelta(days=i) for i in reversed(range(7))]
    start = [datetime.combine(day, time.min).timestamp() for day in days]
    result = dict(total=0, series=[0]*7, markets=dict.fromkeys(MARKETS, 0), counts={}, polls={},
                  items=[], more=False, size=PAGE_SIZE, days=[d.isoformat() for d in days])
    if not Path(STATE_PATH).exists():
        return result
    with StateStore(STATE_PATH, read_only=True) as store:
        db = store.connection
        db.execute("BEGIN")
        if params is not None:
            return listings(db, params, start[-1])
        for row in db.execute("""
            SELECT status, substr(listing_id,1,instr(listing_id,':')-1) AS market,
                   count(*) AS n FROM listings GROUP BY status, market
        """):
            result["total"] += row["n"]
            result["markets"][row["market"]] += row["n"]
            counts = result["counts"]
            counts[row["status"]] = counts.get(row["status"], 0) + row["n"]
        for row in db.execute("""
            SELECT date(created_at,'unixepoch','localtime') AS day, count(*) AS n
            FROM listings WHERE created_at >= ? GROUP BY day
        """, (start[0],)):
            if row["day"] in result["days"]:
                result["series"][result["days"].index(row["day"])] = row["n"]
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='last_polls'").fetchone():
            for row in db.execute("SELECT * FROM last_polls"):
                result["polls"][row["search_key"]] = dict(at=row["checked_at"], failed=row["failed"])
        result["items"] = [listing(row) for row in db.execute(
            "SELECT * FROM listings ORDER BY created_at DESC, rowid DESC LIMIT 5")]
    return result


def settings():
    _, public = read_settings()
    for row in public["searches"]:
        row["id"] = search_key(row["url"])
    return public


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Do not log query strings.

    def reply(self, body, status=200, mime="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src https:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)

    def handle_request(self, write):
        host = self.headers.get("Host")
        port = self.server.server_port
        if host not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return self.reply({}, 403)
        if self.headers.get("Origin", "http://" + host) != "http://" + host:
            return self.reply({}, 403)
        try:
            url = urlsplit(self.path)
            if not write and url.path in ("/", "/app.js"):
                file, mime = ("index.html", "text/html") if url.path == "/" else ("app.js", "text/javascript")
                return self.reply((ROOT / file).read_bytes(), mime=mime)
            if self.headers.get("X-Subot") != "1":
                return self.reply({}, 403)
            if not write and url.path == "/api/status":
                data = {"status": runtime.status(STATE_PATH)}
            elif write and url.path in ("/api/start", "/api/restart", "/api/stop"):
                if self.headers.get("Origin") != "http://" + host:
                    return self.reply({}, 403)
                action = url.path.rsplit("/", 1)[1]
                status = control.command(STATE_PATH, action)
                if status not in ("ready", "stopped"):
                    errors = {
                        "busy": "Operazione in corso o stato del bot cambiato.",
                        "invalid": "Configurazione non valida. Il bot continua con le impostazioni precedenti.",
                        "offline": "Il bot non risponde. Controlla lo stato prima di riprovare.",
                        "failed": ("Avvio non riuscito. Controlla subot.log." if action == "start"
                                   else "Operazione non riuscita. Controlla i log del bot."),
                    }
                    message = errors.get(status, "Operazione non confermata. Controlla i log del bot.")
                    return self.reply({"error": message}, 409)
                data = {"status": status}
            elif url.path == "/api/settings":
                with LOCK:
                    if write:
                        size = int(self.headers.get("Content-Length", 0))
                        if not 0 < size <= 512000:
                            return self.reply({}, 413)
                        save(json.loads(self.rfile.read(size)))
                    data = settings()
            elif not write and url.path == "/api/home":
                data = snapshot()
            elif not write and url.path == "/api/listings":
                data = snapshot(dict(parse_qsl(url.query)))
            else:
                return self.reply({}, 404)
            self.reply(data)
        except Invalid as exc:
            self.reply({"error": str(exc)}, 400)
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
            self.reply({"error": "Dati non validi. Verifica i valori e config.json."}, 400)
        except (sqlite3.Error, OSError):
            self.reply({"error": "Controlla i file di Subot e i permessi di accesso."}, 503)

    def do_GET(self):
        self.handle_request(False)

    def do_POST(self):
        self.handle_request(True)


def serve(port):
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Subot http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
