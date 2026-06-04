import React, { useEffect, useState } from "react";
import api from "../../utils/api";
import config from "../../config/config";
import { getToken } from "../../utils/auth";

const REPORTS = [
  { key: "assessments", label: "Anket Sonuçları", desc: "Tamamlanan anketler ve bireysel skorlar", icon: "📋" },
  { key: "maturity", label: "Kurumsal Olgunluk", desc: "Çok boyutlu olgunluk skorları (YGB 3.2.3)", icon: "📊" },
  { key: "risk", label: "Risk Olayları", desc: "DSEA — operasyonel olaylar", icon: "⚠️" },
  { key: "trainings", label: "Eğitim Atamaları", desc: "Atanan ve tamamlanan eğitimler", icon: "🎓" },
];

function Reports() {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/reports/summary")
      .then((r) => setSummary(r.data))
      .catch((e) => setError(e.response?.data?.error || "Yüklenemedi"))
      .finally(() => setLoading(false));
  }, []);

  const downloadCsv = async (key) => {
    try {
      const res = await fetch(`${config.API_BASE_URL}/reports/${key}.csv`, {
        headers: { Authorization: `Bearer ${getToken()}` },
      });
      if (!res.ok) throw new Error("İndirilemedi");
      const blob = await res.blob();
      const link = document.createElement("a");
      link.href = window.URL.createObjectURL(blob);
      link.download = `${key}.csv`;
      document.body.appendChild(link); link.click(); link.remove();
    } catch (err) { setError(err.message); }
  };

  return (
    <div className="page">
      <div className="page-header">
        <div><h2>Raporlar</h2><p className="text-soft">YGB 3.1.3.4 — Analitik raporlama ve dışa aktarım</p></div>
      </div>
      {error && <div className="alert alert-error">{error}</div>}

      {loading ? <p className="text-muted">Yükleniyor…</p> : summary && (
        <div className="grid grid-4">
          <Kpi label="Aktif Kullanıcı" value={summary.users} accent="var(--info)" />
          <Kpi label="Departman" value={summary.departments} accent="var(--primary)" />
          <Kpi label="Aktif Soru Seti" value={summary.active_question_sets} accent="var(--info)" />
          <Kpi label="Tamamlanan Anket" value={summary.assessments_completed} accent="var(--success)" />
          <Kpi label="Devam Eden Anket" value={summary.assessments_in_progress} accent="var(--warning)" />
          <Kpi label="Ortalama Skor" value={summary.avg_total_score?.toFixed?.(1) || 0} suffix="/100" accent="var(--primary)" />
          <Kpi label="Risk Olayı (90 gün)" value={summary.risk_events_90d} accent="var(--danger)" />
          <Kpi label="Eğitim Tamamlama" value={`${summary.trainings_completed}/${summary.trainings_total}`} suffix={` %${summary.training_completion_rate}`} accent="var(--success)" />
        </div>
      )}

      <h3 style={{ marginTop: 32 }}>Dışa Aktar</h3>
      <div className="grid grid-2 mt-3">
        {REPORTS.map((r) => (
          <div key={r.key} className="card" style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <div style={{ fontSize: 28, width: 52, height: 52, background: "var(--primary-soft)", borderRadius: 12, display: "grid", placeItems: "center" }}>{r.icon}</div>
            <div style={{ flex: 1 }}>
              <div className="font-semibold" style={{ fontSize: 15 }}>{r.label}</div>
              <div className="text-soft text-sm">{r.desc}</div>
            </div>
            <div className="flex gap-2">
              <button className="btn btn-primary btn-sm" onClick={() => downloadCsv(r.key)}>📥 CSV</button>
              <a className="btn btn-ghost btn-sm" href={`${config.API_BASE_URL}/reports/${r.key}.json`} target="_blank" rel="noreferrer">JSON</a>
            </div>
          </div>
        ))}
      </div>

      <p className="text-xs text-muted mt-6">
        CSV dosyaları noktalı virgül ayraçlı ve UTF-8 BOM içerir (Excel uyumlu). JSON çıktısı API token gerektirir.
      </p>
    </div>
  );
}

function Kpi({ label, value, suffix, accent }) {
  return (
    <div className="card" style={{ borderTop: `3px solid ${accent || "var(--primary)"}` }}>
      <div className="card__title">{label}</div>
      <div className="card__value">{value}{suffix && <span className="text-muted text-sm" style={{ fontWeight: 500 }}>{suffix}</span>}</div>
    </div>
  );
}

export default Reports;
