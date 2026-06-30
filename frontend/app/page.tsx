"use client";

import { useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";

const demoUsers = [
  { username: "dr.mehta", password: "doctor", label: "Doctor" },
  { username: "nurse.priya", password: "nurse", label: "Nurse" },
  { username: "billing.ravi", password: "billing_executive", label: "Billing Executive" },
  { username: "tech.anand", password: "technician", label: "Technician" },
  { username: "admin.sys", password: "admin", label: "Admin" }
];

type Source = {
  source_document: string;
  section_title: string;
  collection: string;
};

type ChatMessage = {
  question: string;
  answer: string;
  retrieval_type: string;
  role: string;
  sources: Source[];
};

const collectionIcons: Record<string, string> = {
  general: "🏥",
  clinical: "🩺",
  nursing: "👩‍⚕️",
  billing: "🧾",
  equipment: "🛠️"
};

export default function Home() {
  const [selected, setSelected] = useState(0);
  const [token, setToken] = useState("");
  const [role, setRole] = useState("");
  const [collections, setCollections] = useState<string[]>([]);
  const [question, setQuestion] = useState("procedure for endotracheal suctioning");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function login() {
    setError("");
    const user = demoUsers[selected];

    const res = await fetch(`${API_BASE}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: user.username, password: user.password })
    });

    if (!res.ok) {
      setError("Login failed. Please check demo credentials.");
      return;
    }

    const data = await res.json();
    setToken(data.token);
    setRole(data.role);
    setCollections(data.accessible_collections || []);
  }

  async function ask() {
    if (!token) {
      setError("Please login first.");
      return;
    }

    if (!question.trim()) {
      setError("Please enter a question.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ question })
      });

      const data = await res.json();

      if (!res.ok) {
        setError(data.detail || "Chat failed.");
        return;
      }

      setMessages([{ question, ...data }, ...messages]);
      setQuestion("");
    } catch {
      setError("Unable to reach backend. Make sure FastAPI is running on port 8000.");
    } finally {
      setLoading(false);
    }
  }

  const activeUser = demoUsers[selected];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">💙</div>
          <div>
            <h1>MediAssist</h1>
            <p>Secure internal AI assistant</p>
          </div>
        </div>

        <div className="panel profile-panel">
          <div className="panel-icon">🛡️</div>
          <h2>Accessible Profile</h2>
          <p className="muted">
            Based on your role, MediBot can retrieve only these approved knowledge areas.
          </p>

          <div className="collection-grid">
            {collections.length === 0 && (
              <p className="muted small-text">Login to view accessible profile.</p>
            )}

            {collections.map((c) => (
              <div className="collection-card" key={c}>
                <span>{collectionIcons[c] || "📄"}</span>
                <strong>{c}</strong>
              </div>
            ))}
          </div>
        </div>

        <div className="panel">
          <h3>Demo Account</h3>
          <select value={selected} onChange={(e) => setSelected(Number(e.target.value))}>
            {demoUsers.map((u, i) => (
              <option key={u.username} value={i}>
                {u.username} / {u.password}
              </option>
            ))}
          </select>

          <button className="primary-btn full-btn" onClick={login}>
            Login as {activeUser.label}
          </button>

          {role && (
            <div className="login-status">
              <span>Active role</span>
              <strong>{role}</strong>
            </div>
          )}
        </div>

        <div className="panel history-panel">
          <h3>Chat History</h3>
          {messages.length === 0 && <p className="muted small-text">No chats yet.</p>}

          {messages.slice(0, 5).map((m, i) => (
            <div className="history-item" key={i}>
              <p>{m.question}</p>
              <span>{m.retrieval_type === "sql_rag" ? "SQL RAG" : "Hybrid RAG"}</span>
            </div>
          ))}
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h2>Ask MediBot</h2>
            <p>Your AI assistant for MediAssist knowledge</p>
          </div>

          <div className="user-chip">
            <span>Role: {role || "Not logged in"}</span>
            <div className="avatar">{role ? role[0].toUpperCase() : "?"}</div>
          </div>
        </header>

        {error && <div className="error">{error}</div>}

        <section className="chat-area">
          {messages.length === 0 && (
            <div className="empty-state">
              <h3>Start a secure MediAssist conversation</h3>
              <p>
                Ask about clinical protocols, nursing procedures, billing, equipment,
                or SQL-based analytics based on your role.
              </p>
            </div>
          )}

          {messages.map((m, idx) => (
            <div className="conversation" key={idx}>
              <div className="user-message">
                <span>{m.question}</span>
              </div>

              <div className="bot-row">
                <div className="bot-avatar">🤖</div>

                <div className="bot-card">
                  <p className="answer-text">{m.answer}</p>

                  <div className="meta-row">
                    <span className="meta-chip green">Role: {m.role}</span>
                    <span className="meta-chip blue">
                      Retrieval: {m.retrieval_type === "sql_rag" ? "SQL RAG" : "Hybrid RAG"}
                    </span>
                  </div>

                  <div className="sources-box">
                    <div className="sources-header">
                      <strong>Sources</strong>
                      <span>{m.sources.length} source(s)</span>
                    </div>

                    {m.sources.length === 0 && (
                      <p className="muted small-text">No document sources returned.</p>
                    )}

                    {m.sources.map((s, i) => (
                      <div className="source-row" key={i}>
                        <span className="source-icon">📄</span>
                        <span>
                          <strong>{s.source_document}</strong> | {s.section_title} | {s.collection}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </section>

        <section className="composer">
          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Type your question here..."
          />

          <button className="primary-btn send-btn" onClick={ask} disabled={loading}>
            {loading ? "Thinking..." : "Send"}
          </button>
        </section>

        <p className="disclaimer">MediAssist can make mistakes. Please verify important information.</p>
      </main>
    </div>
  );
}