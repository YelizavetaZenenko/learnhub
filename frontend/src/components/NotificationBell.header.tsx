import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { api } from "../api/client";

function NotificationBell() {
  const [unread, setUnread] = useState(0);
  const navigate = useNavigate();
  const location = useLocation();
  useEffect(() => {
    let alive = true;
    const load = () => api<{ unread: number }>("/notifications").then((r) => alive && setUnread(r.unread)).catch(() => null);
    load();
    const t = window.setInterval(load, 30000);
    return () => {
      alive = false;
      window.clearInterval(t);
    };
  }, [location.pathname]);
  return (
    <button className="btn btn-ghost bell" onClick={() => navigate("/notifications")} aria-label="Сповіщення">
      🔔{unread > 0 && <span className="bell-count">{unread}</span>}
    </button>
  );
}

export const widget = NotificationBell;
