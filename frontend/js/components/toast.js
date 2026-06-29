/* toast.js — notification toasts */
const Toast = {
  show(message, type = "info", timeout = 3500) {
    const wrap = document.getElementById("toast-wrap");
    if (!wrap) return;
    const el = document.createElement("div");
    el.className = "toast " + type;
    el.textContent = message;
    wrap.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transform = "translateX(20px)";
      setTimeout(() => el.remove(), 300);
    }, timeout);
  },
  success: (m) => Toast.show(m, "success"),
  error: (m) => Toast.show(m, "error", 5000),
};
