import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./Base/tokens.css";
import "./Base/estudio.css";
import "./Base/intuitivo.css";
import "./Base/estilos-extraidos.css";
import App from "./App";

const raiz = document.getElementById("root");
if (raiz) {
  createRoot(raiz).render(
    <StrictMode>
      <App />
    </StrictMode>
  );
}
