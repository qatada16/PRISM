/* admin.js — admin panel logic */
const Admin = {
  state: { catalog: {}, settings: {}, categories: [], masks: {}, defaultPrompt: "" },

  async init() {
    try {
      const [catalog, data] = await Promise.all([API.catalog(), API.getSettings()]);
      this.state.catalog = catalog;
      this.state.settings = data.settings;
      this.state.categories = data.categories;
      this.state.masks = data.api_key_masks;
      this.state.defaultPrompt = data.default_system_prompt;

      this.renderModelSelect();
      this.renderKeys();
      this.renderPrompt();
      this.renderReplyStyle(data.tones);
      this.renderCategories();
      this.bindSave();
      this.bindHistory();
      this.bindDangerZone();
      this.loadHistory();
    } catch (err) {
      Toast.error("Failed to load admin: " + err.message);
    }
  },

  // --- 1. Model select ---
  renderModelSelect() {
    const sel = document.getElementById("model-select");
    const active = `${this.state.settings.active_provider}::${this.state.settings.active_model}`;
    let html = "";
    for (const [provider, group] of Object.entries(this.state.catalog)) {
      html += `<optgroup label="${esc(group.label)}">`;
      for (const m of group.models) {
        const val = `${provider}::${m.id}`;
        const free = m.free ? "  ✓ FREE" : "  (paid)";
        html += `<option value="${esc(val)}" ${val === active ? "selected" : ""}>${esc(m.id)}${free}</option>`;
      }
      html += `</optgroup>`;
    }
    sel.innerHTML = html;
  },

  // --- 1b. API keys per provider ---
  renderKeys() {
    const wrap = document.getElementById("keys-container");
    wrap.innerHTML = Object.entries(this.state.catalog)
      .map(([provider, group]) => {
        const mask = this.state.masks[provider];
        const maskHtml = mask
          ? `<span class="key-mask">saved: ${esc(mask)}</span>`
          : `<span class="key-mask">no key saved</span>`;
        const firstModel = group.models[0].id;
        return `
          <div class="key-row" data-provider="${esc(provider)}" data-model="${esc(firstModel)}">
            <div class="field">
              <label class="field-label">${esc(group.label)} ${maskHtml}</label>
              <input class="input key-input" type="password" placeholder="Paste API key…" />
            </div>
            <button class="btn btn-accent key-save">Save</button>
            <button class="btn key-test">Test Connection</button>
            <div class="test-result" style="flex-basis:100%"></div>
          </div>`;
      })
      .join("");

    wrap.querySelectorAll(".key-row").forEach((row) => {
      const provider = row.dataset.provider;
      const model = row.dataset.model;
      const input = row.querySelector(".key-input");
      const result = row.querySelector(".test-result");

      row.querySelector(".key-save").addEventListener("click", async () => {
        if (!input.value.trim()) return Toast.error("Enter a key first.");
        try {
          const r = await API.saveKey(provider, input.value.trim());
          this.state.masks[provider] = r.mask;
          input.value = "";
          this.renderKeys();
          Toast.success(`${provider} key saved`);
        } catch (e) { Toast.error(e.message); }
      });

      row.querySelector(".key-test").addEventListener("click", async () => {
        result.textContent = "Testing…";
        result.className = "test-result";
        try {
          const key = input.value.trim() || null;
          const r = await API.testConnection(provider, model, key);
          result.textContent = r.ok ? `✓ ${r.message}` : `✗ ${r.message}`;
          result.className = "test-result " + (r.ok ? "ok" : "fail");
        } catch (e) {
          result.textContent = "✗ " + e.message;
          result.className = "test-result fail";
        }
      });
    });
  },

  // --- 2. Prompt ---
  renderPrompt() {
    const ta = document.getElementById("system-prompt");
    const count = document.getElementById("prompt-chars");
    ta.value = this.state.settings.system_prompt || this.state.defaultPrompt;
    const update = () => (count.textContent = ta.value.length);
    update();
    ta.addEventListener("input", update);
    document.getElementById("reset-prompt").addEventListener("click", () => {
      ta.value = this.state.defaultPrompt;
      update();
      Toast.show("Prompt reset to default (remember to Save).");
    });
  },

  // --- 3. Reply style ---
  renderReplyStyle(tones) {
    const toneSel = document.getElementById("tone-select");
    toneSel.innerHTML = tones
      .map((t) => `<option ${t === this.state.settings.tone ? "selected" : ""}>${esc(t)}</option>`)
      .join("");
    document.getElementById("company-name").value = this.state.settings.company_name || "";
    document.getElementById("signoff").value = this.state.settings.signoff || "";

    const slider = document.getElementById("max-words");
    const val = document.getElementById("max-words-val");
    slider.value = this.state.settings.max_words || "150";
    val.textContent = slider.value;
    slider.addEventListener("input", () => (val.textContent = slider.value));
  },

  // --- 4. Categories (toggle + drag reorder) ---
  renderCategories() {
    const list = document.getElementById("cat-list");
    const draw = () => {
      list.innerHTML = this.state.categories
        .map(
          (c, i) => `
          <div class="cat-item" draggable="true" data-index="${i}">
            <span class="grip">⠿</span>
            <span class="cat-name">${esc(c.name)}</span>
            <label class="switch">
              <input type="checkbox" data-index="${i}" ${c.enabled ? "checked" : ""} />
              <span class="track"></span>
            </label>
          </div>`
        )
        .join("");

      list.querySelectorAll('input[type="checkbox"]').forEach((cb) => {
        cb.addEventListener("change", () => {
          this.state.categories[+cb.dataset.index].enabled = cb.checked;
        });
      });
      this.bindDrag(list, draw);
    };
    draw();
  },

  bindDrag(list, redraw) {
    let dragIdx = null;
    list.querySelectorAll(".cat-item").forEach((item) => {
      item.addEventListener("dragstart", () => {
        dragIdx = +item.dataset.index;
        item.classList.add("dragging");
      });
      item.addEventListener("dragend", () => item.classList.remove("dragging"));
      item.addEventListener("dragover", (e) => {
        e.preventDefault();
        item.classList.add("drag-over");
      });
      item.addEventListener("dragleave", () => item.classList.remove("drag-over"));
      item.addEventListener("drop", (e) => {
        e.preventDefault();
        item.classList.remove("drag-over");
        const dropIdx = +item.dataset.index;
        if (dragIdx === null || dragIdx === dropIdx) return;
        const arr = this.state.categories;
        const [moved] = arr.splice(dragIdx, 1);
        arr.splice(dropIdx, 0, moved);
        dragIdx = null;
        redraw();
      });
    });
  },

  // --- Save all ---
  bindSave() {
    document.getElementById("save-settings").addEventListener("click", async () => {
      const [provider, model] = document
        .getElementById("model-select")
        .value.split("::");
      const payload = {
        active_provider: provider,
        active_model: model,
        system_prompt: document.getElementById("system-prompt").value,
        tone: document.getElementById("tone-select").value,
        max_words: document.getElementById("max-words").value,
        company_name: document.getElementById("company-name").value,
        signoff: document.getElementById("signoff").value,
      };
      try {
        await API.saveSettings(payload);
        await API.saveCategories(this.state.categories);
        Toast.success("Settings saved");
      } catch (e) { Toast.error(e.message); }
    });
  },

  // --- 5. History table ---
  bindHistory() {
    const refresh = () => this.loadHistory();
    document.getElementById("hist-search").addEventListener("input", debounce(refresh, 300));
    document.getElementById("hist-category").addEventListener("change", refresh);
    document.getElementById("hist-sentiment").addEventListener("change", refresh);
    document.getElementById("export-csv").addEventListener("click", () => {
      window.location.href = API.exportUrl();
    });

    // Populate category filter from enabled categories.
    const catSel = document.getElementById("hist-category");
    this.state.categories.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c.name;
      opt.textContent = c.name;
      catSel.appendChild(opt);
    });
  },

  async loadHistory() {
    const params = {
      search: document.getElementById("hist-search").value,
      category: document.getElementById("hist-category").value,
      sentiment: document.getElementById("hist-sentiment").value,
    };
    try {
      const rows = await API.history(params);
      const body = document.getElementById("hist-body");
      if (!rows.length) {
        body.innerHTML = `<tr><td colspan="5" class="empty-state">No matching messages.</td></tr>`;
        return;
      }
      body.innerHTML = rows
        .map(
          (r) => `<tr>
            <td>${esc(new Date(r.created_at).toLocaleString())}</td>
            <td class="snip">${esc(r.content)}</td>
            <td>${esc(r.category)}</td>
            <td>${esc(r.sentiment)}</td>
            <td class="mono" style="font-size:0.75rem">${esc(r.model_used || "")}</td>
          </tr>`
        )
        .join("");
    } catch (e) { Toast.error(e.message); }
  },

  // --- 6. Danger zone ---
  bindDangerZone() {
    const backdrop = document.getElementById("modal-backdrop");
    document.getElementById("clear-history").addEventListener("click", () =>
      backdrop.classList.add("open")
    );
    document.getElementById("modal-cancel").addEventListener("click", () =>
      backdrop.classList.remove("open")
    );
    document.getElementById("modal-confirm").addEventListener("click", async () => {
      try {
        const r = await API.clearHistory();
        backdrop.classList.remove("open");
        this.loadHistory();
        Toast.success(`Cleared ${r.deleted} messages`);
      } catch (e) { Toast.error(e.message); }
    });
  },
};

function debounce(fn, ms) {
  let t;
  return (...a) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...a), ms);
  };
}

function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

document.addEventListener("DOMContentLoaded", () => Admin.init());
