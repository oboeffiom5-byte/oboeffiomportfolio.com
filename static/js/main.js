document.addEventListener("DOMContentLoaded", function () {
    // Public landing page: mobile navigation and scroll reveal.
    document.documentElement.classList.add("js-ready");
    const navToggle = document.querySelector("#nav-toggle");
    const siteNav = document.querySelector("#site-nav");
    if (navToggle && siteNav) {
        navToggle.addEventListener("click", function () {
            const isOpen = siteNav.classList.toggle("open");
            navToggle.setAttribute("aria-expanded", String(isOpen));
        });
        siteNav.querySelectorAll("a").forEach(function (link) {
            link.addEventListener("click", function () {
                siteNav.classList.remove("open");
                navToggle.setAttribute("aria-expanded", "false");
            });
        });
    }
    const revealItems = document.querySelectorAll(".landing-page .reveal");
    if ("IntersectionObserver" in window) {
        const revealObserver = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible");
                    revealObserver.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12 });
        revealItems.forEach(function (item) { revealObserver.observe(item); });
    } else {
        revealItems.forEach(function (item) { item.classList.add("is-visible"); });
    }

    // Show / hide password fields.
    document.querySelectorAll(".password-toggle").forEach(function (button) {
        button.addEventListener("click", function () {
            const field = button.parentElement.querySelector("input");
            if (!field) return;
            const showing = field.type === "text";
            field.type = showing ? "password" : "text";
            button.textContent = showing ? "Show" : "Hide";
            button.setAttribute("aria-label", showing ? "Show password" : "Hide password");
        });
    });

    // Password strength feedback on the registration page.
    const password = document.querySelector("#password");
    const strength = document.querySelector(".password-strength");
    if (password && strength) {
        password.addEventListener("input", function () {
            const value = password.value;
            let score = 0;
            if (value.length >= 8) score++;
            if (/[A-Z]/.test(value) && /[a-z]/.test(value)) score++;
            if (/[0-9]/.test(value) || /[^A-Za-z0-9]/.test(value)) score++;
            strength.classList.remove("weak", "medium", "strong");
            if (value.length > 0) {
                strength.classList.add(score <= 1 ? "weak" : score === 2 ? "medium" : "strong");
            }
        });
    }

    // Friendly date labels.
    const today = new Date();
    const dateText = today.toLocaleDateString(undefined, {
        weekday: "long", month: "long", day: "numeric", year: "numeric"
    });
    const todayLabel = document.querySelector("#today-label");
    const adminDate = document.querySelector("#admin-date");
    if (todayLabel) todayLabel.textContent = dateText;
    if (adminDate) adminDate.textContent = dateText;

    // Admin dashboard: search and filter users without a page reload.
    const search = document.querySelector("#user-search");
    const filter = document.querySelector("#status-filter");
    const table = document.querySelector("#users-table");
    if (search && filter && table) {
        const rows = Array.from(table.querySelectorAll("tbody tr[data-search]"));
        const count = document.querySelector("#visible-count");
        const empty = document.querySelector("#no-users");

        function filterUsers() {
            const term = search.value.toLowerCase().trim();
            const selected = filter.value;
            let visible = 0;

            rows.forEach(function (row) {
                const matchesText = row.dataset.search.includes(term);
                const matchesFilter = selected === "all" ||
                    (selected === "admin" ? row.dataset.role === "admin" : row.dataset.status === selected);
                const show = matchesText && matchesFilter;
                row.classList.toggle("hidden", !show);
                if (show) visible++;
            });

            if (count) count.textContent = visible;
            if (empty) empty.classList.toggle("hidden", visible !== 0);
        }

        search.addEventListener("input", filterUsers);
        filter.addEventListener("change", filterUsers);
    }

    // Mobile sidebar.
    const menuButton = document.querySelector("#menu-toggle");
    const sidebar = document.querySelector("#admin-sidebar");
    if (menuButton && sidebar) {
        menuButton.addEventListener("click", function () {
            sidebar.classList.toggle("open");
        });
        document.addEventListener("click", function (event) {
            if (!sidebar.contains(event.target) && !menuButton.contains(event.target)) {
                sidebar.classList.remove("open");
            }
        });
        sidebar.querySelectorAll('a[href^="#"]').forEach(function (link) {
            link.addEventListener("click", function () {
                sidebar.classList.remove("open");
            });
        });
    }

    // Small entrance effect for dashboard cards.
    const cards = document.querySelectorAll(".stat-card, .info-card");
    if ("IntersectionObserver" in window) {
        const observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible");
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12 });
        cards.forEach(function (card) { observer.observe(card); });
    } else {
        cards.forEach(function (card) { card.classList.add("is-visible"); });
    }
});

// Account sidebar and profile image preview
const accountMenuButton = document.getElementById('account-menu-toggle');
const accountSidebar = document.getElementById('account-sidebar');
if (accountMenuButton && accountSidebar) {
    accountMenuButton.addEventListener('click', () => accountSidebar.classList.toggle('open'));
}

const profileImageInput = document.getElementById('profile_image');
const profilePreview = document.getElementById('profile-preview');
if (profileImageInput && profilePreview) {
    profileImageInput.addEventListener('change', () => {
        const selectedImage = profileImageInput.files[0];
        if (selectedImage && selectedImage.type.startsWith('image/')) {
            profilePreview.src = URL.createObjectURL(selectedImage);
            profilePreview.classList.remove('profile-placeholder');
        }
    });
}
