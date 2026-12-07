(function () {
  if (window.__RE_AI_WIDGET_LOADED__) return;
  window.__RE_AI_WIDGET_LOADED__ = true;

  const scriptTag = document.currentScript;
  const apiKey = scriptTag.getAttribute("data-api-key");
  const apiUrl = scriptTag.getAttribute("data-api-url") || "http://127.0.0.1:8000/api/chat";
  const brandName = scriptTag.getAttribute("data-brand") || "Property Advisor";

  const host = document.createElement("div");
  document.body.appendChild(host);
  const shadow = host.attachShadow({ mode: "closed" });

  shadow.innerHTML = `
    <style>
      .re-btn { position: fixed; bottom: 20px; right: 20px; background: #0f172a; color: #fff; border: none; border-radius: 50px; padding: 14px 20px; font: 600 14px system-ui, sans-serif; cursor: pointer; box-shadow: 0 8px 24px rgba(0,0,0,0.2); z-index: 99999; }
      .re-box { position: fixed; bottom: 80px; right: 20px; width: 360px; max-width: calc(100vw - 32px); height: 480px; background: #fff; border-radius: 14px; box-shadow: 0 12px 32px rgba(0,0,0,0.22); display: none; flex-direction: column; overflow: hidden; font: 14px/1.4 system-ui, sans-serif; z-index: 99999; border: 1px solid #e2e8f0; }
      .re-box.open { display: flex; }
      .re-hdr { background: #0f172a; color: #fff; padding: 14px 16px; font-weight: 600; display: flex; justify-content: space-between; align-items: center; }
      .re-msgs { flex: 1; padding: 14px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; background: #f8fafc; }
      .re-msg { padding: 10px 12px; border-radius: 10px; max-width: 82%; word-wrap: break-word; }
      .re-bot { background: #fff; color: #0f172a; align-self: flex-start; border: 1px solid #e2e8f0; }
      .re-usr { background: #0f172a; color: #fff; align-self: flex-end; }
      .re-form { display: flex; border-top: 1px solid #e2e8f0; background: #fff; }
      .re-in { flex: 1; border: none; padding: 12px; outline: none; font-size: 14px; }
      .re-send { background: #0f172a; color: #fff; border: none; padding: 0 16px; font-weight: 600; cursor: pointer; }
    </style>
    <button class="re-btn" id="toggle">Chat with ${brandName}</button>
    <div class="re-box" id="box">
      <div class="re-hdr"><span>${brandName}</span><span id="close" style="cursor:pointer;">✕</span></div>
      <div class="re-msgs" id="msgs">
        <div class="re-msg re-bot">Hi! Ask me about configurations, pricing, RERA, or site visits.</div>
      </div>
      <form class="re-form" id="form">
        <input class="re-in" id="input" placeholder="Ask about 2/3 BHK, price, location..." required />
        <button class="re-send" type="submit">Send</button>
      </form>
    </div>
  `;

  const box = shadow.getElementById("box");
  const msgs = shadow.getElementById("msgs");
  const input = shadow.getElementById("input");
  const history = [];

  shadow.getElementById("toggle").onclick = () => box.classList.toggle("open");
  shadow.getElementById("close").onclick = () => box.classList.remove("open");

  function addMsg(text, cls) {
    const div = document.createElement("div");
    div.className = `re-msg ${cls}`;
    div.textContent = text;
    msgs.appendChild(div);
    msgs.scrollTop = msgs.scrollHeight;
  }

  shadow.getElementById("form").onsubmit = async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    addMsg(text, "re-usr");

    try {
      const res = await fetch(apiUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ api_key: apiKey, message: text, history }),
      });
      const data = await res.json();
      const reply = data.reply || "Sorry, please try again.";
      addMsg(reply, "re-bot");
      history.push({ role: "user", content: text }, { role: "assistant", content: reply });
    } catch {
      addMsg("Connection error. Please try again.", "re-bot");
    }
  };
})();