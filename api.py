import json, sqlite3
from contextlib import closing
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from agent import creer_agent, evenements

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])


def _passagers():
    with closing(sqlite3.connect("file:data/carthage_air.sqlite?mode=ro", uri=True)) as con:
        return con.execute("SELECT id, prenom, nom FROM passagers ORDER BY id").fetchall()


_agents = {}


def get_agent(pid):                       # un agent par passager, créé une seule fois
    if pid not in _agents:
        _agents[pid] = creer_agent(pid)
    return _agents[pid]


class Requete(BaseModel):
    passager: str
    messages: list[dict]


@app.get("/")
def accueil():
    return {"statut": "API Carthage Air en ligne", "docs": "/docs"}


@app.get("/passagers")
def passagers():
    return [{"id": i, "nom": f"{i} {p} {n}"} for i, p, n in _passagers()]


@app.post("/chat")
def chat(req: Requete):
    if req.passager not in {i for i, _, _ in _passagers()}:
        raise HTTPException(404, "Passager inconnu")

    def flux():
        try:
            for ev in evenements(get_agent(req.passager), req.messages):
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        except Exception:
            yield 'data: ["reponse", "Je n\'ai pas pu traiter la demande."]\n\n'
    return StreamingResponse(flux(), media_type="text/event-stream")