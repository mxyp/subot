import json
import threading
from contextlib import closing
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from dashboard import server
from subot_core.images import image_fields
from subot_core.state import StateStore, search_key

URL = "https://www.vinted.it/catalog?search_text=test"


@pytest.fixture
def local(tmp_path, monkeypatch):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps(dict(search_urls=[URL], use_llm=False,
                                   notification_channels=["ntfy"], ntfy_server="https://ntfy.sh",
                                   ntfy_topic="private", ntfy_token="secret", poll_interval_min=5,
                                   poll_interval_max=10)), encoding="utf-8")
    monkeypatch.setattr(server, "CONFIG_PATH", cfg)
    monkeypatch.setattr(server, "STATE_PATH", tmp_path / "state.sqlite3")
    monkeypatch.setattr(server, "RULES_PATH", tmp_path / "rules.md")
    return cfg


def test_empty_and_history(local):
    assert not server.snapshot()["items"]
    assert not server.STATE_PATH.exists()
    with StateStore(server.STATE_PATH) as store:
        store.initialize_search(search_key(URL), [{"id":"vinted:0"}])
        store.enqueue_listing({"id":"vinted:1", "subject":"Caffè", "url":"javascript:test()"})
        store.mark_rejected(store.claim_next().listing_id)
        store.enqueue_listing({"id":"subito:1", "price":10})
        store.record_poll(search_key(URL), False)
        result = server.snapshot()
        assert result["series"][-1] == 3
        assert result["counts"] == {"baseline":1, "rejected":1, "queued":1}
        assert result["markets"] == {"vinted":2, "subito":1, "wallapop":0}
        assert not result["polls"][search_key(URL)]["failed"]
        assert len(server.snapshot({})["items"]) == 3
        assert len(server.snapshot({"today":"on"})["items"]) == 3
        assert len(server.snapshot({"today":"on","status":"baseline"})["items"]) == 1
        rows = server.snapshot({"status":"rejected", "q":"CAFFÈ", "market":"vinted"})["items"]
        assert len(rows) == 1 and not rows[0]["url"]
        for i in range(31):
            store.enqueue_listing({"id":f"wallapop:{i}"})
        assert server.snapshot({"market":"wallapop"})["more"]
        assert len(server.snapshot({"market":"wallapop","offset":"30"})["items"]) == 1


def test_settings(local):
    initial = server.settings()
    assert "secret" not in json.dumps(initial)
    row = initial["searches"][0]
    new = dict(url="https://it.wallapop.com/search?keywords=a", name="A", active=True)
    row["active"] = False
    with pytest.raises(server.Invalid):
        server.save(dict(kind="searches", **initial))
    server.save(dict(kind="searches", revision=initial["revision"], searches=[row,new]))
    cfg = json.loads(local.read_text())
    assert cfg["search_urls"] == [new["url"]]
    assert cfg["paused_search_urls"] == [URL]
    assert cfg["ntfy_token"] == "secret"
    with pytest.raises(server.Invalid):
        server.save(dict(kind="rules", rules="old", revision=initial["revision"]))
    server.save(dict(kind="rules", rules="Test", revision=server.settings()["revision"]))
    assert server.settings()["rules"] == "Test"
    update = dict(kind="settings", minimum=20, maximum=30, ai=False,
                  channels=["telegram"], revision=server.settings()["revision"])
    with pytest.raises(server.Invalid):
        server.save(update)
    update["channels"] = ["ntfy"]
    server.save(update)
    assert server.settings()["minimum"] == 20
    assert json.loads(local.read_text())["ntfy_token"] == "secret"


def test_connection_and_ai_options(local):
    server.RULES_PATH.write_text("Regola", encoding="utf-8")
    data = server.settings()
    assert "private" not in json.dumps(data)
    assert data["stored"] == dict(ntfy_topic=True, ntfy_token=True, telegram_bot_token=False,
                                   openrouter_api_key=False)
    options = dict(data["options"], telegram_chat_id="-100", openrouter_model="a/b",
                   llm_reasoning_effort="low", llm_max_retries=2, llm_web_search_max_results=3,
                   llm_web_search_max_total_results=6, llm_web_fetch_max_uses=1,
                   llm_web_fetch_max_content_tokens=500)
    update = dict(kind="settings", minimum=5, maximum=10, ai=False, channels=["ntfy", "telegram"],
                  options=options, secrets=dict(telegram_bot_token=" tok ", ntfy_topic=""))
    server.save(dict(update, revision=data["revision"]))
    cfg = json.loads(local.read_text())
    assert cfg["telegram_bot_token"] == "tok" and cfg["ntfy_topic"] == "private"
    assert cfg["llm_max_retries"] == 2 and cfg["llm_reasoning_effort"] == "low"
    assert cfg["telegram_chat_id"] == "-100"

    data = server.settings()
    for bad in (dict(llm_max_retries=9), dict(llm_web_search_max_total_results=1),
                dict(ntfy_server="ftp://x"), dict(llm_reasoning_effort="huge")):
        with pytest.raises(server.Invalid):
            server.save(dict(update, options=dict(options, **bad), revision=data["revision"]))
    with pytest.raises(server.Invalid):
        server.save(dict(update, ai=True, revision=data["revision"]))  # No API key yet.
    server.save(dict(update, ai=True, revision=data["revision"], clear=["ntfy_token"],
                     secrets=dict(openrouter_api_key="key")))
    cfg = json.loads(local.read_text())
    assert cfg["use_llm"] and cfg["openrouter_api_key"] == "key" and "ntfy_token" not in cfg


def test_example_and_legacy_placeholders(local):
    example = Path(__file__).resolve().parents[1] / "config.example.json"
    cfg = json.loads(example.read_text(encoding="utf-8"))
    assert not any(cfg[k] for k in ("ntfy_topic", "openrouter_api_key", "openrouter_model"))
    cfg.update(ntfy_topic="<private-topic>", openrouter_api_key="<openrouter-api-key>",
               openrouter_model="<provider/model-id>", notification_channels=["ntfy"])
    local.write_text(json.dumps(cfg))
    data = server.settings()
    assert not data["stored"]["ntfy_topic"]
    assert not data["stored"]["openrouter_api_key"]
    assert not data["options"]["openrouter_model"]
    with pytest.raises(ValueError, match="ntfy_topic"):
        server.config.validate_notification_settings(cfg)
    with pytest.raises(ValueError, match="openrouter_api_key"):
        server.config.get_openrouter_settings(cfg)
    with pytest.raises(ValueError, match="openrouter_model"):
        server.config.get_openrouter_settings(dict(cfg, openrouter_api_key="real"))


def test_partial_limits_when_ai_disabled(local):
    cfg = json.loads(local.read_text())
    cfg["llm_max_retries"] = 0
    local.write_text(json.dumps(cfg))
    data = server.settings()
    update = dict(kind="settings", minimum=6, maximum=10, ai=False, channels=["ntfy"],
                  revision=data["revision"], options=data["options"])
    for bad in (None, False, 1.5, 4):
        with pytest.raises(server.Invalid):
            server.save(dict(update, options=dict(data["options"], llm_max_retries=bad)))
    assert json.loads(local.read_text()) == cfg
    server.save(update)
    assert server.settings()["minimum"] == 6
    assert server.settings()["options"]["llm_max_retries"] == 0
    with pytest.raises(server.Invalid, match="Limiti"):
        server.save(dict(update, ai=True, revision=server.settings()["revision"]))


@pytest.mark.parametrize("query", ["", "?keywords=phone&priceMin=-1", "?keywords=phone&priceMax=abc"])
def test_invalid_wallapop_search(local, query):
    data = server.settings()
    row = dict(url="https://it.wallapop.com/search" + query, name="", active=True)
    with pytest.raises(server.Invalid, match="Wallapop"):
        server.save(dict(kind="searches", revision=data["revision"], searches=[row]))
    assert server.settings()["searches"] == data["searches"]


def test_existing_http_search_can_be_paused_and_resumed(local):
    legacy = URL.replace("https:", "http:")
    cfg = json.loads(local.read_text())
    cfg["search_urls"].append(legacy)
    local.write_text(json.dumps(cfg))
    for active in (False, True):
        data = server.settings()
        row = next(s for s in data["searches"] if s["url"] == legacy)
        row.update(active=active, name="Legacy")
        server.save(dict(kind="searches", **data))
        assert row in server.settings()["searches"]

    data = server.settings()
    data["searches"][-1]["url"] = legacy + "2"
    with pytest.raises(server.Invalid, match="HTTPS"):
        server.save(dict(kind="searches", **data))


def test_local_http(local, monkeypatch):
    with ThreadingHTTPServer(("127.0.0.1",0),server.Handler) as http:
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            def request(path, headers, method="GET"):
                with closing(HTTPConnection("127.0.0.1", http.server_port, timeout=3)) as client:
                    client.request(method,path,headers=headers)
                    response = client.getresponse()
                    assert b"secret" not in response.read()
                    return response.status
            headers = {"X-Subot":"1"}
            actions = []
            def command(path, action):
                actions.append(action)
                return "stopped" if action == "stop" else "ready"

            monkeypatch.setattr(server.control, "command", command)
            origin = f"http://127.0.0.1:{http.server_port}"
            assert request("/api/status", headers) == 200
            for action in ("start", "restart", "stop"):
                path = "/api/" + action
                assert request(path, headers) == 404
                assert request(path, headers, "POST") == 403
                assert request(path, {"Origin": origin}, "POST") == 403
                assert request(path, dict(headers, Origin=origin), "POST") == 200
            assert actions == ["start", "restart", "stop"]
            assert request("/",{}) == 200
            assert request("/api/settings",headers) == 200
            assert request("/api/settings",{}) == 403
            assert request("/api/home",dict(headers,Host="external.example")) == 403
            assert request("/api/home",dict(headers,Origin="https://external.example")) == 403
            assert request("/config.json",headers) == 404
        finally:
            http.shutdown()
            thread.join()


def test_poll_to_dashboard(local, monkeypatch):
    from subot_core import runner, subito

    url = "https://www.subito.it/annunci-italia/vendita/telefonia/"
    image = "https://images.subito.it/photos/test.jpg"
    raw = {"urn":"urn:ad:list:42", "subject":"Phone", "images":[{"urls":{"medium":image}}]}
    monkeypatch.setattr(subito, "fetch_page", lambda url: "")
    monkeypatch.setattr(subito, "extract_items", lambda body: [raw])
    with StateStore(server.STATE_PATH) as store:
        runner.run_queued_search(url, 1, 1, store, True)
        assert not server.snapshot()["polls"]
        runner.run_queued_search(url, 1, 1, store, False)
        result = server.snapshot()
        assert result["items"][0]["image"] == image
        assert result["items"][0]["status"] == "baseline"
        assert not result["polls"][search_key(url)]["failed"]
        assert result["series"][-1] == 1


def test_archive_counts_are_independent_of_chart_and_today(local):
    with StateStore(server.STATE_PATH) as store:
        for i in range(3):
            store.enqueue_listing({"id": f"subito:{i}"})
        store.mark_notified(store.claim_next().listing_id)
        store.claim_next()
        store.connection.execute("UPDATE listings SET created_at=1")
        result = server.snapshot()
        assert result["total"] == result["markets"]["subito"] == 3
        assert result["counts"] == {"notified": 1, "claimed": 1, "queued": 1}
        assert sum(result["series"]) == 0
        assert not server.snapshot({"today": "on"})["items"]
        pending = server.snapshot({"status": "pending"})["items"]
        assert sorted(row["status"] for row in pending) == ["claimed", "queued"]
        for status in result["counts"]:
            assert len(server.snapshot({"status": status})["items"]) == 1


def test_subito_cdn_preview_round_trip(local):
    from subot_core import subito

    base = "https://images.sbito.it/api/v1/sbt-ads-images-pro/images/ab/ab123"
    item = subito.parse_item({"urn": "urn:ad:list:42", "images": [{"cdnBaseUrl": base}]})
    with StateStore(server.STATE_PATH) as store:
        store.initialize_search("test", [item])
        assert server.snapshot()["items"][0]["image"] == base + "?rule=vertical-mini-card-2x-auto"
    for invalid in ("https://images.sbito.it.example.org/a", "http://images.sbito.it/a", None):
        assert image_fields({"images": [{"cdnBaseUrl": invalid}]}) == {}
