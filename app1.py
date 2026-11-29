import sqlite3
from contextlib import closing
import streamlit as st
from agent import creer_agent, evenements

st.set_page_config(page_title="Carthage Air", page_icon="✈️")


@st.cache_resource
def get_agent(pid):
    return creer_agent(pid)


@st.cache_data
def passagers():
    with closing(sqlite3.connect("file:data/carthage_air.sqlite?mode=ro", uri=True)) as con:
        return {f"{i} {p} {n}": i for i, p, n in
                con.execute("SELECT id, prenom, nom FROM passagers ORDER BY id")}


EXEMPLES = ["Quels sont mes prochains vols ?",
            "Combien me coûte de partir le lendemain ?",
            "Quel est le poids maximum d'une valise en soute ?",
            "Quel temps fera-t-il à mon arrivée ?"]

# --- barre latérale : contexte ---
with st.sidebar:
    liste = passagers()
    choix = st.selectbox("Passager connecté", list(liste))
    pid = liste[choix]
    if st.session_state.get("pid") != pid:          # changement de passager = nouvelle conversation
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
                for ev in evenements(get_agent(pid), st.session_state.messages):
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
        st.markdown(reponse)
    st.session_state.messages.append({"role": "assistant", "content": reponse})