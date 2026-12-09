function showToast(message, type = "success") {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.remove();
  }, 3200);
}

async function apiRequest(url, options = {}) {
  const config = {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  };
  const res = await fetch(url, config);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || "Terjadi kesalahan pada server.");
  }
  return data;
}

async function handleLogout() {
  try {
    await apiRequest("/logout", { method: "POST" });
    window.location.href = "/";
  } catch (err) {
    showToast(err.message, "error");
  }
}

let _lastKnownUnread = null;

function _renderNavNotifications(notifications, unreadCount) {
  const badge = document.getElementById("notif-badge");
  const listEl = document.getElementById("notif-list");
  if (!badge || !listEl) return;

  badge.textContent = String(unreadCount || 0);
  badge.classList.toggle("hidden", !unreadCount);

  listEl.innerHTML = "";
  if (!notifications.length) {
    const empty = document.createElement("div");
    empty.className = "notif-empty";
    empty.textContent = "Belum ada notifikasi undangan sesi belajar.";
    listEl.appendChild(empty);
    return;
  }

  notifications.forEach((n) => {
    const item = document.createElement("div");
    item.className = `notif-item${n.is_read ? "" : " unread"}`;

    const msg = document.createElement("div");
    msg.className = "notif-msg";
    msg.textContent = n.pesan;

    const meta = document.createElement("div");
    meta.className = "notif-meta";
    meta.textContent = `Status sesi: ${n.session_status || "terjadwal"}`;

    const actions = document.createElement("div");
    actions.className = "notif-actions";

    if (n.session_status === "terjadwal") {
      const acceptBtn = document.createElement("button");
      acceptBtn.type = "button";
      acceptBtn.className = "btn btn-primary";
      acceptBtn.style.cssText = "padding: 0.25rem 0.6rem; font-size: 0.75rem;";
      acceptBtn.textContent = "Terima";
      acceptBtn.onclick = () => respondInviteFromNotif(n.session_id, n.id, "diterima");

      const declineBtn = document.createElement("button");
      declineBtn.type = "button";
      declineBtn.className = "btn btn-ghost";
      declineBtn.style.cssText = "padding: 0.25rem 0.6rem; font-size: 0.75rem;";
      declineBtn.textContent = "Tolak";
      declineBtn.onclick = () => respondInviteFromNotif(n.session_id, n.id, "ditolak");

      actions.appendChild(acceptBtn);
      actions.appendChild(declineBtn);
    }

    if (!n.is_read) {
      const readBtn = document.createElement("button");
      readBtn.type = "button";
      readBtn.className = "btn btn-ghost";
      readBtn.style.cssText = "padding: 0.25rem 0.6rem; font-size: 0.75rem;";
      readBtn.textContent = "Tandai Dibaca";
      readBtn.onclick = () => markNotificationRead(n.id);
      actions.appendChild(readBtn);
    }

    item.appendChild(msg);
    item.appendChild(meta);
    if (actions.children.length) item.appendChild(actions);
    listEl.appendChild(item);
  });
}

async function fetchNotifications() {
  const btn = document.getElementById("notif-btn");
  if (!btn) return;
  try {
    const data = await apiRequest("/notifications");
    const unread = data.unread_count || 0;
    if (_lastKnownUnread !== null && unread > _lastKnownUnread) {
      const latest = (data.notifications || [])[0];
      showToast(latest ? latest.pesan : "Anda memiliki undangan sesi belajar baru!");
    }
    _lastKnownUnread = unread;
    _renderNavNotifications(data.notifications || [], unread);
  } catch {
    // Abaikan jika sesi belum aktif
  }
}

async function markNotificationRead(notifId) {
  try {
    await apiRequest(`/notifications/${notifId}/read`, { method: "PATCH" });
    await fetchNotifications();
    if (typeof loadSessions === "function") loadSessions();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function respondInviteFromNotif(sessionId, notifId, status) {
  try {
    await apiRequest(`/study-sessions/${sessionId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    await apiRequest(`/notifications/${notifId}/read`, { method: "PATCH" }).catch(() => {});
    showToast(status === "diterima" ? "Undangan sesi belajar diterima!" : "Undangan sesi belajar ditolak.");
    await fetchNotifications();
    if (typeof loadSessions === "function") loadSessions();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const btn = document.getElementById("notif-btn");
  const dropdown = document.getElementById("notif-dropdown");
  const readAllBtn = document.getElementById("notif-read-all");
  if (!btn || !dropdown) return;

  btn.addEventListener("click", (e) => {
    e.stopPropagation();
    dropdown.classList.toggle("open");
  });

  document.addEventListener("click", (e) => {
    if (!dropdown.contains(e.target) && e.target !== btn) {
      dropdown.classList.remove("open");
    }
  });

  if (readAllBtn) {
    readAllBtn.addEventListener("click", async () => {
      try {
        await apiRequest("/notifications/read-all", { method: "PATCH" });
        await fetchNotifications();
        if (typeof loadSessions === "function") loadSessions();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  fetchNotifications();
  setInterval(fetchNotifications, 15000);
});