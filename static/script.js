// static/script.js

document.getElementById('screening-form').addEventListener('submit', async function(event) {
    event.preventDefault(); // Prevent the default form submission

    const form = event.target;
    const formData = new FormData(form);

    const resultContainer = document.getElementById('result-container');
    const resultText = document.getElementById('result-text');
    const loader = document.getElementById('loader');
    const analyzeBtn = document.getElementById('analyze-btn');

    // Show loader and disable button
    resultContainer.classList.remove('hidden');
    loader.classList.remove('hidden');
    resultText.innerHTML = '';
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = 'Analyzing...';

    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'An unknown error occurred.');
        }

        const data = await response.json();
        const finalPercentage = data.match_percentage;
        const skillScore = data.skill_score;
        const experienceScore = data.experience_score;

        // The core logic from your request, now using the final weighted score
        if (finalPercentage >= 80) {
            resultText.innerHTML = `
                <div style="color: #28a745; font-size: 24px; font-weight: bold;">Strong Match: ${finalPercentage}%</div>
                <hr style="margin: 15px 0;">
                <div><strong>Skill Match:</strong> ${skillScore}%</div>
                <div><strong>Experience Match:</strong> ${experienceScore}%</div>
            `;
        } else {
            resultText.innerHTML = `
                <div style="color: #dc3545; font-weight: bold;">Not a strong match for this role.</div>
                <div style="font-size: 24px; margin: 10px 0;">Overall Match: ${finalPercentage}%</div>
                <hr style="margin: 15px 0;">
                <div><strong>Skill Match:</strong> ${skillScore}%</div>
                <div><strong>Experience Match:</strong> ${experienceScore}%</div>
            `;
        }

    } catch (error) {
        resultText.innerHTML = `<span style="color: #dc3545;">Error: ${error.message}</span>`;
    } finally {
        // Hide loader and re-enable button
        loader.classList.add('hidden');
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = 'Analyze';
    }
});