import { useState } from "react";
import Accueil from "./Accueil";
import Chat from "./Chat";

export default function App() {
  const [page, setPage] = useState("accueil");
  const [pid, setPid] = useState("P1001");
  const [question, setQuestion] = useState(null);

  function ouvrir(q = null) {
    setQuestion(q);
    setPage("chat");
  }

  if (page === "accueil") {
    return <Accueil pid={pid} setPid={setPid} ouvrir={ouvrir} />;
  }
  return (
    <Chat
      key={question ?? "libre"}
      pid={pid}
      setPid={setPid}
      questionInitiale={question}
      retour={() => setPage("accueil")}
    />
  );
}