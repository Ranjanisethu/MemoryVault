# ===============================
# FACE & VOICE INTEGRATION IMPORTS
# ===============================

import os
import sys
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask import send_from_directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MINDVOICE_SCRIPTS = os.path.join(BASE_DIR, "MindVoice", "MindVoice")
sys.path.append(MINDVOICE_SCRIPTS)
ALZHFACE_SCRIPTS = os.path.join(BASE_DIR, "Alzhface", "Alzhface")
sys.path.append(ALZHFACE_SCRIPTS)

from voice_pipeline_fixed import run_voice_pipeline
from face_pipeline import recognize_once




app = Flask(__name__)
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024
from werkzeug.exceptions import RequestEntityTooLarge

@app.errorhandler(RequestEntityTooLarge)
def handle_large_file(e):
    return "File too large", 413

import os
from werkzeug.utils import secure_filename



app.secret_key = "memoryvault_secret_key"  # needed for session

# Database setup
import os
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'database', 'memoryvault.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
from flask import request, redirect, url_for, render_template


def create_user_folders(user_id):
    base = os.path.join(app.config['UPLOAD_FOLDER'], f"user_{user_id}")
    photo_path = os.path.join(base, "photos")
    voice_path = os.path.join(base, "voices")

    os.makedirs(photo_path, exist_ok=True)
    os.makedirs(voice_path, exist_ok=True)


reminders = []  # i


# ---------------------- Database Models ----------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))
class Reminder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)

    title = db.Column(db.String(200), nullable=False)
    desc = db.Column(db.Text, nullable=False)

    reminder_time = db.Column(db.String(50))




# create tables if not exist
with app.app_context():
    db.create_all()
# create tables if not exist
with app.app_context():
    db.create_all()

# ---------------------- Routes ----------------------
@app.route('/')
def home():
    # If logged in → redirect to dashboard
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        # Check if user exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            # Pass error message to signup template
            return render_template('signup.html', error='Email already registered. Please login.')

        # Hash password and save
        hashed_password = generate_password_hash(password)
        new_user = User(name=name, email=email, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        flash('Signup successful! Please login now.', 'success')
        return redirect(url_for('login'))
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            create_user_folders(user.id)   # ✅ ADD THIS LINE
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))

        else:
            # Instead of redirecting again, render the same login page with message
            error = 'Invalid email or password. Please try again.'
            return render_template('login.html', error=error)
    return render_template('login.html')



@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        user = User.query.filter_by(email=email).first()

        if user:
            # redirect to reset password page (no email needed)
            return redirect(url_for('reset_password', email=email))
        else:
            flash("No account found with that email!", "danger")
    return render_template('forgot_password.html')

# ==================================
# RESET PASSWORD PAGE
# ==================================
@app.route('/reset_password/<email>', methods=['GET', 'POST'])
def reset_password(email):
    user = User.query.filter_by(email=email).first()
    if not user:
        flash("Invalid reset request!", "danger")
        return redirect(url_for('forgot_password'))

    from werkzeug.security import generate_password_hash

    if request.method == 'POST':
     new_password = request.form['new_password']
     hashed_password = generate_password_hash(new_password)  # <-- hash it
     user.password = hashed_password
     db.session.commit()
     flash("Password reset successfully! Please login.", "success")
     return redirect(url_for('login'))


    return render_template('reset_password.html', email=email)
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Please login first.', 'error')
        return redirect(url_for('login'))

    user_base = os.path.join(
        app.config['UPLOAD_FOLDER'],
        f"user_{session['user_id']}"
    )

    photo_folder = os.path.join(user_base, "photos")
    voice_folder = os.path.join(user_base, "voices")

    photos = os.listdir(photo_folder) if os.path.exists(photo_folder) else []
    voices = os.listdir(voice_folder) if os.path.exists(voice_folder) else []

    reminders = Reminder.query.filter_by(user_id=session['user_id']).all()

    return render_template(
        'dashboard.html',
        user_name=session['user_name'],
        photos=photos,
        voices=voices,
        reminders=reminders,
        user_id=session['user_id']
    )

"""@app.route('/capture_photo', methods=['POST'])
def capture_photo():
    if 'user_id' not in session:
        return {"status": "error", "msg": "Unauthorized"}, 401

    photo_data = request.form.get('photo')
    if not photo_data:
        return {"status": "error", "msg": "No photo"}, 400

    try:
        import base64
        from datetime import datetime

        image_data = base64.b64decode(photo_data.split(',')[1])

        filename = f"user{session['user_id']}_camera_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        user_photo_dir = os.path.join(
         app.config['UPLOAD_FOLDER'],
         f"user_{session['user_id']}",
         "photos"
        )

        filepath = os.path.join(user_photo_dir, filename)

        with open(filepath, 'wb') as f:
            f.write(image_data)

        return {"status": "success"}, 200

    except Exception as e:
        print(e)
        return {"status": "error"}, 500"""
@app.route('/record_voice', methods=['POST'])
def record_voice():
    if 'user_id' not in session:
        return {"status": "error"}, 401

    if 'voice' not in request.files:
        return {"status": "error"}, 400

    voice = request.files['voice']

    from datetime import datetime

    filename = f"user{session['user_id']}_voice_{datetime.now().strftime('%Y%m%d_%H%M%S')}.webm"
    user_voice_dir = os.path.join(
     app.config['UPLOAD_FOLDER'],
     f"user_{session['user_id']}",
     "voices"
    )

    filepath = os.path.join(user_voice_dir, filename)

    voice.save(filepath)

    return {"status": "success"}, 200

@app.route('/upload', methods=['POST'])
def upload():
    if 'user_id' not in session:
        flash('Please login first.', 'error')
        return redirect(url_for('login'))

    if 'file' not in request.files:
        flash('No file selected!', 'danger')
        return redirect(url_for('dashboard'))

    file = request.files['file']
    if file.filename == '':
        flash('No file selected!', 'danger')
        return redirect(url_for('dashboard'))

    filename = secure_filename(file.filename)
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    flash(f'File "{filename}" uploaded successfully!', 'success')
    return redirect(url_for('dashboard'))
    # ================================
# SEPARATE PHOTO UPLOAD
# ================================
@app.route('/upload_photo', methods=['POST'])
def upload_photo():
    if 'user_id' not in session:
        flash("Please login first!", "danger")
        return redirect(url_for('login'))

    file = request.files['file']
    if file.filename != "":
        filename = secure_filename(file.filename)
        user_photo_dir = os.path.join(
         app.config['UPLOAD_FOLDER'],
         f"user_{session['user_id']}",
         "photos"
        )
        file.save(os.path.join(user_photo_dir, filename))

    flash("Photo uploaded!", "success")
    return redirect(url_for('dashboard'))


# ================================
# SEPARATE VOICE UPLOAD
# ================================
from voice_pipeline_fixed import run_voice_pipeline, create_voice_embeddings, convert_to_wav # Updated import

# ... (omitted parts stay same) ...

@app.route('/upload_voice', methods=['POST'])
def upload_voice():
    if 'user_id' not in session:
        flash("Please login first!", "danger")
        return redirect(url_for('login'))

    file = request.files['file']
    if file.filename != "":
        filename = secure_filename(file.filename)
        
        # 1. Save to User Display Folder (Keep original format)
        user_voice_dir = os.path.join(
         app.config['UPLOAD_FOLDER'],
         f"user_{session['user_id']}",
         "voices"
        )
        os.makedirs(user_voice_dir, exist_ok=True)
        file_path = os.path.join(user_voice_dir, filename)
        file.save(file_path)

        # 2. Save to Training Dataset Folder (CONVERT TO WAV)
        user_name = session.get('user_name', f"user_{session['user_id']}")
        safe_name = "".join([c for c in user_name if c.isalnum() or c in (' ', '_')]).rstrip()
        
        dataset_dir = os.path.join(BASE_DIR, "MindVoice", "MindVoice", "dataset", safe_name)
        os.makedirs(dataset_dir, exist_ok=True)
        
        # Determine strict WAV filename
        base_name = os.path.splitext(filename)[0]
        wav_filename = base_name + ".wav"
        dataset_path = os.path.join(dataset_dir, wav_filename)
        
        # Convert!
        success = convert_to_wav(file_path, dataset_path)
        
        if success:
             # 3. Retrain ONLY if conversion succeeded
            try:
                create_voice_embeddings()
                flash("Voice file uploaded & Model Retrained!", "success")
            except Exception as e:
                print(f"Training Error: {e}")
                flash("File uploaded but Training Failed.", "warning")
        else:
             flash("File uploaded, but could not process for AI (Conversion Failed).", "warning")

    return redirect(url_for('dashboard'))

@app.route('/photos/<filename>')
def uploaded_photo(filename):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_photo_dir = os.path.join(
        app.config['UPLOAD_FOLDER'],
        f"user_{session['user_id']}",
        "photos"
    )

    return send_from_directory(user_photo_dir, filename)

@app.route('/voices/<filename>')
def uploaded_voice(filename):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_voice_dir = os.path.join(
        app.config['UPLOAD_FOLDER'],
        f"user_{session['user_id']}",
        "voices"
    )

    return send_from_directory(user_voice_dir, filename)

@app.route('/delete/photo/<filename>')
def delete_photo(filename):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_photo_dir = os.path.join(
        app.config['UPLOAD_FOLDER'],
        f"user_{session['user_id']}",
        "photos"
    )

    file_path = os.path.join(user_photo_dir, filename)

    if os.path.exists(file_path):
        os.remove(file_path)
        flash("Photo deleted!", "info")
    else:
        flash("Photo not found!", "danger")

    return redirect(url_for('dashboard'))


@app.route('/delete/voice/<filename>')
def delete_voice(filename):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_voice_dir = os.path.join(
        app.config['UPLOAD_FOLDER'],
        f"user_{session['user_id']}",
        "voices"
    )

    file_path = os.path.join(user_voice_dir, filename)

    if os.path.exists(file_path):
        os.remove(file_path)
        flash("Voice file deleted!", "info")
    else:
        flash("Voice file not found!", "danger")

    return redirect(url_for('dashboard'))



 # simple in-memory storage

@app.route('/add_reminder', methods=['POST'])
def add_reminder():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    title = request.form.get('reminder_title')
    desc = request.form.get('reminder_desc')
    time = request.form.get('reminder_time')

    reminder = Reminder(
        user_id=session['user_id'],
        title=title,
        desc=desc,
        reminder_time=time
    )

    db.session.add(reminder)
    db.session.commit()

    flash("Reminder added!", "success")
    return redirect(url_for('dashboard'))


@app.route('/delete/reminder/<int:id>')
def delete_reminder(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    reminder = Reminder.query.filter_by(
        id=id,
        user_id=session['user_id']   # 👈 SECURITY CHECK
    ).first()

    if reminder:
        db.session.delete(reminder)
        db.session.commit()
        flash("Reminder deleted", "info")
    else:
        flash("Unauthorized action", "danger")

    return redirect(url_for('dashboard'))


@app.route('/recognize/voice', methods=['POST'])
def recognize_voice_api():
    if 'user_id' not in session:
        return {"status": "error", "msg": "Unauthorized"}, 401

    if 'voice' not in request.files:  # <--- Changed 'audio' to 'voice'
        return {"status": "error", "msg": "No voice file provided"}, 400

    audio_file = request.files['voice'] # <--- Changed 'audio' to 'voice'
    
    # Create a unique filename to avoid conflicts
    import uuid
    filename = f"temp_voice_{uuid.uuid4()}.wav"
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    audio_file.save(file_path)

    # Pass the PATH to the pipeline
    speaker = run_voice_pipeline(file_path)
    
    # Cleanup: remove the temp file
    if os.path.exists(file_path):
        os.remove(file_path)

    return {"status": "success", "speaker": speaker}
    
@app.route('/recognize/face', methods=['POST'])
def recognize_face_api():
    if 'user_id' not in session:
        return {"status": "error", "person": "Unauthorized"}

    data = request.json
    image = data.get("image")

    if not image:
        return {"status": "error", "person": "No image received"}

    try:
        person = recognize_once(session['user_id'], image)
        return {"status": "success", "person": person}
    except RuntimeError as e:
        return {"status": "error", "person": str(e)}


"""@app.route('/recognize/both', methods=['POST'])
def recognize_face_voice_api():
    if 'user_id' not in session:
        return {"status": "error", "msg": "Unauthorized"}, 401

    face = recognize_once()
    voice = run_voice_pipeline()

    return {
        "status": "success",
        "face": face,
        "voice": voice
    }"""




# ---------------------- Run ----------------------
if __name__ == '__main__':
    app.run(debug=True)
 