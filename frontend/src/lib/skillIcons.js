// Skill group icons: the PNG files in src/assets/icons. Drop a file there and it shows up in the
// admin picker. A group stores the file name without ".png" (e.g. "icons8-idea-96"), so renaming
// a file means choosing that icon again for the groups that used it.
const files = import.meta.glob("../assets/icons/*.png", { eager: true, query: "?url", import: "default" });

export const SKILL_ICONS = Object.entries(files)
  .map(([path, url]) => {
    const key = path.split("/").pop().replace(/\.png$/, "");
    // "icons8-investment-portfolio-96-2" -> "investment portfolio 2"
    const label = key.replace(/^icons8-/, "").replace(/-96(-(\d+))?$/, (_, __, n) => (n ? `-${n}` : "")).replace(/-/g, " ");
    return { key, url, label };
  })
  .sort((a, b) => a.label.localeCompare(b.label));

const byKey = new Map(SKILL_ICONS.map((icon) => [icon.key, icon]));

export const DEFAULT_SKILL_ICON = byKey.has("icons8-development-skill-96") ? "icons8-development-skill-96" : SKILL_ICONS[0]?.key;

/** The icon for a stored key, or null for an old emoji / a file that is gone. */
export const skillIcon = (key) => byKey.get(key) || null;
