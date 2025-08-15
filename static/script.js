document.getElementById('screening-form').addEventListener('submit', async function(event) {
    event.preventDefault();

    const form = event.target;
    const formData = new FormData(form);

    const resultContainer = document.getElementById('result-container');
    const resultText = document.getElementById('result-text');
    const loader = document.getElementById('loader');
    const analyzeBtn = document.getElementById('analyze-btn');
    const skillsBreakdown = document.getElementById('skills-breakdown');
    const matchedSkillsList = document.getElementById('matched-skills-list');
    const missingSkillsList = document.getElementById('missing-skills-list');

    // Reset display
    resultContainer.classList.remove('hidden');
    loader.classList.remove('hidden');
    resultText.innerHTML = '';
    skillsBreakdown.classList.add('hidden');
    matchedSkillsList.innerHTML = '';
    missingSkillsList.innerHTML = '';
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
        const percentage = data.match_percentage;
        const matchedSkills = data.matched_skills || [];
        const missingSkills = data.missing_skills || [];

        // Show percentage
        resultText.innerHTML = `Skill Match Score: <span style="font-size: 20px; color: ${percentage >= 50 ? '#28a745' : '#dc3545'}">${percentage}%</span>`;

        // Show skills breakdown
        skillsBreakdown.classList.remove('hidden');
        matchedSkills.forEach(skill => {
            let li = document.createElement('li');
            li.textContent = skill;
            li.style.color = 'green';
            matchedSkillsList.appendChild(li);
        });
        missingSkills.forEach(skill => {
            let li = document.createElement('li');
            li.textContent = skill;
            li.style.color = 'red';
            missingSkillsList.appendChild(li);
        });

    } catch (error) {
        resultText.innerHTML = `<span style="color: #dc3545;">Error: ${error.message}</span>`;
    } finally {
        loader.classList.add('hidden');
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = 'Analyze';
    }
});
