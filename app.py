import os, sys, time
os.environ["TZ"] = "Africa/Tunis"            # « demain » = le lendemain en Tunisie
if hasattr(time, "tzset"):
    time.tzset()

import sqlite3
from contextlib import closing
from datetime import date
import streamlit as st

st.set_page_config(page_title="Carthage Air", page_icon="✈️")

try:                                          # clé Groq : Secrets de Streamlit Cloud
    if "GROQ_API_KEY" in st.secrets:
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
except Exception:
    pass                                      # en local : fichier .env


@st.cache_resource(show_spinner="Préparation de la base et de l'index (1re visite : quelques minutes)...")
def preparer_projet(jour: str):
    from preparation import preparer
    preparer()
    return True


preparer_projet(date.today().isoformat())

from agent import creer_agent, evenements     # importé après la préparation


@st.cache_resource
def get_agent(pid, jour):
    return creer_agent(pid)


@st.cache_data
def passagers(jour):
    with closing(sqlite3.connect("file:data/carthage_air.sqlite?mode=ro", uri=True)) as con:
        return {f"{i} {p} {n}": i for i, p, n in
                con.execute("SELECT id, prenom, nom FROM passagers ORDER BY id")}


EXEMPLES = ["Quels sont mes prochains vols ?",
            "Combien me coûte de partir le lendemain ?",
            "Quel est le poids maximum d'une valise en soute ?",
            "Quel temps fera-t-il à mon arrivée ?"]

jour = date.today().isoformat()

# --- barre latérale : contexte ---
with st.sidebar:
    liste = passagers(jour)
    choix = st.selectbox("Passager connecté", list(liste))
    pid = liste[choix]
    if st.session_state.get("pid") != pid:
        st.session_state.pid = pid
        st.session_state.messages = []
    for q in EXEMPLES:
        if st.button(q):
            st.session_state.en_attente = q

# --- historique ---
st.title("Assistant Carthage Air")
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# --- nouvelle question ---
question = st.chat_input("Posez votre question") or st.session_state.pop("en_attente", None)
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        reponse = ""
        with st.status("Raisonnement en cours...", expanded=True) as statut:
            try:
                for ev in evenements(get_agent(pid, jour), st.session_state.messages):
                    if ev[0] == "appel":
                        st.write(f"Outil : `{ev[1]}`")
                        st.json(ev[2])
                    elif ev[0] == "resultat":
                        st.code(ev[1][:400])
                    else:
                        reponse = ev[1]
            except Exception:
                reponse = "Je n'ai pas pu traiter la demande."
            statut.update(label="Raisonnement terminé", state="complete", expanded=False)
        st.markdown(reponse or "Je n'ai pas pu traiter la demande.")
    st.session_state.messages.append({"role": "assistant", "content": reponse})