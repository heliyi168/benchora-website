import type { Context } from "https://edge.netlify.com";

const AI_HOSTS = [
  "chatgpt.com",
  "chat.openai.com",
  "perplexity.ai",
  "claude.ai",
  "gemini.google.com",
  "copilot.microsoft.com",
  "you.com",
];
const SEARCH_HOSTS = [
  "google.",
  "bing.com",
  "search.yahoo.",
  "duckduckgo.com",
  "baidu.com",
  "ecosia.org",
  "yandex.",
];

function isHost(host: string, candidate: string): boolean {
  return host === candidate || host.endsWith(`.${candidate}`);
}

export default async (request: Request, context: Context): Promise<Response> => {
  const url = new URL(request.url);
  const referrer = request.headers.get("referer") || "";
  let referrerHost = "";
  try {
    referrerHost = referrer ? new URL(referrer).hostname.toLowerCase() : "";
  } catch {
    referrerHost = "";
  }

  const utmSource = (url.searchParams.get("utm_source") || "").toLowerCase();
  const utmMedium = (url.searchParams.get("utm_medium") || "").toLowerCase();
  const aiReferral = AI_HOSTS.some((host) => isHost(referrerHost, host)) ||
    /(chatgpt|openai|perplexity|claude|gemini|copilot|you\.com)/i.test(utmSource);
  const organicSearch = SEARCH_HOSTS.some((host) => referrerHost.includes(host)) ||
    ["organic", "organic_search"].includes(utmMedium);

  const channel = aiReferral
    ? "ai_referral"
    : organicSearch
      ? "organic_search"
      : utmSource
        ? "campaign"
        : referrerHost
          ? "referral"
          : "direct_or_unknown";

  // Deliberately omit IP address, full query string, cookies and user identifiers.
  console.log(JSON.stringify({
    event: "benchora_traffic_classification",
    channel,
    referrer_host: referrerHost || null,
    path: url.pathname,
    method: request.method,
    timestamp: new Date().toISOString(),
  }));

  return context.next();
};
