/**
 * FitTrack Live Chart.js Analytics Renderer.
 * Consumes dynamic SQL aggregations directly from /api/dashboard/stats.
 */

let revenueChart = null;
let branchChart = null;

export function renderDashboardCharts(chartData) {
    if (typeof window.Chart === "undefined" || !chartData) return;

    const monthlySeries = chartData.monthly_revenue || [];
    const branchSeries = chartData.branch_distribution || [];

    const revCanvas = document.getElementById("chart-revenue");
    if (revCanvas) {
        const ctx = revCanvas.getContext("2d");
        if (revenueChart) revenueChart.destroy();

        revenueChart = new window.Chart(ctx, {
            type: "line",
            data: {
                labels: monthlySeries.map((r) => r.month),
                datasets: [
                    {
                        label: "Monthly Revenue (INR)",
                        data: monthlySeries.map((r) => r.revenue),
                        borderColor: "#FF1E27",
                        backgroundColor: "rgba(255, 30, 39, 0.14)",
                        fill: true,
                        tension: 0.35,
                        borderWidth: 2.5,
                        pointBackgroundColor: "#FF1E27",
                        pointBorderColor: "#FFFFFF",
                        pointRadius: 4,
                    },
                ],
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { display: false },
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { color: "#94A3B8" },
                    },
                    y: {
                        grid: { color: "rgba(255, 255, 255, 0.06)" },
                        ticks: {
                            color: "#94A3B8",
                            callback: (val) => "INR " + Number(val).toLocaleString("en-IN"),
                        },
                    },
                },
            },
        });
    }

    const branchCanvas = document.getElementById("chart-branches");
    if (branchCanvas) {
        const ctx = branchCanvas.getContext("2d");
        if (branchChart) branchChart.destroy();

        const palette = [
            "#FF1E27",
            "#B91C1C",
            "#F59E0B",
            "#10B981",
            "#3B82F6",
            "#8B5CF6",
            "#EC4899",
            "#14B8A6",
            "#F97316",
            "#6366F1",
        ];

        branchChart = new window.Chart(ctx, {
            type: "doughnut",
            data: {
                labels: branchSeries.map((b) => b.branch_name.replace("FitTrack ", "")),
                datasets: [
                    {
                        data: branchSeries.map((b) => b.subscriptions),
                        backgroundColor: branchSeries.map((_, idx) => palette[idx % palette.length]),
                        borderColor: "#0B0D13",
                        borderWidth: 2,
                    },
                ],
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: "right",
                        labels: { color: "#CBD5E1", boxWidth: 12, font: { size: 11 } },
                    },
                },
            },
        });
    }
}
