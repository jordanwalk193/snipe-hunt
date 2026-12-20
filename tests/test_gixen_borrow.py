"""A second bot on the same Gixen account borrows the first bot's session: it never
logs in (that would sign the other bot out), never writes the borrowed file, and
shows only the snipes on its own hunt."""
import json

import pytest
import requests

from snipehunt import config, db, gixen, jobs


def row(item_id, title, amount="5.05"):
    return (f'<a href="x?ViewItem&amp;item={item_id}">x</a><td colspan=2>{title} <i>(by '
            f'<a href="y">someseller</a>)</i> Time to end: 1 d, 2 h<br> Max bid: {amount} '
            f'Current bid: 1.00 Status (main): </td> <td>SCHEDULED</td>')


PAGE = ('<input name="logout">' + row("111111111111", "2023 Topps Chrome Jordan Walker #209 RC")
        + row("222222222222", "1909 T206 Somebody Else Piedmont")
        + row("333333333333", "1912 C46 Another Player Imperial"))


@pytest.fixture
def borrowed(tmp_path, monkeypatch):
    path = tmp_path / "other-bot-session.json"
    path.write_text(json.dumps({"sessionid": "made-up"}))
    monkeypatch.setitem(config._cache, "GIXEN_SESSION_FROM", str(path))
    return path


def fake_get(page, calls):
    def get(self, url, *a, **kw):
        calls.append(("GET", url, dict(self.cookies)))
        resp = requests.Response()
        resp.status_code, resp._content = 200, page.encode()
        return resp
    return get


def no_post(self, *a, **kw):
    raise AssertionError("a borrowing bot must never log in")


def test_borrowed_session_is_read_with_the_other_bots_cookie(borrowed, monkeypatch):
    calls = []
    monkeypatch.setattr(requests.Session, "get", fake_get(PAGE, calls))
    monkeypatch.setattr(requests.Session, "post", no_post)
    before = borrowed.read_text()
    con = db.connect()
    got = gixen.fetch(con)
    assert calls and calls[0][2] == {"sessionid": "made-up"}
    assert borrowed.read_text() == before
    assert not (config.STATE_DIR / gixen.SESSION_FILE).exists()
    assert [s["item_id"] for s in got] == ["111111111111"]   # only this hunt's snipe


def test_a_snipe_on_a_listing_this_bot_found_is_kept_whatever_the_title(borrowed, monkeypatch):
    monkeypatch.setattr(requests.Session, "get", fake_get(PAGE, []))
    con = db.connect()
    db.touch(con, "333333333333", "1912 C46 Another Player Imperial")
    assert [s["item_id"] for s in gixen.fetch(con)] == ["111111111111", "333333333333"]


def test_signed_out_borrowed_session_waits_for_the_other_bot(borrowed, monkeypatch):
    monkeypatch.setattr(requests.Session, "get", fake_get("<p>please sign in</p>", []))
    monkeypatch.setattr(requests.Session, "post", no_post)
    with pytest.raises(gixen.GixenError, match="other bot"):
        gixen.fetch(db.connect())


def test_borrowing_needs_no_gixen_password(borrowed, monkeypatch):
    assert not config.get("GIXEN_USER")
    assert gixen.account()
    monkeypatch.setattr(gixen, "snipes", lambda con: ([{"item_id": "1"}], None, 0))
    con = db.connect()
    assert jobs._gixen_list(con) == [{"item_id": "1"}]


def test_no_account_without_a_login_or_a_borrowed_session():
    assert not gixen.account()
    assert jobs._gixen_list(db.connect()) == []


def test_own_login_keeps_every_snipe(monkeypatch):
    """Without borrowing nothing changes: the account is this bot's own."""
    monkeypatch.setitem(config._cache, "GIXEN_USER", "someone")
    monkeypatch.setitem(config._cache, "GIXEN_PASS", "made-up")
    monkeypatch.setattr(requests.Session, "get", fake_get(PAGE, []))
    (config.ensure_state_dir() / gixen.SESSION_FILE).write_text(json.dumps({"sessionid": "x"}))
    assert len(gixen.fetch(db.connect())) == 3
