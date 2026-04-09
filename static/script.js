// Modal Functions
function openAddExpenseModal() {
  const modal = document.getElementById('addExpenseModal');
  if (modal) {
    modal.classList.add('active');
  }
}

function closeAddExpenseModal() {
  const modal = document.getElementById('addExpenseModal');
  if (modal) {
    modal.classList.remove('active');
  }
}

// Close modal when clicking outside
document.addEventListener('click', function(event) {
  const modal = document.getElementById('addExpenseModal');
  if (modal && event.target === modal) {
    closeAddExpenseModal();
  }
});

// Close modal with Escape key
document.addEventListener('keydown', function(event) {
  if (event.key === 'Escape') {
    closeAddExpenseModal();
  }
});

// Split Type Selection
function selectSplitType(type) {
  const equalOption = document.querySelector('.split-type-option:first-child');
  const customOption = document.querySelector('.split-type-option:last-child');
  const equalInfo = document.getElementById('equalSplitInfo');
  const customSplits = document.getElementById('customSplits');

  if (!equalOption || !customOption) return;

  if (type === 'equal') {
    equalOption.classList.add('active');
    customOption.classList.remove('active');

    if (equalInfo) equalInfo.style.display = 'block';
    if (customSplits) customSplits.classList.remove('active');
  } else if (type === 'custom') {
    customOption.classList.add('active');
    equalOption.classList.remove('active');

    if (equalInfo) equalInfo.style.display = 'none';
    if (customSplits) customSplits.classList.add('active');
  }
}

// Toggle Switch
function toggleSwitch(element) {
  element.classList.toggle('active');
}

// Theme Toggle
function toggleTheme() {
  const body = document.body;
  const isDark = body.classList.contains('dark-theme');

  if (isDark) {
    body.classList.remove('dark-theme');
    localStorage.setItem('theme', 'light');
  } else {
    body.classList.add('dark-theme');
    localStorage.setItem('theme', 'dark');
  }
}

// Load saved theme on page load
document.addEventListener('DOMContentLoaded', function() {
  const savedTheme = localStorage.getItem('theme');
  if (savedTheme === 'dark') {
    document.body.classList.add('dark-theme');
    const darkModeToggle = document.querySelector('[onclick*="toggleTheme"]');
    if (darkModeToggle) {
      darkModeToggle.classList.add('active');
    }
  }
});

// Delete Account Confirmation
function confirmDelete() {
  const confirmed = confirm('Are you sure you want to delete your account? This action cannot be undone.');
  if (confirmed) {
    alert('Account deletion requested.');
  }
}

// Search functionality (basic filter)
function handleSearch(event) {
  const searchTerm = event.target.value.toLowerCase();
  console.log('Searching for:', searchTerm);
}

// Add event listener to search inputs
document.addEventListener('DOMContentLoaded', function() {
  const searchInputs = document.querySelectorAll('.search-input');
  searchInputs.forEach(input => {
    input.addEventListener('input', handleSearch);
  });
});
