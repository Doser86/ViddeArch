import { createRoot } from "react-dom/client";
import "@fontsource-variable/inter";
import "./theme.css";
import App from "./App";
import { esc } from "./esc";
window.addEventListener("keydown", esc, true);
createRoot(document.getElementById("root")!).render(<App />);
