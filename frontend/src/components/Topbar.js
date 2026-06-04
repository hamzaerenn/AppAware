import React from "react";
import { useLocation } from "react-router-dom";

const TITLES = {
  "/": { crumb: "home", title: "Genel Bakış", sub: "Kişisel güvenlik farkındalık özetiniz" },
  "/my-assessments": { crumb: "user / assessments", title: "Anketlerim", sub: "Size atanan farkındalık ölçümleri" },
  "/my-trainings": { crumb: "user / trainings", title: "Eğitimlerim", sub: "Atanan mikro öğrenme modülleri" },
  "/dashboard": { crumb: "ayp / dashboard", title: "Çok Boyutlu Olgunluk Skoru", sub: "Farkındalık × operasyonel risk ağırlıklı skor (YGB 3.2.3)" },
  "/admin/reports": { crumb: "ayp / reports", title: "Analitik Raporlar", sub: "CSV / JSON dışa aktarım" },
  "/admin/question-sets": { crumb: "ayp / question-sets", title: "Soru Setleri", sub: "Anket / ölçüm tasarımı" },
  "/admin/assignments": { crumb: "ayp / assignments", title: "Anket Atamaları", sub: "Kullanıcılara anket gönderme" },
  "/admin/risk-indicators": { crumb: "dsea / events", title: "Risk Olayları", sub: "SIEM / DLP / EDR — operasyonel risk göstergeleri" },
  "/admin/training-content": { crumb: "ayp / training", title: "Eğitim İçerikleri", sub: "Mikro öğrenme materyali yönetimi" },
  "/admin/training-assignments": { crumb: "ayp / training-assignments", title: "Eğitim Atamaları", sub: "Manuel + otomatik (zayıf alan bazlı) atama" },
  "/admin/departments": { crumb: "system / departments", title: "Departmanlar", sub: "Kurumsal hiyerarşi" },
  "/admin/users": { crumb: "system / users", title: "Kullanıcılar", sub: "Kullanıcı, rol ve departman atamaları" },
  "/admin/audit": { crumb: "system / audit-log", title: "Denetim İzleri", sub: "YGB 3.2.1.3 — login olayları" },
};

function Topbar() {
  const { pathname } = useLocation();
  let info = TITLES[pathname];
  if (!info) {
    const key = Object.keys(TITLES).find((k) => k !== "/" && pathname.startsWith(k));
    info = key ? TITLES[key] : { crumb: "appaware", title: "AppAware", sub: "" };
  }
  return (
    <div className="page-bar">
      <div className="page-bar__inner">
        <div className="page-bar__crumb">$ {info.crumb}</div>
        <div className="page-bar__title">{info.title}</div>
        {info.sub && <div className="page-bar__sub">{info.sub}</div>}
      </div>
    </div>
  );
}

export default Topbar;
