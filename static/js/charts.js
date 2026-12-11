// Draws charts with Chart.js. The numbers come from Python: each chart canvas has
// a data-chart attribute containing JSON that the server calculated from MySQL.
document.addEventListener("DOMContentLoaded", function () {
  if (typeof Chart === "undefined") { return; }

  document.querySelectorAll("canvas[data-chart]").forEach(function (canvas) {
    var config;
    try {
      config = JSON.parse(canvas.getAttribute("data-chart"));
    } catch (e) {
      return;
    }
    var symbol = canvas.getAttribute("data-symbol") || "";
    var textColor = "#1F2937";
    var gridColor = "#D1D5DB";

    var options = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { labels: { color: textColor } },
        tooltip: {
          callbacks: {
            label: function (ctx) {
              var value = ctx.parsed.y !== undefined ? ctx.parsed.y : ctx.parsed;
              return " " + ctx.dataset.label + ": " + symbol + Number(value).toFixed(2);
            }
          }
        }
      }
    };

    if (config.type === "doughnut" || config.type === "pie") {
      options.plugins.tooltip.callbacks.label = function (ctx) {
        return " " + ctx.label + ": " + symbol + Number(ctx.parsed).toFixed(2);
      };
    } else {
      options.scales = {
        x: { ticks: { color: textColor }, grid: { color: gridColor } },
        y: { beginAtZero: true, ticks: { color: textColor }, grid: { color: gridColor } }
      };
    }

    new Chart(canvas, { type: config.type, data: config.data, options: options });
  });
});
