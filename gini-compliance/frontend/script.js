// GINI Compliance Dashboard - Interactive Features

document.addEventListener('DOMContentLoaded', function() {
    console.log('🎯 GINI Compliance Dashboard loaded');

    // ==================== ANIMATIONS ====================

    // Animate KPI cards on load
    animateKpiCards();

    // Smooth scroll for table rows
    enableTableRowAnimations();

    // Add ripple effect to buttons
    enableRippleEffect();

    // Add loading animations
    enableLoadingAnimations();

    // Tooltip functionality
    enableTooltips();

    // Search and filter animations
    enableSearchAnimations();
});

// ==================== KPI CARD ANIMATIONS ====================

function animateKpiCards() {
    const cards = document.querySelectorAll('.kpis .card');
    cards.forEach((card, index) => {
        setTimeout(() => {
            card.style.animation = `fadeIn 0.6s ease forwards`;
            card.style.animationDelay = `${index * 0.1}s`;

            // Add hover scale effect
            card.addEventListener('mouseenter', function() {
                this.style.transform = 'scale(1.05) rotateY(5deg)';
            });

            card.addEventListener('mouseleave', function() {
                this.style.transform = 'scale(1) rotateY(0deg)';
            });
        }, 100);
    });
}

// ==================== TABLE ROW ANIMATIONS ====================

function enableTableRowAnimations() {
    const rows = document.querySelectorAll('tbody tr');
    rows.forEach((row, index) => {
        row.style.animation = `slideIn 0.5s ease`;
        row.style.animationDelay = `${index * 0.05}s`;
        row.style.animationFillMode = 'both';

        // Add row click effect
        row.addEventListener('click', function(e) {
            this.style.animation = 'pulse 0.5s ease';

            // Remove animation after it completes
            setTimeout(() => {
                this.style.animation = '';
            }, 500);
        });
    });
}

// Add slide-in animation CSS
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateX(-20px);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }

    @keyframes slideInRight {
        from {
            opacity: 0;
            transform: translateX(20px);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }

    @keyframes scaleIn {
        from {
            opacity: 0;
            transform: scale(0.9);
        }
        to {
            opacity: 1;
            transform: scale(1);
        }
    }

    @keyframes rotate {
        from {
            transform: rotate(0deg);
        }
        to {
            transform: rotate(360deg);
        }
    }

    .loading::after {
        content: '';
        animation: rotate 1s linear infinite;
        display: inline-block;
        margin-left: 5px;
    }
`;
document.head.appendChild(style);

// ==================== RIPPLE EFFECT ====================

function enableRippleEffect() {
    const buttons = document.querySelectorAll('button');
    buttons.forEach(button => {
        button.addEventListener('click', function(e) {
            const ripple = document.createElement('span');
            const rect = this.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const x = e.clientX - rect.left - size / 2;
            const y = e.clientY - rect.top - size / 2;

            ripple.style.width = ripple.style.height = size + 'px';
            ripple.style.left = x + 'px';
            ripple.style.top = y + 'px';
            ripple.style.position = 'absolute';
            ripple.style.borderRadius = '50%';
            ripple.style.backgroundColor = 'rgba(255, 255, 255, 0.7)';
            ripple.style.pointerEvents = 'none';
            ripple.style.transform = 'scale(0)';
            ripple.style.animation = 'ripple 0.6s ease-out';

            this.style.position = 'relative';
            this.style.overflow = 'hidden';
            this.appendChild(ripple);

            setTimeout(() => ripple.remove(), 600);
        });
    });
}

// Add ripple animation
const rippleStyle = document.createElement('style');
rippleStyle.textContent = `
    @keyframes ripple {
        to {
            transform: scale(4);
            opacity: 0;
        }
    }
`;
document.head.appendChild(rippleStyle);

// ==================== LOADING ANIMATIONS ====================

function enableLoadingAnimations() {
    const loadingElements = document.querySelectorAll('p');
    loadingElements.forEach(el => {
        if (el.textContent.includes('Chargement')) {
            el.classList.add('loading');
        }
    });
}

// ==================== TOOLTIPS ====================

function enableTooltips() {
    const cells = document.querySelectorAll('td');
    cells.forEach(cell => {
        if (cell.textContent.length > 20) {
            cell.title = cell.textContent;
            cell.style.cursor = 'help';
        }
    });
}

// ==================== SEARCH ANIMATIONS ====================

function enableSearchAnimations() {
    // This would be used when adding search functionality
    const searchInputs = document.querySelectorAll('input[type="text"]');
    searchInputs.forEach(input => {
        input.addEventListener('focus', function() {
            this.style.borderColor = '#FF6600';
            this.style.boxShadow = '0 0 8px rgba(255, 102, 0, 0.3)';
        });

        input.addEventListener('blur', function() {
            this.style.borderColor = '#e0e0e0';
            this.style.boxShadow = 'none';
        });
    });
}

// ==================== NUMBER COUNTER ANIMATION ====================

function animateNumberCounter(element, target, duration = 1500) {
    const start = 0;
    const increment = target / (duration / 16);
    let current = start;

    const counter = setInterval(() => {
        current += increment;
        if (current >= target) {
            element.textContent = target;
            clearInterval(counter);
        } else {
            element.textContent = Math.floor(current);
        }
    }, 16);
}

// ==================== PAGE VISIBILITY EFFECTS ====================

document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
        document.title = '⏸ GINI Dashboard';
    } else {
        document.title = '🎯 GINI Compliance Console';
    }
});

// ==================== KEYBOARD SHORTCUTS ====================

document.addEventListener('keydown', (e) => {
    // Ctrl/Cmd + K to focus search (if search exists)
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        const searchInput = document.querySelector('input[type="text"]');
        if (searchInput) {
            searchInput.focus();
        }
    }

    // Escape to close details
    if (e.key === 'Escape') {
        const closeBtn = document.querySelector('.close-btn');
        if (closeBtn && closeBtn.offsetParent !== null) {
            closeBtn.click();
        }
    }
});

// ==================== PERFORMANCE MONITORING ====================

if ('PerformanceObserver' in window) {
    try {
        const observer = new PerformanceObserver((list) => {
            for (const entry of list.getEntries()) {
                if (entry.duration > 100) {
                    console.warn(`⚠️ Slow operation: ${entry.name} (${entry.duration.toFixed(2)}ms)`);
                }
            }
        });
        observer.observe({ entryTypes: ['measure'] });
    } catch (e) {
        console.log('Performance monitoring not available');
    }
}

// ==================== DARK MODE TOGGLE ====================

function initDarkMode() {
    const darkModeToggle = document.querySelector('[data-dark-mode]');
    if (darkModeToggle) {
        const isDark = localStorage.getItem('darkMode') === 'true';
        if (isDark) {
            document.body.classList.add('dark-mode');
        }

        darkModeToggle.addEventListener('click', () => {
            const isCurrentlyDark = document.body.classList.toggle('dark-mode');
            localStorage.setItem('darkMode', isCurrentlyDark);
        });
    }
}

initDarkMode();

// ==================== EXPORT FUNCTION ====================

function exportTableToCSV() {
    const table = document.querySelector('table');
    if (!table) return;

    let csv = '';
    const rows = table.querySelectorAll('tr');

    rows.forEach(row => {
        const cols = row.querySelectorAll('td, th');
        const rowData = Array.from(cols)
            .map(col => `"${col.textContent.trim()}"`)
            .join(',');
        csv += rowData + '\n';
    });

    const element = document.createElement('a');
    element.setAttribute('href', 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv));
    element.setAttribute('download', 'gini-devices.csv');
    element.style.display = 'none';
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);
}

// ==================== THEME COLOR META TAG ====================

function updateThemeColor() {
    let metaThemeColor = document.querySelector('meta[name="theme-color"]');
    if (!metaThemeColor) {
        metaThemeColor = document.createElement('meta');
        metaThemeColor.name = 'theme-color';
        document.head.appendChild(metaThemeColor);
    }

    const isDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    metaThemeColor.content = isDark ? '#0f1419' : '#FF6600';
}

updateThemeColor();
window.matchMedia('(prefers-color-scheme: dark)').addListener(updateThemeColor);

// ==================== CONSOLE WELCOME MESSAGE ====================

console.log('%c🎯 GINI Compliance Engine', 'color: #FF6600; font-size: 16px; font-weight: bold;');
console.log('%cVersion 1.0 | Enhanced with animations and interactivity', 'color: #757575; font-size: 12px;');
console.log('%cBased on confidence scoring: variance (40%) + quality (30%) + systems (20%) + patterns (10%)', 'color: #757575; font-size: 11px;');
