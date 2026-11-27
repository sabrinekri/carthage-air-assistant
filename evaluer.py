import json, os, re, sys, time
from agent import creer_agent, evenements, MODELE

N = int(os.environ.get("N", "3"))            # nombre de passages par scénario


def norm(t):
    """Neutralise la typographie : espaces insécables, **gras**, [crochets], 08 h 40."""
    t = t.replace("\u202f", " ").replace("\u00a0", " ").replace("\u2011", "-")
    t = t.replace("*", "").replace("[", "").replace("]", "")
    t = re.sub(r"(\d{1,2})\s*h\s*(\d{2})", r"\1:\2", t)
    return re.sub(r"\s+", " ", t).lower()


# sections acceptées quand plusieurs sont justes (remboursement : sections 1 et 3)
ALT = {"T04": {"section 1": ["section 1", "section 3"]},
       "T10": {"section 1": ["section 1", "section 3"]}}

scenarios = json.load(open("scenarios_test.json", encoding="utf-8"))["scenarios"]
if len(sys.argv) > 1:                                   # ex : uv run evaluer.py T06 T07
    scenarios = [s for s in scenarios if s["id"] in sys.argv[1:]]


def lancer(question, passager, essais=3):
    erreur = None
    for i in range(essais):
        outils, reponse = [], ""
        try:
            ag = creer_agent(passager)
            q = [{"role": "user", "content": question}]
            for ev in evenements(ag, q):
                if ev[0] == "appel":
                    outils.append(ev[1])
                elif ev[0] == "reponse":
                    reponse = ev[1]
            return outils, reponse, None
        except Exception as e:
            erreur = f"{type(e).__name__}: {str(e)[:250]}"
            time.sleep(25 * (i + 1))
    return outils, reponse, erreur


print(f"Modèle utilisé : {MODELE} | {N} passage(s) par scénario\n")
resume, journal, total = [], [], 0.0
for s in scenarios:
    victoires, details = 0, []
    for _ in range(N):
        outils, reponse, erreur = lancer(s["question"], s["passager"] or "P1001")
        attendus = s["outils_attendus"]
        oublies = [o for o in attendus if o not in outils]
        en_trop = [o for o in set(outils) if o not in attendus]
        mots = [e for e in s["elements_attendus"] if not e.startswith("J+")]
        absents = [e for e in mots
                   if not any(norm(a) in norm(reponse)
                              for a in ALT.get(s["id"], {}).get(e, [e]))]
        interdits = [e for e in s["elements_interdits"] if norm(e) in norm(reponse)]
        ok = not (erreur or oublies or en_trop or absents or interdits)
        victoires += ok
        if not ok:
            details.append(f"erreur={erreur} oubliés={oublies} en trop={en_trop} "
                           f"absents={absents} interdits={interdits}")
            journal.append(f"{s['id']} | outils={outils}\n{reponse}\n")
            print(f"   {s['id']} Réponse : {reponse[:500]}")
        time.sleep(10)
    total += victoires / N
    ligne = f"{s['id']} {victoires}/{N}"
    if details:
        ligne += " | " + " || ".join(sorted(set(details)))
    resume.append(ligne)
    print(ligne)

print(f"\n=== RESUME (modèle {MODELE}, {N} passage(s)) ===")
print("\n".join(resume))
open("resultats.txt", "w", encoding="utf-8").write(f"Modèle : {MODELE}\n" + "\n".join(resume))
open("reponses.txt", "w", encoding="utf-8").write("\n".join(journal))
print(f"\nScore moyen : {total:.1f}/{len(scenarios)} (objectif : 10, dont T05, T10, T11)")