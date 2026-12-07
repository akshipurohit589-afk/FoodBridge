/* ==========================================================
   FoodBridge Client-Side JavaScript
   Handles password toggles, form validation, deadline helpers,
   and confirmation prompts.
   ========================================================== */

document.addEventListener("DOMContentLoaded", function () {
    // 1. Toggle password visibility on login and register pages
    const toggleButtons = document.querySelectorAll(".toggle-password-btn");
    toggleButtons.forEach(function (button) {
        button.addEventListener("click", function () {
            const targetId = button.getAttribute("data-target");
            const input = document.getElementById(targetId);
            const icon = button.querySelector("i");
            if (!input) return;

            if (input.type === "password") {
                input.type = "text";
                if (icon) {
                    icon.classList.remove("bi-eye");
                    icon.classList.add("bi-eye-slash");
                }
            } else {
                input.type = "password";
                if (icon) {
                    icon.classList.remove("bi-eye-slash");
                    icon.classList.add("bi-eye");
                }
            }
        });
    });

    // 2. Confirm password matching check on registration form
    const registerForm = document.getElementById("registerForm");
    if (registerForm) {
        registerForm.addEventListener("submit", function (event) {
            const password = document.getElementById("password").value;
            const confirmPassword = document.getElementById("confirm_password").value;
            const mismatchAlert = document.getElementById("passwordMismatchMsg");

            if (password !== confirmPassword) {
                event.preventDefault();
                if (mismatchAlert) {
                    mismatchAlert.classList.remove("d-none");
                } else {
                    alert("Passwords do not match. Please check and try again.");
                }
            } else if (mismatchAlert) {
                mismatchAlert.classList.add("d-none");
            }
        });
    }

    // 3. Set minimum selectable date/time on the Add Food deadline input
    const deadlineInput = document.getElementById("deadline");
    if (deadlineInput) {
        const now = new Date();
        // Format local date/time as YYYY-MM-DDTHH:MM for datetime-local min attribute
        const year = now.getFullYear();
        const month = String(now.getMonth() + 1).padStart(2, "0");
        const day = String(now.getDate()).padStart(2, "0");
        const hours = String(now.getHours()).padStart(2, "0");
        const minutes = String(now.getMinutes()).padStart(2, "0");
        deadlineInput.min = `${year}-${month}-${day}T${hours}:${minutes}`;

        // Pre-fill a helpful default (4 hours from now) if the field is empty
        if (!deadlineInput.value) {
            const defaultTime = new Date(now.getTime() + 4 * 60 * 60 * 1000);
            const dy = defaultTime.getFullYear();
            const dm = String(defaultTime.getMonth() + 1).padStart(2, "0");
            const dd = String(defaultTime.getDate()).padStart(2, "0");
            const dh = String(defaultTime.getHours()).padStart(2, "0");
            const dmin = String(defaultTime.getMinutes()).padStart(2, "0");
            deadlineInput.value = `${dy}-${dm}-${dd}T${dh}:${dmin}`;
        }
    }

    // 4. Confirmation prompts for Claim Food and Mark as Collected actions
    const confirmForms = document.querySelectorAll("form[data-confirm]");
    confirmForms.forEach(function (form) {
        form.addEventListener("submit", function (event) {
            const message = form.getAttribute("data-confirm");
            if (message && !window.confirm(message)) {
                event.preventDefault();
            }
        });
    });

    // 5. Display friendly remaining time badges on food cards
    const deadlineBadges = document.querySelectorAll("[data-deadline]");
    deadlineBadges.forEach(function (badge) {
        const raw = badge.getAttribute("data-deadline");
        if (!raw) return;
        const target = new Date(raw.replace(" ", "T"));
        const now = new Date();
        const diffMs = target - now;

        if (isNaN(target.getTime())) return;

        if (diffMs <= 0) {
            badge.textContent = "Expired";
            badge.classList.add("text-danger", "fw-semibold");
        } else {
            const totalMinutes = Math.floor(diffMs / 60000);
            const hours = Math.floor(totalMinutes / 60);
            const mins = totalMinutes % 60;
            if (hours >= 24) {
                const days = Math.floor(hours / 24);
                badge.textContent = `${days}d ${hours % 24}h left`;
            } else if (hours > 0) {
                badge.textContent = `${hours}h ${mins}m left`;
            } else {
                badge.textContent = `${mins}m left`;
            }
        }
    });
});
