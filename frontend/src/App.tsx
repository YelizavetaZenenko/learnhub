import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { ReactElement } from "react";
import { useAuth } from "./auth/AuthContext";
import { Layout } from "./components/Layout";
import { Loading } from "./components/ui";
import { LoginPage } from "./pages/LoginPage";
import { routes } from "./registry";
import type { Role } from "./api/types";

function Guard({ roles, children }: { roles?: Role[]; children: ReactElement }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Loading />;
  if (!user) return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />;
  return children;
}

function Home() {
  const { user } = useAuth();
  return <Navigate to={user?.role === "ADMIN" ? "/admin/courses" : "/courses"} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Guard><Layout /></Guard>}>
        <Route index element={<Home />} />
        {routes.map((r) => (
          <Route key={r.path} path={r.path} element={<Guard roles={r.roles}>{r.element}</Guard>} />
        ))}
        <Route path="*" element={<Home />} />
      </Route>
    </Routes>
  );
}
