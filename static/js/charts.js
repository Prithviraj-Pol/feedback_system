(() => {
  const dataEl = document.getElementById("analysis-data");
  if (!dataEl) return;

  let data;
  try {
    data = JSON.parse(dataEl.textContent);
  } catch {
    return;
  }

  const COLORS = {
    blue: "#145a9e",
    blueDark: "#123b63",
    green: "#198754",
    greenSoft: "#3ba676",
    orange: "#f0a12b",
    red: "#dc3545",
    redSoft: "#e06c75",
    neutral: "#6c757d",
  };

  const q1to4 = (data.questions || []).filter((q) => q.order < 5);
  const likertLabels = [
    "Strongly Agree",
    "Agree",
    "Neutral",
    "Disagree",
    "Strongly Disagree",
  ];

  const chartSpecs = {
    "chart-overall-sentiment": {
      type: "doughnut",
      total: data.total_classified || 0,
      labels: ["Positive", "Neutral", "Negative"],
      datasets: [
        {
          label: "Responses",
          data: [data.positive || 0, data.neutral || 0, data.negative || 0],
          colors: [COLORS.green, COLORS.neutral, COLORS.red],
        },
      ],
    },
    "chart-question-sentiment": {
      type: "grouped-bar",
      total: data.total_classified || 0,
      labels: q1to4.map((q) => `Q${q.order}`),
      subtitles: q1to4.map((q) => q.text),
      datasets: [
        { label: "Positive", data: q1to4.map((q) => q.positive || 0), colors: COLORS.green },
        { label: "Neutral", data: q1to4.map((q) => q.neutral || 0), colors: COLORS.neutral },
        { label: "Negative", data: q1to4.map((q) => q.negative || 0), colors: COLORS.red },
      ],
    },
    "chart-training-requests": {
      type: "doughnut",
      total: (data.yes_count || 0) + (data.no_count || 0),
      labels: ["Yes (Need training)", "No"],
      datasets: [
        {
          label: "Responses",
          data: [data.yes_count || 0, data.no_count || 0],
          colors: [COLORS.blue, COLORS.orange],
        },
      ],
    },
    "chart-likert-breakdown": {
      type: "bar",
      total: data.total_classified || 0,
      labels: likertLabels,
      datasets: [
        {
          label: "Responses",
          data: likertLabels.map((l) => (data.likert_breakdown && data.likert_breakdown[l]) || 0),
          colors: [COLORS.green, COLORS.greenSoft, COLORS.orange, COLORS.redSoft, COLORS.red],
        },
      ],
    },
  };

  function showEmptyState(canvas) {
    const box = canvas.parentElement;
    canvas.hidden = true;
    const empty = document.createElement("div");
    empty.className = "chart-empty";
    empty.textContent =
      "No feedback submissions recorded yet. Graphs will appear once participants submit feedback.";
    box.appendChild(empty);
  }

  function renderWithChartJs(canvas, spec) {
    const isDoughnut = spec.type === "doughnut";
    const isGrouped = spec.type === "grouped-bar";

    const datasets = spec.datasets.map((ds) => ({
      label: ds.label,
      data: ds.data,
      backgroundColor: ds.colors,
      borderColor: isDoughnut ? "#ffffff" : ds.colors,
      borderWidth: isDoughnut ? 2 : 0,
      borderRadius: isDoughnut ? 0 : 6,
    }));

    new window.Chart(canvas, {
      type: isDoughnut ? "doughnut" : "bar",
      data: { labels: spec.labels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: isDoughnut ? "62%" : undefined,
        plugins: {
          legend: {
            display: isDoughnut || isGrouped,
            position: "bottom",
            labels: { boxWidth: 12, padding: 14, color: "#1d2b3a" },
          },
          tooltip: {
            callbacks: {
              title(items) {
                if (!items.length) return "";
                const idx = items[0].dataIndex;
                return spec.subtitles ? `${items[0].label}: ${spec.subtitles[idx]}` : items[0].label;
              },
              label(ctx) {
                const value = ctx.raw || 0;
                if (isDoughnut) {
                  const pct = spec.total ? Math.round((value * 1000) / spec.total) / 10 : 0;
                  return ` ${ctx.label}: ${value} (${pct}%)`;
                }
                return ` ${ctx.dataset.label}: ${value}`;
              },
            },
          },
        },
        scales: isDoughnut
          ? undefined
          : {
              x: { grid: { display: false }, ticks: { color: "#1d2b3a" } },
              y: {
                beginAtZero: true,
                ticks: { precision: 0, color: "#5e6e7e" },
                grid: { color: "#e8eef4" },
              },
            },
      },
    });
  }

  function svgEl(tag, attrs = {}, text = "") {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
    if (text) el.textContent = text;
    return el;
  }

  function renderSvgDoughnut(box, spec) {
    const svg = svgEl("svg", { viewBox: "0 0 320 180", class: "chart-svg", role: "img" });
    const values = spec.datasets[0].data;
    const colors = spec.datasets[0].colors;
    const total = values.reduce((a, b) => a + b, 0) || 1;
    const r = 52;
    const circ = 2 * Math.PI * r;
    let offset = 0;

    values.forEach((val, i) => {
      if (val <= 0) return;
      const segLen = (val / total) * circ;
      const circle = svgEl("circle", {
        cx: 85,
        cy: 90,
        r,
        fill: "none",
        stroke: colors[i],
        "stroke-width": 26,
        "stroke-dasharray": `${segLen} ${circ}`,
        "stroke-dashoffset": -offset,
        transform: "rotate(-90 85 90)",
      });
      const pct = Math.round((val * 1000) / total) / 10;
      circle.appendChild(svgEl("title", {}, `${spec.labels[i]}: ${val} (${pct}%)`));
      svg.appendChild(circle);
      offset += segLen;
    });

    svg.appendChild(
      svgEl("text", { x: 85, y: 95, "text-anchor": "middle", "font-size": 16, "font-weight": 700, fill: "#1d2b3a" }, String(total))
    );

    spec.labels.forEach((label, i) => {
      const y = 48 + i * 32;
      const val = values[i];
      const pct = Math.round((val * 1000) / total) / 10;
      svg.appendChild(svgEl("rect", { x: 168, y: y - 10, width: 12, height: 12, rx: 3, fill: colors[i] }));
      svg.appendChild(
        svgEl("text", { x: 186, y, "font-size": 12, fill: "#1d2b3a" }, `${label}: ${val} (${pct}%)`)
      );
    });

    box.appendChild(svg);
  }

  function renderSvgBar(box, spec) {
    const svg = svgEl("svg", { viewBox: "0 0 480 220", class: "chart-svg", role: "img" });
    const allVals = spec.datasets.flatMap((d) => d.data);
    const maxVal = Math.max(1, ...allVals);
    const tickStep = Math.max(1, Math.ceil(maxVal / 4));
    const axisMax = tickStep * 4;
    const chartLeft = 38;
    const chartTop = 18;
    const chartW = 424;
    const chartH = 146;
    const groupW = chartW / spec.labels.length;

    for (let step = 0; step <= 4; step++) {
      const y = chartTop + (chartH * step) / 4;
      const tickVal = tickStep * (4 - step);
      svg.appendChild(svgEl("line", { x1: chartLeft, y1: y, x2: chartLeft + chartW, y2: y, stroke: "#e8eef4" }));
      svg.appendChild(svgEl("text", { x: chartLeft - 6, y: y + 4, "text-anchor": "end", "font-size": 10, fill: "#5e6e7e" }, String(tickVal)));
    }

    const dsCount = spec.datasets.length;
    spec.labels.forEach((label, idx) => {
      const gx = chartLeft + idx * groupW;
      const innerW = Math.min(groupW * 0.72, dsCount * 28);
      const barW = innerW / dsCount;
      const startX = gx + (groupW - innerW) / 2;

      spec.datasets.forEach((ds, dIdx) => {
        const val = ds.data[idx] || 0;
        const h = (val / axisMax) * chartH;
        const x = startX + dIdx * barW + 2;
        const y = chartTop + chartH - h;
        const color = Array.isArray(ds.colors) ? ds.colors[idx] : ds.colors;
        const rect = svgEl("rect", { x, y, width: Math.max(4, barW - 4), height: Math.max(0, h), rx: 3, fill: color });
        const titlePrefix = spec.subtitles ? `${label} (${spec.subtitles[idx]})` : label;
        rect.appendChild(svgEl("title", {}, `${titlePrefix} — ${ds.label}: ${val}`));
        svg.appendChild(rect);
        if (val > 0) {
          svg.appendChild(
            svgEl("text", { x: x + (barW - 4) / 2, y: y - 4, "text-anchor": "middle", "font-size": 10, fill: "#1d2b3a" }, String(val))
          );
        }
      });

      const shortLabel = label.length > 15 ? `${label.slice(0, 13)}…` : label;
      svg.appendChild(
        svgEl("text", { x: gx + groupW / 2, y: chartTop + chartH + 16, "text-anchor": "middle", "font-size": 11, fill: "#1d2b3a" }, shortLabel)
      );
    });

    if (dsCount > 1) {
      spec.datasets.forEach((ds, dIdx) => {
        const lx = chartLeft + dIdx * 95;
        svg.appendChild(svgEl("rect", { x: lx, y: 198, width: 10, height: 10, rx: 2, fill: ds.colors }));
        svg.appendChild(svgEl("text", { x: lx + 15, y: 207, "font-size": 11, fill: "#1d2b3a" }, ds.label));
      });
    }

    box.appendChild(svg);
  }

  Object.entries(chartSpecs).forEach(([id, spec]) => {
    const canvas = document.getElementById(id);
    if (!canvas) return;
    if (spec.total <= 0) {
      showEmptyState(canvas);
      return;
    }
    if (typeof window.Chart !== "undefined") {
      renderWithChartJs(canvas, spec);
      return;
    }
    canvas.hidden = true;
    if (spec.type === "doughnut") {
      renderSvgDoughnut(canvas.parentElement, spec);
    } else {
      renderSvgBar(canvas.parentElement, spec);
    }
  });
})();
