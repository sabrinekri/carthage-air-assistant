import { useEffect, useState } from "react";
import "./Accueil.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const FONCTIONS = [
  { ico: "🎫", titre: "Mes vols", source: "Base SQL",
    texte: "Vos billets confirmés, les vols disponibles, les places restantes et les prix." },
  { ico: "📘", titre: "Règles de la compagnie", source: "Document (RAG)",
    texte: "Remboursement, bagages, retards : la réponse cite la section de la politique." },
  { ico: "⛅", titre: "Météo à destination", source: "API Open-Meteo",
    texte: "Températures et risque de pluie prévus à votre arrivée, jusqu'à 15 jours." },
  { ico: "🧮", titre: "Coût d'un changement", source: "Calcul Python",
    texte: "Frais et différence tarifaire calculés par le code, jamais estimés." },
];

const ETAPES = [
  { n: "1", titre: "Vous posez votre question",
    texte: "En langage naturel, comme à un conseiller au guichet." },
  { n: "2", titre: "L'agent choisit un outil",
    texte: "Billets, politique, météo ou calcul : il décide où chercher." },
  { n: "3", titre: "Il lit le résultat et continue",
    texte: "Si une seule source ne suffit pas, il en enchaîne plusieurs." },
  { n: "4", titre: "Vous recevez la réponse",
    texte: "Avec la trace du raisonnement pour voir comment il y est arrivé." },
];

const EXEMPLES = [
  "Quels sont mes prochains vols ?",
  "Combien me coûte de partir le lendemain ?",
  "Mon billet est-il remboursable ?",
  "Quel est le poids maximum d'une valise en soute ?",
  "Quel temps fera-t-il à mon arrivée ?",
  "Mon vol est retardé, ai-je droit à quelque chose ?",
];

const STATS = [
  ["5", "outils en lecture seule"],
  ["4", "sources d'information"],
  ["12", "scénarios de test"],
  ["0", "donnée modifiée"],
];

export default function Accueil({ pid, setPid, ouvrir }) {
  const [passagers, setPassagers] = useState([]);
  const [horsLigne, setHorsLigne] = useState(false);

  useEffect(() => {
    fetch(`${API_URL}/api/passagers`)
      .then(r => r.json())
      .then(setPassagers)
      .catch(() => setHorsLigne(true));
  }, []);

  return (
    <div className="acc">
      {/* ---------- navigation ---------- */}
      <nav className="acc-nav">
        <div className="logo">
       <div className="logo-badge">
       <img src="/Logo-Carthage-Air.png" alt="Logo Carthage Air" />
       </div>
          <div>Carthage Air<small>Assistant client</small></div>
        </div>
        <div className="acc-liens">
          <a href="#fonctions">Fonctionnalités</a>
          <a href="#fonctionnement">Fonctionnement</a>
          <a href="#securite">Sécurité</a>
          <a href="#exemples">Exemples</a>
        </div>
        <button className="acc-btn petit" onClick={() => ouvrir()}>Ouvrir l'assistant</button>
      </nav>

      {/* ---------- bandeau principal ---------- */}
      <header className="acc-section acc-hero">
        <div>
          <span className="acc-badge">✨ Projet pédagogique · iTech University</span>
          <h1>Voyagez l'esprit tranquille avec l'assistant <span>Carthage Air</span></h1>
          <p className="acc-lead">
            Posez vos questions sur vos vols, les règles de la compagnie, la météo à
            destination ou le coût d'un changement. L'assistant cherche la bonne
            information, au bon endroit, et vous montre comment il l'a trouvée.
          </p>

          <div className="acc-choix">
            <label htmlFor="pass">Passager connecté</label>
            <select id="pass" value={pid} onChange={e => setPid(e.target.value)}>
              {passagers.length === 0 && <option>{horsLigne ? "API non démarrée" : "Chargement..."}</option>}
              {passagers.map(p => <option key={p.id} value={p.id}>{p.nom}</option>)}
            </select>
          </div>
          {horsLigne && (
            <p className="acc-alerte">
              L'API ne répond pas : lance <code>uv run python -m uvicorn api:app --port 8000</code>
            </p>
          )}

          <div className="acc-actions">
            <button className="acc-btn" onClick={() => ouvrir()}>Démarrer la conversation →</button>
            <a className="acc-btn vide" href="#fonctionnement">Comment ça marche</a>
          </div>
        </div>

        {/* aperçu d'une conversation */}
        <div className="acc-apercu" aria-hidden="true">
          <div className="ap-entete"><i /><i /><i /><span>Assistant Carthage Air</span></div>
          <div className="ap-corps">
            <div className="ap-user">Combien me coûte de partir le lendemain ?</div>
            <div className="ap-trace">
              <span>consulter_mes_vols</span>
              <span>rechercher_vols</span>
              <span>calculer_cout_modification</span>
            </div>
            <div className="ap-bot">
              Le vol du lendemain à 08:40 a de la place. Le changement vous coûterait
              <b> 205 DT</b> : 80 DT de frais pour un billet Light et 125 DT de différence de prix.
            </div>
          </div>
        </div>
      </header>

      {/* ---------- chiffres ---------- */}
      <section className="acc-section acc-stats">
        {STATS.map(([n, t]) => (
          <div key={t}><b>{n}</b><span>{t}</span></div>
        ))}
      </section>

      {/* ---------- fonctionnalités ---------- */}
      <section id="fonctions" className="acc-section">
        <h2>Quatre sources, un seul assistant</h2>
        <p className="acc-sous">Chaque question va chercher l'information là où elle se trouve.</p>
        <div className="acc-grille">
          {FONCTIONS.map(f => (
            <div className="acc-carte" key={f.titre}>
              <div className="acc-ico">{f.ico}</div>
              <small>{f.source}</small>
              <h3>{f.titre}</h3>
              <p>{f.texte}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ---------- fonctionnement ---------- */}
      <section id="fonctionnement" className="acc-section">
        <h2>Comment ça marche</h2>
        <p className="acc-sous">Un agent qui raisonne, choisit un outil, lit le résultat, puis recommence.</p>
        <div className="acc-grille">
          {ETAPES.map(e => (
            <div className="acc-etape" key={e.n}>
              <div className="acc-num">{e.n}</div>
              <h3>{e.titre}</h3>
              <p>{e.texte}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ---------- sécurité ---------- */}
      <section id="securite" className="acc-section">
        <div className="acc-secu">
          <div>
            <h2>Vos données restent les vôtres</h2>
            <p className="acc-sous">L'assistant informe et conseille, il ne modifie rien.</p>
          </div>
          <ul>
            <li>🔒 Le passager connecté est fixé par l'application, pas par l'IA.</li>
            <li>👁️ Base de données ouverte en lecture seule.</li>
            <li>🚫 Aucune information sur un autre passager.</li>
            <li>💬 Questions hors domaine : refus poli.</li>
          </ul>
        </div>
      </section>

      {/* ---------- exemples ---------- */}
      <section id="exemples" className="acc-section">
        <h2>Essayez une question</h2>
        <p className="acc-sous">Un clic ouvre le chat avec la question déjà posée.</p>
        <div className="acc-exemples">
          {EXEMPLES.map(q => (
            <button key={q} onClick={() => ouvrir(q)}>{q}</button>
          ))}
        </div>
      </section>

      <footer className="acc-pied">
        Carthage Air est une compagnie fictive créée pour un projet pédagogique (iTech University).
      </footer>
    </div>
  );
}