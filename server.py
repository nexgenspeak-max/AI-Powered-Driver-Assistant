"""Token server + static web client for the Huế guide.

    uv run python server.py            # http://127.0.0.1:8790

GET /api/token?tour=lang_tu_duc&lang=vi&identity=visitor
    -> {"url", "token", "room"}; creates room hue-<tour>-<id> with {"tour","lang"} metadata and
       dispatches the "hue-guide" agent into it.
"""
from __future__ import annotations

import json
import os
import secrets
from pathlib import Path

from aiohttp import web
from dotenv import load_dotenv
from livekit import api

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
TOURS = {p.stem for p in (ROOT / "data" / "tour").glob("*.json")}
DIST = ROOT / "web" / "dist"


async def token(request: web.Request) -> web.Response:
    tour = request.query.get("tour", "lang_tu_duc")
    lang = request.query.get("lang", "vi")
    identity = request.query.get("identity", "visitor")[:40] or "visitor"
    if tour not in TOURS or lang not in ("vi", "en", "multi"):
        raise web.HTTPBadRequest(text="unknown tour or lang")
    room = request.query.get("room") or f"hue-{tour}-{secrets.token_hex(3)}"
    if not room.startswith("hue-"):
        raise web.HTTPBadRequest(text="room must start with hue-")
    # listen=<identity>: the participant whose microphone Hương answers (the AI tourist when
    # recording the demo; empty = whoever joins first, i.e. the app user).
    listen = request.query.get("listen", "")[:40]
    async with api.LiveKitAPI() as lk:
        existing = (await lk.room.list_rooms(api.ListRoomsRequest(names=[room]))).rooms
        if existing:  # second participant (app viewer + AI tourist) joins the same room
            return web.json_response({"url": os.environ["LIVEKIT_URL"], "room": room,
                                      "token": _token(identity, room)})
        await lk.room.create_room(api.CreateRoomRequest(
            name=room, metadata=json.dumps({"tour": tour, "lang": lang, "listen": listen}), empty_timeout=120,
            # The room exists before anyone joins, so the token's room_config is ignored:
            # the agent must be dispatched here.
            agents=[api.RoomAgentDispatch(agent_name="hue-guide")],
        ))
    return web.json_response({"url": os.environ["LIVEKIT_URL"], "token": _token(identity, room), "room": room})


def _token(identity: str, room: str) -> str:
    return (
        api.AccessToken()
        .with_identity(identity)
        .with_name(identity)
        .with_grants(api.VideoGrants(room_join=True, room=room))
        .to_jwt()
    )


async def tours(_: web.Request) -> web.Response:
    out = []
    for tid in sorted(TOURS):
        d = json.loads((ROOT / "data" / "tour" / f"{tid}.json").read_text(encoding="utf-8"))
        out.append({"id": tid, "title": d["title"],
                    "stops": [{"id": s["id"], "title": s["title"]} for s in d["stops"]]})
    return web.json_response(out)


async def index(_: web.Request) -> web.StreamResponse:
    return web.FileResponse(DIST / "index.html")


def make_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/api/token", token)
    app.router.add_get("/api/tours", tours)
    if (ROOT / "data" / "photos").exists():
        app.router.add_static("/photos/", ROOT / "data" / "photos")
    if DIST.exists():
        app.router.add_get("/", index)
        app.router.add_static("/", DIST)
    return app


if __name__ == "__main__":
    web.run_app(make_app(), host="127.0.0.1", port=int(os.getenv("PORT", "8790")))
