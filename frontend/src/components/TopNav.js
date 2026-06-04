import React, { useState } from "react";
import { NavLink, useNavigate, Link } from "react-router-dom";
import { getUser, clearSession } from "../utils/auth";

const NAV = [
  { to: "/", label: "Ana", icon: "◈", roles: null, end: true },
  { to: "/dashboard", label: "Dashboard", icon: "▤", roles: ["admin", "manager"] },
  { to: "/my-assessments", label: "Anketler", icon: "◧", roles: ["user"] },
  { to: "/my-trainings", label: "Eğitim", icon: "◐", roles: ["user"] },
  { to: "/admin/question-sets", label: "Soru Setleri", icon: "▢", roles: ["admin", "manager"] },
  { to: "/admin/assignments", label: "Atamalar", icon: "↗", roles: ["admin", "manager"] },
  { to: "/admin/risk-indicators", label: "Risk", icon: "⚠", roles: ["admin", "manager"] },
  { to: "/admin/training-content", label: "İçerikler", icon: "▦", roles: ["admin", "manager"] },
  { to: "/admin/training-assignments", label: "Eğitim Atama", icon: "⇉", roles: ["admin", "manager"] },
  { to: "/admin/reports", label: "Raporlar", icon: "▥", roles: ["admin", "manager"] },
  { to: "/admin/users", label: "Kullanıcılar", icon: "◉", roles: ["admin"] },
  { to: "/admin/departments", label: "Departman", icon: "◫", roles: ["admin"] },
  { to: "/admin/audit", label: "Audit", icon: "◌", roles: ["admin"] },
];

function TopNav() {
  const navigate = useNavigate();
  const user = getUser();
  const role = user?.role;
  const [open, setOpen] = useState(false);

  const allowed = (it) => !it.roles || it.roles.includes(role);
  const initials = (user?.username || "?").slice(0, 2).toUpperCase();
  const roleLabel = role === "admin" ? "Sistem Yön." : role === "manager" ? "Yönetici" : "Çalışan";

  const handleLogout = () => { clearSession(); navigate("/login"); };

  return (
    <nav className="topnav">
      <div className="topnav__inner">
        <Link to="/" className="brand">
          <div className="brand__mark">A</div>
          <div>
            <div className="brand__name">App<span>Aware</span></div>
            <div className="brand__tag">v1.0 · sec.aware</div>
          </div>
        </Link>

        <div className="topnav__links">
          {NAV.filter(allowed).map((it) => (
            <NavLink
              key={it.to}
              to={it.to}
              end={it.end}
              className={({ isActive }) => `topnav__link${isActive ? " topnav__link--active" : ""}`}
            >
              <span className="topnav__icon">{it.icon}</span>
              {it.label}
            </NavLink>
          ))}
        </div>

        <div className="topnav__user">
          <div className="user-chip">
            <div className="user-chip__avatar">{initials}</div>
            <div className="user-chip__info">
              <div className="user-chip__name">{user?.username}</div>
              <div className="user-chip__role">{roleLabel}</div>
            </div>
          </div>
          <button className="btn-logout" onClick={handleLogout} title="Oturumu Kapat">⏻ exit</button>
        </div>
      </div>
    </nav>
  );
}

export default TopNav;
