import json, re, sqlite3, urllib.parse, urllib.request
from contextlib import closing
from pathlib import Path
from langchain_core.tools import tool
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

BASE = Path(__file__).parent / "data" / "carthage_air.sqlite"
MODELE_EMB = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

_db_embeddings = HuggingFaceEmbeddings(
    model_name=MODELE_EMB,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)

_db = Chroma(
    persist_directory="chroma_db",
    embedding_function=_db_embeddings
)



def _con():
    return sqlite3.connect(f"file:{BASE}?mode=ro", uri=True)      # lecture seule


def _get(url):
    with urllib.request.urlopen(url, timeout=10) as r:            # délai de 10 s
        return json.load(r)


def _etiquette(d):
    """Transforme le titre de section en « section 1 (Familles tarifaires) »."""
    s = d.metadata.get("section", "?")
    m = re.match(r"\W*(\d+(?:\.\d+)?)\W*(.*)", s)
    return f"section {m.group(1)} ({m.group(2).strip()})" if m else f"section {s}"


# ---------- outils qui ne dépendent pas du passager ----------
@tool
def rechercher_politique(question: str) -> str:
    """Cherche dans la politique de Carthage Air (remboursement, retards, annulation,
    bagages, enregistrement...). À utiliser pour une règle. Cite la section.
    Ne sert pas à calculer le coût d'un changement de vol."""
    docs = _db.similarity_search(question, k=2)
    if not docs:
        return "Aucune section de la politique ne correspond."
    texte = "\n\n".join(f"[{_etiquette(d)}]\n{d.page_content[:700]}" for d in docs)
    return texte + "\n\nIMPORTANT : termine ta réponse en citant la section utilisée, par exemple « (section 5) »."


FRAIS = {"light": 80, "classic": 40, "flex": 0, "business": 0}


@tool
def calculer_cout_modification(famille: str, prix_paye: float, nouveau_prix: float,
                               vol_annule_par_compagnie: bool = False) -> str:
    """Calcule le coût exact d'un changement de vol : frais selon la famille tarifaire
    (Light, Classic, Flex, Business) + différence tarifaire si le nouveau vol est plus cher.
    Si le vol a été annulé par la compagnie, le changement est gratuit.
    Les règles de frais sont déjà intégrées : inutile de consulter la politique avant."""
    if vol_annule_par_compagnie:
        return "Vol annulé par la compagnie : changement gratuit (0 DT)."
    f = famille.strip().lower()
    if f not in FRAIS:
        return f"Famille inconnue : {famille}. Familles valides : Light, Classic, Flex, Business."
    diff = max(0, nouveau_prix - prix_paye)
    total = FRAIS[f] + diff
    return (f"Billet actuel payé {prix_paye:g} DT ; nouveau vol à {nouveau_prix:g} DT. "
            f"Frais de modification {famille} : {FRAIS[f]} DT ; différence tarifaire : "
            f"{diff:g} DT ; total à payer : {total:g} DT.")


@tool
def meteo_destination(ville: str, date_vol: str) -> str:
    """Météo prévue dans une ville à une date (AAAA-MM-JJ, 15 jours au plus) :
    températures min/max et risque de pluie."""
    try:
        g = _get("https://geocoding-api.open-meteo.com/v1/search?"
                 + urllib.parse.urlencode({"name": ville, "count": 1}))
        lieu = g["results"][0]
        m = _get("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({
            "latitude": lieu["latitude"], "longitude": lieu["longitude"], "timezone": "auto",
            "daily": "temperature_2m_min,temperature_2m_max,precipitation_probability_max",
            "start_date": date_vol, "end_date": date_vol}))
        d = m["daily"]
        return (f"{ville} le {date_vol} : {d['temperature_2m_min'][0]}°C à "
                f"{d['temperature_2m_max'][0]}°C, risque de pluie "
                f"{d['precipitation_probability_max'][0]} %.")
    except Exception:
        return "Météo indisponible pour le moment (service ou date non disponible)."


# ---------- outils liés au passager connecté ----------
def creer_outils(passager_id: str):

    @tool
    def consulter_mes_vols() -> str:
        """Liste les billets confirmés du passager connecté : vol, trajet, date,
        statut du vol, retard, famille, siège, prix payé."""
        try:
            with closing(_con()) as con:
                rows = con.execute("""
                    SELECT v.numero, o.ville, d.ville, v.date_depart, v.heure_depart,
                           v.statut, v.retard_minutes, b.famille, b.siege, b.prix_paye
                    FROM billets b JOIN vols v ON v.id = b.vol_id
                    JOIN aeroports o ON o.code = v.origine
                    JOIN aeroports d ON d.code = v.destination
                    WHERE b.passager_id = ? AND b.statut = 'confirmé'
                    ORDER BY v.date_depart, v.heure_depart""", (passager_id,)).fetchall()
        except Exception as e:
            return f"Erreur de base de données : {e}"
        if not rows:
            return "Aucun billet confirmé."

        def etat(st, r):
            e = f"vol {st}"
            if st == "annulé":
                e += " par la compagnie"
            if r:
                e += f" de {r} minutes"
            return e

        texte = "\n".join(
            f"{n} {o}→{d} le {dt} à {h}, {etat(st, r)}, {fam}, siège {s}, payé {p} DT"
            for n, o, d, dt, h, st, r, fam, s, p in rows)

        for r in rows:
            if r[5] == "annulé":
                texte += (f"\n\nIMPORTANT : le vol {r[0]} est annulé. Tu dois appeler "
                          f"rechercher_politique (annulation, réacheminement gratuit) ET "
                          f"rechercher_vols (vols de remplacement). Dans ta réponse, écris : "
                          f"« Votre vol {r[0]} est annulé par la compagnie : le changement "
                          f"est gratuit (section 4.1). »")
            if r[5] == "retardé":
                texte += (f"\n\nIMPORTANT : le vol {r[0]} est retardé. Tu dois appeler "
                          f"rechercher_politique (retard, droits du passager). Dans ta réponse, "
                          f"écris : « Votre vol {r[0]} est retardé de {r[6]} minutes. » puis "
                          f"les droits avec leur section.")
        return texte

    @tool
    def rechercher_vols(ville_depart: str, ville_arrivee: str, date_vol: str) -> str:
        """Cherche les vols entre deux villes à une date (AAAA-MM-JJ) : heure, statut,
        places restantes, prix Light/Classic/Flex. Un vol complet est signalé."""
        try:
            with closing(_con()) as con:
                rows = con.execute("""
                    SELECT v.numero, v.heure_depart, v.destination, v.statut,
                           v.places_restantes, v.prix_light, v.prix_classic, v.prix_flex
                    FROM vols v JOIN aeroports o ON o.code = v.origine
                                JOIN aeroports d ON d.code = v.destination
                    WHERE o.ville = ? COLLATE NOCASE AND d.ville = ? COLLATE NOCASE
                      AND v.date_depart = ?
                    ORDER BY v.heure_depart""",
                    (ville_depart, ville_arrivee, date_vol)).fetchall()
        except Exception as e:
            return f"Erreur de base de données : {e}"
        if not rows:
            return "Aucun vol trouvé pour ce trajet et cette date."
        texte = "\n".join(
            f"{n} {h} → {dest}, {st}, "
            + ("complet (0 place)" if pl == 0 else f"{pl} places")
            + f", Light {l} / Classic {c} / Flex {f} DT"
            for n, h, dest, st, pl, l, c, f in rows)
        if any(r[4] == 0 for r in rows):
            texte += ("\n\nIMPORTANT : cite aussi dans ta réponse le ou les vols complets "
                      "(heure et « complet »).")
        return texte

    return [rechercher_politique, consulter_mes_vols, rechercher_vols,
            meteo_destination, calculer_cout_modification]