// Sites built from this codebase. Pick one at build time with SITE=<key> (default: tienmai).
// Each runs its own backend and database; only what has to be known before the profile loads
// (domain, page title, link previews) lives here. Everything else comes from the admin.
export const SITES = {
  tienmai: {
    domain: "tienmai.space",
    name: "Tien Mai",
    title: "Tien Mai Duc – Senior Master Data Operations Analyst",
    description: "Personal portfolio of Tien Mai Duc — Data Analyst with 4+ years in SQL, Python, Power BI, AWS, and Microsoft Fabric. Based in Ho Chi Minh City, Vietnam.",
    shortDescription: "Personal portfolio of Tien Mai Duc — Data Analyst with 4+ years in SQL, Python, Power BI, AWS, and Microsoft Fabric.",
    image: "https://res.cloudinary.com/djohgtlci/image/upload/v1778357271/IMG_20240604_084813_tsdpl6.jpg",
    liveApps: true, // the Live Apps tab lists the apps deployed under this domain
    profileXml: true, // public/profile.xml describes this site's owner
  },
  thanhnhan: {
    domain: "thanhnhan.space",
    name: "Thanh Nhan",
    title: "Thanh Nhan – Portfolio",
    description: "Personal portfolio of Thanh Nhan.",
    shortDescription: "Personal portfolio of Thanh Nhan.",
    image: null,
    liveApps: false,
    profileXml: false,
  },
};

export function getSite(key = "tienmai") {
  const site = SITES[key];
  if (!site) throw new Error(`Unknown SITE "${key}". Known: ${Object.keys(SITES).join(", ")}`);
  return { key, ...site };
}
