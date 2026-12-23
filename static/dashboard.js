const dashboardMenuButton = document.querySelector('.dash-menu-toggle');
const dashboardNavigation = document.querySelector('#dash-navigation');
const dashboardNavLinks = document.querySelectorAll('#dash-navigation a');

function closeDashboardNavigation() {
    if (!dashboardMenuButton || !dashboardNavigation) return;

    dashboardMenuButton.setAttribute('aria-expanded', 'false');
    dashboardMenuButton.setAttribute('aria-label', 'Open dashboard navigation');
    dashboardNavigation.classList.remove('is-open');
}

if (dashboardMenuButton && dashboardNavigation) {
    dashboardMenuButton.addEventListener('click', () => {
        const isExpanded = dashboardMenuButton.getAttribute('aria-expanded') === 'true';
        dashboardMenuButton.setAttribute('aria-expanded', String(!isExpanded));
        dashboardMenuButton.setAttribute('aria-label', isExpanded ? 'Open dashboard navigation' : 'Close dashboard navigation');
        dashboardNavigation.classList.toggle('is-open', !isExpanded);
    });

    dashboardNavLinks.forEach((link) => {
        link.addEventListener('click', () => {
            dashboardNavLinks.forEach((navLink) => {
                navLink.classList.remove('active');
                navLink.removeAttribute('aria-current');
            });
            link.classList.add('active');
            link.setAttribute('aria-current', 'page');
            closeDashboardNavigation();
        });
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') closeDashboardNavigation();
    });
}

document.querySelectorAll('[data-progress]').forEach((progressBar) => {
    const progress = Number(progressBar.dataset.progress);
    if (Number.isFinite(progress)) {
        progressBar.style.width = `${Math.max(0, Math.min(100, progress))}%`;
    }
});

const resourceGrid = document.querySelector('#resource-grid');
const resourceCards = resourceGrid ? Array.from(resourceGrid.querySelectorAll('.resource-card')) : [];
const resourceFilters = {
    subject: document.querySelector('#resource-subject-filter'),
    type: document.querySelector('#resource-type-filter'),
    difficulty: document.querySelector('#resource-difficulty-filter'),
    search: document.querySelector('#resource-search'),
};
const resourceCount = document.querySelector('#resource-result-count');
const resourceEmptyState = document.querySelector('#resource-empty-state');

function filterResources() {
    if (!resourceGrid) return;

    const subject = resourceFilters.subject?.value || 'all';
    const type = resourceFilters.type?.value || 'all';
    const difficulty = resourceFilters.difficulty?.value || 'all';
    const search = resourceFilters.search?.value.trim().toLowerCase() || '';
    let visibleCount = 0;

    resourceCards.forEach((card) => {
        const matches = (subject === 'all' || card.dataset.subject === subject)
            && (type === 'all' || card.dataset.type === type)
            && (difficulty === 'all' || card.dataset.difficulty === difficulty)
            && (!search || card.dataset.search?.includes(search));
        card.hidden = !matches;
        if (matches) visibleCount += 1;
    });

    if (resourceCount) {
        resourceCount.textContent = `${visibleCount} ${visibleCount === 1 ? 'resource' : 'resources'}`;
    }
    if (resourceEmptyState) resourceEmptyState.hidden = visibleCount > 0;
}

Object.values(resourceFilters).forEach((filter) => {
    filter?.addEventListener(filter === resourceFilters.search ? 'input' : 'change', filterResources);
});
