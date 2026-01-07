# Memory Vault

Memory Vault is a comprehensive web application designed to assist caregivers and individuals with memory-related conditions. It serves as a central hub for managing personal memories through photos and voice recordings, integrated with advanced AI features for face and voice recognition.

## 🚀 Features

### 🔐 User System
*   **Secure Authentication**: Signup, Login, and Logout functionality using password hashing.
*   **Password Recovery**: "Forgot Password" flow with email-based reset logic.
*   **Personalized Profiles**: Each user has a private repository for their data.

### 📸 Media Management
*   **Photo Gallery**: Upload, view, and organize personal photos.
*   **Voice Repository**: Store and listen to voice recordings.
*   **File Management**: Easy deletion of old or incorrect files.

### 🧠 AI Integration
*   **Face Recognition (Alzhface)**: Integrated `face_pipeline` to help identify people in uploaded photos.
*   **Voice Recognition (MindVoice)**: Integrated `voice_pipeline` to identify speakers from audio recordings.

### 📅 Utilities
*   **Reminders**: Set, view, and delete daily reminders (Title, Description, Time).
*   **Dashboard**: A clean, user-friendly interface to access all features at a glance.

---

## 🛠️ Technology Stack

*   **Backend**: Python (Flask)
*   **Database**: SQLite (via Flask-SQLAlchemy)
*   **Frontend**: HTML5, CSS3, Jinja2 Templates
*   **AI/ML**: Custom Python pipelines for Computer Vision and Audio Processing

---

## 📂 Project Structure

```
caregiver_dashboard/
├── Alzhface/           # Face recognition module and scripts
├── MindVoice/          # Voice recognition module and scripts
├── database/           # SQLite database storage
├── static/             # Static assets (CSS, JS, Uploads)
│   └── uploads/        # User-specific media folders
├── templates/          # HTML templates (Login, Dashboard, etc.)
├── app.py              # Main Flask application entry point
└── README.md           # Project documentation
```

---

## ⚙️ Installation & Setup

1.  **Clone the repository** (if applicable) or navigate to the project folder.

2.  **Create a Virtual Environment** (Recommended):
    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    # Mac/Linux
    source venv/bin/activate
    ```

3.  **Install Dependencies**:
    *   Ensure you have the necessary Python packages installed.
    *   *Note: Since this project integrates specific AI modules, check the `Alzhface` and `MindVoice` directories for additional requirement files if needed.*
    ```bash
    pip install Flask Flask-SQLAlchemy Werkzeug
    # Add other ML libraries as required (e.g., torch, opencv-python, sounddevice, etc.)
    ```

4.  **Run the Application**:
    ```bash
    python app.py
    ```

5.  **Access the App**:
    *   Open your browser and navigate to `http://127.0.0.1:5000/`.

---

## 📝 Usage Guide

1.  **Register**: Create a new account on the Signup page.
2.  **Dashboard**: Once logged in, you will see sections for Photos, Voices, and Reminders.
3.  **Upload**: Use the respective "Upload" buttons to add images or voice memos.
4.  **AI Recognition**: The system is designed to process these uploads to provide recognition context (configured via the specialized endpoints).
5.  **Reminders**: Add important tasks or memory joggers in the reminders section.

---

## ⚠️ Notes
*   **Database**: Generally created automatically (`memoryvault.db`) upon the first run within the `database/` folder.
*   **Privacy**: All uploaded contents are stored locally in the `static/uploads/user_<id>` directories.
