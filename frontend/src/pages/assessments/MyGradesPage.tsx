import { api } from "../../api/client";
import type { Course } from "../../api/types";
import { Card, Empty, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";
import { Gradebook } from "./types";

export function MyGradesPage() {
  const { data, error } = useData(async () => {
    const courses = await api<Course[]>("/courses");
    return Promise.all(courses.map(async (c) => ({ course: c, gb: await api<Gradebook>(`/courses/${c.id}/gradebook`) })));
  });
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading />;
  return (
    <>
      <PageHeader title="Мої оцінки" subtitle="Оцінки за завдання і тести в усіх курсах" />
      {data.length === 0 && <Empty>Немає курсів</Empty>}
      {data.map(({ course, gb }) => {
        const row = gb.rows[0];
        const max = gb.columns.reduce((s, c) => s + c.max, 0);
        return (
          <Card key={course.id} title={course.title} actions={row && <b>{row.total} / {max}</b>}>
            {gb.columns.length === 0 ? <p className="muted">Ще немає оцінюваних робіт</p> : (
              <table className="table">
                <thead><tr><th>Робота</th><th>Бал</th><th>Максимум</th></tr></thead>
                <tbody>
                  {gb.columns.map((c) => (
                    <tr key={c.key}>
                      <td>{c.title}</td>
                      <td>{row?.scores[c.key] ?? <span className="muted">—</span>}</td>
                      <td>{c.max}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
        );
      })}
    </>
  );
}
