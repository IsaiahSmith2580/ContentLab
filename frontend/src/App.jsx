import TextAnalyzer from "./components/TextAnalyzer";
import "./App.css";

function App() {
  return (
    <div className="app-container">
      <header className="app-header">
        <div className="app-logo">
          <div className="app-logo-icon">🔬</div>
          <h1 className="app-title">ContentLab</h1>
        </div>
        <p className="app-subtitle">
          Advanced AI text detection powered by hybrid ensemble analysis.
          Paste text or upload a document to analyze.
        </p>
      </header>

      <main className="app-main">
        <TextAnalyzer />
      </main>
    </div>
  );
}

export default App;