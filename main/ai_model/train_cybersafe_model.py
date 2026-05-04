import os
import re
import json

# ── PATHS ──────────────────────────────────────────────────────────────────────
# Use relative paths so it works on any machine
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AI_MODEL_DIR = os.path.join(BASE_DIR, 'main', 'ai_model')

DATASET_PATH = os.path.join(AI_MODEL_DIR, 'data', 'cybersafe_combined_dataset_v3.csv')
MODEL_SAVE_PATH = os.path.join(AI_MODEL_DIR, 'saved_model_v3')

# ── DATASET ────────────────────────────────────────────────────────────────────
def get_dataset_class():
    import torch
    from torch.utils.data import Dataset
    class CyberSafeDataset(Dataset):
        def __init__(self, encodings, labels):
            self.encodings = encodings
            self.labels    = labels

        def __getitem__(self, idx):
            item = {k: torch.tensor(v[idx]) for k, v in self.encodings.items()}
            item['labels'] = torch.tensor(self.labels[idx])
            return item

        def __len__(self):
            return len(self.labels)
    return CyberSafeDataset

# ── METRICS ────────────────────────────────────────────────────────────────────
def compute_metrics(pred):
    from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
    labels = pred.label_ids
    preds  = pred.predictions.argmax(-1)
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, preds, average='binary', zero_division=0
    )
    acc = accuracy_score(labels, preds)
    cm  = confusion_matrix(labels, preds)
    tn, fp, fn, tp = cm.ravel() if cm.shape == (2, 2) else (0, 0, 0, 0)
    return {
        'accuracy': acc, 'f1': f1,
        'precision': precision, 'recall': recall,
        'tn': int(tn), 'fp': int(fp), 'fn': int(fn), 'tp': int(tp)
    }

# ── WEIGHTED TRAINER ───────────────────────────────────────────────────────────
def get_weighted_trainer():
    from torch import nn
    from transformers import Trainer
    class WeightedTrainer(Trainer):
        def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
            labels  = inputs.get("labels")
            outputs = model(**inputs)
            logits  = outputs.get("logits")
            weight  = getattr(self, "class_weights", None)
            if weight is not None:
                weight = weight.to(model.device)
            loss = nn.CrossEntropyLoss(weight=weight)(
                logits.view(-1, self.model.config.num_labels),
                labels.view(-1)
            )
            return (loss, outputs) if return_outputs else loss
    return WeightedTrainer

# ── DATA LOADING ───────────────────────────────────────────────────────────────
def load_and_preprocess_data(file_path):
    import pandas as pd
    df = pd.read_csv(file_path)

    # Auto-detect columns
    cols = df.columns.str.lower()
    text_col  = next((df.columns[cols == c][0] for c in ['message','text','sms','content'] if c in cols), None)
    label_col = next((df.columns[cols == c][0] for c in ['label','target','class','is_spam'] if c in cols), None)

    if not text_col or not label_col:
        raise ValueError("Could not detect text/label columns.")

    df = df.dropna(subset=[text_col, label_col])

    def normalize_label(val):
        if pd.isna(val): return 0
        if isinstance(val, (int, float)): return 1 if val > 0 else 0
        v = str(val).lower().strip()
        return 1 if v in ['fraud','spam','scam','1','1.0','true'] else 0

    df['normalized_label'] = df[label_col].apply(normalize_label)

    def clean_text(text):
        text = str(text)
        # Normalise common abbreviations
        text = re.sub(r'\bu\b',   'you',        text, flags=re.I)
        text = re.sub(r'\bur\b',  'your',       text, flags=re.I)
        text = re.sub(r'\byr\b',  'your',       text, flags=re.I)
        text = re.sub(r'\bplz\b', 'please',     text, flags=re.I)
        text = re.sub(r'\bmsg\b', 'message',    text, flags=re.I)
        text = text.replace('₹', 'Rs ')
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    texts  = df[text_col].apply(clean_text).tolist()
    labels = df['normalized_label'].tolist()
    return texts, labels

# ── TRAINING ───────────────────────────────────────────────────────────────────
def train_model():
    import torch
    import numpy as np
    from sklearn.model_selection import train_test_split
    from sklearn.utils.class_weight import compute_class_weight
    from transformers import (
        DistilBertTokenizerFast,
        DistilBertForSequenceClassification,
        TrainingArguments,
        EarlyStoppingCallback
    )
    
    print("Loading and cleaning data...")
    texts, labels = load_and_preprocess_data(DATASET_PATH)

    print("Splitting data (70 / 15 / 15)...")
    train_texts, temp_texts, train_labels, temp_labels = train_test_split(
        texts, labels, test_size=0.30, random_state=42, stratify=labels
    )
    val_texts, test_texts, val_labels, test_labels = train_test_split(
        temp_texts, temp_labels, test_size=0.50, random_state=42, stratify=temp_labels
    )

    print("Computing class weights...")
    classes = np.unique(train_labels)
    weights = compute_class_weight(class_weight='balanced', classes=classes, y=train_labels)
    class_weights_tensor = torch.tensor(weights, dtype=torch.float32)

    print("Tokenising...")
    tokenizer = DistilBertTokenizerFast.from_pretrained('distilbert-base-uncased')
    train_enc = tokenizer(train_texts, truncation=True, padding=True, max_length=128)
    val_enc   = tokenizer(val_texts,   truncation=True, padding=True, max_length=128)
    test_enc  = tokenizer(test_texts,  truncation=True, padding=True, max_length=128)

    CyberSafeDataset = get_dataset_class()
    train_dataset = CyberSafeDataset(train_enc, train_labels)
    val_dataset   = CyberSafeDataset(val_enc,   val_labels)
    test_dataset  = CyberSafeDataset(test_enc,  test_labels)

    print("Initialising model...")
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model  = DistilBertForSequenceClassification.from_pretrained('distilbert-base-uncased', num_labels=2)
    model.to(device)

    training_args = TrainingArguments(
        output_dir               = './results_v2',
        num_train_epochs         = 5,
        learning_rate            = 2e-5,
        per_device_train_batch_size = 8,
        logging_steps            = 50,
        eval_strategy            = "epoch",
        save_strategy            = "epoch",
        load_best_model_at_end   = True,
        metric_for_best_model    = "f1",
        report_to                = "none",
    )

    WeightedTrainer = get_weighted_trainer()
    trainer = WeightedTrainer(
        model           = model,
        args            = training_args,
        train_dataset   = train_dataset,
        eval_dataset    = val_dataset,
        compute_metrics = compute_metrics,
        callbacks       = [EarlyStoppingCallback(early_stopping_patience=2)]
    )
    trainer.class_weights = class_weights_tensor

    print(f"\nTraining on: {device}")
    trainer.train()

    print(f"\nSaving model to {MODEL_SAVE_PATH}...")
    os.makedirs(MODEL_SAVE_PATH, exist_ok=True)
    model.save_pretrained(MODEL_SAVE_PATH)
    tokenizer.save_pretrained(MODEL_SAVE_PATH)
    print("Saved.\n")

    return model, tokenizer

# ── FRAUD DNA ──────────────────────────────────────────────────────────────────
FRAUD_CATEGORIES = {
    "urgency":    ["urgent", "immediately", "now", "asap", "within", "abhi", "jaldi", "2 hours", "expires", 
                   "limited time", "deadline", "last chance", "hurry", "quick", "instant"],
    "fear":       ["blocked", "suspended", "legal", "freeze", "deactivated", "arrested", "penalty", "case",
                   "court", "police", "fir", "investigation", "crime", "illegal", "threat", "cancel"],
    "greed":      ["win", "prize", "lottery", "cashback", "reward", "free", "earn", "profit", "claim",
                   "bonus", "gift", "voucher", "crore", "lakh", "dollar", "income", "job offer"],
    "authority":  ["bank", "sbi", "rbi", "hdfc", "icici", "income tax", "trai", "cbi", "police", "aadhaar",
                   "kyc", "customer care", "support", "official", "government", "dept", "manager"],
    "deception":  ["click", "verify", "login", "update", "link", "share", "password", "pin", "cvv",
                   "otp", "vpa", "request", "payment", "unauthorized", "security", "confirm"],
    "social_eng": ["send me", "transfer", "bhej", "accident", "hospital", "emergency", "my friend",
                   "relative", "help", "need money", "borrow", "save me", "please", "kindly"],
    "protective":  ["do not share", "never ask", "security alert", "warning", "official", "secure", 
                    "don't share", "keep safe", "confidential", "bank will never", "never asks", 
                    "stay alert", "fake", "scam alert", "protect yourself"],
    "safe_context": ["credited", "debited", "balance", "statement", "receipt", "invoice", "meeting",
                     "appointment", "hello", "hi", "how are you", "dear customer", "thank you"]
}

FRAUD_WEIGHTS = {
    "urgency": 1.5, "fear": 1.8, "greed": 1.4, "authority": 1.2, "deception": 1.6, "social_eng": 2.0,
    "protective": -3.0,
    "safe_context": -1.5
}

def analyze_fraud_dna(text, ai_confidence=0.0):
    text_lower = text.lower()
    dna_scores = {cat: 0.0 for cat in FRAUD_CATEGORIES}
    total_score = 0.0
    cat_found   = {cat: False for cat in FRAUD_CATEGORIES}
    explanations = []

    for category, keywords in FRAUD_CATEGORIES.items():
        for kw in keywords:
            if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
                score = FRAUD_WEIGHTS[category]
                dna_scores[category] += abs(score)
                total_score += score
                cat_found[category] = True

    if ai_confidence > 0.7 and total_score < 1.0:
        dna_scores["deception"] = 2.0
        total_score = 2.0
        explanations.append("AI Pattern: Detected high-risk structural anomalies.")

    if total_score > 1.5:
        if cat_found["urgency"]:    explanations.append("High pressure: Demands immediate action.")
        if cat_found["fear"]:       explanations.append("Fear tactic: Threatens account loss or legal action.")
        if cat_found["greed"]:      explanations.append("Lure: Promises unrealistic financial gains.")
        if cat_found["authority"]:  explanations.append("Impersonation: Claims to be a trusted organization.")
        if cat_found["deception"]:  explanations.append("Deceptive intent: Asks for sensitive credentials/links.")
        if cat_found["social_eng"]: explanations.append("Social engineering: Manipulates personal emotions.")
    
    if cat_found["protective"]:     explanations.append("Safety Guard: Message contains legitimate security warnings.")
    if cat_found["safe_context"]:  explanations.append("Context: Typical transactional or personal content.")

    display_dna = {cat: score for cat, score in dna_scores.items() if cat not in ["protective", "safe_context"]}
    total_display = sum(display_dna.values())
    
    dna_pct = {
        cat: round((score / total_display) * 100, 2) if total_display > 0 else 0.0
        for cat, score in display_dna.items()
    }

    has_link = any(p in text_lower for p in ["http", "www", ".com", ".in", ".xyz", ".net"])
    base_intensity = total_score / 10.0
    if total_score < 0:
        base_intensity = min(base_intensity, 0.1)
    
    return dna_pct, explanations, has_link, base_intensity

# ── PREDICTION ─────────────────────────────────────────────────────────────────
def predict_message(text, model=None, tokenizer=None, threshold=0.55):
    import torch
    from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification

    if model is None or tokenizer is None:
        try:
            model     = DistilBertForSequenceClassification.from_pretrained(MODEL_SAVE_PATH)
            tokenizer = DistilBertTokenizerFast.from_pretrained(MODEL_SAVE_PATH)
        except Exception:
            raise RuntimeError("Model not found. Train and save the model first.")

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model.to(device)
    model.eval()

    cleaned = re.sub(r'\s+', ' ', text).strip()
    inputs  = tokenizer(cleaned, return_tensors="pt", truncation=True, padding=True, max_length=128).to(device)

    with torch.no_grad():
        outputs = model(**inputs)
        probs   = torch.nn.functional.softmax(outputs.logits, dim=-1)

    prob_fraud = probs[0][1].item()
    fraud_dna, dna_explanations, has_link, base_intensity = analyze_fraud_dna(text, ai_confidence=prob_fraud)

    text_lower = text.lower()
    is_safe = any(w in text_lower for w in ["do not share", "never ask", "security alert", "balance", "credited", "debited"])
    
    if is_safe:
        prob_fraud = max(0.01, prob_fraud - 0.5)
    
    if has_link and (prob_fraud > 0.3 or base_intensity > 0.5):
        prob_fraud = min(0.99, prob_fraud + 0.25)
        
    if base_intensity < 0.1 and not has_link:
        prob_fraud = min(prob_fraud, 0.3)

    verdict = "fraud" if prob_fraud >= threshold else "safe"
    final_explanations = []
    if verdict == "fraud":
        final_explanations.append(f"AI Risk detected ({prob_fraud*100:.1f}% confidence).")
        final_explanations.extend([e for e in dna_explanations if "Safety" not in e and "Context" not in e])
    else:
        final_explanations.append(f"AI Verified: Safe ({(1-prob_fraud)*100:.1f}% confidence).")
        if is_safe:
            final_explanations.append("Identified as a legitimate alert or transactional message.")

    return {
        "verdict":     verdict,
        "confidence":  round(prob_fraud, 4),
        "fraud_dna":   fraud_dna,
        "explanation": final_explanations
    }

if __name__ == "__main__":
    train_model()