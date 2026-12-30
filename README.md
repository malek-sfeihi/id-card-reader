# 🪪 ID Card Reader

**Reads both sides of an Arabic ID card, fills in the form, and tells the agent what to double-check.**

| Front | Back |
|:---:|:---:|
| ![Fictional front](specimen_front.png) | ![Fictional back](specimen_back.png) |

> ⚠️ Fictional cards only. Never commit a real ID card.

## Why

Typing ID details by hand is slow, and one wrong digit can block a customer's file. This tool reads the card, but a person always makes the final decision.

## How it works

1. **Detect:** finds the card in the photo, at any angle, and straightens it
2. **Read:** extracts each field from its position on the card (Arabic OCR)
3. **Clean:** converts dates such as `01 افريل 2000` to `2000-04-01` and fixes known place names
4. **Cross-check:** compares the number on the front with the barcode on the back
5. **Flag:** marks doubtful fields for review
6. **Validate:** the agent corrects and approves; impossible values are refused

## Results

**Unflagged errors** matter most: these are wrong values shown as correct.

| Test | Correct fields | Unflagged errors | Barcode read |
|---|:---:|:---:|:---:|
| Generated photos, 4 angles | 27/32 | 0 | 3/4 |
| Laptop webcam, 1 attempt | 4/8 | 0 | 0/1 |

These are early results on a single fictional card. They do not predict accuracy on real cards.

## Privacy

- Nothing is saved, and OCR runs on the local machine
- The mother's name and the parent line are not extracted
- The fictional card has no flag, emblem, stamp or fingerprint

## Run it

Requires Python 3.11 on Windows (the sample cards use the Arial font).

```powershell
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python create_specimen.py
venv\Scripts\python -m streamlit run app.py
```

To reproduce the generated-photo results:

```powershell
venv\Scripts\python read_zones.py
```

The OCR models are downloaded on the first run.

## Project structure

| File | Role |
|---|---|
| `app.py` | Review screen for the agent |
| `detect_card.py` | Finds and straightens the card |
| `read_zones.py` | Reads each field by position, with its tests |
| `create_specimen.py` | Generates the fictional two-sided card |
| `check_quality.py` | Measures photo sharpness |
| `read_arabic.py`, `lire_carte.py`, `lire_code_barres.py` | First OCR and barcode modules |
| `creer_carte.py`, `create_arabic_card.py`, `evaluate.py` | First sample cards and tests |

## Known limits

- Field positions are set for the fictional card, not for a real one
- The hamza is often lost, so names starting with a bare alif are always flagged
- Laptop webcams are often too soft for small Arabic text


## Tech stack

Python · EasyOCR (PyTorch) · OpenCV · ZXing-C++ · Streamlit