import { skillIcon } from "../lib/skillIcons";

// A skill group's icon from the icon set. Groups saved before the set still hold an emoji: it is
// shown as it is until another icon is chosen in the admin.
export default function SkillIcon({ icon, size }) {
  const found = skillIcon(icon);
  if (!found) return <span style={{ fontSize: Math.round(size * 0.8), lineHeight: 1 }}>{icon}</span>;
  return <img src={found.url} alt="" title={found.label} draggable={false} loading="lazy" style={{ width: size, height: size, objectFit: "contain", display: "block" }} />;
}
