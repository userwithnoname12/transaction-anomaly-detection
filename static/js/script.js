console.log("script.js loaded successfully");

// This code only runs on the dashboard page,
// where the variable "dashboardData" exists.
if (typeof dashboardData !== "undefined") {

    // Chart 1: Transactions by status (doughnut)
    new Chart(document.getElementById("statusChart"), {
        type: "doughnut",
        data: {
            labels: dashboardData.status_labels,
            datasets: [{
                data: dashboardData.status_values,
                // green, yellow, red, grey (same order as the labels)
                backgroundColor: ["#28a745", "#ffc107", "#dc3545", "#adb5bd"]
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false
        }
    });

    // Chart 2: Spending by category (bar)
    new Chart(document.getElementById("categoryChart"), {
        type: "bar",
        data: {
            labels: dashboardData.category_labels,
            datasets: [{
                label: "Total spending (₹)",
                data: dashboardData.category_values,
                backgroundColor: "#1f3b73"
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: { y: { beginAtZero: true } }
        }
    });

    // Chart 3: Spending per day (line)
    new Chart(document.getElementById("dailyChart"), {
        type: "line",
        data: {
            labels: dashboardData.daily_labels,
            datasets: [{
                label: "Spending per day (₹)",
                data: dashboardData.daily_values,
                borderColor: "#1f3b73",
                backgroundColor: "rgba(31, 59, 115, 0.15)",
                fill: true,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: { y: { beginAtZero: true } }
        }
    });
}