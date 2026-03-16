import { useEffect, useMemo, useState } from "react";

import HistoryPanel from "./components/HistoryPanel";
import ResultCard from "./components/ResultCard";
import { checkHealth, clearHistory, getHistory, verifyText, verifyUpload } from "./lib/api";

const DEFAULT_TEXT =
  "Congratulations! You have been selected for a Google job. Salary 50 LPA. No interview needed. Just pay Rs 5000 registration fee.";

export default function App() {
  const [text, setText] = useState(DEFAULT_TEXT);
  const [selectedFile, setSelectedFile] = useState(null);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [health, setHealth] = useState(null);
  const [textLoading, setTextLoading] = useState(false);
  const [uploadLoading, setUploadLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState("");
  const [backendDown, setBackendDown] = useState(false);

  const healthStatus = useMemo(() => {
    if (!health) return { text: "Connecting to backend...", state: "loading" };
    const modelsReady = health.fake_news_model_available && health.claim_classifier_available;
    const extras = [];
    if (health.ner_available) extras.push("NER");
    if (health.similarity_available) extras.push("Similarity");
    if (health.evidence_api_configured) extras.push("NewsAPI");
    const extrasText = extras.length > 0 ? ` • ${extras.join(", ")}` : "";
    return {
      text: modelsReady ? `All systems operational${extrasText}` : "Models loading...",
      state: modelsReady ? "online" : "loading",
    };
  }, [health]);

  useEffect(() => {
    void boot();
  }, []);

  async function boot() {
    try {
      const [healthPayload, historyPayload] = await Promise.all([checkHealth(), getHistory(20)]);
      setHealth(healthPayload);
      setHistory(historyPayload);
      setBackendDown(false);
    } catch (err) {
      setBackendDown(true);
      setError(err.message || "Failed to connect to backend");
    }
  }

  async function handleVerifyText(event) {
    event.preventDefault();
    if (uploadLoading) {
      setError("Upload verification is in progress. Please wait.");
      return;
    }
    setError("");
    setTextLoading(true);
    try {
      const payload = await verifyText(text);
      setResult(payload);
      await refreshHistory();
    } catch (err) {
      setError(err.message || "Verification failed");
    } finally {
      setTextLoading(false);
    }
  }

  async function handleVerifyUpload(event) {
    event.preventDefault();
    if (textLoading) {
      setError("Text verification is in progress. Please wait.");
      return;
    }
    if (!selectedFile) {
      setError("Please choose an image file before upload verification.");
      return;
    }
    setError("");
    setUploadLoading(true);
    try {
      const payload = await verifyUpload(selectedFile);
      setResult(payload);
      await refreshHistory();
    } catch (err) {
      setError(err.message || "Upload verification failed");
    } finally {
      setUploadLoading(false);
    }
  }

  async function refreshHistory() {
    setHistoryLoading(true);
    try {
      const payload = await getHistory(20);
      setHistory(payload);
    } finally {
      setHistoryLoading(false);
    }
  }

  async function handleClearHistory() {
    setHistoryLoading(true);
    try {
      await clearHistory();
      setHistory([]);
    } catch (err) {
      setError(err.message || "Failed to clear history");
    } finally {
      setHistoryLoading(false);
    }
  }

  const isLoading = textLoading || uploadLoading;

  // ── Backend Down Screen ──
  if (backendDown) {
    return (
      <main className="app-shell">
        <header className="hero">
          <p className="eyebrow">TruthGuard AI</p>
          <h1>Social Post Verification</h1>
          <div className="health-status">
            <span className="status-dot offline" />
            Backend unreachable
          </div>
        </header>

        <section className="panel backend-down">
          <div className="down-icon">🔌</div>
          <h2>Backend is not reachable</h2>
          <p>
            Make sure the FastAPI server is running at{" "}
            <strong>localhost:8000</strong> and try again.
          </p>
          <button className="button button-primary" onClick={boot}>
            🔄 Retry Connection
          </button>
        </section>
      </main>
    );
  }

  return (
    <main className="app-shell">
      {/* ── Hero ── */}
      <header className="hero">
        <p className="eyebrow">TruthGuard AI</p>
        <h1>Social Post Verification Dashboard</h1>
        <div className="health-status">
          <span className={`status-dot ${healthStatus.state === "online" ? "" : healthStatus.state}`} />
          {healthStatus.text}
        </div>
      </header>

      {/* ── Verify Text ── */}
      <section className="panel">
        <h2><span className="panel-icon">📝</span> Verify Text Post</h2>
        <form onSubmit={handleVerifyText} className="form-stack">
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={5}
            placeholder="Paste social media text here..."
          />
          <button className="button button-primary" type="submit" disabled={isLoading}>
            {textLoading ? (
              <>
                <span className="spinner" />
                Analyzing...
              </>
            ) : (
              <>🔍 Verify Text</>
            )}
          </button>
        </form>
      </section>

      {/* ── Verify Upload ── */}
      <section className="panel">
        <h2><span className="panel-icon">📸</span> Verify Screenshot</h2>
        <form onSubmit={handleVerifyUpload} className="form-stack">
          <input
            type="file"
            accept="image/png,image/jpeg,image/jpg"
            onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
          />
          <button className="button button-primary" type="submit" disabled={isLoading}>
            {uploadLoading ? (
              <>
                <span className="spinner" />
                Processing...
              </>
            ) : (
              <>📤 Verify Upload</>
            )}
          </button>
        </form>
      </section>

      {/* ── Error ── */}
      {error && (
        <div className="error-banner">
          <span className="error-icon">⚠️</span>
          {error}
        </div>
      )}

      {/* ── Result ── */}
      <ResultCard data={result} />

      {/* ── History ── */}
      <HistoryPanel
        items={history}
        onRefresh={refreshHistory}
        onClear={handleClearHistory}
        loading={historyLoading}
      />
    </main>
  );
}
