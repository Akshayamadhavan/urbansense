"""
UrbanSense ML Predictor - loaded by the Flask server
"""

import pickle
import re
import os

STOPWORDS = {
    'i','me','my','myself','we','our','ours','ourselves','you','your','yours',
    'yourself','he','him','his','himself','she','her','hers','herself','it',
    'its','itself','they','them','their','theirs','themselves','what','which',
    'who','whom','this','that','these','those','am','is','are','was','were',
    'be','been','being','have','has','had','having','do','does','did','doing',
    'a','an','the','and','but','if','or','because','as','until','while','of',
    'at','by','for','with','about','against','between','into','through',
    'during','before','after','above','below','to','from','up','down','in',
    'out','on','off','over','under','again','further','then','once','here',
    'there','when','where','why','how','all','both','each','few','more',
    'most','other','some','such','no','nor','not','only','own','same','so',
    'than','too','very','s','t','can','will','just','don','should','now'
}

DEPARTMENT_MAP = {
    'waste':       'Sanitation Department',
    'road':        'Public Works Department',
    'water':       'Water Supply Department',
    'drainage':    'Drainage & Sewage Department',
    'streetlight': 'Electricity Department',
}

PRIORITY_SCORE = {'high': 3, 'medium': 2, 'low': 1}

_category_model = None
_priority_model = None

def _load_models():
    global _category_model, _priority_model
    base = os.path.dirname(__file__)
    cat_path = os.path.join(base, 'category_model.pkl')
    pri_path = os.path.join(base, 'priority_model.pkl')

    if not os.path.exists(cat_path):
        raise FileNotFoundError(
            "Model not found! Please run:  python ml_model/train_model.py"
        )

    with open(cat_path, 'rb') as f:
        _category_model = pickle.load(f)
    with open(pri_path, 'rb') as f:
        _priority_model = pickle.load(f)

def _preprocess(text):
    text = text.lower()
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    tokens = [t for t in text.split() if t not in STOPWORDS and len(t) > 2]
    return ' '.join(tokens)

def predict(complaint_text: str) -> dict:
    """Return category, department, priority, and confidence."""
    if _category_model is None:
        _load_models()

    clean = _preprocess(complaint_text)

    category  = _category_model.predict([clean])[0]
    cat_proba = _category_model.predict_proba([clean])[0]
    confidence = round(float(max(cat_proba)) * 100, 1)

    priority = _priority_model.predict([clean])[0]
    department = DEPARTMENT_MAP.get(category, 'General Administration')

    return {
        'category':   category,
        'department': department,
        'priority':   priority,
        'confidence': confidence,
    }
