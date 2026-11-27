import { Fragment, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import "./App.css";

const API = "http://localhost:8000";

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

function Trace({ etapes, enCours }) {
  return (
    <div className="ligne assistant">
      <div className="mini-orbe" />
      <details className="trace" open={enCours}>
        <summary>{enCours ? "Raisonnement en cours..." : "Raisonnement"}</summary>
        {etapes.length === 0 && (
          <div className="points"><span /><span /><span /></div>
        )}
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
    </div>
  );
}

export default function App() {
  const [passagers, setPassagers] = useState([]);
  const [pid, setPid] = useState("P1001");
  const [messages, setMessages] = useState([]);
  const [trace, setTrace] = useState([]);
  const [saisie, setSaisie] = useState("");
  const [attente, setAttente] = useState(false);
  const fin = useRef(null);

  useEffect(() => {
    fetch(`${API}/passagers`).then(r => r.json()).then(setPassagers);
  }, []);

  useEffect(() => {
    fin.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, trace]);

  const courant = passagers.find(p => p.id === pid);
  const mots = courant ? courant.nom.split(" ") : [];     // ["P1001", "Amine", "Trabelsi"]
  const prenom = mots[1] ?? "";
  const initiales = ((mots[1] ?? "")[0] ?? "") + ((mots[2] ?? "")[0] ?? "");

  function nouvelle() {
    setMessages([]); setTrace([]);
  }

  function changerPassager(id) {            // nouveau passager = nouvelle conversation
    setPid(id); nouvelle();
  }

  async function envoyer(texte) {
    if (!texte.trim() || attente) return;
    const historique = [...messages, { role: "user", content: texte }];
    setMessages(historique); setTrace([]); setSaisie(""); setAttente(true);

    try {
      const rep = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ passager: pid, messages: historique }),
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
            setMessages(m => [...m, { role: "assistant", content: ev[1] }]);
          } else {
            setTrace(t => [...t, ev]);
          }
        }
      }
    } catch {
      setMessages(m => [...m, { role: "assistant", content: "Service indisponible." }]);
    }
    setAttente(false);
  }

  const traceAvant = i =>
    i === messages.length - 1 && messages[i].role === "assistant" && trace.length > 0;

  return (
    <div className="shell">
      {/* ---------- barre latérale ---------- */}
      <aside className="sidebar verre">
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
      <main className="main verre">
        <div className="barre">
          <span className="modele">✨ Assistant IA · Groq</span>
          <span className="etat">● En ligne</span>
        </div>

        <div className="zone">
          {messages.length === 0 && !attente ? (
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
              {messages.map((m, i) => (
                <Fragment key={i}>
                  {traceAvant(i) && <Trace etapes={trace} enCours={false} />}
                  <div className={`ligne ${m.role}`}>
                    {m.role === "assistant" && <div className="mini-orbe" />}
                    <div className="bulle"><ReactMarkdown>{m.content}</ReactMarkdown></div>
                  </div>
                </Fragment>
              ))}
              {attente && <Trace etapes={trace} enCours={true} />}
            </div>
          )}
          <div ref={fin} />
        </div>

        <div className="saisie">
          <form onSubmit={e => { e.preventDefault(); envoyer(saisie); }}>
            <input value={saisie} onChange={e => setSaisie(e.target.value)}
                   placeholder="Posez votre question..." />
            <button className="envoyer" disabled={attente}>➤</button>
          </form>
        </div>
      </main>
    </div>
  );
}