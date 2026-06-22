# Randomization / Resampling Tests

# Shuffle labels of both datasets and run zeroshot again.
# If GPT still scores ~50–60%, then your difference was likely random chance.
# If GPT drops to ~50% flat on both, then the original gap was due to some signal in the newer dataset.
# Bootstrap resampling: Repeatedly sample 50 or 80 images from each dataset and compute accuracy distributions.
# Compare the overlap between “before” vs “after” distributions.
# If they overlap heavily, your 10% difference is not statistically meaningful.
# If they separate clearly, then there’s a real effect.

# randomization / resampling test wrapper. 

# The idea is:
# Randomization test: shuffle labels randomly, rerun classification, and check if GPT still scores high. If accuracy drops to ~50%, your dataset has real signal.
# Bootstrap resampling: repeatedly sample subsets of images and compute accuracy distribution. This tells you how stable the 50% vs 60% difference really is.

import numpy as np
import random
import json
from sklearn.utils import resample
from midas100_kshot import compute_metrics, load_images, fewshot_gpt4, zeroshot_gpt4, fewshot_gpt5

# Configuration
melanoma_dir = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_resized/malignant"
benign_dir = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_resized/benign"
model = "gpt-4.1-2025-04-14"  # or "gpt-5-mini"
shot = 0  # 0 = zeroshot, >0 fewshot
n_bootstrap = 20   # number of bootstrap samples
random.seed(42)

# Load data
melanoma_images = load_images(melanoma_dir, "Melanoma")
benign_images = load_images(benign_dir, "Benign")
all_images = melanoma_images + benign_images

def run_inference(images, shuffle_labels=False):
    y_true, y_pred = [], []

    for image_name, label in images:
        query_path = (melanoma_dir if label == "Melanoma" else benign_dir) + "/" + image_name

        # Fewshot examples (random selection excluding current)
        available_mm = [img for img in melanoma_images if img[0] != image_name]
        available_bn = [img for img in benign_images if img[0] != image_name]

        fewshot_mm = random.sample(available_mm, min(shot, len(available_mm)))
        fewshot_bn = random.sample(available_bn, min(shot, len(available_bn)))
        fewshot_examples = [
            ((melanoma_dir if ex[1] == "Melanoma" else benign_dir) + "/" + ex[0], ex[1])
            for ex in fewshot_mm + fewshot_bn
        ]

        # Call GPT (zeroshot or fewshot)
        if shot == 0:
            resp = zeroshot_gpt4(model, query_path)
        else:
            resp = fewshot_gpt4(model, query_path, fewshot_examples)

        try:
            parsed = json.loads(resp)
            answer = parsed.get("answer", "Unknown")
        except Exception:
            answer = "Unknown"

        if "melanoma" in answer.lower():
            pred = "Melanoma"
        elif "benign" in answer.lower():
            pred = "Benign"
        else:
            pred = "Unknown"

        y_true.append(label)
        y_pred.append(pred)

    if shuffle_labels:
        random.shuffle(y_true)  # break association between images and labels

    return compute_metrics(y_true, y_pred)

### 1. Randomization Test
print("\n--- Randomization Test ---")
acc, sens, spec = run_inference(all_images, shuffle_labels=True)
print(f"Shuffled labels → Acc: {acc:.2f}, Sens: {sens:.2f}, Spec: {spec:.2f}")

### 2. Bootstrap Resampling
print("\n--- Bootstrap Resampling ---")
accs = []
for b in range(n_bootstrap):
    sample = resample(all_images, n_samples=len(all_images), random_state=b)
    acc, sens, spec = run_inference(sample, shuffle_labels=False)
    accs.append(acc)
    print(f"Bootstrap {b+1}: Acc={acc:.2f}")

print(f"\nBootstrap mean accuracy = {np.mean(accs):.2f}, std = {np.std(accs):.2f}")
