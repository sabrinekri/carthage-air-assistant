import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const CARTES = [
  { ico: "🎫", titre: "Mes vols", texte: "Consulter mes billets et mes prochains départs.",
    q: "Quels sont mes prochains vols ?" },
  { ico: "🔄", titre: "Changer de vol", texte: "Calculer le coût exact d'un changement.",
    q: "Combien me coûte de partir le lendemain ?" },
  { ico: "🧳", titre: "Règles et bagages", texte: "Frais, remboursement, retards, bagages.",
    q: "Quel est le poids maximum d'une valise en soute ?" },
  { ico: "⛅", titre: "Météo à destination", texte: "Prévisions à mon arrivée.",
    q: "Quel temps fera-t-il à mon arrivée ?" },
];

const QUESTIONS = [
  ...CARTES.map(c => c.q),
  "Mon billet est-il remboursable ?",
  "Mon vol est retardé, ai-je droit à quelque chose ?",
];

function Trace({ etapes, ouvert, enCours }) {
  const nb = etapes.filter(e => e[0] === "appel").length;
  return (
    <details className="trace" open={ouvert}>
      <summary>
        {enCours ? "Raisonnement en cours..." : `Raisonnement (${nb} outil${nb > 1 ? "s" : ""})`}
      </summary>
      {etapes.length === 0 && <div className="points"><span /><span /><span /></div>}
      {etapes.map((ev, i) =>
        ev[0] === "appel" ? (
          <div className="etape" key={i}>
            <span className="pill">{ev[1]}</span>
            <code>{JSON.stringify(ev[2])}</code>
          </div>
        ) : (
          <pre className="resultat" key={i}>{String(ev[1]).slice(0, 400)}</pre>
        )
      )}
    </details>
  );
}

export default function Chat({ pid, setPid, retour, questionInitiale }) {
  const [passagers, setPassagers] = useState([]);
  const [messages, setMessages] = useState([]);      // {role, content, trace?}
  const [traceLive, setTraceLive] = useState([]);
  const [saisie, setSaisie] = useState("");
  const [attente, setAttente] = useState(false);
  const [menu, setMenu] = useState(window.innerWidth > 800);
  const [sombre, setSombre] = useState(false);
  const fin = useRef(null);
  const zone = useRef(null);

  useEffect(() => {
    fetch(`${API}/passagers`).then(r => r.json()).then(setPassagers);
  }, []);

    const demarre = useRef(false);
  useEffect(() => {
    if (questionInitiale && !demarre.current) {
      demarre.current = true;
      envoyer(questionInitiale);
    }
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = sombre ? "sombre" : "clair";
  }, [sombre]);

  useEffect(() => {
    fin.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, traceLive]);

  useEffect(() => {                                  // zone de saisie qui grandit
    const el = zone.current;
    if (el) {
      el.style.height = "auto";
      el.style.height = Math.min(el.scrollHeight, 180) + "px";
    }
  }, [saisie]);

  const courant = passagers.find(p => p.id === pid);
  const mots = courant ? courant.nom.split(" ") : [];
  const prenom = mots[1] ?? "";
  const initiales = ((mots[1] ?? "")[0] ?? "") + ((mots[2] ?? "")[0] ?? "");

  function nouvelle() {
    setMessages([]); setTraceLive([]);
  }

  function changerPassager(id) {
    setPid(id); nouvelle();
  }

  async function envoyer(texte) {
    if (!texte.trim() || attente) return;
    const historique = [...messages, { role: "user", content: texte }];
    setMessages(historique); setTraceLive([]); setSaisie(""); setAttente(true);

    const etapes = [];
    let reponse = "";
    try {
      const rep = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          passager: pid,
          // on n'envoie que role et content (pas la trace)
          messages: historique.map(({ role, content }) => ({ role, content })),
        }),
      });
      const lecteur = rep.body.getReader();
      const decodeur = new TextDecoder();
      let reste = "";
      while (true) {
        const { done, value } = await lecteur.read();
        if (done) break;
        reste += decodeur.decode(value, { stream: true });
        const blocs = reste.split("\n\n");
        reste = blocs.pop();
        for (const b of blocs) {
          const ev = JSON.parse(b.replace("data: ", ""));
          if (ev[0] === "reponse") {
            reponse = ev[1];
          } else {
            etapes.push(ev);
            setTraceLive([...etapes]);
          }
        }
      }
    } catch {
      reponse = "Service indisponible.";
    }
    setMessages(m => [...m, {
      role: "assistant",
      content: reponse || "Je n'ai pas pu traiter la demande.",
      trace: etapes,
    }]);
    setTraceLive([]);
    setAttente(false);
  }

  function touche(e) {
    if (e.key === "Enter" && !e.shiftKey) {          // Entrée = envoyer, Maj+Entrée = ligne
      e.preventDefault();
      envoyer(saisie);
    }
  }

  const vide = messages.length === 0 && !attente;

  return (
    <div className={`shell ${menu ? "" : "ferme"}`}>
      {/* ---------- barre latérale ---------- */}
      <aside className="sidebar">
        <div className="logo">
          <div className="logo-badge">✈</div>
          <div>Carthage Air<small>Assistant client</small></div>
        </div>

        <button className="btn-nouveau" onClick={nouvelle}>+ Nouvelle conversation</button>

        <div className="titre-liste">Questions types</div>
        <div className="liste">
          {QUESTIONS.map(q => (
            <button key={q} className="recente" onClick={() => envoyer(q)}>
              <span>💬</span><span>{q}</span>
            </button>
          ))}
        </div>

        <div className="profil">
          <div className="avatar">{initiales}</div>
          <select value={pid} onChange={e => changerPassager(e.target.value)}>
            {passagers.map(p => <option key={p.id} value={p.id}>{p.nom}</option>)}
          </select>
        </div>
      </aside>

      {/* ---------- zone principale ---------- */}
      <section className="main">
        <header className="barre">
          <button className="icone" onClick={() => setMenu(!menu)} title="Menu">☰</button>
                    <button className="icone" onClick={() => setMenu(!menu)} title="Menu">☰</button>
          <button className="icone" onClick={retour} title="Accueil">🏠</button>
          <div className="titre">
            Assistant Carthage Air <span className="etat">● En ligne</span>
          </div>
          <button className="icone" onClick={nouvelle} title="Nouvelle conversation">＋</button>
          <button className="icone" onClick={() => setSombre(!sombre)} title="Thème">
            {sombre ? "☀️" : "🌙"}
          </button>
        </header>

        <div className="zone">
          {vide ? (
            <div className="accueil">
              <div className="orbe" />
              <h1>Bonjour, <span>{prenom}</span></h1>
              <h1>Comment puis-je vous aider ?</h1>
              <p>Vos vols, les règles de la compagnie, la météo ou le coût d'un changement.</p>
              <div className="cartes">
                {CARTES.map(c => (
                  <button key={c.titre} className="carte" onClick={() => envoyer(c.q)}>
                    <div className="ico">{c.ico}</div>
                    <div><b>{c.titre}</b><small>{c.texte}</small></div>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="fil">
              {messages.map((m, i) =>
                m.role === "user" ? (
                  <div key={i} className="ligne user">
                    <div className="bulle">{m.content}</div>
                  </div>
                ) : (
                  <div key={i} className="ligne assistant">
                    <div className="mini-orbe" />
                    <div className="colonne">
                      {m.trace?.length > 0 && <Trace etapes={m.trace} ouvert={false} />}
                      <div className="bulle"><ReactMarkdown>{m.content}</ReactMarkdown></div>
                      <button className="copier"
                              onClick={() => navigator.clipboard.writeText(m.content)}>
                        Copier
                      </button>
                    </div>
                  </div>
                )
              )}
              {attente && (
                <div className="ligne assistant">
                  <div className="mini-orbe" />
                  <div className="colonne">
                    <Trace etapes={traceLive} ouvert={true} enCours />
                  </div>
                </div>
              )}
            </div>
          )}
          <div ref={fin} />
        </div>

        <footer className="saisie">
          <form onSubmit={e => { e.preventDefault(); envoyer(saisie); }}>
            <textarea ref={zone} rows={1} value={saisie} onKeyDown={touche}
                      onChange={e => setSaisie(e.target.value)}
                      placeholder="Posez votre question..." />
            <button className="envoyer" disabled={attente || !saisie.trim()}>➤</button>
          </form>
          <div className="aide">Entrée pour envoyer · Maj+Entrée pour une nouvelle ligne</div>
        </footer>
      </section>
    </div>
  );
}