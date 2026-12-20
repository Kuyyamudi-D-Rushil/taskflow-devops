(() => {
  const state = {
    tasks: Array.isArray(window.__INITIAL_TASKS__) ? window.__INITIAL_TASKS__ : [],
    stats: window.__INITIAL_STATS__ || {
      total: 0,
      completed: 0,
      pending: 0,
      high_priority_pending: 0,
      completion_rate: 0,
    },
    filters: {
      q: "",
      status: "all",
      priority: "all",
    },
  };

  const els = {
    sidebar: document.getElementById("sidebar"),
    openSidebarBtn: document.getElementById("openSidebarBtn"),
    closeSidebarBtn: document.getElementById("closeSidebarBtn"),
    navItems: document.querySelectorAll(".nav-item"),
    toastContainer: document.getElementById("toastContainer"),
    taskList: document.getElementById("taskList"),
    createTaskForm: document.getElementById("createTaskForm"),
    createSubmitBtn: document.getElementById("createSubmitBtn"),
    searchInput: document.getElementById("searchInput"),
    statusFilter: document.getElementById("statusFilter"),
    priorityFilter: document.getElementById("priorityFilter"),
    resetFiltersBtn: document.getElementById("resetFiltersBtn"),
    checkHealthBtn: document.getElementById("checkHealthBtn"),
    healthDot: document.getElementById("healthDot"),
    healthText: document.getElementById("healthText"),
    editModal: document.getElementById("editModal"),
    editTaskForm: document.getElementById("editTaskForm"),
    closeEditModalBtn: document.getElementById("closeEditModalBtn"),
    cancelEditBtn: document.getElementById("cancelEditBtn"),
    statTotal: document.getElementById("statTotal"),
    statPending: document.getElementById("statPending"),
    statCompleted: document.getElementById("statCompleted"),
    statRate: document.getElementById("statRate"),
    navTotal: document.getElementById("navTotal"),
    navPending: document.getElementById("navPending"),
    navCompleted: document.getElementById("navCompleted"),
    navHighPriority: document.getElementById("navHighPriority"),
  };

  function showToast(message, type = "success") {
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    els.toastContainer.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 4000);
  }

  function escapeHtml(value) {
    const div = document.createElement("div");
    div.textContent = value ?? "";
    return div.innerHTML;
  }

  function renderStats(stats) {
    state.stats = stats;
    els.statTotal.textContent = stats.total;
    els.statPending.textContent = stats.pending;
    els.statCompleted.textContent = stats.completed;
    els.statRate.textContent = `${stats.completion_rate}%`;
    els.navTotal.textContent = stats.total;
    els.navPending.textContent = stats.pending;
    els.navCompleted.textContent = stats.completed;
    els.navHighPriority.textContent = stats.high_priority_pending;
  }

  function renderTasks() {
    if (!state.tasks.length) {
      els.taskList.innerHTML =
        '<div class="empty-state">No tasks match the current filter. Create one to get started.</div>';
      return;
    }

    els.taskList.innerHTML = state.tasks
      .map((task) => {
        const isCompleted = task.status === "completed";
        const toggleLabel = isCompleted ? "Mark Pending" : "Complete";
        const dueDateText = task.due_date ? `Due: ${escapeHtml(task.due_date)}` : "No due date";
        const descHtml = task.description
          ? `<p class="task-desc">${escapeHtml(task.description)}</p>`
          : "";

        return `
          <article class="task-card ${isCompleted ? "completed" : ""}" data-task-id="${task.id}">
            <div class="task-main">
              <div class="task-title-row">
                <span class="task-title">${escapeHtml(task.title)}</span>
                <span class="badge badge-${escapeHtml(task.status)}">${escapeHtml(task.status)}</span>
                <span class="badge badge-${escapeHtml(task.priority)}">${escapeHtml(task.priority)}</span>
              </div>
              ${descHtml}
              <div class="task-meta">
                <span>${dueDateText}</span>
                <span>ID #${task.id}</span>
              </div>
            </div>
            <div class="task-actions">
              <button type="button" class="btn btn-secondary btn-sm" data-action="toggle" data-id="${task.id}">
                ${toggleLabel}
              </button>
              <button type="button" class="btn btn-secondary btn-sm" data-action="edit" data-id="${task.id}">
                Edit
              </button>
              <button type="button" class="btn btn-danger btn-sm" data-action="delete" data-id="${task.id}">
                Delete
              </button>
            </div>
          </article>
        `;
      })
      .join("");
  }

  async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.error || `Request failed (${response.status})`);
    }
    return data;
  }

  async function fetchTasks() {
    const params = new URLSearchParams();
    if (state.filters.q) params.set("q", state.filters.q);
    if (state.filters.status !== "all") params.set("status", state.filters.status);
    if (state.filters.priority !== "all") params.set("priority", state.filters.priority);

    try {
      const data = await apiRequest(`/api/tasks?${params.toString()}`);
      state.tasks = data.tasks;
      renderStats(data.stats);
      renderTasks();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  function openEditModal(task) {
    document.getElementById("editTaskId").value = task.id;
    document.getElementById("editTaskTitle").value = task.title;
    document.getElementById("editTaskDescription").value = task.description || "";
    document.getElementById("editTaskPriority").value = task.priority;
    document.getElementById("editTaskStatus").value = task.status;
    document.getElementById("editTaskDueDate").value = task.due_date || "";
    els.editModal.classList.remove("hidden");
  }

  function closeEditModal() {
    els.editModal.classList.add("hidden");
  }

  async function verifyHealth(silent = false) {
    try {
      const response = await fetch("/health");
      const data = await response.json();
      if (response.ok && data.status === "healthy") {
        els.healthDot.className = "status-dot healthy";
        els.healthText.textContent = "System Healthy";
        if (!silent) showToast(`Health check passed (DB: ${data.database})`);
      } else {
        throw new Error(data.database || "Unhealthy");
      }
    } catch (err) {
      els.healthDot.className = "status-dot unhealthy";
      els.healthText.textContent = "System Unhealthy";
      if (!silent) showToast(`Health check failed: ${err.message}`, "error");
    }
  }

  // Event Listeners
  els.createTaskForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const title = document.getElementById("taskTitle").value.trim();
    const description = document.getElementById("taskDescription").value.trim();
    const priority = document.getElementById("taskPriority").value;
    const dueDate = document.getElementById("taskDueDate").value;

    if (!title) {
      showToast("Task title is required.", "error");
      return;
    }

    els.createSubmitBtn.disabled = true;
    try {
      const data = await apiRequest("/api/tasks", {
        method: "POST",
        body: JSON.stringify({
          title,
          description,
          priority,
          due_date: dueDate || null,
        }),
      });
      els.createTaskForm.reset();
      document.getElementById("taskPriority").value = "medium";
      showToast(data.message || "Task created.");
      await fetchTasks();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      els.createSubmitBtn.disabled = false;
    }
  });

  els.taskList.addEventListener("click", async (event) => {
    const btn = event.target.closest("button[data-action]");
    if (!btn) return;

    const action = btn.dataset.action;
    const id = Number(btn.dataset.id);

    if (action === "toggle") {
      try {
        const data = await apiRequest(`/api/tasks/${id}/toggle`, { method: "PATCH" });
        showToast(data.message);
        await fetchTasks();
      } catch (err) {
        showToast(err.message, "error");
      }
    } else if (action === "edit") {
      const task = state.tasks.find((item) => item.id === id);
      if (task) openEditModal(task);
    } else if (action === "delete") {
      try {
        const data = await apiRequest(`/api/tasks/${id}`, { method: "DELETE" });
        showToast(data.message);
        await fetchTasks();
      } catch (err) {
        showToast(err.message, "error");
      }
    }
  });

  els.editTaskForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const id = Number(document.getElementById("editTaskId").value);
    const title = document.getElementById("editTaskTitle").value.trim();
    if (!title) {
      showToast("Task title is required.", "error");
      return;
    }

    try {
      const data = await apiRequest(`/api/tasks/${id}`, {
        method: "PATCH",
        body: JSON.stringify({
          title,
          description: document.getElementById("editTaskDescription").value.trim(),
          priority: document.getElementById("editTaskPriority").value,
          status: document.getElementById("editTaskStatus").value,
          due_date: document.getElementById("editTaskDueDate").value || null,
        }),
      });
      closeEditModal();
      showToast(data.message);
      await fetchTasks();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  let searchTimer = null;
  els.searchInput.addEventListener("input", (event) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.filters.q = event.target.value.trim();
      fetchTasks();
    }, 200);
  });

  els.statusFilter.addEventListener("change", (event) => {
    state.filters.status = event.target.value;
    fetchTasks();
  });

  els.priorityFilter.addEventListener("change", (event) => {
    state.filters.priority = event.target.value;
    fetchTasks();
  });

  els.resetFiltersBtn.addEventListener("click", () => {
    state.filters = { q: "", status: "all", priority: "all" };
    els.searchInput.value = "";
    els.statusFilter.value = "all";
    els.priorityFilter.value = "all";
    els.navItems.forEach((item, idx) => item.classList.toggle("active", idx === 0));
    fetchTasks();
  });

  els.navItems.forEach((btn) => {
    btn.addEventListener("click", () => {
      els.navItems.forEach((item) => item.classList.remove("active"));
      btn.classList.add("active");
      state.filters.status = btn.dataset.filterStatus || "all";
      state.filters.priority = btn.dataset.filterPriority || "all";
      els.statusFilter.value = state.filters.status;
      els.priorityFilter.value = state.filters.priority;
      els.sidebar.classList.remove("open");
      fetchTasks();
    });
  });

  els.openSidebarBtn.addEventListener("click", () => els.sidebar.classList.add("open"));
  els.closeSidebarBtn.addEventListener("click", () => els.sidebar.classList.remove("open"));
  els.closeEditModalBtn.addEventListener("click", closeEditModal);
  els.cancelEditBtn.addEventListener("click", closeEditModal);
  els.checkHealthBtn.addEventListener("click", () => verifyHealth(false));

  // Initial render
  renderStats(state.stats);
  renderTasks();
  verifyHealth(true);
})();
