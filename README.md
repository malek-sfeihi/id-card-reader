# 🪪 ID Card Reader

**Reads an ID card, fills in the form, and tells the agent what to double-check.**

![Fictional sample card](carte_fictive.png)

> ⚠️ This project only uses fictional cards. Never commit a real ID card.

## Why

Typing ID details by hand is slow, and one wrong digit can block a customer's file. This tool reads the card and leaves the final decision to a person.

## How it works

1. **Barcode:** reads the card number
2. **OCR:** reads the number, name and date of birth
3. **Cross-check:** compares the barcode number with the printed one
4. **Confidence:** any missing field, or any field below 60% confidence, is marked for review

## Results

Tested on one generated card, degraded on purpose:

| Condition      | Correct fields | Unflagged errors | Barcode read |
| -------------- | :------------: | :--------------: | :----------: |
| Clean          |      4/4       |        0         |      ✅      |
| Tilted (6°)    |      4/4       |        0         |      ✅      |
| Dark           |      4/4       |        0         |      ✅      |
| Low resolution |      4/4       |        0         |      ❌      |
| Blurry         |      1/4       |        0         |      ❌      |

**Unflagged errors** are wrong values shown as correct. This is the number that matters most: a flagged field gets fixed, a silent error ends up in the file.

These are early results on a single synthetic card. They do not predict accuracy on real photos.

## Run it

Requires Python 3.11 on Windows (the sample card uses the Arial font).

```powershell
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python creer_carte.py
venv\Scripts\python lire_carte.py
venv\Scripts\python evaluate.py
```

The OCR models are downloaded on the first run.

## Project structure

| File                  | Role                                   |
| --------------------- | -------------------------------------- |
| `creer_carte.py`      | Generates a fictional card             |
| `lire_code_barres.py` | Reads the card number from the barcode |
| `lire_carte.py`       | Extracts the fields with OCR           |
| `evaluate.py`         | Measures accuracy on degraded images   |

## Roadmap

- [x] Barcode reading
- [x] OCR with confidence scores
- [x] Evaluation on degraded images
- [ ] Blur detection, to ask for a new photo
- [ ] Arabic text
- [ ] Review screen for agents

## Tech stack

Python · EasyOCR (PyTorch) · ZXing-C++ · Pillow
