function getMiniBadge(verdict) {
  switch (verdict) {
    case "REAL":
      return { bg: "rgba(16,185,129,0.15)", color: "#10b981" };
    case "FAKE":
      return { bg: "rgba(239,68,68,0.15)", color: "#ef4444" };
    case "UNCERTAIN":
      return { bg: "rgba(245,158,11,0.15)", color: "#f59e0b" };
    default:
      return { bg: "rgba(148,163,184,0.1)", color: "#94a3b8" };
  }
}

function getScoreColor(score) {
  if (score >= 75) return "#10b981";
  if (score >= 50) return "#3b82f6";
  if (score >= 30) return "#f59e0b";
  return "#ef4444";
}

function formatTime(isoString) {
  if (!isoString) return "";
  try {
    const date = new Date(isoString);
    const now = new Date();
    const diffMs = now - date;
    const diffMin = Math.floor(diffMs / 60000);
    if (diffMin < 1) return "Just now";
    if (diffMin < 60) return `${diffMin}m ago`;
    const diffHr = Math.floor(diffMin / 60);
    if (diffHr < 24) return `${diffHr}h ago`;
    const diffDay = Math.floor(diffHr / 24);
    return `${diffDay}d ago`;
  } catch {
    return "";
  }
}

export default function HistoryPanel({ items, onRefresh, onClear, loading }) {
  return (
    <section className="panel history-panel">
      <div className="result-header">
        <h2><span className="panel-icon">📋</span> Recent Verifications</h2>
        <div className="button-row">
          <button type="button" className="button button-ghost" onClick={onRefresh} disabled={loading}>
            {loading ? <span className="spinner" /> : "↻"} Refresh
          </button>
          <button type="button" className="button button-danger" onClick={onClear} disabled={loading}>
            🗑️ Clear
          </button>
        </div>
      </div>

      {items.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">📭</div>
          <p>No verifications yet. Submit a post above to get started.</p>
        </div>
      ) : (
        <div className="history-list">
          {items.map((item) => {
            const badge = getMiniBadge(item.fake_news.verdict);
            const scoreColor = getScoreColor(item.credibility_score);
            const preview =
              item.extracted_text?.length > 80
                ? item.extracted_text.slice(0, 80) + "…"
                : item.extracted_text || "—";
            return (
              <article className="history-item" key={item.id}>
                <div className="history-main">
                  <div className="history-verdict">
                    <span
                      className="mini-badge"
                      style={{ background: badge.bg, color: badge.color }}
                    >
                      {item.fake_news.verdict}
                    </span>
                    <span style={{ color: "var(--text-secondary)", fontSize: "0.82rem" }}>
                      {item.claim_type.label.replace(/_/g, " ")}
                    </span>
                  </div>
                  <p className="history-text-preview">{preview}</p>
                </div>
                <div className="history-meta">
                  <p className="history-score" style={{ color: scoreColor }}>
                    {item.credibility_score}/100
                  </p>
                  <p className="history-time">{formatTime(item.created_at)}</p>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
