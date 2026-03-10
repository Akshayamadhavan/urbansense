# UrbanSense – Complete Setup Guide
### For Someone Who Has Never Coded Before

---

## 📁 Project Folder Structure

```
UrbanSense/
│
├── app.py                    ← Main server (you run this)
├── requirements.txt          ← Python libraries list
│
├── ml_model/
│   ├── dataset.csv           ← Training data (60 complaint examples)
│   ├── train_model.py        ← Run this ONCE to train the AI
│   ├── predictor.py          ← Used by server (don't edit)
│   ├── category_model.pkl    ← Created after training
│   └── priority_model.pkl    ← Created after training
│
├── backend/
│   └── uploads/              ← Complaint images saved here
│
├── database/
│   ├── schema.sql            ← Database structure
│   └── urbansense.db         ← Created automatically on first run
│
├── frontend/
│   └── index.html            ← Complete website UI
│
└── docs/
    └── UrbanSense_API_Collection.postman.json
```

---

## 🖥️ System Architecture

```
┌─────────────────────────────────────────────────────┐
│                  USER / BROWSER                      │
│         (Opens http://localhost:5000)                │
└───────────────────┬─────────────────────────────────┘
                    │ HTTP Requests
┌───────────────────▼─────────────────────────────────┐
│              FLASK WEB SERVER (app.py)               │
│                                                      │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────┐  │
│  │  Auth APIs  │  │ Complaint API│  │ Admin APIs │  │
│  └─────────────┘  └──────┬───────┘  └────────────┘  │
│                          │                           │
│                 ┌────────▼────────┐                  │
│                 │   ML Predictor  │                  │
│                 │  (predictor.py) │                  │
│                 └────────┬────────┘                  │
│                          │                           │
│                 ┌────────▼────────┐                  │
│                 │  Trained Models │                  │
│                 │ (.pkl files)    │                  │
│                 └─────────────────┘                  │
└───────────────────┬─────────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────────┐
│           SQLite DATABASE (urbansense.db)            │
│  users | complaints | departments | locations | logs │
└─────────────────────────────────────────────────────┘
```

---

## 🔧 STEP-BY-STEP SETUP (Read Every Step Carefully)

### STEP 1 — Check Python is installed

Open **Command Prompt** (Windows: press Win+R, type `cmd`, press Enter)

Type this and press Enter:
```
python --version
```
You should see something like `Python 3.10.x` or higher.

If you see an error, download Python from https://python.org and install it.
**Important:** During installation, check the box that says "Add Python to PATH"

---

### STEP 2 — Navigate to the Project Folder

In Command Prompt, type:
```
cd Desktop\UrbanSense
```
(or wherever you saved the folder. Replace `Desktop\UrbanSense` with the actual path)

To confirm you're in the right folder, type:
```
dir
```
You should see `app.py` in the list.

---

### STEP 3 — Install Required Libraries

Type this command and press Enter:
```
pip install flask scikit-learn pandas numpy
```

This will download and install everything needed. It might take 2-5 minutes.
Wait for it to finish completely.

---

### STEP 4 — Train the AI Model (Run ONCE)

This trains the machine learning model on the complaint data.

Type:
```
python ml_model/train_model.py
```

You should see output like:
```
✅ Loaded 60 training samples
✅ Text preprocessing complete
✅ Category Model trained  →  Accuracy: 92.0%
✅ Priority Model trained  →  Accuracy: 88.0%
✅ Models saved
🎉 Training complete!
```

**This step only needs to be done once.** After this, two files will appear:
- `ml_model/category_model.pkl`
- `ml_model/priority_model.pkl`

---

### STEP 5 — Start the Server

Type:
```
python app.py
```

You will see:
```
✅ Database initialised
==================================================
  🌆  UrbanSense Server Starting
==================================================
  Open your browser and go to:
  👉  http://127.0.0.1:5000
==================================================
```

**Do NOT close this Command Prompt window.** The server needs to stay running.

---

### STEP 6 — Open the Website

Open any web browser (Chrome, Firefox, Edge) and go to:
```
http://127.0.0.1:5000
```

The UrbanSense website will load! 🎉

---

## 🔑 Default Login Credentials

### Admin Login
- **Email:** `admin@urbansense.com`
- **Password:** `admin123`
- Go to Login → "Admin Portal →" button

### User Registration
- Click "Register" on the website
- Fill in your details and create an account

---

## 📱 How to Use the System

### As a Citizen:
1. Register an account
2. Click "Report Issue"
3. Fill in the title and description
4. Watch the AI automatically classify your complaint!
5. Pin the location on the map
6. Submit → You'll get a complaint number
7. Track your complaint under "My Complaints"

### As an Admin:
1. Login using admin credentials
2. View the dashboard with statistics and charts
3. Filter complaints by status or category
4. Click "Update" to change complaint status
5. View the issue heatmap on the map

---

## 📋 API Endpoints Reference

| Method | Endpoint | What it does |
|--------|----------|-------------|
| GET | /api/health | Check server status |
| POST | /api/register | Register new user |
| POST | /api/login | User login |
| POST | /api/admin/login | Admin login |
| POST | /api/classify | ML classify text |
| POST | /api/complaints | Submit complaint |
| GET | /api/complaints/my | Get my complaints |
| GET | /api/complaints/{id}/status | Get complaint status |
| GET | /api/admin/complaints | Admin: view all |
| PUT | /api/admin/complaints/{id}/status | Admin: update status |
| GET | /api/admin/dashboard | Dashboard stats |
| GET | /api/admin/analytics | Charts data |
| GET | /api/departments | List departments |

---

## 🤖 ML Model Details

### How it works:
1. Citizen types a complaint description
2. Text is cleaned (lowercase, remove stopwords)
3. TF-IDF converts text to numbers
4. Naive Bayes model predicts the category
5. Department is auto-assigned based on category
6. Priority (high/medium/low) is also predicted

### Categories:
| Category | Department Assigned |
|----------|-------------------|
| waste | Sanitation Department |
| road | Public Works Department |
| water | Water Supply Department |
| drainage | Drainage & Sewage Department |
| streetlight | Electricity Department |

---

## ❓ Troubleshooting

**Problem:** `python` not found
**Fix:** Install Python from python.org, check "Add to PATH" during install

**Problem:** `ModuleNotFoundError: No module named 'flask'`
**Fix:** Run `pip install flask scikit-learn pandas numpy`

**Problem:** `Model not found! Please run: python ml_model/train_model.py`
**Fix:** Run Step 4 again

**Problem:** Port 5000 already in use
**Fix:** Open `app.py`, find `port=5000` at the bottom, change to `port=5001`

**Problem:** Website doesn't load
**Fix:** Make sure the server is running (Command Prompt window with `python app.py` is open)

---

## 🎯 For Your Project Demo

### Things to show in your demo:
1. **Registration & Login** — Show user creating an account
2. **AI Classification** — Type a complaint and show real-time category prediction
3. **Map Selection** — Show pinning location on the map
4. **Complaint Submission** — Submit and show auto-department assignment
5. **Admin Dashboard** — Show charts, stats, and complaint list
6. **Status Update** — Change a complaint status as admin
7. **Issue Heatmap** — Show complaints plotted on the map

### Sample complaints to demo:
- "Large pothole on MG road causing accidents" → road / high
- "Garbage pile not collected for 3 days" → waste / high
- "Water pipe burst flooding the street" → water / high
- "Streetlight not working near bus stop" → streetlight / medium
- "Drainage blocked causing flooding" → drainage / high

---

*UrbanSense — Final Year Engineering Project*
*Machine Learning Based City Issue Management System*
