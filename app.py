from flask import Flask, request, jsonify, render_template
import fitz  # PyMuPDF
import re
from rapidfuzz import fuzz

app = Flask(__name__)

# ------------------ Normalization helpers ------------------
def canonicalize(text: str) -> str:
    """Normalize common tech terms to canonical forms before tokenization."""
    t = text.lower()

    # common tech normalizations
    t = re.sub(r'c\+\+', 'cpp', t)
    t = re.sub(r'\bc#\b', 'csharp', t)
    t = re.sub(r'\b\.net\b', 'dotnet', t)

    # node/react/etc variations
    t = re.sub(r'\bnode\.?\s*js\b', 'nodejs', t)
    t = re.sub(r'\breact\.?\s*js\b', 'reactjs', t)
    t = re.sub(r'\bnext\.?\s*js\b', 'nextjs', t)
    t = re.sub(r'\bexpress\.?\s*js\b', 'expressjs', t)
    t = re.sub(r'\bvue\.?\s*js\b', 'vuejs', t)
    t = re.sub(r'\bangular\.?\s*js\b', 'angularjs', t)

    # whitespace & punctuation tidy (keep alnum and spaces)
    t = re.sub(r'[^a-z0-9\s]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t

SYNONYMS = {
    # abbreviations -> canonical phrases
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "dl": "deep learning",
    "nlp": "natural language processing",
    "cv": "computer vision",
    "js": "javascript",

    # popular aliases already handled by canonicalize but kept for inputs
    "react": "reactjs",
    "node": "nodejs",
    "express": "expressjs",
    "next": "nextjs",
    "c++": "cpp",
    "c#": "csharp",
    ".net": "dotnet",
}

# skills jinke liye 3-letter substring ko allow karna reasonable hai
SAFE_SUBSTRING_SHORT = {"sql"}  # matches mysql, postgresql, nosql (still relevant)

# ------------------ PDF extraction ------------------
def extract_text_from_pdf(pdf_file):
    try:
        pdf_document = fitz.open(stream=pdf_file.read(), filetype="pdf")
        text = ""
        for page in pdf_document:
            text += page.get_text()
        return text
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return None

# ------------------ Resume token sets ------------------
def build_resume_index(text: str):
    """
    Build unigram/bigram/trigram sets from canonicalized resume text.
    """
    canon = canonicalize(text)
    tokens = canon.split()

    unigrams = set(tokens)
    bigrams = set(" ".join(tokens[i:i+2]) for i in range(len(tokens)-1))
    trigrams = set(" ".join(tokens[i:i+3]) for i in range(len(tokens)-2))

    return {
        "unigrams": unigrams,
        "bigrams": bigrams,
        "trigrams": trigrams,
        "all_tokens": tokens,  # for fuzzy scanning
    }

def normalize_skill(s: str) -> str:
    s = s.strip().lower()
    s = SYNONYMS.get(s, s)
    return canonicalize(s)

# ------------------ Matching logic ------------------
def match_single_token(skill: str, idx):
    """
    Match a single-token skill against resume index.
    Rules:
      - exact match in unigrams -> match
      - if length >= 4: fuzzy ratio vs unigrams (>=90) -> match
      - if length == 3: allow safe substring for whitelisted skills (e.g., 'sql')
      - if length <= 2: exact only (avoid false positives like 'ai', 'c')
    """
    unigrams = idx["unigrams"]
    all_tokens = idx["all_tokens"]

    if skill in unigrams:
        return True

    n = len(skill)

    if n <= 2:
        return False  # too short, avoid fuzzy

    if n == 3 and skill in SAFE_SUBSTRING_SHORT:
        for tok in all_tokens:
            if skill in tok:
                return True
        return False

    # n >= 4 -> fuzzy vs unigrams
    best = 0
    for tok in unigrams:
        score = fuzz.ratio(skill, tok)
        if score > best:
            best = score
        if score >= 90:
            return True
    return False

def match_multi_token(skill: str, idx):
    """
    Match multi-word skill against bigrams/trigrams using exact or fuzzy (token_set_ratio).
    """
    bigrams = idx["bigrams"]
    trigrams = idx["trigrams"]

    # exact first
    if skill in bigrams or skill in trigrams:
        return True

    # fuzzy over n-grams
    candidates = list(bigrams) + list(trigrams)
    for ng in candidates:
        if fuzz.token_set_ratio(skill, ng) >= 90:
            return True
    return False

def match_skills(resume_text: str, skills_input):
    """
    Return matched, missing and percentage for the given skills list.
    """
    idx = build_resume_index(resume_text)

    matched, missing = [], []

    for raw in skills_input:
        if not raw.strip():
            continue

        # normalize & synonym expand
        normalized = normalize_skill(raw)
        candidates = {normalized}

        # if user gave a synonym itself, also try original (after canonicalize)
        orig_canon = canonicalize(raw)
        candidates.add(orig_canon)

        # multi vs single token
        found = False
        for cand in candidates:
            if not cand:
                continue
            if " " in cand:
                if match_multi_token(cand, idx):
                    found = True
                    break
            else:
                if match_single_token(cand, idx):
                    found = True
                    break

        if found:
            matched.append(raw.strip())
        else:
            missing.append(raw.strip())

    total = len(matched) + len(missing)
    pct = (len(matched) / total) * 100 if total else 0.0
    return matched, missing, pct

# ------------------ Routes ------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze_resume():
    if 'resume' not in request.files:
        return jsonify({'error': 'No resume file uploaded.'}), 400

    resume_file = request.files['resume']
    skills_raw = request.form.get('skills', '')

    if resume_file.filename == '':
        return jsonify({'error': 'No resume file selected.'}), 400

    # parse skills from comma-separated string
    skills_list = [s.strip() for s in skills_raw.split(',') if s.strip()]

    resume_text = extract_text_from_pdf(resume_file)
    if resume_text is None:
        return jsonify({'error': 'Could not read text from the PDF file.'}), 500

    matched, missing, percentage = match_skills(resume_text, skills_list)

    return jsonify({
        'match_percentage': round(percentage, 2),
        'matched_skills': matched,
        'missing_skills': missing
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
