document.addEventListener("DOMContentLoaded", () => {
    // Navigation & Tabs
    const navItems = document.querySelectorAll(".nav-menu .nav-item");
    const tabContents = document.querySelectorAll(".tab-content");
    const tabTitle = document.getElementById("tab-title");
    const tabSubtitle = document.getElementById("tab-subtitle");

    const tabMeta = {
        overview: {
            title: "Overview Metrics",
            subtitle: "So sánh hiệu năng của RAG Agent qua các pha dữ liệu"
        },
        flow: {
            title: "Pipeline Flow Diagram",
            subtitle: "Sơ đồ luồng dữ liệu ETL cho hệ thống RAG. Click vào từng bước để xem mã nguồn tương ứng."
        },
        observability: {
            title: "Data Observability & Quality",
            subtitle: "Giám sát chất lượng và độ tươi mới (freshness) của dữ liệu"
        },
        chat: {
            title: "RAG Agent Playground",
            subtitle: "Trò chuyện tương tác với Agent trên các tập dữ liệu khác nhau"
        }
    };

    navItems.forEach(item => {
        item.addEventListener("click", () => {
            const tabName = item.getAttribute("data-tab");
            
            // Toggle active menu
            navItems.forEach(i => i.classList.remove("active"));
            item.classList.add("active");

            // Toggle active tab content
            tabContents.forEach(content => content.classList.remove("active"));
            document.getElementById(`tab-${tabName}`).classList.add("active");

            // Update titles
            tabTitle.textContent = tabMeta[tabName].title;
            tabSubtitle.textContent = tabMeta[tabName].subtitle;

            // Trigger action based on tab
            if (tabName === "flow") {
                // Default load first node code
                loadNodeCode("ingest");
            }
        });
    });

    // Chart instances store
    const charts = {};

    // 1. Fetch and render Metrics
    async function loadMetrics() {
        try {
            const response = await fetch("/api/metrics");
            const data = await response.json();
            
            renderChart("chart-hitrate", "Retrieval Hit Rate", data, "retrieval_hit_rate");
            renderChart("chart-tokenf1", "Mean Token F1", data, "mean_token_f1");
            renderChart("chart-accuracy", "Judge Accuracy", data, "judge_accuracy");
            renderChart("chart-judgescore", "Mean Judge Score", data, "mean_judge_score");

            renderMetricsTable(data);
        } catch (error) {
            console.error("Error loading metrics:", error);
        }
    }

    // Helper to render Chart.js
    function renderChart(canvasId, label, data, key) {
        const ctx = document.getElementById(canvasId).getContext("2d");
        
        // Destroy old chart if exists
        if (charts[canvasId]) {
            charts[canvasId].destroy();
        }

        const stages = ["baseline", "corrupted", "repaired"];
        const values = stages.map(stage => {
            if (data[stage] && data[stage][key] !== undefined) {
                return data[stage][key];
            }
            return 0;
        });

        // Config gradient coloring
        const bgGradients = [
            "rgba(6, 182, 212, 0.4)", // baseline (cyan)
            "rgba(239, 68, 68, 0.4)",  // corrupted (red)
            "rgba(16, 185, 129, 0.4)"  // repaired (green)
        ];
        const borderColors = [
            "rgb(6, 182, 212)",
            "rgb(239, 68, 68)",
            "rgb(16, 185, 129)"
        ];

        charts[canvasId] = new Chart(ctx, {
            type: "bar",
            data: {
                labels: ["Baseline", "Corrupted", "Repaired"],
                datasets: [{
                    label: label,
                    data: values,
                    backgroundColor: bgGradients,
                    borderColor: borderColors,
                    borderWidth: 1.5,
                    borderRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: { color: "rgba(255, 255, 255, 0.05)" },
                        ticks: { color: "#9ca3af" }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: "#9ca3af" }
                    }
                }
            }
        });
    }

    // Render Metrics Table
    function renderMetricsTable(data) {
        const tbody = document.getElementById("metrics-table-body");
        tbody.innerHTML = "";

        const stages = [
            { id: "baseline", name: "Baseline (Clean)", badge: "badge-baseline" },
            { id: "corrupted", name: "Corrupted (Lỗi)", badge: "badge-corrupted" },
            { id: "repaired", name: "Repaired (Đã sửa)", badge: "badge-repaired" }
        ];

        stages.forEach(stage => {
            const metrics = data[stage.id];
            if (!metrics || metrics.error) {
                tbody.innerHTML += `
                    <tr>
                        <td><span class="badge ${stage.badge}">${stage.name}</span></td>
                        <td colspan="5" class="text-danger">Không tìm thấy dữ liệu hoặc lỗi chạy.</td>
                    </tr>
                `;
                return;
            }

            tbody.innerHTML += `
                <tr>
                    <td><span class="badge ${stage.badge}">${stage.name}</span></td>
                    <td>${metrics.samples}</td>
                    <td><strong>${(metrics.retrieval_hit_rate).toFixed(4)}</strong></td>
                    <td>${(metrics.mean_token_f1).toFixed(4)}</td>
                    <td>${(metrics.judge_accuracy).toFixed(4)}</td>
                    <td>${(metrics.mean_judge_score).toFixed(2)} / 5.0</td>
                </tr>
            `;
        });
    }

    // 2. Fetch and render Data Quality & Observability
    async function loadObservability() {
        try {
            // Freshness
            const freshResp = await fetch("/api/freshness");
            const freshness = await freshResp.json();
            
            const freshnessStatusEl = document.getElementById("freshness-status");
            if (freshness.is_fresh) {
                freshnessStatusEl.textContent = "FRESH";
                freshnessStatusEl.className = "value text-success";
            } else {
                freshnessStatusEl.textContent = "STALE";
                freshnessStatusEl.className = "value text-danger";
            }
            document.getElementById("freshness-latest").textContent = freshness.latest_published || "N/A";
            document.getElementById("freshness-oldest").textContent = freshness.oldest_published || "N/A";
            document.getElementById("freshness-stale-count").textContent = freshness.stale_rows || 0;

            // Quality Checks
            const qualResp = await fetch("/api/quality");
            const quality = await qualResp.json();
            
            renderCheckList("corrupted-checks-list", quality.corrupted);
            renderCheckList("repaired-checks-list", quality.repaired);
        } catch (error) {
            console.error("Error loading observability:", error);
        }
    }

    function renderCheckList(listId, checkReport) {
        const listEl = document.getElementById(listId);
        listEl.innerHTML = "";

        if (!checkReport || checkReport.error) {
            listEl.innerHTML = `<li class="text-danger">Không tìm thấy báo cáo chất lượng.</li>`;
            return;
        }

        const checks = [
            { key: "row_count_ok", name: "Kiểm tra số lượng bản ghi (>0)" },
            { key: "paper_id_ok", name: "Định danh paper_id (không null & unique)" },
            { key: "title_ok", name: "Tiêu đề không rỗng" },
            { key: "summary_ok", name: "Tóm tắt hợp lệ (>20 ký tự)" },
            { key: "freshness_ok", name: "Kiểm tra độ mới (Freshness check)" },
            { key: "duplicate_ok", name: "Kiểm tra trùng lặp bản ghi" }
        ];

        checks.forEach(check => {
            const passed = checkReport.checks[check.key];
            const badgeClass = passed ? "pass" : "fail";
            const icon = passed ? "fa-circle-check" : "fa-circle-xmark";
            const text = passed ? "PASSED" : "FAILED";

            listEl.innerHTML += `
                <li>
                    <span>${check.name}</span>
                    <span class="check-status-badge ${badgeClass}">
                        <i class="fa-solid ${icon}"></i> ${text}
                    </span>
                </li>
            `;
        });
    }

    // 3. Pipeline Flow Source Code Viewer
    const flowNodes = document.querySelectorAll(".flow-node");
    flowNodes.forEach(node => {
        node.addEventListener("click", () => {
            flowNodes.forEach(n => n.classList.remove("active-preview"));
            node.classList.add("active-preview");
            
            const nodeName = node.getAttribute("data-node");
            loadNodeCode(nodeName);
        });
    });

    const fileMap = {
        ingest: { title: "Source Code: crossref.py", path: "/src/ingestion/crossref.py" },
        clean: { title: "Source Code: cleaning.py", path: "/src/ingestion/cleaning.py" },
        index: { title: "Source Code: index.py", path: "/src/retrieval/index.py" },
        retrieve: { title: "Source Code: qa.py", path: "/src/retrieval/qa.py" },
        llm: { title: "Source Code: agent.py", path: "/src/retrieval/agent.py" }
    };

    async function loadNodeCode(nodeName) {
        const codeDisplay = document.getElementById("code-display");
        const codeTitle = document.getElementById("code-title");
        const codeFilePath = document.getElementById("code-file-path");

        const meta = fileMap[nodeName];
        codeTitle.textContent = meta.title;
        codeFilePath.textContent = meta.path.slice(1); // remove leading slash for visual

        try {
            const resp = await fetch(meta.path);
            if (!resp.ok) throw new Error("Failed to load file");
            const codeText = await resp.text();
            codeDisplay.textContent = codeText;
        } catch (error) {
            codeDisplay.textContent = `# Lỗi tải file: ${error.message}\n# Hãy đảm bảo máy chủ đang chạy và tệp tin tồn tại.`;
        }
    }

    // 4. Chat Sandbox RAG Playround
    const chatInput = document.getElementById("chat-input");
    const chatSendBtn = document.getElementById("chat-send-btn");
    const chatHistoryBox = document.getElementById("chat-history-box");
    const contextsListBox = document.getElementById("contexts-list-box");
    const modeSelect = document.getElementById("rag-mode-select");
    const modeDesc = document.getElementById("mode-desc");

    const modeDescriptions = {
        baseline: "<strong>Baseline Mode</strong>: Dữ liệu bài báo sạch, đầy đủ abstract và trường thông tin. Agent phản hồi với độ chính xác tối đa.",
        corrupted: "<strong>Corrupted Mode</strong>: Dữ liệu đã bị lỗi (xóa abstract, tráo ngày tháng, add duplicate). Agent có khả năng trả lời sai, không có ngữ cảnh hoặc điểm chất lượng sụt giảm.",
        repaired: "<strong>Repaired Mode</strong>: Dữ liệu được sửa lỗi thông qua việc đồng bộ lại trực tiếp từ raw records. Agent khôi phục lại hiệu năng ban đầu."
    };

    modeSelect.addEventListener("change", () => {
        modeDesc.innerHTML = modeDescriptions[modeSelect.value];
    });

    async function sendMessage() {
        const question = chatInput.value.trim();
        if (!question) return;

        // Clear input
        chatInput.value = "";

        // Add user bubble
        appendChatBubble(question, "user");

        // Add loading bubble for bot
        const loadingId = appendChatBubble("Đang truy vấn RAG Agent...", "bot loading");

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    question: question,
                    mode: modeSelect.value
                })
            });
            const data = await response.json();
            
            // Remove loading bubble
            document.getElementById(loadingId).remove();

            if (data.error) {
                appendChatBubble(`Lỗi: ${data.error}`, "bot text-danger");
            } else {
                const answerToShow = data.answer.trim() || "[CẢNH BÁO: Không thể trích xuất câu trả lời vì tóm tắt (summary) của tài liệu này đã bị xóa hoặc làm trống ở chế độ Corrupted!]";
                appendChatBubble(answerToShow, "bot");
                renderContexts(data.retrieved_titles, data.retrieved_contexts);
            }
        } catch (error) {
            document.getElementById(loadingId).remove();
            appendChatBubble(`Lỗi kết nối máy chủ: ${error.message}`, "bot text-danger");
        }
    }

    function appendChatBubble(text, sender) {
        const bubble = document.createElement("div");
        const id = "bubble_" + Math.random().toString(36).substring(2, 9);
        bubble.id = id;
        bubble.className = `chat-bubble ${sender}`;
        bubble.textContent = text;
        chatHistoryBox.appendChild(bubble);
        chatHistoryBox.scrollTop = chatHistoryBox.scrollHeight;
        return id;
    }

    function renderContexts(titles, contexts) {
        contextsListBox.innerHTML = "";
        
        if (!contexts || contexts.length === 0) {
            contextsListBox.innerHTML = `<p class="text-secondary text-center">Không tìm thấy tài liệu liên quan.</p>`;
            return;
        }

        contexts.forEach((context, i) => {
            const title = titles && titles[i] ? titles[i] : `Tài liệu ${i + 1}`;
            contextsListBox.innerHTML += `
                <div class="context-item">
                    <h5>${title}</h5>
                    <p>${context}</p>
                </div>
            `;
        });
    }

    chatSendBtn.addEventListener("click", sendMessage);
    chatInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            sendMessage();
        }
    });

    // Run Initial Load
    loadMetrics();
    loadObservability();
});
