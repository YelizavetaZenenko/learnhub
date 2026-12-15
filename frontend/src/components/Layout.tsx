import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { headerWidgets, nav } from "../registry";

const ROLE_LABEL = { ADMIN: "Адміністратор", TEACHER: "Викладач", STUDENT: "Студент" };

export function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  if (!user) return null;
  const items = nav.filter((n) => n.roles.includes(user.role));
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <img src="/favicon.svg" alt="" width={30} height={30} />
          <span>LearnHub</span>
        </div>
        <nav>
          {items.map((n) => (
            <NavLink key={n.to} to={n.to} className={({ isActive }) => (isActive ? "nav-item active" : "nav-item")}>
              <span className="nav-icon" aria-hidden>{n.icon}</span>
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot muted">Платформа дистанційного навчання</div>
      </aside>
      <div className="main">
        <header className="topbar">
          <div />
          <div className="topbar-right">
            {headerWidgets.map((W, i) => (
              <W key={i} />
            ))}
            <div className="user-chip">
              <div className="avatar">{user.full_name.split(" ").map((p) => p[0]).slice(0, 2).join("")}</div>
              <div>
                <div className="user-name">{user.full_name}</div>
                <div className="muted small">{ROLE_LABEL[user.role]}{user.group_name ? ` · ${user.group_name}` : ""}</div>
              </div>
            </div>
            <button
              className="btn btn-ghost"
              onClick={() => {
                logout();
                navigate("/login");
              }}
            >
              Вийти
            </button>
          </div>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
