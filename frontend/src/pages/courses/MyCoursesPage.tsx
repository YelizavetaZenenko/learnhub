import { Link, useNavigate } from "react-router-dom";
import { api } from "../../api/client";
import type { Course } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { Badge, Empty, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";

export function MyCoursesPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { data, error } = useData(() => api<Course[]>("/courses"));
  return (
    <>
      <PageHeader
        title="Мої курси"
        subtitle={user?.role === "TEACHER" ? "Курси, які ви викладаєте" : "Курси, на які вас зараховано"}
      />
      <ErrorBox error={error} />
      {!data ? (
        <Loading />
      ) : data.length === 0 ? (
        <Empty>Поки що немає курсів. Зверніться до адміністратора.</Empty>
      ) : (
        <div className="grid">
          {data.map((c) => (
            <div key={c.id} className="card course-card" onClick={() => navigate(`/courses/${c.id}`)}>
              <div className="row">
                <h2>
                  <Link to={`/courses/${c.id}`} onClick={(e) => e.stopPropagation()}>{c.title}</Link>
                </h2>
                <span className="spacer" />
                {c.my_role === "TEACHER" && <Badge tone="blue">Викладаю</Badge>}
              </div>
              <p>{c.description || "Без опису"}</p>
              <div className="course-meta">
                <span>👩‍🏫 {c.teachers.join(", ") || "—"}</span>
                <span>👥 {c.students} студ.</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
