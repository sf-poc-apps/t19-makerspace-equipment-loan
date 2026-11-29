import itertools

from fastapi.testclient import TestClient

from app.main import app, store
from app import store as store_mod

_seq = itertools.count(1)


def client(role="Member"):
    c = TestClient(app)
    c.cookies.set("role", role)
    return c


def submit(**overrides):
    data = {"display_name": "Ana", "tool": f"Belt sander {next(_seq)}", "start_date": "2026-12-01",
            "end_date": "2026-12-05", "reason": "Sand a cabinet"}
    data.update(overrides)
    return data


def create(**overrides):
    r = client().post("/requests", data=submit(**overrides), follow_redirects=False)
    return r


def latest():
    return store_mod.list_requests(store)[0]


def test_health():
    assert client().get("/healthz").status_code == 200


def test_banner_on_every_page():
    c = client()
    create()
    req = latest()
    for path in ("/", "/requests/new", f"/requests/{req['id']}"):
        assert "sf-banner.js" in c.get(path).text


def test_valid_submission_creates_pending_request_and_history():
    create()
    req = latest()
    assert req["status"] == "Pending"
    assert req["display_name"] == "Ana"
    assert req["tool"].startswith("Belt sander")
    assert req["start_date"] == "2026-12-01"
    assert req["end_date"] == "2026-12-05"
    assert req["reason"] == "Sand a cabinet"
    history = store_mod.list_history(store, req["id"])
    assert len(history) == 1
    assert history[0]["status"] == "Pending"
    assert history[0]["role"] == "Member"
    assert history[0]["note"] == ""


def test_missing_fields_rejected_nothing_saved():
    before = len(store_mod.list_requests(store))
    for field in ("display_name", "tool", "start_date", "end_date", "reason"):
        data = {k: v for k, v in submit().items() if k != field}
        r = client().post("/requests", data=data)
        assert r.status_code == 422, field
    assert len(store_mod.list_requests(store)) == before


def test_end_date_before_start_rejected():
    before = len(store_mod.list_requests(store))
    r = client().post("/requests", data=submit(end_date="2026-11-30"))
    assert r.status_code == 422
    assert len(store_mod.list_requests(store)) == before


def test_approver_can_approve_and_reject_with_note():
    for decision, status in (("approve", "Approved"), ("reject", "Rejected")):
        create(tool="Tool " + decision)
        req = [r for r in store_mod.list_requests(store) if r["tool"] == "Tool " + decision][0]
        r = client("Approver").post(f"/requests/{req['id']}/decision",
                                    data={"decision": decision, "note": "Fine by me"}, follow_redirects=False)
        assert r.status_code == 303
        req = store_mod.get_request(store, req["id"])
        assert req["status"] == status
        history = store_mod.list_history(store, req["id"])
        assert len(history) == 2
        assert history[1]["status"] == status
        assert history[1]["role"] == "Approver"
        assert history[1]["note"] == "Fine by me"
        assert history[1]["timestamp"] >= history[0]["timestamp"]


def test_decision_with_empty_note_rejected():
    create()
    req = latest()
    r = client("Approver").post(f"/requests/{req['id']}/decision", data={"decision": "approve", "note": ""})
    assert r.status_code == 422
    assert store_mod.get_request(store, req["id"])["status"] == "Pending"


def test_member_decision_returns_403():
    create()
    req = latest()
    r = client("Member").post(f"/requests/{req['id']}/decision", data={"decision": "approve", "note": "x"})
    assert r.status_code == 403
    assert store_mod.get_request(store, req["id"])["status"] == "Pending"


def test_deciding_already_decided_request_refused():
    create()
    req = latest()
    c = client("Approver")
    c.post(f"/requests/{req['id']}/decision", data={"decision": "approve", "note": "first"})
    r = c.post(f"/requests/{req['id']}/decision", data={"decision": "reject", "note": "second"})
    assert r.status_code == 409
    assert store_mod.get_request(store, req["id"])["status"] == "Approved"


def test_unknown_decision_value_and_unknown_request():
    create()
    req = latest()
    r = client("Approver").post(f"/requests/{req['id']}/decision", data={"decision": "maybe", "note": "x"})
    assert r.status_code == 400
    r = client("Approver").post("/requests/does-not-exist/decision", data={"decision": "approve", "note": "x"})
    assert r.status_code == 404
    assert client().get("/requests/does-not-exist").status_code == 404


def test_list_renders_status_and_detail_renders_history():
    create(tool="Belt sander special")
    req = [r for r in store_mod.list_requests(store) if r["tool"] == "Belt sander special"][0]
    page = client().get("/").text
    assert "Belt sander special" in page
    assert "Ana" in page
    assert "Pending" in page
    client("Approver").post(f"/requests/{req['id']}/decision", data={"decision": "approve", "note": "OK gear"})
    page = client().get(f"/requests/{req['id']}").text
    assert "Approved" in page
    assert "OK gear" in page
    assert "Approver" in page
    assert "Pending" in page


def test_member_sees_no_decision_controls_on_decided_request():
    create()
    req = latest()
    client("Approver").post(f"/requests/{req['id']}/decision", data={"decision": "reject", "note": "no"})
    for role in ("Member", "Approver"):
        page = client(role).get(f"/requests/{req['id']}").text
        assert "/decision" not in page
    page = client("Approver").get(f"/requests/{req['id']}").text
    assert "Decision" not in page


def test_role_switcher_sets_cookie_and_persists():
    c = TestClient(app)
    r = c.post("/role", data={"role": "Approver"}, follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["set-cookie"].split(";")[0] == "role=Approver"
    assert 'value="Approver"' in c.get("/").text
    assert client().get("/").text.count('value="Member" selected')


def test_role_cookie_defaults_to_member_and_invalid_role_rejected():
    c = TestClient(app)
    assert 'value="Member" selected' in c.get("/").text
    assert TestClient(app).post("/role", data={"role": "Admin"}).status_code == 400


FOOTER_TEXT = "Built by the software factory POC"


def test_footer_on_index_page():
    r = client().get("/")
    assert r.status_code == 200
    assert FOOTER_TEXT in r.text
    assert r.text.count(FOOTER_TEXT) == 1


def test_footer_on_new_form_and_detail_pages():
    create()
    req = latest()
    for path in ("/requests/new", f"/requests/{req['id']}"):
        page = client().get(path).text
        assert FOOTER_TEXT in page
        assert page.count(FOOTER_TEXT) == 1


def test_footer_on_form_error_rerender():
    r = client().post("/requests", data=submit(tool=""))
    assert r.status_code == 422
    assert FOOTER_TEXT in r.text
    assert r.text.count(FOOTER_TEXT) == 1


def test_footer_is_static_and_banner_unchanged():
    create()
    req = latest()
    page = client().get(f"/requests/{req['id']}").text
    assert '<footer class="site-footer">Built by the software factory POC</footer>' in page
    assert "sf-banner.js" in page
