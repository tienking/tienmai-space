// Texts that name the site's owner, taken from the profile (each site has its own).

/** Download name for the resume, same rule as the backend: "Thanh Nhàn" -> Thanh_Nhan_Resume.pdf. */
export function resumeFilename(name) {
  const ascii = (name || "").replace(/đ/g, "d").replace(/Đ/g, "D").normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
  const words = ascii.match(/[A-Za-z0-9]+/g) || [];
  return [...words, "Resume"].join("_") + ".pdf";
}

/** The chatbot's first message. */
export function welcomeText(name) {
  const n = (name || "").trim();
  return n ? `Hey! I'm ${n} — feel free to ask me anything 👋` : "Hey! Feel free to ask me anything 👋";
}
