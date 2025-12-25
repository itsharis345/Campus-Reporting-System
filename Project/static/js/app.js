// --- MOBILE NAVIGATION TOGGLE ---
function toggleNav() {
    const navLinks = document.getElementById('navLinks');
    navLinks.classList.toggle('active');
}

// --- AUTO-DISMISS FLASH MESSAGES ---
// Automatically fades out success/error messages after 4 seconds
document.addEventListener("DOMContentLoaded", () => {
    const alerts = document.querySelectorAll('.alert');
    if (alerts.length > 0) {
        setTimeout(() => {
            alerts.forEach(alert => {
                alert.style.transition = "opacity 0.5s ease";
                alert.style.opacity = "0";
                setTimeout(() => alert.remove(), 500); // Remove from DOM after fade
            });
        }, 4000); // Wait 4 seconds
    }
});

// --- ADMIN REPORTS SEARCH FILTER ---
// Allows admin to type in the search box and instantly filter the table rows
const searchInput = document.getElementById('searchInput');
if (searchInput) {
    searchInput.addEventListener('keyup', function() {
        const filter = this.value.toLowerCase();
        const table = document.getElementById('reportsTable');
        const rows = table.getElementsByTagName('tr');

        // Start loop from 1 to skip the table header row
        for (let i = 1; i < rows.length; i++) {
            const cells = rows[i].getElementsByTagName('td');
            let match = false;

            // Check all cells in the row (ID, Name, Title, etc.)
            for (let j = 0; j < cells.length; j++) {
                if (cells[j]) {
                    const textValue = cells[j].textContent || cells[j].innerText;
                    if (textValue.toLowerCase().indexOf(filter) > -1) {
                        match = true;
                        break;
                    }
                }
            }

            // Show or hide row
            rows[i].style.display = match ? "" : "none";
        }
    });
}