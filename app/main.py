import os
import pathlib

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import store as store_mod
from app.main_support import DecisionIn, LoanRequestIn, now_iso
from app.store import make_store

BASE = pathlib.Path(__file__).parent
app = FastAPI(title="Makerspace equipment loan requests")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")
templates.env.globals["sf"] = {"expires": os.environ.get("SF_EXPIRES", ""), "env": os.environ.get("SF_ENV", "local")}
store = make_store()

ROLES = ("Member", "Approver")


def role_of(request: Request) -> str:
    role = request.cookies.get("role", "Member")
    return role if role in ROLES else "Member"


def _redirect(url: str = "/") -> RedirectResponse:
    return RedirectResponse(url, status_code=303)


@app.get("/healthz", response_class=PlainTextResponse)
def healthz():
    return "ok"


@app.post("/role")
def set_role(role: str = Form(...)):
    if role not in ROLES:
        raise HTTPException(400, "Unknown role")
    resp = _redirect()
    resp.set_cookie("role", role, samesite="lax", httponly=True)
    return resp


@app.get("/")
def index(request: Request, status: str | None = None):
    return templates.TemplateResponse(
        request, "index.html",
        {"requests": store_mod.list_requests(store, status), "role": role_of(request), "status": status})


def _validation_error(errors: list[str]) -> HTTPException:
    return HTTPException(422, "; ".join(errors))


@app.get("/requests/new")
def new_request(request: Request):
    return templates.TemplateResponse(request, "new.html", {"role": role_of(request), "errors": [], "form": {}})


@app.post("/requests")
def submit(request: Request, display_name: str = Form("", max_length=80), tool: str = Form("", max_length=120),
           start_date: str = Form("", max_length=10), end_date: str = Form("", max_length=10),
           reason: str = Form("", max_length=1000)):
    payload = LoanRequestIn(display_name, tool, start_date, end_date, reason)
    errors = payload.validate()
    if errors:
        return templates.TemplateResponse(request, "new.html",
                                          {"role": role_of(request), "errors": errors,
                                           "form": payload.model_dump()}, status_code=422)
    store_mod.create_request(store, payload.model_dump())
    return _redirect("/")


@app.get("/requests/{req_id}")
def detail(request: Request, req_id: str):
    req = store_mod.get_request(store, req_id)
    if not req:
        raise HTTPException(404, "Request not found")
    return templates.TemplateResponse(
        request, "detail.html",
        {"req": req, "history": store_mod.list_history(store, req_id), "role": role_of(request)})


@app.post("/requests/{req_id}/decision")
def decide(request: Request, req_id: str, decision: str = Form(...), note: str = Form("", max_length=1000)):
    if role_of(request) != "Approver":
        raise HTTPException(403, "Only approvers can decide")
    if decision not in ("approve", "reject"):
        raise HTTPException(400, "Unknown decision")
    payload = DecisionIn(decision=decision, note=note)
    if errors := payload.validate():
        raise _validation_error(errors)
    try:
        store_mod.decide(store, req_id, decision, payload.note, role="Approver")
    except store_mod.DecisionError as exc:
        code = {"not_found": 404, "already_decided": 409}.get(str(exc), 400)
        raise HTTPException(code, "Cannot record the decision")
    return _redirect(f"/requests/{req_id}")
