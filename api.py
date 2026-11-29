import os, sys, time
if hasattr(time, "tzset"):
    os.environ["TZ"] = "Africa/Tunis"
    time.tzset()

from contextlib import closing
from datetime import date
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from preparation import preparer

preparer()                                  # base du jour + index, avant d'importer l'agent
from agent import creer_agent, evenements

ORIGINES = [o.strip() for o in os.environ.get("ORIGINES", "http://localhost:5173").split(",")
            if o.strip()]

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=ORIGINES,
                   allow_methods=["*"], allow_headers=["*"])

_agents = {}
_verrou = threading.Lock()
_jour = date.today().isoformat()


def _assurer_jour():
    """Si le jour a changé : nouvelle base, nouveaux agents (la date est dans le prompt)."""
    global _jour
    aujourdhui = date.today().isoformat()
    if aujourdhui != _jour:
        with _verrou:
            if aujourdhui != _jour:
                preparer()
                _agents.clear()
                _jour = aujourdhui


def _passagers():
    with closing(sqlite3.connect("file:data/carthage_air.sqlite?mode=ro", uri=True)) as con:
        return con.execute("SELECT id, prenom, nom FROM passagers ORDER BY id").fetchall()


def get_agent(pid):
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
    _assurer_jour()
    if req.passager not in {i for i, _, _ in _passagers()}:
        raise HTTPException(404, "Passager inconnu")

    def flux():
        try:
            for ev in evenements(get_agent(req.passager), req.messages):
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        except Exception as e:
            texte = str(e).lower()
            if "429" in texte or "rate limit" in texte:
                msg = "Limite de requêtes Groq atteinte. Réessayez dans une minute."
            else:
                msg = "Je n'ai pas pu traiter la demande."
            yield f"data: {json.dumps(['reponse', msg], ensure_ascii=False)}\n\n"
    return StreamingResponse(flux(), media_type="text/event-stream")