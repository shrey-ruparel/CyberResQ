import json
import warnings
warnings.filterwarnings('ignore')

from train_cybersafe_model import predict_message, MODEL_SAVE_PATH
from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification

print("Loading CyberSafe model...")
try:
    model     = DistilBertForSequenceClassification.from_pretrained(MODEL_SAVE_PATH)
    tokenizer = DistilBertTokenizerFast.from_pretrained(MODEL_SAVE_PATH)
    print(f"Model loaded from: {MODEL_SAVE_PATH}\n")
except Exception as e:
    print(f"Error loading model: {e}")
    print("Make sure you have run train_cybersafe_model.py first.")
    exit()

print("=" * 50)
print("        CYBERSAFE MODEL TESTER")
print("=" * 50)
print()
print("FRAUD examples to try:")
print("  > hey i am your father send me 5000 rs urgently")
print("  > yr sbi accnt bloked clik here nw")
print("  > Your ATM card is deactivated. Call now to reactivate.")
print("  > Hi I am from HDFC. Please share the OTP you received.")
print("  > Bhai emergency hai hospital mein hoon. 5000 bhej de.")
print("  > Congratulations! You won Rs 25 lakh. Pay Rs 5000 processing fee.")
print()
print("SAFE examples to try:")
print("  > Hey are we meeting for lunch at 2pm today?")
print("  > Your HDFC OTP is 739201 for Rs 450 at Swiggy. Do NOT share.")
print("  > Aaj dinner pe kya banana hai?")
print("  > Your Amazon order has been shipped. Arriving tomorrow.")
print()
print("Type 'quit' to exit.")
print("=" * 50)

while True:
    text = input("\nEnter a message to test:\n> ").strip()

    if text.lower() in ['quit', 'exit', 'q', '']:
        print("Exiting...")
        break

    print("\nAnalyzing...")
    result = predict_message(text, model, tokenizer)

    verdict    = result["verdict"].upper()
    confidence = result["confidence"] * 100

    print()
    print(f"  VERDICT     : {verdict}")
    print(f"  CONFIDENCE  : {confidence:.1f}%")
    print()
    print("  FRAUD DNA:")
    for category, score in result["fraud_dna"].items():
        bar = "█" * int(score / 5)
        print(f"    {category:<12} {score:5.1f}%  {bar}")
    print()
    print("  EXPLANATION:")
    for line in result["explanation"]:
        print(f"    - {line}")
    print()
    print("-" * 50)