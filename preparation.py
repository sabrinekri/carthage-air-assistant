import sqlite3, sys
from contextlib import closing
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE))

BASE = RACINE / "data" / "carthage_air.sqlite"
POLITIQUE = RACINE / "data" / "politique_carthage_air.md"
CHROMA = RACINE / "chroma_db"
MODELE_EMB = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def _base_a_jour() -> bool:
    if not BASE.exists():
        return False
    try:
        with closing(sqlite3.connect(BASE)) as con:
            row = con.execute("SELECT valeur FROM meta WHERE cle='date_generation'").fetchone()
        return bool(row) and row[0] == date.today().isoformat()
    except Exception:
        return False


def preparer():
    """Génère la base du jour et l'index de la politique s'ils manquent."""
    if not _base_a_jour():
        from data.generer_base import generer
        generer()
    if not CHROMA.exists() or not any(CHROMA.iterdir()):
        from langchain_text_splitters import MarkdownHeaderTextSplitter
        from langchain_huggingface import HuggingFaceEmbeddings
        from langchain_chroma import Chroma
        texte = POLITIQUE.read_text(encoding="utf-8")
        # mêmes titres que dans ton indexer.py
        splitter = MarkdownHeaderTextSplitter(headers_to_split_on=[("#", "titre"), ("##", "section")])
        Chroma.from_documents(splitter.split_text(texte),
                              HuggingFaceEmbeddings(model_name=MODELE_EMB),
                              persist_directory=str(CHROMA))