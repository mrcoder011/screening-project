# app.py

from flask import Flask, request, jsonify, render_template
import fitz  # PyMuPDF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re

# Initialize the Flask application
app = Flask(__name__)

def preprocess_text(text):
    """Cleans and preprocesses the text."""
    text = text.lower()
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[^a-z0-9\s]', '', text)
    return text.strip()

def extract_text_from_pdf(pdf_file):
    """Extracts text from an uploaded PDF file."""
    try:
        pdf_document = fitz.open(stream=pdf_file.read(), filetype="pdf")
        text = ""
        for page_num in range(len(pdf_document)):
            page = pdf_document.load_page(page_num)
            text += page.get_text()
        return text
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return None

def calculate_similarity(text1, text2):
    """Calculates cosine similarity between two texts."""
    if not text1 or not text2:
        return 0.0 # Return 0 if either text is empty

    documents = [text1, text2]
    tfidf_vectorizer = TfidfVectorizer(stop_words='english')
    tfidf_matrix = tfidf_vectorizer.fit_transform(documents)
    cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
    return cosine_sim[0][0]

@app.route('/')
def index():
    """Renders the main page."""
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze_resume():
    """Analyzes the resume against the job description with weighted scores."""
    if 'resume' not in request.files:
        return jsonify({'error': 'No resume file uploaded.'}), 400

    resume_file = request.files['resume']
    skills_req = request.form.get('skills', '')
    experience_req = request.form.get('description', '')

    if resume_file.filename == '':
        return jsonify({'error': 'No resume file selected.'}), 400

    resume_text = extract_text_from_pdf(resume_file)
    if resume_text is None:
        return jsonify({'error': 'Could not read text from the PDF file.'}), 500

    # Preprocess all texts
    clean_resume = preprocess_text(resume_text)
    clean_skills = preprocess_text(skills_req)
    clean_experience = preprocess_text(experience_req)

    # --- SEPARATE SIMILARITY CALCULATIONS ---

    # 1. Calculate similarity for skills
    skill_similarity = calculate_similarity(clean_resume, clean_skills)

    # 2. Calculate similarity for experience/description
    experience_similarity = calculate_similarity(clean_resume, clean_experience)

    # --- WEIGHTED SCORING ---
    # You can change these weights. They must add up to 1.0.
    # Here, we're saying skills are 60% important and experience is 40% important.
    skill_weight = 0.6
    experience_weight = 0.4
    
    # Calculate the final weighted score
    final_match_score = (skill_similarity * skill_weight) + (experience_similarity * experience_weight)

    # Convert scores to percentages for display
    final_percentage = round(final_match_score * 100, 2)
    skill_percentage = round(skill_similarity * 100, 2)
    experience_percentage = round(experience_similarity * 100, 2)

    # Return all results as JSON
    return jsonify({
        'match_percentage': final_percentage,
        'skill_score': skill_percentage,
        'experience_score': experience_percentage
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')