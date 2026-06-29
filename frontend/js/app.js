/* app.js — main app init and orchestration */
const App = {
  els: {},
  streaming: false,

  init() {
    this.els.input = document.getElementById("message-input");
    this.els.analyze = document.getElementById("analyze-btn");
    this.els.mount = document.getElementById("result-mount");
    this.els.history = document.getElementById("history-list");

    this.els.mount.innerHTML = ResultCard.empty();

    this.els.analyze.addEventListener("click", () => this.analyze());
    this.els.input.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") this.analyze();
    });

    this.loadHistory();
  },

  async analyze() {
    const message = this.els.input.value.trim();
    if (!message) {
      Toast.error("Please enter a message first.");
      return;
    }
    if (this.streaming) return;
    this.streaming = true;
    this.els.analyze.disabled = true;

    this.els.mount.innerHTML = MessageCard.render(message) + ResultCard.loading();

    let replyText = "";
    Stream.run(message, {
      onMeta: (meta) => {
        // Replace loading card with the result shell (keep message card).
        this.els.mount.innerHTML =
          MessageCard.render(message) + ResultCard.shell(meta);
        const body = document.getElementById("reply-body");
        body.innerHTML = '<span class="stream-cursor"></span>';
      },
      onToken: (ch) => {
        replyText += ch;
        const body = document.getElementById("reply-body");
        if (body) {
          body.innerHTML =
            esc(replyText) + '<span class="stream-cursor"></span>';
          body.scrollTop = body.scrollHeight;
        }
      },
      onDone: (msg) => {
        const body = document.getElementById("reply-body");
        if (body) body.textContent = msg.reply || replyText;
        ResultCard.addCopyButton(msg.reply || replyText);
        this.finish();
        this.loadHistory();
        Toast.success("Analysis complete");
      },
      onError: (detail) => {
        this.els.mount.innerHTML =
          MessageCard.render(message) +
          `<div class="card"><div class="empty-state" style="color:var(--negative)">${esc(detail)}</div></div>`;
        this.finish();
        Toast.error(detail);
      },
    });
  },

  finish() {
    this.streaming = false;
    this.els.analyze.disabled = false;
  },

  async loadHistory() {
    try {
      const rows = await API.history();
      if (!rows.length) {
        this.els.history.innerHTML =
          '<div class="empty-state">No messages yet.</div>';
        return;
      }
      this.els.history.innerHTML = rows
        .map((r) => {
          const abbr = CAT_ABBREV[r.category] || "GQ";
          const time = new Date(r.created_at).toLocaleString();
          return `<div class="history-item" data-id="${r.id}">
              <span class="cat-pill">${esc(abbr)}</span>
              <div style="flex:1;min-width:0">
                <div class="snippet">${esc(r.content)}</div>
                <div class="meta">${esc(time)} · ${esc(r.sentiment)}</div>
              </div>
            </div>`;
        })
        .join("");
      // Click to re-open a past result.
      this.els.history.querySelectorAll(".history-item").forEach((el) => {
        el.addEventListener("click", () => {
          const row = rows.find((r) => String(r.id) === el.dataset.id);
          if (row) ResultCard.full(row);
        });
      });
    } catch (err) {
      this.els.history.innerHTML =
        `<div class="empty-state">Could not load history.</div>`;
    }
  },
};

document.addEventListener("DOMContentLoaded", () => App.init());
