document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('prediction-form');
  const resultsArea = document.getElementById('results-area');

  if (!form || !resultsArea) {
    return;
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();

    const formData = new FormData(form);
    const submitButton = form.querySelector('button[type="submit"]');

    if (submitButton) {
      submitButton.disabled = true;
      submitButton.textContent = 'Predicting...';
    }

    try {
      const response = await fetch('/', {
        method: 'POST',
        body: formData,
        headers: {
          'X-Requested-With': 'XMLHttpRequest'
        }
      });

      const data = await response.json();

      if (data.results && data.results.length > 0) {
        resultsArea.innerHTML = `
          <h2>Recommended Colleges</h2>
          <ul>
            ${data.results.map((item) => `
              <li>
                <strong>${item.college}</strong> - ${item.branch}<br>
                <span>Location: ${item.location} | Category: ${item.category} | Score: ${item.score}</span>
              </li>
            `).join('')}
          </ul>
        `;
      } else {
        resultsArea.innerHTML = '<p>No recommendations found for the selected inputs.</p>';
      }
    } catch (error) {
      resultsArea.innerHTML = '<p>Unable to load predictions right now. Please try again.</p>';
    } finally {
      if (submitButton) {
        submitButton.disabled = false;
        submitButton.textContent = 'Predict';
      }
    }
  });
});
