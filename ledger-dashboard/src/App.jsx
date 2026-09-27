import { useState } from "react";
import Sidebar from "./components/Sidebar.jsx";
import SettingsModal from "./components/SettingsModal.jsx";
import TransformPage from "./pages/TransformPage.jsx";
import AuditPage from "./pages/AuditPage.jsx";
import SystemPage from "./pages/SystemPage.jsx";
import { useLocalStorage } from "./lib/useLocalStorage.js";

export default function App() {
  const [view, setView] = useState("transform");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [apiBase, setApiBase] = useLocalStorage("ledger.apiBase", "http://localhost:8000");
  const [apiKey, setApiKey] = useLocalStorage("ledger.apiKey", "");
  const [lastAuditId, setLastAuditId] = useState("");

  const apiCtx = { apiBase, apiKey };

  return (
    <div className="flex h-full">
      <Sidebar view={view} onNavigate={setView} onOpenSettings={() => setSettingsOpen(true)} />
      <main className="flex-1 overflow-y-auto">
        {view === "transform" && (
          <TransformPage apiCtx={apiCtx} onResult={(r) => setLastAuditId(r.audit_id)} />
        )}
        {view === "audit" && <AuditPage apiCtx={apiCtx} initialAuditId={lastAuditId} />}
        {view === "system" && <SystemPage apiCtx={apiCtx} />}
      </main>
      {settingsOpen && (
        <SettingsModal
          apiBase={apiBase}
          apiKey={apiKey}
          onSave={(b, k) => {
            setApiBase(b);
            setApiKey(k);
          }}
          onClose={() => setSettingsOpen(false)}
        />
      )}
    </div>
  );
}
