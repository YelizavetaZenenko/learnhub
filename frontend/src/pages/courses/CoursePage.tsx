import { useParams, useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import type { CourseDetail, Role } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { ErrorBox, Loading, PageHeader, useData } from "../../components/ui";
import { courseTabs } from "../../registry";

export function CoursePage() {
  const { id } = useParams();
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const { data: course, error, reload } = useData(() => api<CourseDetail>(`/courses/${id}`), [id]);

  if (error) return <ErrorBox error={error} />;
  if (!course || !user) return <Loading />;

  const role: Role = (course.my_role as Role) || user.role;
  const tabs = courseTabs.filter((t) => t.roles.includes(role));
  const active = tabs.find((t) => t.key === params.get("tab")) || tabs[0];

  return (
    <>
      <PageHeader
        title={course.title}
        subtitle={<>{course.description} · Викладач: {course.teachers.join(", ") || "—"} · Студентів: {course.students}</>}
      />
      <div className="tabs" role="tablist">
        {tabs.map((t) => (
          <button
            key={t.key}
            role="tab"
            className={t.key === active?.key ? "tab active" : "tab"}
            onClick={() => setParams({ tab: t.key })}
          >
            {t.label}
          </button>
        ))}
      </div>
      {active && <active.Component course={course} reload={reload} />}
    </>
  );
}
