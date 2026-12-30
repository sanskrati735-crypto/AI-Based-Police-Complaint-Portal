
import os
import csv
import re
import json
import math
import random

from collections import Counter, defaultdict

# =====================================================
# 1. FILE PATHS
# =====================================================

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATASET_PATH = os.path.join(
    PROJECT_ROOT,
    "models",
    "complete_training_dataset.csv"
)

MODEL_PATH = os.path.join(
    PROJECT_ROOT,
    "models",
    "complaint_category_model.json"
)


# =====================================================
# 2. TEXT PREPROCESSING
# =====================================================

def tokenize(text):
    text = str(text).lower()
    return re.findall(r"[a-z]+", text)


# =====================================================
# 3. LOAD DATASET
# =====================================================

def load_dataset():

    records = []

    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            complaint = row.get("Cleaned_Complaint", "").strip()
            category = row.get("Category", "").strip()

            if not complaint:
                complaint = row.get("Complaint", "").strip()

            if complaint and category:
                records.append({
                    "text": tokenize(complaint),
                    "category": category
                })

    return records


# =====================================================
# 4. TRAIN NAIVE BAYES MODEL
# =====================================================

def train_model(records):

    class_counts = Counter()
    word_counts = defaultdict(Counter)
    vocabulary = set()

    for record in records:

        category = record["category"]
        words = record["text"]

        class_counts[category] += 1
        word_counts[category].update(words)
        vocabulary.update(words)

    return {
        "class_counts": dict(class_counts),
        "word_counts": {
            category: dict(counts)
            for category, counts in word_counts.items()
        },
        "vocabulary": sorted(vocabulary),
        "total_documents": len(records)
    }


# =====================================================
# 5. PREDICT CATEGORY
# =====================================================

def predict_category(text, model):

    words = tokenize(text)

    class_counts = model["class_counts"]
    word_counts = model["word_counts"]
    vocabulary_size = len(model["vocabulary"])
    total_documents = model["total_documents"]

    scores = {}

    for category, document_count in class_counts.items():

        score = math.log(
            document_count / total_documents
        )

        total_words = sum(word_counts[category].values())

        denominator = total_words + vocabulary_size

        for word in words:

            word_frequency = word_counts[category].get(word, 0)

            probability = (
                word_frequency + 1
            ) / denominator

            score += math.log(probability)

        scores[category] = score

    best_category = max(scores, key=scores.get)

    max_score = max(scores.values())

    probabilities = {
        category: math.exp(score - max_score)
        for category, score in scores.items()
    }

    total_probability = sum(probabilities.values())

    confidence = (
        probabilities[best_category] / total_probability
    ) * 100

    return best_category, round(confidence, 2)


# =====================================================
# 6. SPLIT DATA FOR TESTING
# =====================================================

def split_dataset(records):

    grouped = defaultdict(list)

    for record in records:
        grouped[record["category"]].append(record)

    training_data = []
    testing_data = []

    random.seed(42)

    for category_records in grouped.values():

        random.shuffle(category_records)

        test_count = max(
            1,
            round(len(category_records) * 0.20)
        )

        testing_data.extend(category_records[:test_count])
        training_data.extend(category_records[test_count:])

    return training_data, testing_data


# =====================================================
# 7. MAIN TRAINING PROCESS
# =====================================================

def main():

    print("\nLoading complaint dataset...")

    records = load_dataset()

    if not records:
        print("ERROR: No valid training records found.")
        return

    print("Total records:", len(records))

    categories = sorted({
        record["category"] for record in records
    })

    print("\nAvailable categories:")

    for category in categories:
        count = sum(
            1 for record in records
            if record["category"] == category
        )
        print(category, ":", count)

    # Testing
    training_data, testing_data = split_dataset(records)

    print("\nTraining test model...")

    test_model = train_model(training_data)

    correct = 0

    for record in testing_data:

        prediction, confidence = predict_category(
            " ".join(record["text"]),
            test_model
        )

        if prediction == record["category"]:
            correct += 1

    accuracy = (correct / len(testing_data)) * 100

    print("\nTEST RESULTS")
    print("-------------------------")
    print("Training records:", len(training_data))
    print("Testing records:", len(testing_data))
    print("Correct predictions:", correct)
    print("Test accuracy:", round(accuracy, 2), "%")

    # Final training using all records
    print("\nTraining final model using all records...")

    final_model = train_model(records)

    os.makedirs(
        os.path.dirname(MODEL_PATH),
        exist_ok=True
    )

    with open(
        MODEL_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            final_model,
            file,
            ensure_ascii=False
        )

    print("\nFINAL MODEL SAVED SUCCESSFULLY!")
    print(MODEL_PATH)
    print("Vocabulary size:", len(final_model["vocabulary"]))


if __name__ == "__main__":
    main()
