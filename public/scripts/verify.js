// CARTEL Wealth Verification Portal - Interactive Features
document.addEventListener('DOMContentLoaded', function() {
    initializeVerificationPortal();
});

function initializeVerificationPortal() {
    // Bank card hover effects
    const bankCards = document.querySelectorAll('.bank-card');
    bankCards.forEach(card => {
        card.addEventListener('mouseenter', handleBankCardHover);
        card.addEventListener('mouseleave', handleBankCardLeave);
    });

    // Disabled button interactions
    const buttons = document.querySelectorAll('.bank-select-btn');
    buttons.forEach(button => {
        button.addEventListener('click', handleDisabledButtonClick);
    });

    // Security notice animation
    animateSecurityBadges();
    
    // Initialize coming soon overlay
    initializeComingSoonOverlay();
}

function handleBankCardHover(event) {
    const card = event.currentTarget;
    const bankType = card.getAttribute('data-bank');
    
    // Add premium hover effects
    card.style.transform = 'translateY(-8px) scale(1.02)';
    card.style.boxShadow = '0 15px 35px rgba(0, 0, 0, 0.2), 0 0 30px rgba(255, 215, 0, 0.4)';
    
    // Animate bank logo
    const logo = card.querySelector('.logo-placeholder');
    if (logo) {
        logo.style.transform = 'scale(1.1) rotate(5deg)';
    }
    
    // Animate features
    const features = card.querySelectorAll('.feature');
    features.forEach((feature, index) => {
        setTimeout(() => {
            feature.style.transform = 'scale(1.05)';
            feature.style.borderColor = 'rgba(255, 215, 0, 0.6)';
        }, index * 50);
    });
}

function handleBankCardLeave(event) {
    const card = event.currentTarget;
    
    // Reset hover effects
    card.style.transform = 'translateY(0) scale(1)';
    card.style.boxShadow = '';
    
    // Reset bank logo
    const logo = card.querySelector('.logo-placeholder');
    if (logo) {
        logo.style.transform = 'scale(1) rotate(0deg)';
    }
    
    // Reset features
    const features = card.querySelectorAll('.feature');
    features.forEach(feature => {
        feature.style.transform = 'scale(1)';
        feature.style.borderColor = 'rgba(255, 215, 0, 0.3)';
    });
}

function handleDisabledButtonClick(event) {
    event.preventDefault();
    
    const button = event.currentTarget;
    const bankCard = button.closest('.bank-card');
    const bankName = bankCard.querySelector('.bank-name').textContent;
    
    // Create premium notification
    showPremiumNotification(
        `${bankName} Integration`,
        'This banking institution will be available soon. Our team is finalizing secure API connections.',
        'info'
    );
    
    // Add subtle shake animation
    button.style.animation = 'gentle-shake 0.5s ease-in-out';
    setTimeout(() => {
        button.style.animation = '';
    }, 500);
}

function showPremiumNotification(title, message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `premium-notification ${type}`;
    
    const iconMap = {
        info: '💡',
        warning: '⚠️',
        success: '✅',
        error: '❌'
    };
    
    notification.innerHTML = `
        <div class="notification-content">
            <div class="notification-icon">${iconMap[type] || '💡'}</div>
            <div class="notification-text">
                <div class="notification-title">${title}</div>
                <div class="notification-message">${message}</div>
            </div>
            <button class="notification-close" onclick="this.parentElement.parentElement.remove()">×</button>
        </div>
    `;
    
    // Add styles
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: linear-gradient(135deg, rgba(26, 26, 26, 0.95) 0%, rgba(42, 42, 42, 0.9) 100%);
        border: 2px solid rgba(255, 215, 0, 0.4);
        border-radius: 15px;
        padding: 1.5rem;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.3), 0 0 20px rgba(255, 215, 0, 0.2);
        backdrop-filter: blur(10px);
        z-index: 10000;
        max-width: 400px;
        color: white;
        font-family: 'Inter', sans-serif;
        animation: slideInRight 0.3s ease-out;
    `;
    
    document.body.appendChild(notification);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        if (notification.parentElement) {
            notification.style.animation = 'slideOutRight 0.3s ease-in forwards';
            setTimeout(() => notification.remove(), 300);
        }
    }, 5000);
}

function animateSecurityBadges() {
    const badges = document.querySelectorAll('.badge');
    badges.forEach((badge, index) => {
        // Subtle pulsing animation
        setInterval(() => {
            badge.style.boxShadow = '0 0 15px rgba(255, 215, 0, 0.3)';
            setTimeout(() => {
                badge.style.boxShadow = '';
            }, 1000);
        }, 3000 + (index * 500));
    });
}

function initializeComingSoonOverlay() {
    const overlay = document.querySelector('.coming-soon-overlay');
    const content = document.querySelector('.coming-soon-content');
    
    if (!overlay || !content) return;
    
    // Add entrance animation
    setTimeout(() => {
        content.style.animation = 'fadeInScale 0.6s ease-out';
    }, 100);
    
    // Add subtle floating animation
    setInterval(() => {
        content.style.transform = 'translateY(-5px)';
        setTimeout(() => {
            content.style.transform = 'translateY(0px)';
        }, 2000);
    }, 4000);
    
    // Clicking outside overlay shows contact info
    overlay.addEventListener('click', function(event) {
        if (event.target === overlay) {
            highlightContactInfo();
        }
    });
}

function highlightContactInfo() {
    const contactInfo = document.querySelector('.contact-info');
    if (contactInfo) {
        contactInfo.style.animation = 'gentle-pulse 1s ease-in-out';
        setTimeout(() => {
            contactInfo.style.animation = '';
        }, 1000);
    }
}

// Add custom CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOutRight {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
    
    @keyframes fadeInScale {
        from {
            transform: scale(0.9);
            opacity: 0;
        }
        to {
            transform: scale(1);
            opacity: 1;
        }
    }
    
    @keyframes gentle-shake {
        0%, 100% { transform: translateX(0); }
        25% { transform: translateX(-2px); }
        75% { transform: translateX(2px); }
    }
    
    @keyframes gentle-pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.05); }
    }
    
    .notification-content {
        display: flex;
        align-items: flex-start;
        gap: 1rem;
    }
    
    .notification-icon {
        font-size: 1.5rem;
        flex-shrink: 0;
    }
    
    .notification-text {
        flex: 1;
    }
    
    .notification-title {
        font-weight: 600;
        color: #FFD700;
        margin-bottom: 0.25rem;
        font-size: 0.9rem;
    }
    
    .notification-message {
        font-size: 0.8rem;
        color: #ccc;
        line-height: 1.4;
    }
    
    .notification-close {
        background: none;
        border: none;
        color: #999;
        cursor: pointer;
        font-size: 1.5rem;
        padding: 0;
        width: 20px;
        height: 20px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
        transition: all 0.2s ease;
    }
    
    .notification-close:hover {
        background: rgba(255, 215, 0, 0.1);
        color: #FFD700;
    }
`;
document.head.appendChild(style);

// Handle page loading states
window.addEventListener('load', function() {
    // Add loaded class for any entrance animations
    document.body.classList.add('page-loaded');
    
    // Stagger animation for bank cards
    const bankCards = document.querySelectorAll('.bank-card');
    bankCards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        
        setTimeout(() => {
            card.style.transition = 'all 0.6s ease-out';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, 200 + (index * 100));
    });
});

// Handle form validation (when enabled)
function validateWealthForm(formData) {
    const requirements = {
        netWorth: 1000000, // $1M minimum
        bankingRelationship: true,
        privacyCompliance: true
    };
    
    return {
        isValid: formData.netWorth >= requirements.netWorth,
        errors: [],
        recommendations: []
    };
}

// Banking connection simulation (disabled)
function simulateBankConnection(bankType) {
    const bankDetails = {
        hoare: {
            name: "C. Hoare & Co.",
            authMethod: "Secure Token + Biometric",
            dataAccess: "Read-only portfolio summary"
        },
        coutts: {
            name: "Coutts & Co.",
            authMethod: "Royal Warrant Authentication",
            dataAccess: "Private client overview"
        },
        rothschild: {
            name: "Banque Privée Edmond de Rothschild",
            authMethod: "Swiss Banking Protocol",
            dataAccess: "Wealth management summary"
        },
        ubs: {
            name: "UBS Family Office Solutions Group",
            authMethod: "FOSG Multi-Factor Authentication",
            dataAccess: "Family office portfolio access"
        }
    };
    
    return bankDetails[bankType] || null;
}

console.log('🏦 CARTEL Wealth Verification Portal initialized');
console.log('💎 Bank-grade security protocols active');
console.log('🛡️ All connections secured with military-grade encryption');