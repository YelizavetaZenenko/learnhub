import { FormEvent, useState } from "react";
import { api, uploadFile } from "../../api/client";
import type { CourseDetail, Material } from "../../api/types";
import { Badge, Empty, ErrorBox, fmtDate } from "../../components/ui";
import type { CourseTab } from "../../registry";

const ICON = { TEXT: "📄", LINK: "🔗", FILE: "📎" };

function MaterialRow({ m, canEdit, onChange }: { m: Material; canEdit: boolean; onChange: () => void }) {
  async function download() {
    const { url } = await api<{ url: string }>(`/materials/${m.id}/download`);
    window.open(url, "_blank");
  }
  return (
    <div className={m.is_visible ? "material" : "material hidden"}>
      <div className="material-icon">{ICON[m.kind]}</div>
      <div style={{ flex: 1 }}>
        <div className="row">
          <h3>{m.title}</h3>
          {!m.is_visible && <Badge tone="amber">Відкриється {fmtDate(m.visible_from)}</Badge>}
        </div>
        {m.body && <p>{m.body}</p>}
        {m.url && (
          <p>
            <a href={m.url} target="_blank" rel="noreferrer">{m.url}</a>
          </p>
        )}
        {m.file_name && (
          <p>
            <button className="btn btn-sm btn-ghost" onClick={download}>⬇ {m.file_name}</button>
          </p>
        )}
      </div>
      {canEdit && (
        <button
          className="btn btn-sm btn-danger"
          onClick={async () => {
            if (confirm(`Видалити «${m.title}»?`)) {
              await api(`/materials/${m.id}`, { method: "DELETE" });
              onChange();
            }
          }}
        >
          Видалити
        </button>
      )}
    </div>
  );
}

function AddMaterial({ sectionId, onDone }: { sectionId: number; onDone: () => void }) {
  const [kind, setKind] = useState<"TEXT" | "LINK" | "FILE">("FILE");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [url, setUrl] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [visibleFrom, setVisibleFrom] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      let file_key: string | undefined;
      if (kind === "FILE") {
        if (!file) throw new Error("Оберіть файл");
        const up = await api<{ url: string; file_key: string }>(`/sections/${sectionId}/materials/upload-url`, {
          method: "POST",
          body: { file_name: file.name, size: file.size, content_type: file.type },
        });
        await uploadFile(up.url, file);
        file_key = up.file_key;
      }
      await api(`/sections/${sectionId}/materials`, {
        method: "POST",
        body: {
          title, kind, body: body || null, url: url || null, file_key, file_name: file?.name,
          visible_from: visibleFrom ? new Date(visibleFrom).toISOString() : null,
        },
      });
      onDone();
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="material" onSubmit={submit} style={{ display: "block", background: "#fbfcfb" }}>
      <div className="form-grid">
        <label className="field"><span>Назва матеріалу</span>
          <input value={title} onChange={(e) => setTitle(e.target.value)} required /></label>
        <label className="field"><span>Тип</span>
          <select value={kind} onChange={(e) => setKind(e.target.value as typeof kind)}>
            <option value="FILE">Файл</option><option value="TEXT">Текст</option><option value="LINK">Посилання</option>
          </select></label>
        <label className="field"><span>Відкрити з (необов'язково)</span>
          <input type="datetime-local" value={visibleFrom} onChange={(e) => setVisibleFrom(e.target.value)} /></label>
      </div>
      {kind === "TEXT" && <label className="field"><span>Текст</span>
        <textarea value={body} onChange={(e) => setBody(e.target.value)} /></label>}
      {kind === "LINK" && <label className="field"><span>Посилання</span>
        <input type="url" value={url} onChange={(e) => setUrl(e.target.value)} required /></label>}
      {kind === "FILE" && <label className="field"><span>Файл (до 50 МБ)</span>
        <input type="file" onChange={(e) => setFile(e.target.files?.[0] || null)} /></label>}
      <ErrorBox error={error} />
      <button className="btn btn-primary" disabled={busy}>{busy ? "Збереження…" : "Додати матеріал"}</button>
    </form>
  );
}

function MaterialsTab({ course, reload }: { course: CourseDetail; reload: () => void }) {
  const canEdit = course.my_role === "TEACHER" || course.my_role === "ADMIN";
  const [adding, setAdding] = useState<number | null>(null);
  const [newSection, setNewSection] = useState("");
  const [error, setError] = useState<unknown>(null);

  async function addSection(e: FormEvent) {
    e.preventDefault();
    try {
      await api(`/courses/${course.id}/sections`, { method: "POST", body: { title: newSection } });
      setNewSection("");
      reload();
    } catch (err) {
      setError(err);
    }
  }

  return (
    <div>
      {course.sections.length === 0 && <Empty>У курсі ще немає розділів.</Empty>}
      {course.sections.map((s) => (
        <div className="section" key={s.id}>
          <div className="section-head">
            <h3>{s.title}</h3>
            {canEdit && (
              <button className="btn btn-sm" onClick={() => setAdding(adding === s.id ? null : s.id)}>
                {adding === s.id ? "Скасувати" : "+ Матеріал"}
              </button>
            )}
          </div>
          {adding === s.id && <AddMaterial sectionId={s.id} onDone={() => { setAdding(null); reload(); }} />}
          {s.materials.length === 0 && adding !== s.id && <div className="material muted">Матеріалів ще немає</div>}
          {s.materials.map((m) => <MaterialRow key={m.id} m={m} canEdit={canEdit} onChange={reload} />)}
        </div>
      ))}
      {canEdit && (
        <form className="row" onSubmit={addSection}>
          <input placeholder="Назва нового розділу, напр. «Тиждень 4»" value={newSection}
            onChange={(e) => setNewSection(e.target.value)} required style={{ maxWidth: 420 }} />
          <button className="btn btn-primary">Додати розділ</button>
          <ErrorBox error={error} />
        </form>
      )}
    </div>
  );
}

export const tab: CourseTab = {
  key: "materials", label: "Матеріали", order: 10, roles: ["STUDENT", "TEACHER", "ADMIN"], Component: MaterialsTab,
};
