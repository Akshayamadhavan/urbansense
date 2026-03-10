"""
UrbanSense ML Model - Train and Save
Run this ONCE to train the model before starting the server.
Command: python train_model.py
"""

import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
from sklearn.pipeline import Pipeline
import pickle
import re
import os

# ── Simple stopwords (no NLTK needed) ────────────────────────────────────────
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
    'than','too','very','s','t','can','will','just','don','should','now','d',
    'll','m','o','re','ve','y','ain','aren','couldn','didn','doesn','hadn',
    'hasn','haven','isn','ma','mightn','mustn','needn','shan','shouldn',
    'wasn','weren','won','wouldn'
}

def preprocess_text(text):
    """Clean and preprocess complaint text."""
    text = text.lower()
    text = re.sub(r'[^a-zA-Z\s]', '', text)          # remove punctuation/numbers
    tokens = text.split()
    tokens = [t for t in tokens if t not in STOPWORDS and len(t) > 2]
    return ' '.join(tokens)

def train_and_save_model():
    print("=" * 50)
    print("  UrbanSense ML Model Training")
    print("=" * 50)

    # ── Load dataset ──────────────────────────────────────────────────────────
    csv_path = os.path.join(os.path.dirname(__file__), 'dataset.csv')
    df = pd.read_csv(csv_path)
    print(f"\n✅ Loaded {len(df)} training samples")
    print(f"   Categories: {df['category'].unique().tolist()}")

    # ── Preprocess ────────────────────────────────────────────────────────────
    df['clean_text'] = df['text'].apply(preprocess_text)
    print("\n✅ Text preprocessing complete")

    # ── Category model ────────────────────────────────────────────────────────
    X = df['clean_text']
    y_cat = df['category']

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_cat, test_size=0.2, random_state=42, stratify=y_cat
    )

    category_pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=5000,
            min_df=1
        )),
        ('clf', MultinomialNB(alpha=0.5))
    ])

    category_pipeline.fit(X_train, y_train)
    y_pred = category_pipeline.predict(X_test)

    print(f"\n✅ Category Model trained")
    print(f"   Accuracy: {accuracy_score(y_test, y_pred)*100:.1f}%")
    print("\n   Detailed Report:")
    print(classification_report(y_test, y_pred))

    # ── Priority model ────────────────────────────────────────────────────────
    y_pri = df['priority']
    X_train2, X_test2, y_train2, y_test2 = train_test_split(
        X, y_pri, test_size=0.2, random_state=42
    )

    priority_pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2), max_features=3000)),
        ('clf', MultinomialNB(alpha=0.3))
    ])
    priority_pipeline.fit(X_train2, y_train2)
    p_pred = priority_pipeline.predict(X_test2)
    print(f"✅ Priority Model trained")
    print(f"   Accuracy: {accuracy_score(y_test2, p_pred)*100:.1f}%")

    # ── Save models ───────────────────────────────────────────────────────────
    model_dir = os.path.dirname(__file__)
    with open(os.path.join(model_dir, 'category_model.pkl'), 'wb') as f:
        pickle.dump(category_pipeline, f)
    with open(os.path.join(model_dir, 'priority_model.pkl'), 'wb') as f:
        pickle.dump(priority_pipeline, f)

    print("\n✅ Models saved:")
    print("   → ml_model/category_model.pkl")
    print("   → ml_model/priority_model.pkl")
    print("\n🎉 Training complete! You can now start the server.")
    print("=" * 50)

if __name__ == '__main__':
    train_and_save_model()
