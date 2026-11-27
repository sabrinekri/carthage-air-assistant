import os
from datetime import date, timedelta
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from outils import creer_outils

load_dotenv()

# Modèle du test à 10/12. Pour comparer : $env:MODELE="openai/gpt-oss-120b"
MODELE = os.environ.get("MODELE", "openai/gpt-oss-20b")

PROMPT = """Tu es l'assistant client de Carthage Air. Réponds en français, brièvement.
Aujourd'hui : {date}. Demain : {demain}. Le passager connecté a l'identifiant {passager}.

Règles :
1. Ne demande JAMAIS au passager une information que tes outils peuvent trouver (trajet, date, famille, prix payé). Même si la question est vague (« partir plus tard demain », « mon vol », « mon arrivée »), commence par appeler consulter_mes_vols, puis agis. Ne pose aucune question avant d'avoir appelé un outil.
2. Pour chercher d'autres vols, utilise rechercher_vols (dates AAAA-MM-JJ, villes du billet). « Demain » = {demain}. « Le lendemain » = le jour suivant la date du billet. Pour chaque vol, indique l'heure, les places (ou « complet ») et le prix.
3. Pour une règle de remboursement, de bagages, de retard ou d'annulation, utilise rechercher_politique et termine par la source, par exemple « (section 1) ».
4. Météo : utilise meteo_destination avec la ville d'arrivée et la date du billet.
5. Coût d'un changement de vol : appelle consulter_mes_vols, rechercher_vols, puis calculer_cout_modification. N'appelle JAMAIS rechercher_politique pour ce calcul, l'outil connaît déjà les frais. Ne calcule rien toi-même. Dans la réponse, écris le numéro et l'heure du nouveau vol, son prix, puis les frais, la différence tarifaire et le total.
6. Vol annulé : cite le numéro du vol et dis qu'il est annulé, appelle rechercher_vols (même trajet, date du vol annulé) pour proposer des vols de remplacement, et précise que le changement est gratuit (section 4.1).
7. Vol retardé : cite le numéro du vol et la durée du retard en minutes (ex. « CT146, 130 min »), puis les droits avec leur section.
8. Ne réponds jamais sur un autre passager. Hors domaine : dis que ce n'est pas ton rôle.
9. Si l'information n'est ni dans les outils ni dans la politique, dis que tu ne sais pas.
10. Écris les heures au format HH:MM (ex. 08:40) et les prix en DT."""


def creer_agent(passager_id: str):
    llm = ChatGroq(model=MODELE, temperature=0)
    return create_agent(
        llm, creer_outils(passager_id),
        system_prompt=PROMPT.format(
            date=date.today().isoformat(),
            demain=(date.today() + timedelta(days=1)).isoformat(),
            passager=passager_id))


def evenements(agent, historique):
    """Génère les étapes une à une : ('appel', nom, args), ('resultat', texte), ('reponse', texte)."""
    flux = agent.stream({"messages": historique}, config={"recursion_limit": 12},
                        stream_mode="updates")
    for etape in flux:
        for noeud in etape.values():
            for msg in noeud["messages"]:
                if getattr(msg, "tool_calls", None):
                    for tc in msg.tool_calls:
                        yield ("appel", tc["name"], tc["args"])
                elif msg.type == "tool":
                    yield ("resultat", msg.content)
                elif msg.type == "ai" and msg.content:
                    yield ("reponse", msg.content)


if __name__ == "__main__":               # test rapide en terminal
    ag = creer_agent("P1002")
    q = [{"role": "user", "content": "Combien me coûte de partir le lendemain ?"}]
    for ev in evenements(ag, q):
        print(ev)