/* The whole repo folder is published, so notes, page generators and their data would open for anyone.
   This asks for a password (any username) before serving them. The password is the INTERNAL_PASSWORD
   environment variable in Netlify, never in this repo. If it is not set, the files stay locked. */
const INTERNAL = /^_|\.(md|py)\b|^preview-readme|^vercel\.json/;

export default async (request, context) => {
  let parts;
  try { parts = decodeURIComponent(new URL(request.url).pathname).toLowerCase().split(/[\\/]+/).filter(Boolean); }
  catch { return new Response("Bad request", { status: 400 }); }
  if (parts[0] !== "netlify" && !parts.some(p => INTERNAL.test(p))) return;

  const password = Netlify.env.get("INTERNAL_PASSWORD");
  let given = "";
  try { given = atob((request.headers.get("authorization") || "").replace(/^basic /i, "")).replace(/^[^:]*:/, ""); } catch { /* not a valid header: treated as no password */ }
  const headers = { "cache-control": "no-store", "x-robots-tag": "noindex" };
  if (!password || given !== password) return new Response("Password needed", { status: 401, headers: { ...headers, "www-authenticate": 'Basic realm="Spring Money internal"' } });
  const response = await context.next();
  Object.entries(headers).forEach(([k, v]) => response.headers.set(k, v));
  return response;
};

export const config = { path: "/*", excludedPath: ["/assets/*", "/fonts/*"] };
