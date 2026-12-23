const menuToggle = document.querySelector('.menu-toggle');
const navigation = document.querySelector('#main-navigation');
const navigationLinks = document.querySelectorAll('#main-navigation a');
const currentYear = document.querySelector('#current-year');

if (currentYear) {
	currentYear.textContent = new Date().getFullYear();
}

function closeNavigation() {
	if (!menuToggle || !navigation) return;

	menuToggle.setAttribute('aria-expanded', 'false');
	menuToggle.setAttribute('aria-label', 'Open navigation');
	navigation.classList.remove('is-open');
}

if (menuToggle && navigation) {
	menuToggle.addEventListener('click', () => {
		const isExpanded = menuToggle.getAttribute('aria-expanded') === 'true';
		menuToggle.setAttribute('aria-expanded', String(!isExpanded));
		menuToggle.setAttribute('aria-label', isExpanded ? 'Open navigation' : 'Close navigation');
		navigation.classList.toggle('is-open', !isExpanded);
	});

	navigationLinks.forEach((link) => {
		link.addEventListener('click', closeNavigation);
	});

	document.addEventListener('keydown', (event) => {
		if (event.key === 'Escape') closeNavigation();
	});
}

const revealElements = document.querySelectorAll('.reveal');
if ('IntersectionObserver' in window) {
	const revealObserver = new IntersectionObserver((entries, observer) => {
		entries.forEach((entry) => {
			if (entry.isIntersecting) {
				entry.target.classList.add('is-visible');
				observer.unobserve(entry.target);
			}
		});
	}, { threshold: 0.12 });

	revealElements.forEach((element) => revealObserver.observe(element));
} else {
	revealElements.forEach((element) => element.classList.add('is-visible'));
}
