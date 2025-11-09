# 🏋️‍♀️ Gymnasio MVP  
### AI-Driven Athletic Coaching & Performance Analytics  

> Real-time motion analysis, adaptive voice coaching, and injury prevention powered by computer vision, reinforcement learning, and biomechanics.

---

## 🚀 Overview
**Gymnasio** is an **AI-powered athletic assistant** that merges **computer vision, biomechanics, and reinforcement learning** to evaluate athlete performance, prevent injuries, and deliver adaptive, real-time feedback.  
Developed as a **hackathon MVP**, Gymnasio showcases how AI can transform training — combining **pose estimation**, **emotion recognition**, and **contextual coaching** into one intelligent system.

---

## 🧩 Core Features

### 🎥 Real-Time Motion Analysis  
Analyzes posture, synchronization, and landing precision using **OpenCV** and **MediaPipe**, generating elite-grade KPIs like:
- Landing Stability Index  
- Trunk Lean Angle  
- Movement Coherence Score  
- Stick-Hold Time  

### 💪 Endurance & Mood Tracking  
Monitors fatigue, motivation, and recovery by analyzing rest intervals, set intensity, and emotional cues — dynamically adapting workout difficulty and suggesting mood-based music.

### 🩰 Injury Prevention & Recovery  
Detects unsafe movements (valgus, trunk lean, poor symmetry) and generates **stretching** and **recovery** recommendations tailored to the athlete’s motion data.

### 🧠 Adaptive Reinforcement Learning Coach  
A **Contextual Multi-Armed Bandit RL agent** searches and ranks the best drills and tutorials from Google/YouTube, learning which improve user performance over time.

### 🥗 Weekly Training & Meal Planner  
Generates **personalized**, **allergy-aware**, **calorie-optimized** training and meal schedules, adapting weekly to energy and endurance levels.

### 🗣️ Voice-Based Coaching  
Delivers **hands-free spoken guidance and motivation** via **Coqui-TTS**, **Edge-TTS**, and **Pyttsx3**, simulating a personal coach during workouts.

### 📊 Performance Analytics Dashboard  
Visualizes progress, fatigue, and skill trends using **React**, **Chart.js**, and **TailwindCSS**.  
Displays elite-level comparisons and improvement tracking through interactive graphs.

---

## 🧠 Tech Stack

### **AI & Machine Learning**
- **Pose Estimation:** OpenCV, MediaPipe, FilterPy  
- **Performance Scoring:** Random Forest Regression (scikit-learn)  
- **Reinforcement Learning:** Contextual Multi-Armed Bandit  
- **Emotion Recognition:** DeepFace  
- **Calorie Prediction:** ML-based energy expenditure regression  

### **Backend**
- **FastAPI**, **Python 3.10**, **SQLite**  
- **Modules:**
  - `landing_scoring.py` – biomechanics & elite landing scoring  
  - `movement_coherence.py` – motion synchronization analyzer  
  - `mood_music.py` – emotion-driven music recommender  
  - `true_gym_injury.py` – risk & injury detection model  
  - `predict.py` – calorie/performance estimation  
  - `coach_guidance.py` – LLM-based personalized feedback  
- **AI APIs:** Groq + LLaMA 3 for contextual reasoning  

### **Frontend**
- **React + Vite** – responsive single-page dashboard  
- **TailwindCSS + Chart.js** – clean analytics UI  
- **Components:**
  - `Dashboard.jsx`, `ShowcaseDashboard.jsx`  
  - `PerformanceChart.jsx`, `PerformanceTrend.jsx`  
  - `WeeklyProgress.jsx`, `WorkoutSchedule.jsx`  
  - `CoachFeedback.jsx`, `CalorieComparison.jsx`  

### **Voice & Interaction**
- **Coqui-TTS**, **Edge-TTS**, **Pyttsx3** for real-time voice feedback  
- **Groq + LLaMA 3** for adaptive instruction generation  

```
Gymnasio MVP/
│
├── backend/
│ └── app/
│ ├── core/
│ │ ├── main.py # FastAPI entry point
│ │ ├── config.py # Configuration and .env handler
│ │ ├── db.py # SQLite database
│ └── data/
│ ├── app.db
│ ├── dashboard.json
│ ├── plan.json
│ └── profile.json
│
├── utils/
│ ├── models/
│ │ ├── fitness_model.pkl
│ │ ├── label_encoders.pkl
│ │ ├── test_data.pkl
│ │ └── evaluation_plots.png
│ ├── coach_guidance.py
│ ├── predict.py
│ ├── perf_trend.py
│ └── true_gym_injury.py
│
├── frontend/
│ └── src/
│ ├── components/
│ │ ├── Dashboard.jsx
│ │ ├── CoachFeedback.jsx
│ │ ├── PerformanceTrend.jsx
│ │ ├── WeeklyProgress.jsx
│ │ ├── WorkoutSchedule.jsx
│ │ └── ShowcaseDashboard.jsx
│ ├── api.js
│ ├── main.jsx
│ ├── index.css
│ └── styles.css
│
├── videos/
│ └── demo_clips.mp4
│
├── landing_scoring.py
├── movement_coherence.py
├── mood_music.py
├── squat.py / push.py / yoga.py
├── charts.py
├── performance_log.csv
├── .env.example
└── requirements.txt
```


## 📁 Project Structure

