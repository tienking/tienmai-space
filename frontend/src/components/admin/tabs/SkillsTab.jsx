import { useState, useRef, useEffect } from "react";
import { TabCard, Field, SmallBtn, inputStyle } from "../shared";
import SkillIcon from "../../SkillIcon";
import { SKILL_ICONS, DEFAULT_SKILL_ICON, skillIcon } from "../../../lib/skillIcons";

// ── Icon dropdown picker (the icon set in src/assets/icons) ───────────────────
function IconPicker({ value, onChange }) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const ref = useRef(null);
  const current = skillIcon(value);

  useEffect(() => {
    if (!open) return;
    const handler = e => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [open]);

  const q = query.trim().toLowerCase();
  const shown = q ? SKILL_ICONS.filter(icon => icon.label.includes(q)) : SKILL_ICONS;

  return (
    <div ref={ref} style={{ position: "relative", display: "inline-block" }}>
      <button
        type="button"
        onClick={() => { setOpen(o => !o); setQuery(""); }}
        title={current ? current.label : "Old emoji icon: choose one from the set"}
        style={{
          display: "flex", alignItems: "center", gap: 8,
          padding: "7px 12px", borderRadius: 9,
          border: `1px solid ${current ? "var(--border)" : "var(--accent-border)"}`, background: "var(--bg-card)",
          color: "var(--text-muted)", cursor: "pointer", transition: "border-color .15s",
        }}
      >
        <SkillIcon icon={value} size={22} />
        <span style={{ fontSize: 11, fontFamily: "var(--font-display)", color: current ? undefined : "var(--accent)" }}>
          {current ? "Change" : "Choose new"} {open ? "▴" : "▾"}
        </span>
      </button>

      {open && (
        <>
          <style>{`
            .ikp-scroll { scrollbar-width: thin; scrollbar-color: rgba(255,255,255,0.18) transparent; }
            .ikp-scroll::-webkit-scrollbar { width: 4px; }
            .ikp-scroll::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.22); border-radius: 10px; }
            .ikp-scroll::-webkit-scrollbar-track { background: transparent; margin: 8px 0; }
          `}</style>
          {/* outer: border + radius + shadow — overflow:hidden clips scroll container at corners */}
          <div style={{
            position: "absolute", top: "calc(100% + 6px)", right: 0, zIndex: 200,
            border: "1px solid var(--border)", borderRadius: 12, background: "var(--bg-surface)",
            boxShadow: "0 8px 28px rgba(0,0,0,0.45)", overflow: "hidden", width: 288, maxWidth: "calc(100vw - 32px)",
          }}>
            <div style={{ padding: "10px 10px 6px" }}>
              <input
                type="search" aria-label="Search icons" placeholder={`Search ${SKILL_ICONS.length} icons…`} autoFocus
                value={query} onChange={e => setQuery(e.target.value)}
                onKeyDown={e => { if (e.key === "Escape") setOpen(false); }}
                style={{ ...inputStyle, padding: "6px 10px", fontSize: 12 }}
              />
            </div>
            {/* inner: scrollable grid */}
            <div className="ikp-scroll" role="listbox" aria-label="Icons" style={{
              maxHeight: 240, overflowY: "auto", overflowX: "hidden",
              padding: "4px 12px 10px 10px",
              display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 4,
            }}>
              {shown.map(icon => (
                <button
                  key={icon.key}
                  type="button"
                  role="option"
                  aria-selected={value === icon.key}
                  aria-label={icon.label}
                  title={icon.label}
                  onClick={() => { onChange(icon.key); setOpen(false); }}
                  style={{
                    padding: 5, borderRadius: 6, aspectRatio: "1",
                    border: value === icon.key ? "2px solid var(--accent)" : "1px solid transparent",
                    background: value === icon.key ? "var(--accent-dim)" : "transparent",
                    cursor: "pointer", transition: "background .1s",
                    display: "flex", alignItems: "center", justifyContent: "center",
                  }}
                  onMouseEnter={e => { if (icon.key !== value) e.currentTarget.style.background = "var(--bg-card)"; }}
                  onMouseLeave={e => { if (icon.key !== value) e.currentTarget.style.background = "transparent"; }}
                >
                  <img src={icon.url} alt="" loading="lazy" draggable={false} style={{ width: 28, height: 28, objectFit: "contain" }} />
                </button>
              ))}
              {!shown.length && <p style={{ gridColumn: "1 / -1", fontSize: 12, color: "var(--text-muted)", textAlign: "center", padding: "12px 0" }}>No icon matches "{query.trim()}"</p>}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

// ── Tab ────────────────────────────────────────────────────────────────────────
export default function SkillsTab({ profile, onSave, saving }) {
  const rawSkills = profile.skills || [];
  const isGrouped = rawSkills.length > 0 && typeof rawSkills[0] === "object";

  const initGroups = () => {
    if (isGrouped) return rawSkills.map(g => ({ group: g.group || "", icon: g.icon || DEFAULT_SKILL_ICON, items: (g.items || []).join(", ") }));
    return rawSkills.length > 0 ? [{ group: "General", icon: DEFAULT_SKILL_ICON, items: rawSkills.join(", ") }] : [{ group: "", icon: DEFAULT_SKILL_ICON, items: "" }];
  };

  const [groups, setGroups] = useState(initGroups);

  const addGroup    = ()      => setGroups(p => [...p, { group: "", icon: DEFAULT_SKILL_ICON, items: "" }]);
  const removeGroup = i       => setGroups(p => p.filter((_, idx) => idx !== i));
  const updateGroup = (i,k,v) => setGroups(p => p.map((g, idx) => idx === i ? { ...g, [k]: v } : g));
  const moveUp      = i       => { if (i === 0) return; const l = [...groups]; [l[i-1], l[i]] = [l[i], l[i-1]]; setGroups(l); };
  const moveDown    = i       => { if (i === groups.length - 1) return; const l = [...groups]; [l[i], l[i+1]] = [l[i+1], l[i]]; setGroups(l); };

  const handleSave = async () => {
    const skills = groups.map(g => ({
      group: g.group.trim(),
      icon: g.icon || DEFAULT_SKILL_ICON,
      items: g.items.split(",").map(s => s.trim()).filter(Boolean),
    })).filter(g => g.items.length > 0);
    await onSave({ skills });
    setGroups(skills.map(g => ({ group: g.group, icon: g.icon, items: g.items.join(", ") })));
  };

  return (
    <TabCard title="Skills" onSave={handleSave} saving={saving}
      footer={<button onClick={addGroup} style={{ width: "100%", padding: "10px", borderRadius: 10, border: "1px dashed var(--border)", background: "none", color: "var(--text-muted)", fontSize: 13, cursor: "pointer", fontFamily: "var(--font-display)" }}>+ Add Group</button>}
    >
      {groups.map((g, i) => (
        <div key={i} style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 12, padding: 16, marginBottom: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}>
            <span style={{ fontSize: 12, color: "var(--text-muted)", fontFamily: "var(--font-mono)" }}>Group #{i + 1}</span>
            <div style={{ display: "flex", gap: 6 }}>
              <SmallBtn onClick={() => moveUp(i)} disabled={i === 0}>↑</SmallBtn>
              <SmallBtn onClick={() => moveDown(i)} disabled={i === groups.length - 1}>↓</SmallBtn>
              <SmallBtn onClick={() => removeGroup(i)} danger>✕</SmallBtn>
            </div>
          </div>
          <div style={{ display: "flex", gap: 12, marginBottom: 14 }}>
            <div style={{ flex: 1 }}>
              <Field label="Group Name">
                <input value={g.group} onChange={e => updateGroup(i, "group", e.target.value)} placeholder="e.g. Languages, Frameworks, Tools" style={inputStyle} />
              </Field>
            </div>
            <div>
              <Field label="Icon">
                <IconPicker value={g.icon} onChange={v => updateGroup(i, "icon", v)} />
              </Field>
            </div>
          </div>
          <Field label="Skills (comma separated)">
            <textarea value={g.items} onChange={e => updateGroup(i, "items", e.target.value)} rows={2} placeholder="e.g. Python, SQL, JavaScript" style={{ ...inputStyle, resize: "vertical" }} />
          </Field>
        </div>
      ))}
    </TabCard>
  );
}
