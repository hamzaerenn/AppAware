import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import api from "../../utils/api";

const newAnswer = () => ({ option_text: "", is_correct: false, score_point: 0 });
const newQuestion = () => ({
  question_text: "", question_type: "knowledge",
  weight: 1.0, difficulty_level: 1,
  answers: [newAnswer(), newAnswer()],
});

function QuestionSetEditor() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [qset, setQset] = useState(null);
  const [editing, setEditing] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try { const r = await api.get(`/question-sets/${id}`); setQset(r.data); }
    catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, [id]);

  const startEdit = (q) => setEditing({
    question_id: q.question_id,
    question_text: q.question_text,
    question_type: q.question_type || "knowledge",
    weight: q.weight, difficulty_level: q.difficulty_level || 1,
    answers: (q.answers && q.answers.length > 0)
      ? q.answers.map((a) => ({ option_text: a.option_text, is_correct: a.is_correct, score_point: a.score_point }))
      : [newAnswer(), newAnswer()],
  });

  const saveQuestion = async (e) => {
    e.preventDefault(); setError("");
    try {
      const payload = {
        question_text: editing.question_text,
        question_type: editing.question_type,
        weight: parseFloat(editing.weight) || 1.0,
        difficulty_level: parseInt(editing.difficulty_level) || 1,
        answers: editing.answers.map((a) => ({
          option_text: a.option_text, is_correct: !!a.is_correct,
          score_point: parseInt(a.score_point) || 0,
        })),
      };
      if (editing.question_id) await api.put(`/questions/${editing.question_id}`, payload);
      else await api.post(`/question-sets/${id}/questions`, payload);
      setEditing(null); load();
    } catch (err) { setError(err.response?.data?.error || "Kayıt başarısız"); }
  };

  const removeQuestion = async (qid) => {
    if (!window.confirm("Bu soruyu silmek istediğinize emin misiniz?")) return;
    try { await api.delete(`/questions/${qid}`); load(); }
    catch (err) { setError(err.response?.data?.error || "Silinemedi"); }
  };

  const updateAnswer = (idx, patch) => {
    const arr = [...editing.answers]; arr[idx] = { ...arr[idx], ...patch };
    setEditing({ ...editing, answers: arr });
  };
  const addAnswer = () => setEditing({ ...editing, answers: [...editing.answers, newAnswer()] });
  const removeAnswer = (idx) => {
    if (editing.answers.length <= 2) return;
    setEditing({ ...editing, answers: editing.answers.filter((_, i) => i !== idx) });
  };

  if (loading) return <div className="page"><p className="text-muted">Yükleniyor…</p></div>;
  if (!qset) return <div className="page"><p>{error}</p></div>;

  return (
    <div className="page">
      <button className="btn btn-ghost btn-sm" onClick={() => navigate("/admin/question-sets")}>← Soru Setleri</button>
      <div className="page-header" style={{ marginTop: 12 }}>
        <div>
          <h2>{qset.set_name}</h2>
          <p className="text-soft">{qset.description || "—"} · Kategori: <strong>{qset.category || "—"}</strong> · {qset.questions.length} soru</p>
        </div>
        <button className="btn btn-primary" onClick={() => setEditing(newQuestion())}>+ Yeni Soru</button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="stack">
        {qset.questions.map((q, i) => (
          <div className="card" key={q.question_id}>
            <div className="flex justify-between gap-3">
              <div className="flex-1">
                <div className="text-xs text-muted">
                  <span>Soru {i + 1}</span> ·
                  <span className={`badge ${q.question_type === "behavior" ? "badge-warning" : "badge-info"}`} style={{ marginLeft: 6 }}>
                    {q.question_type === "behavior" ? "Davranış" : "Bilgi"}
                  </span>
                  <span style={{ marginLeft: 8 }}>ağırlık {q.weight} · zorluk {q.difficulty_level}</span>
                </div>
                <div className="font-semibold mt-2" style={{ fontSize: 15 }}>{q.question_text}</div>
                <ul style={{ marginTop: 10, paddingLeft: 18 }}>
                  {(q.answers || []).map((a) => (
                    <li key={a.answer_id} style={{ color: a.is_correct ? "var(--success)" : "var(--text-soft)", marginBottom: 4 }}>
                      {a.option_text} {a.is_correct && <span className="badge badge-success" style={{ marginLeft: 4 }}>doğru</span>}
                      <span className="text-xs text-muted"> ({a.score_point} puan)</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="flex gap-2" style={{ alignItems: "flex-start" }}>
                <button className="btn btn-ghost btn-sm" onClick={() => startEdit(q)}>Düzenle</button>
                <button className="btn btn-danger btn-sm" onClick={() => removeQuestion(q.question_id)}>Sil</button>
              </div>
            </div>
          </div>
        ))}
        {qset.questions.length === 0 && <p className="text-muted">Henüz soru yok.</p>}
      </div>

      {editing && (
        <div className="modal-overlay" onClick={() => setEditing(null)}>
          <form className="modal modal--wide" onClick={(e) => e.stopPropagation()} onSubmit={saveQuestion}>
            <div className="modal__header"><h3>{editing.question_id ? "Soruyu Düzenle" : "Yeni Soru"}</h3></div>
            <div className="modal__body">
              <label>Soru Metni</label>
              <textarea value={editing.question_text} onChange={(e) => setEditing({ ...editing, question_text: e.target.value })} required />

              <div className="grid grid-3 mt-3">
                <div>
                  <label>Tip</label>
                  <select value={editing.question_type} onChange={(e) => setEditing({ ...editing, question_type: e.target.value })}>
                    <option value="knowledge">Bilgi</option>
                    <option value="behavior">Davranış</option>
                  </select>
                </div>
                <div>
                  <label>Ağırlık</label>
                  <input type="number" step="0.1" value={editing.weight} onChange={(e) => setEditing({ ...editing, weight: e.target.value })} />
                </div>
                <div>
                  <label>Zorluk (1-5)</label>
                  <input type="number" min="1" max="5" value={editing.difficulty_level} onChange={(e) => setEditing({ ...editing, difficulty_level: e.target.value })} />
                </div>
              </div>

              <label style={{ marginTop: 16 }}>Cevap Şıkları</label>
              {editing.answers.map((a, idx) => (
                <div key={idx} className="flex gap-2 items-center mt-2">
                  <input style={{ flex: 1 }} placeholder={`Şık ${idx + 1}`} value={a.option_text} onChange={(e) => updateAnswer(idx, { option_text: e.target.value })} required />
                  <input type="number" style={{ width: 80 }} placeholder="puan" value={a.score_point} onChange={(e) => updateAnswer(idx, { score_point: e.target.value })} />
                  <label className="checkbox-row" style={{ marginTop: 0 }}>
                    <input type="checkbox" checked={!!a.is_correct} onChange={(e) => updateAnswer(idx, { is_correct: e.target.checked })} />
                    Doğru
                  </label>
                  <button type="button" className="btn btn-ghost btn-sm" onClick={() => removeAnswer(idx)} disabled={editing.answers.length <= 2}>×</button>
                </div>
              ))}
              <button type="button" className="btn btn-secondary btn-sm mt-3" onClick={addAnswer}>+ Şık Ekle</button>
            </div>
            <div className="modal__actions">
              <button type="button" className="btn btn-secondary" onClick={() => setEditing(null)}>İptal</button>
              <button type="submit" className="btn btn-primary">Kaydet</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

export default QuestionSetEditor;
