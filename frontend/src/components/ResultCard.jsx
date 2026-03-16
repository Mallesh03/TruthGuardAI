import { useMemo } from "react";

function getGaugeColor(score) {
  if (score >= 75) return "#10b981";
  if (score >= 50) return "#3b82f6";
  if (score >= 30) return "#f59e0b";
  return "#ef4444";
}

function getVerdictInfo(verdict) {
  switch (verdict) {
    case "REAL":
      return { class: "badge-real", icon: "✅" };
    case "FAKE":
      return { class: "badge-fake", icon: "🚫" };
    case "UNCERTAIN":
      return { class: "badge-uncertain", icon: "⚠️" };
    default:
      return { class: "badge-uncertain", icon: "❓" };
  }
}

function getStanceIcon(stance) {
  switch (stance) {
    case "supports":
      return "✅";
    case "contradicts":
      return "❌";
    default:
      return "➖";
  }
}

const ENTITY_COLORS = {
  PERSON: "#a78bfa",
  ORG: "#60a5fa",
  GPE: "#34d399",
  DATE: "#fbbf24",
  MONEY: "#f87171",
  PRODUCT: "#fb923c",
  EVENT: "#e879f9",
  LOC: "#2dd4bf",
  NORP: "#818cf8",
};

function getEntityColor(label) {
  return ENTITY_COLORS[label] || "#94a3b8";
}

export default function ResultCard({ data }) {
  if (!data) return null;

  const { fake_news, claim_type, evidence, credibility_score, explanation, language, entities } = data;
  const verdictInfo = getVerdictInfo(fake_news.verdict);
  const gaugeColor = getGaugeColor(credibility_score);

  // SVG gauge math
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const progress = (credibility_score / 100) * circumference;
  const offset = circumference - progress;

  return (
    <section className="panel result-panel">
      <div className="result-header">
        <h2><span className="panel-icon">📊</span> Verification Result</h2>
        <span className={`badge ${verdictInfo.class}`}>
          {verdictInfo.icon} {fake_news.verdict}
        </span>
      </div>

      {/* ── Credibility Gauge ── */}
      <div className="gauge-container">
        <div className="gauge-ring">
          <svg viewBox="0 0 80 80">
            <circle className="gauge-track" cx="40" cy="40" r={radius} />
            <circle
              className="gauge-fill"
              cx="40"
              cy="40"
              r={radius}
              stroke={gaugeColor}
              strokeDasharray={circumference}
              strokeDashoffset={offset}
            />
          </svg>
          <div className="gauge-score" style={{ color: gaugeColor }}>
            {credibility_score}
            <small>/ 100</small>
          </div>
        </div>
        <div className="gauge-info">
          <p className="gauge-label">Credibility Score</p>
          <p className="gauge-explanation">{explanation}</p>
        </div>
      </div>

      {/* ── Stats Grid ── */}
      <div className="stat-grid">
        <div className="stat-card">
          <p className="label">Claim Type</p>
          <p className="value">{claim_type.label.replace(/_/g, " ")}</p>
        </div>
        <div className="stat-card">
          <p className="label">Confidence</p>
          <p className="value">{(fake_news.confidence * 100).toFixed(1)}%</p>
        </div>
        <div className="stat-card">
          <p className="label">Language</p>
          <p className="value">{language.toUpperCase()}</p>
        </div>
        <div className="stat-card">
          <p className="label">Model</p>
          <p className="value">{fake_news.model_source}</p>
        </div>
      </div>

      {/* ── Entities ── */}
      {entities && entities.length > 0 && (
        <div className="entities-section">
          <h3>🏷️ Detected Entities</h3>
          <div className="entity-tags">
            {entities.map((ent, idx) => (
              <span
                key={`${ent.text}-${idx}`}
                className="entity-tag"
                style={{
                  borderColor: getEntityColor(ent.label),
                  color: getEntityColor(ent.label),
                }}
              >
                {ent.text}
                <span className="entity-label" style={{ background: getEntityColor(ent.label) }}>
                  {ent.label}
                </span>
              </span>
            ))}
          </div>
        </div>
      )}

      {/* ── Evidence ── */}
      <div className="evidence-section">
        <h3>🔗 Evidence Signals</h3>
        <div className="evidence-list">
          {evidence.map((item, idx) => (
            <div className="evidence-item" key={`${item.title}-${idx}`}>
              <span className="stance-icon">{getStanceIcon(item.stance)}</span>
              <div>
                <strong>{item.title}</strong>
                <span className="evidence-source"> — {item.source}</span>
                <br />
                <span>{item.summary}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
