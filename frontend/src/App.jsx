import { useState, useEffect } from "react";

const API = "http://127.0.0.1:8000";

export default function App() {
  const [tab, setTab] = useState("upload"); // "upload" | "quiz" | "profile"
  const [studentId, setStudentId] = useState("arpan_01");
  const [docId, setDocId] = useState("");
  const [totalChunks, setTotalChunks] = useState(0);
  const [chunkPreview, setChunkPreview] = useState("");

  const [file, setFile] = useState(null);
  const [chunkIndex, setChunkIndex] = useState(0);
  const [numMcqs, setNumMcqs] = useState(2);
  const [numShort, setNumShort] = useState(1);
  const [difficultyOverride, setDifficultyOverride] = useState("");

  const [questions, setQuestions] = useState(null);
  const [mcqAnswers, setMcqAnswers] = useState({});
  const [shortAnswers, setShortAnswers] = useState({});
  const [gradingResults, setGradingResults] = useState({});

  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const fetchProfile = async (id = studentId) => {
    try {
      const res = await fetch(`${API}/student-profile/${encodeURIComponent(id)}`);
      if (!res.ok) throw new Error("Failed to load student profile.");
      const data = await res.json();
      setProfile(data);
    } catch (e) {
      setError(e.message);
    }
  };

  useEffect(() => {
    fetchProfile();
  }, []);

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a PDF, PPTX, or TXT file first.");
      return;
    }
    setLoading(true);
    setError("");
    setNotice("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(`${API}/upload`, { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed.");
      setDocId(data.doc_id);
      setTotalChunks(data.total_chunks);
      setChunkPreview(data.preview || "");
      setNotice(`Uploaded "${data.doc_id}" (${data.total_chunks} chunks).`);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerate = async () => {
    if (!docId) {
      setError("Upload a document or enter an existing doc_id first.");
      return;
    }
    setLoading(true);
    setError("");
    setNotice("");
    setMcqAnswers({});
    setShortAnswers({});
    setGradingResults({});
    try {
      const payload = {
        doc_id: docId,
        chunk_index: Number(chunkIndex),
        num_mcqs: Number(numMcqs),
        num_short: Number(numShort),
        student_id: studentId,
      };
      if (difficultyOverride) payload.target_difficulty = difficultyOverride;

      const res = await fetch(`${API}/generate-questions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Question generation failed.");
      setQuestions(data);
      setNotice("Questions generated successfully.");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleGradeShort = async (idx, q) => {
    const answer = (shortAnswers[idx] || "").trim();
    if (!answer) {
      setError("Type an answer before submitting.");
      return;
    }
    setLoading(true);
    setError("");
    setNotice("");
    try {
      const rubric = (q.rubric || []).map((r) => ({
        criterion: r.criterion,
        max_marks: Number(r.max_marks),
      }));

      const res = await fetch(`${API}/grade-answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: q.question,
          reference_answer: q.correct_answer || q.reference_answer || q.expected_answer || "",
          student_answer: answer,
          rubric: rubric.length
            ? rubric
            : [{ criterion: "Overall accuracy and completeness", max_marks: 5 }],
          student_id: studentId,
          doc_id: docId || null,
          topic: q.topic || "General",
          bloom_level: q.bloom_level || "Understand",
          difficulty: q.difficulty || "Medium",
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Grading failed.");
      setGradingResults((prev) => ({ ...prev, [idx]: data }));
      fetchProfile();
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const allQuestions = questions?.questions || [];
  const mcqs = allQuestions.filter((q) => q.question_type === "mcq");
  const shortList = allQuestions.filter((q) => q.question_type === "short_answer");

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>Adaptive Learning & Grading</h1>
          <p className="muted">NLP-Powered QG · 3-Tier Grading · Adaptive Engine</p>
        </div>
        <div className="student-bar">
          <input
            type="text"
            value={studentId}
            onChange={(e) => setStudentId(e.target.value)}
            placeholder="Student ID"
            style={{ width: 140 }}
          />
          <button className="secondary" onClick={() => fetchProfile(studentId)}>
            Load Profile
          </button>
        </div>
      </header>

      <nav className="tabs">
        <button className={`tab ${tab === "upload" ? "active" : ""}`} onClick={() => setTab("upload")}>
          1. Upload
        </button>
        <button className={`tab ${tab === "quiz" ? "active" : ""}`} onClick={() => setTab("quiz")}>
          2. Practice Quiz
        </button>
        <button
          className={`tab ${tab === "profile" ? "active" : ""}`}
          onClick={() => {
            setTab("profile");
            fetchProfile();
          }}
        >
          3. Progress
        </button>
      </nav>

      {error && <div className="error-banner">{error}</div>}
      {notice && <div className="success-banner">{notice}</div>}

      {/* TAB 1: UPLOAD */}
      {tab === "upload" && (
        <div className="card">
          <h2>Upload Course Material</h2>
          <p className="muted" style={{ marginBottom: 16 }}>
            Upload a PDF, PPTX, or TXT file. It will be chunked and persisted in SQLite.
          </p>
          <div className="row">
            <input
              type="file"
              accept=".pdf,.pptx,.txt"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              style={{ maxWidth: 360 }}
            />
            <button className="primary" onClick={handleUpload} disabled={loading}>
              {loading ? "Uploading..." : "Upload & Process"}
            </button>
          </div>

          {docId && (
            <div style={{ marginTop: 20, paddingTop: 16, borderTop: "1px solid var(--border)" }}>
              <div className="row" style={{ marginBottom: 10 }}>
                <span className="badge">doc_id: {docId}</span>
                <span className="badge">{totalChunks} chunks</span>
              </div>
              {chunkPreview && <p className="muted">{chunkPreview}</p>}
              <button className="secondary" style={{ marginTop: 14 }} onClick={() => setTab("quiz")}>
                Continue to Practice Quiz →
              </button>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: QUIZ */}
      {tab === "quiz" && (
        <>
          <div className="card">
            <h2>Generate Adaptive Questions</h2>
            <div className="grid-3" style={{ marginBottom: 16 }}>
              <div>
                <label>Document ID (doc_id)</label>
                <input
                  type="text"
                  value={docId}
                  onChange={(e) => setDocId(e.target.value)}
                  placeholder="e.g. syllabus.pdf"
                />
              </div>
              <div>
                <label>Chunk Index</label>
                <input
                  type="number"
                  min={0}
                  value={chunkIndex}
                  onChange={(e) => setChunkIndex(e.target.value)}
                />
              </div>
              <div>
                <label>Difficulty</label>
                <select
                  value={difficultyOverride}
                  onChange={(e) => setDifficultyOverride(e.target.value)}
                >
                  <option value="">Auto ({profile?.recommended_difficulty || "Medium"})</option>
                  <option value="Easy">Easy</option>
                  <option value="Medium">Medium</option>
                  <option value="Hard">Hard</option>
                </select>
              </div>
              <div>
                <label>MCQs</label>
                <input
                  type="number"
                  min={0}
                  max={5}
                  value={numMcqs}
                  onChange={(e) => setNumMcqs(e.target.value)}
                />
              </div>
              <div>
                <label>Short Answer</label>
                <input
                  type="number"
                  min={0}
                  max={5}
                  value={numShort}
                  onChange={(e) => setNumShort(e.target.value)}
                />
              </div>
            </div>
            <button className="primary" onClick={handleGenerate} disabled={loading}>
              {loading ? "Generating..." : "Generate Questions"}
            </button>
          </div>

          {mcqs.length > 0 && (
            <div className="card">
              <h2>Multiple Choice Questions</h2>
              {mcqs.map((q, idx) => {
                const picked = mcqAnswers[idx];
                const correctAns = q.correct_answer || q.answer;
                return (
                  <div key={idx} className="rubric-item">
                    <div className="row" style={{ marginBottom: 6 }}>
                      <span className="badge">{q.bloom_level || "Remember"}</span>
                      <span className={`badge ${(q.difficulty || "medium").toLowerCase()}`}>
                        {q.difficulty || "Medium"}
                      </span>
                    </div>
                    <h3>
                      Q{idx + 1}. {q.question}
                    </h3>
                    {(q.options || []).map((opt, oIdx) => {
                      const isPicked = picked === opt;
                      const isCorrect = opt === correctAns;
                      let cls = "option-btn";
                      if (picked) {
                        if (isCorrect) cls += " correct";
                        else if (isPicked) cls += " wrong";
                      }
                      return (
                        <button
                          key={oIdx}
                          className={cls}
                          onClick={() => setMcqAnswers((p) => ({ ...p, [idx]: opt }))}
                        >
                          {opt}
                        </button>
                      );
                    })}
                    {picked && q.explanation && (
                      <p className="muted" style={{ marginTop: 8 }}>
                        {q.explanation}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {shortList.length > 0 && (
            <div className="card">
              <h2>Short-Answer Questions (3-Tier Grading)</h2>
              {shortList.map((q, idx) => {
                const res = gradingResults[idx];
                return (
                  <div key={idx} className="rubric-item">
                    <div className="row" style={{ marginBottom: 6 }}>
                      <span className="badge">{q.bloom_level || "Understand"}</span>
                      <span className={`badge ${(q.difficulty || "medium").toLowerCase()}`}>
                        {q.difficulty || "Medium"}
                      </span>
                    </div>
                    <h3>
                      Q{idx + 1}. {q.question}
                    </h3>
                    <textarea
                      placeholder="Write your answer here..."
                      value={shortAnswers[idx] || ""}
                      onChange={(e) =>
                        setShortAnswers((p) => ({ ...p, [idx]: e.target.value }))
                      }
                      style={{ marginTop: 8, marginBottom: 10 }}
                    />
                    <button
                      className="primary"
                      onClick={() => handleGradeShort(idx, q)}
                      disabled={loading}
                    >
                      {loading ? "Grading..." : "Submit & Grade"}
                    </button>

                    {res && (
                      <div style={{ marginTop: 16, padding: 14, background: "#000", border: "1px solid var(--border)", borderRadius: 8 }}>
                        <div className="grid-3" style={{ marginBottom: 14 }}>
                          <div className="stat-box">
                            <div className="muted">Rubric Score</div>
                            <div className="stat-value">
                              {res.total_awarded} / {res.total_max}
                            </div>
                          </div>
                          <div className="stat-box">
                            <div className="muted">Tier 1 (Bi-Encoder)</div>
                            <div className="stat-value">{res.tier1_bi_encoder_score}</div>
                          </div>
                          <div className="stat-box">
                            <div className="muted">Tier 2 (Cross-Encoder)</div>
                            <div className="stat-value">{res.tier2_cross_encoder_score}</div>
                          </div>
                        </div>
                        <p style={{ marginBottom: 12 }}>
                          <strong>Feedback:</strong> {res.overall_feedback}
                        </p>
                        {(res.breakdown || []).map((item, bIdx) => (
                          <div key={bIdx} className="rubric-item">
                            <div className="row" style={{ justifyContent: "space-between" }}>
                              <span>{item.criterion}</span>
                              <span className="badge">
                                {item.awarded_marks} / {item.max_marks}
                              </span>
                            </div>
                            <p className="muted" style={{ marginTop: 4 }}>
                              {item.feedback}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}

      {/* TAB 3: PROGRESS */}
      {tab === "profile" && (
        <>
          <div className="card">
            <h2>Adaptive Student Profile ({profile?.student_id || studentId})</h2>
            <div className="grid-3">
              <div className="stat-box">
                <div className="muted">Total Attempts</div>
                <div className="stat-value">{profile?.total_attempts ?? 0}</div>
              </div>
              <div className="stat-box">
                <div className="muted">Overall Accuracy</div>
                <div className="stat-value">{profile?.overall_accuracy ?? 0}%</div>
              </div>
              <div className="stat-box">
                <div className="muted">Recommended Difficulty</div>
                <div className="stat-value">{profile?.recommended_difficulty ?? "Medium"}</div>
              </div>
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <h2>Mastery by Topic</h2>
              {Object.keys(profile?.by_topic || {}).length === 0 ? (
                <p className="muted">No topic attempts yet.</p>
              ) : (
                Object.entries(profile.by_topic).map(([topic, info]) => (
                  <div key={topic} style={{ marginBottom: 14 }}>
                    <div className="row" style={{ justifyContent: "space-between" }}>
                      <span>{topic}</span>
                      <span className="muted">
                        {info.accuracy}% ({info.attempts})
                      </span>
                    </div>
                    <div className="progress-track">
                      <div className="progress-fill" style={{ width: `${info.accuracy}%` }} />
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="card">
              <h2>Mastery by Bloom Level</h2>
              {Object.keys(profile?.by_bloom || {}).length === 0 ? (
                <p className="muted">No Bloom-level attempts yet.</p>
              ) : (
                Object.entries(profile.by_bloom).map(([bloom, info]) => (
                  <div key={bloom} style={{ marginBottom: 14 }}>
                    <div className="row" style={{ justifyContent: "space-between" }}>
                      <span>{bloom}</span>
                      <span className="muted">
                        {info.accuracy}% ({info.attempts})
                      </span>
                    </div>
                    <div className="progress-track">
                      <div className="progress-fill" style={{ width: `${info.accuracy}%` }} />
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}