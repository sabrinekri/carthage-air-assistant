from pathlib import Path
from langchain_text_splitters import MarkdownHeaderTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

MODELE_EMB = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

texte = Path("data/politique_carthage_air.md").read_text(encoding="utf-8")

# adapte ("##", ...) aux vrais titres du fichier .md
splitter = MarkdownHeaderTextSplitter(headers_to_split_on=[("#", "titre"), ("##", "section")])
chunks = splitter.split_text(texte)

emb = HuggingFaceEmbeddings(
    model_name=MODELE_EMB,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)
Chroma.from_documents(chunks, emb, persist_directory="chroma_db")
print(len(chunks), "sections indexées")