import { useState } from "react";
import { X } from "lucide-react";

export default function SettingsModal({ apiBase, apiKey, onSave, onClose }) {
  const [base, setBase] = useState(apiBase);
  const [key, setKey] = useState(apiKey);

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4">
      <div className="bg-ink-800 border border-ink-700 rounded-lg w-full max-w-md p-6">
        <div className="flex items-center justify-between mb-5">
          <h2 className="font-display text-lg text-paper-50">Connection settings</h2>
          <button type="button" onClick={onClose} className="text-slate-400 hover:text-paper-50">
            <X size={18} />
          </button>
        </div>

        <label className="block text-xs text-slate-400 mb-1">API base URL</label>
        <input
          value={base}
          onChange={(e) => setBase(e.target.value)}
          className="w-full bg-ink-900 border border-ink-700 rounded-md px-3 py-2 text-sm text-paper-50 mb-4 focus:outline-none focus:ring-1 focus:ring-seal"
          placeholder="http://localhost:8000"
        />

        <label className="block text-xs text-slate-400 mb-1">API key</label>
        <input
          value={key}
          onChange={(e) => setKey(e.target.value)}
          type="password"
          className="w-full bg-ink-900 border border-ink-700 rounded-md px-3 py-2 text-sm text-paper-50 mb-1 focus:outline-none focus:ring-1 focus:ring-seal"
          placeholder="Only needed if API_AUTH_KEY is set on the backend"
        />
        <p className="text-[11px] text-slate-500 mb-6">Stored in this browser only.</p>

        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm text-slate-400 hover:text-paper-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={() => {
              onSave(base.trim(), key.trim());
              onClose();
            }}
            className="px-4 py-2 text-sm bg-seal text-ink-900 rounded-md font-medium hover:bg-seal-light transition-colors"
          >
            Save
          </button>
        </div>
      </div>
    </div>
  );
}
