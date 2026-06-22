import { useState } from "react";
import { analyzeText, analyzeFile } from "../services/api";

function TextAnalyzer() {
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState("text"); // "text" or "file"

  // ── Analyze pasted text ──
  const handleTextAnalyze = async () => {
    if (text.trim().length < 20) {
      setResult({ error: "Please enter at least 20 characters for accurate analysis." });
      return;
    }
    setLoading(true);
    setResult(null);
    try {
      const data = await analyzeText(text);
      setResult(data);
    } catch (err) {
      setResult({ error: err.message || "Text analysis failed." });
    } finally {
      setLoading(false);
    }
  };

  // ── Analyze uploaded file ──
  const handleFileAnalyze = async () => {
    if (!file) {
      setResult({ error: "Please select a PDF or DOCX file to analyze." });
      return;
    }
    setLoading(true);
    setResult(null);
    try {
      const data = await analyzeFile(file);
      setResult(data);
    } catch (err) {
      setResult({ error: err.message || "File analysis failed." });
    } finally {
      setLoading(false);
    }
  };

  // ── Reset ──
  const handleReset = () => {
    setResult(null);
    setText("");
    setFile(null);
  };

  // ── Helpers ──
  const getVerdictClass = (r) => {
    if (r === "AI-Generated") return "ai";
    if (r === "Human-Written") return "human";
    return "mixed";
  };

  const getVerdictIcon = (r) => {
    if (r === "AI-Generated") return "🤖";
    if (r === "Human-Written") return "✍️";
    return "🔀";
  };

  const getScoreClass = (score) => {
    if (score >= 0.6) return "high";
    if (score <= 0.4) return "low";
    return "mid";
  };

  const formatFeatureName = (name) => {
    return name
      .replace(/_/g, " ")
      .replace(/\b\w/g, (c) => c.toUpperCase());
  };

  const featureIcons = {
    burstiness: "📊",
    vocabulary_diversity: "📖",
    sentence_length_variance: "📏",
    perplexity_estimate: "🧩",
    stop_word_ratio: "🔤",
  };

  return (
    <div className="analyzer-card">
      {/* ════ Input Phase ════ */}
      {!loading && !result && (
        <>
          {/* Tab Switcher */}
          <div className="action-row" style={{ marginBottom: 20 }}>
            <button
              className={activeTab === "text" ? "btn-primary" : "btn-secondary"}
              onClick={() => setActiveTab("text")}
              style={{ flex: 1 }}
            >
              ✏️ Paste Text
            </button>
            <button
              className={activeTab === "file" ? "btn-primary" : "btn-secondary"}
              onClick={() => setActiveTab("file")}
              style={{ flex: 1 }}
            >
              📄 Upload File
            </button>
          </div>

          {/* Text Input */}
          {activeTab === "text" && (
            <div className="input-section">
              <label className="input-label">Text to analyze</label>
              <textarea
                id="text-input"
                rows="7"
                placeholder="Paste the text you want to analyze here... (minimum 20 characters)"
                value={text}
                onChange={(e) => setText(e.target.value)}
              />
              <div className="char-count">
                {text.length} characters
              </div>
              <div className="action-row" style={{ marginTop: 16 }}>
                <button
                  id="analyze-text-btn"
                  className="btn-primary"
                  onClick={handleTextAnalyze}
                  disabled={text.trim().length < 20}
                  style={{ flex: 1 }}
                >
                  🔍 Analyze Text
                </button>
              </div>
            </div>
          )}

          {/* File Input */}
          {activeTab === "file" && (
            <div className="input-section">
              <label className="input-label">Upload document</label>
              <div className={`file-upload-area ${file ? "has-file" : ""}`}>
                <input
                  id="file-input"
                  type="file"
                  accept=".pdf,.docx"
                  onChange={(e) => setFile(e.target.files[0])}
                />
                <div className="file-upload-icon">
                  {file ? "✅" : "📁"}
                </div>
                <div className="file-upload-text">
                  {file ? (
                    <span className="file-name">{file.name}</span>
                  ) : (
                    <>
                      <strong>Click to upload</strong> or drag and drop
                      <br />
                      PDF or DOCX files
                    </>
                  )}
                </div>
              </div>
              <div className="action-row" style={{ marginTop: 16 }}>
                <button
                  id="analyze-file-btn"
                  className="btn-primary"
                  onClick={handleFileAnalyze}
                  disabled={!file}
                  style={{ flex: 1 }}
                >
                  🔍 Analyze Document
                </button>
              </div>
            </div>
          )}
        </>
      )}

      {/* ════ Loading State ════ */}
      {loading && (
        <div className="loading-overlay">
          <div className="spinner" />
          <div className="loading-text">Analyzing content...</div>
          <div className="loading-subtext">
            Running transformer model + linguistic analysis
          </div>
        </div>
      )}

      {/* ════ Error State ════ */}
      {result && result.error && (
        <>
          <div className="error-banner">
            <span className="error-icon">⚠️</span>
            <span className="error-text">{result.error}</span>
          </div>
          <div className="new-analysis-row">
            <button className="btn-secondary" onClick={handleReset}>
              ← Try Again
            </button>
          </div>
        </>
      )}

      {/* ════ Results Dashboard ════ */}
      {result && !result.error && (
        <div className="results-container">
          {/* ── Verdict Banner ── */}
          <div className={`verdict-banner ${getVerdictClass(result.result)}`}>
            <div className="verdict-icon">{getVerdictIcon(result.result)}</div>
            <div className="verdict-label">{result.result}</div>
            <div className="verdict-confidence">
              Confidence: <strong>{result.confidence}%</strong>
            </div>
          </div>

          {/* ── Stats Row ── */}
          <div className="stats-row">
            <div className="stat-chip">
              <div className="stat-value">{result.word_count}</div>
              <div className="stat-label">Words</div>
            </div>
            <div className="stat-chip">
              <div className="stat-value">{result.sentence_count}</div>
              <div className="stat-label">Sentences</div>
            </div>
            <div className="stat-chip">
              <div className="stat-value">
                {Math.round(result.ensemble_score * 100)}%
              </div>
              <div className="stat-label">AI Score</div>
            </div>
          </div>

          {/* ── Score Breakdown ── */}
          <div className="section-title">Detection Signals</div>
          <div className="scores-grid">
            {[
              { name: "Transformer Model", icon: "🧠", score: result.model_score, weight: "60%" },
              { name: "Linguistic Analysis", icon: "📝", score: result.linguistic_score, weight: "25%" },
              { name: "Sentence-Level", icon: "📋", score: result.sentence_score, weight: "15%" },
            ].map((item) => (
              <div className="score-item" key={item.name}>
                <div className="score-header">
                  <span className="score-name">
                    <span className="icon">{item.icon}</span>
                    {item.name}
                    <span style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>
                      ({item.weight})
                    </span>
                  </span>
                  <span className={`score-value ${getScoreClass(item.score)}`}>
                    {Math.round(item.score * 100)}% AI
                  </span>
                </div>
                <div className="score-bar-track">
                  <div
                    className={`score-bar-fill ${getScoreClass(item.score)}`}
                    style={{ width: `${Math.round(item.score * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          {/* ── Linguistic Features ── */}
          <div className="section-title">Linguistic Features</div>
          <div className="features-grid">
            {Object.entries(result.features).map(([name, feat]) => (
              <div className="feature-card" key={name}>
                <div className="feature-name">
                  {featureIcons[name] || "📊"} {formatFeatureName(name)}
                </div>
                <div className="feature-value">{feat.value}</div>
                <div className="feature-label">
                  <span className={`feature-score-dot ${getScoreClass(feat.score)}`} />
                  {feat.label}
                </div>
              </div>
            ))}
          </div>

          {/* ── Sentence-Level Breakdown ── */}
          {result.sentences && result.sentences.length > 0 && (
            <div className="sentence-section">
              <div className="section-title">Sentence-Level Analysis</div>
              <div className="sentence-list">
                {result.sentences.map((sent, idx) => {
                  const badgeClass =
                    sent.label === "AI"
                      ? "ai"
                      : sent.label === "Human"
                      ? "human"
                      : "neutral";
                  return (
                    <div className="sentence-item" key={idx}>
                      <span className={`sentence-badge ${badgeClass}`}>
                        {sent.label}
                      </span>
                      <span className="sentence-text">{sent.text}</span>
                      {sent.confidence > 0 && (
                        <span className="sentence-conf">
                          {sent.confidence}%
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* ── New Analysis ── */}
          <div className="new-analysis-row">
            <button className="btn-secondary" onClick={handleReset}>
              ← New Analysis
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default TextAnalyzer;
