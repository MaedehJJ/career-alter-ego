// Cloudflare Worker that passes the assistant's notifications on to Telegram.
// Hugging Face Spaces cannot reach api.telegram.org, but they can reach this Worker.
//
// It only forwards the two calls the assistant makes (sendMessage, getChat), and only
// for your bot when the Worker variable ALLOWED_BOT_ID is set (the digits before the
// colon in your bot token). It stores and logs nothing.

const ALLOWED_METHODS = new Set(["sendMessage", "getChat"]);

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const match = url.pathname.match(/^\/bot(\d+):[A-Za-z0-9_-]+\/([A-Za-z]+)$/);
    if (!match || !ALLOWED_METHODS.has(match[2])) {
      return new Response("Not found", { status: 404 });
    }
    if (env.ALLOWED_BOT_ID && match[1] !== String(env.ALLOWED_BOT_ID).trim()) {
      return new Response("Forbidden", { status: 403 });
    }
    if (request.method !== "GET" && request.method !== "POST") {
      return new Response("Method not allowed", { status: 405 });
    }
    const target = "https://api.telegram.org" + url.pathname + url.search;
    return fetch(target, {
      method: request.method,
      headers: { "content-type": request.headers.get("content-type") || "application/json" },
      body: request.method === "POST" ? await request.text() : undefined,
    });
  },
};
