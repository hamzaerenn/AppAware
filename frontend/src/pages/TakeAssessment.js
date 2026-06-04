import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import api from "../utils/api";

function TakeAssessment() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [a, setA] = useState(null);
  const [responses, setResponses] = useState({});
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get(`/assessments/${id}`)
      .then((r) => {
        setA(r.data);
        if (r.data.status === "Completed") navigate(`/assessments/${id}/result`, { replace: true });
      })
      .catch((e) => setError(e.response?.data?.error || "Yüklenemedi"))
      .finally(() => setLoading(false));
  }, [id, navigate]);

  const submit = async (e) => {
    e.preventDefault(); setError(""); setSubmitting(true);
    try {
      const payload = {
        answers: Object.entries(responses).map(([qid, aid]) => ({
          question_id: parseInt(qid), answer_id: parseInt(aid),
        })),
      };
      await api.post(`/assessments/${id}/submit`, payload);
      navigate(`/assessments/${id}/result`);
    } catch (err) { setError(err.response?.data?.error || "Gönderilemedi"); }
    finally { setSubmitting(false); }
  };

  if (loading) return <div className="page"><p className="text-muted">Yükleniyor…</p></div>;
  if (!a) return <div className="page"><p>{error || "Atama bulunamadı"}</p></div>;

  const answeredCount = Object.keys(responses).length;
  const total = a.questions.length;
  const allAnswered = answeredCount === total;
  const pct = total ? Math.round((answeredCount / total) * 100) : 0;

  return (
    <div className="page page--narrow">
      <h2>{a.set_name}</h2>
      {a.description && <p className="text-soft">{a.description}</p>}

      <div className="card mt-4" style={{ display: "flex", alignItems: "center", gap: 16 }}>
        <div style={{ flex: 1 }}>
          <div className="text-xs text-muted">İlerleme</div>
          <div className="font-semibold mt-2"><strong>{answeredCount}</strong> / {total} soru cevaplandı</div>
          <div className="progress mt-2" style={{ maxWidth: "100%" }}>
            <div className="progress__fill" style={{ width: `${pct}%` }} />
          </div>
        </div>
        <div className="text-center">
          <div style={{ fontSize: 28, fontWeight: 700, color: "var(--primary)" }}>{pct}%</div>
        </div>
      </div>

      {error && <div className="alert alert-error mt-4">{error}</div>}

      <form onSubmit={submit} className="stack mt-4">
        {a.questions.map((q, i) => (
          <div key={q.question_id} className="card">
            <div className="text-xs text-muted">
              Soru {i + 1} ·
              <span className={`badge ${q.question_type === "behavior" ? "badge-warning" : "badge-info"}`} style={{ marginLeft: 6 }}>
                {q.question_type === "behavior" ? "Davranış" : "Bilgi"}
              </span>
            </div>
            <div className="font-semibold mt-2" style={{ fontSize: 15 }}>{q.question_text}</div>
            <div className="stack mt-3" style={{ gap: 8 }}>
              {q.answers.map((ans) => {
                const checked = responses[q.question_id] === ans.answer_id;
                return (
                  <label key={ans.answer_id} style={{
                    display: "flex", alignItems: "center", gap: 10, padding: "10px 12px",
                    border: `1px solid ${checked ? "var(--primary)" : "var(--border)"}`,
                    borderRadius: 8, cursor: "pointer", fontSize: 13.5,
                    background: checked ? "var(--primary-soft)" : "var(--bg-elevated)",
                    transition: "all 150ms",
                    marginTop: 0,
                  }}>
                    <input type="radio" name={`q-${q.question_id}`} value={ans.answer_id}
                      checked={checked}
                      onChange={() => setResponses({ ...responses, [q.question_id]: ans.answer_id })} />
                    <span>{ans.option_text}</span>
                  </label>
                );
              })}
            </div>
          </div>
        ))}

        <div className="flex justify-between mt-4">
          <button type="button" className="btn btn-secondary" onClick={() => navigate("/my-assessments")}>İptal</button>
          <button type="submit" className="btn btn-success btn-lg" disabled={!allAnswered || submitting}>
            {submitting ? "Gönderiliyor…" : `Anketi Tamamla${!allAnswered ? ` (${total - answeredCount} kaldı)` : ""}`}
          </button>
        </div>
      </form>
    </div>
  );
}

export default TakeAssessment;
