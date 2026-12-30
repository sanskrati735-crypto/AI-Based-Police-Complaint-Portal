

import os
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from supabase import create_client
from dotenv import load_dotenv

import re
import uuid
import json
import math

from datetime import datetime

# =====================================================
# 1. LOAD ENVIRONMENT VARIABLES
# =====================================================

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY")
POLICE_SUPABASE_KEY = os.getenv("POLICE_SUPABASE_KEY")


# =====================================================
# 2. FLASK CONFIGURATION
# =====================================================

app = Flask(
    __name__,
    template_folder="../templates",
    static_folder="../frontend",
    static_url_path="/static"
)

if not FLASK_SECRET_KEY:
    raise ValueError("FLASK_SECRET_KEY is missing in .env file.")

app.secret_key = FLASK_SECRET_KEY

# =====================================================
# 2.1 AI MODEL LOADING
# =====================================================

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

MODEL_PATH = os.path.join(
    PROJECT_ROOT,
    "models",
    "complaint_category_model.json"
)

with open(MODEL_PATH, "r", encoding="utf-8") as file:
    model = json.load(file)

print("AI complaint classification model loaded successfully!")

# =====================================================
# 3. SUPABASE CONNECTION
# =====================================================

try:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("Supabase credentials are missing.")

    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

    print("Supabase connected successfully!")

except Exception as error:
    supabase = None
    print("Supabase connection failed:", error)

# =====================================================
# 3.1. AI COMPLAINT CLASSIFICATION FUNCTIONS
# =====================================================

def clean_text(text):

    text = str(text).lower()

    return re.findall(r"[a-z]+", text)


def classify_complaint(description):

    words = clean_text(description)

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
# 4. SUPABASE HELPER FUNCTIONS
# =====================================================

def get_supabase_client():
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("Supabase connection is unavailable.")

    return create_client(SUPABASE_URL, SUPABASE_KEY)


def get_authenticated_client():
    if not session.get("access_token") or not session.get("refresh_token"):
        return None

    client = get_supabase_client()

    client.auth.set_session(
        session["access_token"],
        session["refresh_token"]
    )

    return client


def load_citizen_profile():
    try:
        client = get_authenticated_client()

        if client is None:
            return False

        response = (
            client.table("citizens")
            .select("id, full_name")
            .eq("auth_user_id", session["user_id"])
            .maybe_single()
            .execute()
        )

        if response.data:
            session["citizen_id"] = response.data["id"]
            session["citizen_name"] = response.data["full_name"]
            return True

        return False

    except Exception as error:
        print("Profile loading error:", error)
        return False


def save_citizen_profile(profile_data):
    client = get_authenticated_client()

    if client is None:
        raise ValueError("Please log in again.")

    response = (
        client.table("citizens")
        .insert(profile_data)
        .execute()
    )

    if response.data:
        session["citizen_id"] = response.data[0]["id"]
        session["citizen_name"] = response.data[0]["full_name"]
        return True

    return False

def get_police_supabase_client():

    if not SUPABASE_URL or not POLICE_SUPABASE_KEY:
        raise ValueError("Police Supabase credentials are missing.")

    return create_client(
        SUPABASE_URL,
        POLICE_SUPABASE_KEY
    )

# =====================================================
# 5. HOME PAGE
# =====================================================

@app.route("/")
def home():
    return render_template(
        "index.html",
        logged_in=session.get("logged_in", False),
        citizen_id=session.get("citizen_id"),
        citizen_name=session.get("citizen_name")
    )

# =====================================================
# 6. CITIZEN REGISTRATION PAGE
# =====================================================

@app.route("/register")
def register():
    return render_template(
        "register.html",
        logged_in=session.get("logged_in", False),
        citizen_id=session.get("citizen_id"),
        citizen_name=session.get("citizen_name")
    )


# =====================================================
# 7. NEW CITIZEN REGISTRATION
# =====================================================

@app.route("/register-citizen", methods=["POST"])
def register_citizen():

    try:
        full_name = request.form.get("full_name", "").strip()
        mobile_number = request.form.get("mobile_number", "").strip()
        age = request.form.get("age", "").strip()
        gender = request.form.get("gender", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        area = request.form.get("area", "").strip()
        city = request.form.get("city", "").strip()
        state = request.form.get("state", "").strip()
        pincode = request.form.get("pincode", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        required_fields = [
            full_name, mobile_number, age, gender, email,
            address, area, city, state, pincode,
            password, confirm_password
        ]

        if not all(required_fields):
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("register"))

        if gender not in ["Male", "Female", "Other"]:
            flash("Please select a valid gender.", "error")
            return redirect(url_for("register"))

        try:
            age = int(age)
        except ValueError:
            flash("Please enter a valid age.", "error")
            return redirect(url_for("register"))

        if age < 18 or age > 120:
            flash("Age must be between 18 and 120.", "error")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        if len(password) < 6:
            flash("Password must contain at least 6 characters.", "error")
            return redirect(url_for("register"))

        auth_client = get_supabase_client()

        response = auth_client.auth.sign_up({
            "email": email,
            "password": password
        })

        if not response.user:
            flash("Account registration failed. Please try again.", "error")
            return redirect(url_for("register"))

        if not response.session:
            flash(
                "Account created. Please log in to continue.",
                "success"
            )
            return redirect(url_for("register"))

        session["user_id"] = response.user.id
        session["access_token"] = response.session.access_token
        session["refresh_token"] = response.session.refresh_token
        session["logged_in"] = True

        profile_data = {
            "auth_user_id": response.user.id,
            "full_name": full_name,
            "mobile_number": mobile_number,
            "age": age,
            "gender": gender,
            "email": email,
            "address": address,
            "area": area,
            "city": city,
            "state": state,
            "pincode": pincode
        }

        if save_citizen_profile(profile_data):
            flash("Registration completed successfully!", "success")
            return redirect(url_for("register_complaint"))

        flash(
            "Account created, but profile could not be saved. Please complete your profile.",
            "error"
        )
        return redirect(url_for("register"))

    except Exception as error:
        print("Registration error:", error)
        flash("Registration failed. Please check your details and try again.", "error")
        return redirect(url_for("register"))


# =====================================================
# 8. CITIZEN LOGIN
# =====================================================

@app.route("/citizen-login", methods=["POST"])
def citizen_login():

    try:
        email = request.form.get("login_email", "").strip()
        password = request.form.get("login_password", "")

        if not email or not password:
            flash("Please enter your email and password.", "error")
            return redirect(url_for("register"))

        auth_client = get_supabase_client()

        response = auth_client.auth.sign_in_with_password({
            "email": email,
            "password": password
        })

        if not response.user or not response.session:
            flash("Invalid email or password.", "error")
            return redirect(url_for("register"))

        session["user_id"] = response.user.id
        session["access_token"] = response.session.access_token
        session["refresh_token"] = response.session.refresh_token
        session["logged_in"] = True

        if load_citizen_profile():
            flash("Welcome back!", "success")
            return redirect(url_for("register_complaint"))

        flash("Please complete your citizen profile.", "success")
        return redirect(url_for("register"))

    except Exception as error:
        print("Login error:", error)
        flash("Login failed. Please check your email and password.", "error")
        return redirect(url_for("register"))


# =====================================================
# 9. COMPLETE CITIZEN PROFILE
# =====================================================

@app.route("/complete-profile", methods=["POST"])
def complete_profile():

    if not session.get("logged_in"):
        flash("Please log in first.", "error")
        return redirect(url_for("register"))

    if session.get("citizen_id"):
        return redirect(url_for("register_complaint"))

    try:
        full_name = request.form.get("full_name", "").strip()
        mobile_number = request.form.get("mobile_number", "").strip()
        age = request.form.get("age", "").strip()
        gender = request.form.get("gender", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        area = request.form.get("area", "").strip()
        city = request.form.get("city", "").strip()
        state = request.form.get("state", "").strip()
        pincode = request.form.get("pincode", "").strip()

        required_fields = [
            full_name, mobile_number, age, gender, email,
            address, area, city, state, pincode
        ]

        if not all(required_fields):
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("register"))

        if gender not in ["Male", "Female", "Other"]:
            flash("Please select a valid gender.", "error")
            return redirect(url_for("register"))

        try:
            age = int(age)
        except ValueError:
            flash("Please enter a valid age.", "error")
            return redirect(url_for("register"))

        if age < 18 or age > 120:
            flash("Age must be between 18 and 120.", "error")
            return redirect(url_for("register"))

        profile_data = {
            "auth_user_id": session["user_id"],
            "full_name": full_name,
            "mobile_number": mobile_number,
            "age": age,
            "gender": gender,
            "email": email,
            "address": address,
            "area": area,
            "city": city,
            "state": state,
            "pincode": pincode
        }

        if save_citizen_profile(profile_data):
            flash("Citizen profile saved successfully!", "success")
            return redirect(url_for("register_complaint"))

        flash("Profile could not be saved.", "error")
        return redirect(url_for("register"))

    except Exception as error:
        print("Profile error:", error)
        flash("Unable to save your profile. Please try again.", "error")
        return redirect(url_for("register"))



# =====================================================
# 10. REGISTER COMPLAINT
# =====================================================

@app.route("/register-complaint")
def register_complaint():

    if not session.get("logged_in") or not session.get("citizen_id"):
        flash("Please complete citizen registration first.", "error")
        return redirect(url_for("register"))

    return render_template("complaint.html")


# =====================================================
# 11. SUBMIT COMPLAINT
# =====================================================

@app.route("/submit-complaint", methods=["POST"])
def submit_complaint():

    if not session.get("logged_in") or not session.get("citizen_id"):
        flash("Please log in before submitting a complaint.", "error")
        return redirect(url_for("register"))

    try:
        subject = request.form.get("subject", "").strip()
        description = request.form.get("description", "").strip()

        incident_date = request.form.get("incident_date", "").strip()
        incident_time = request.form.get("incident_time", "").strip()

        incident_address = request.form.get("incident_address", "").strip()
        incident_area = request.form.get("incident_area", "").strip()
        incident_city = request.form.get("incident_city", "").strip()
        incident_state = request.form.get("incident_state", "").strip()
        incident_pincode = request.form.get("incident_pincode", "").strip()

        required_fields = [
            subject, description, incident_date, incident_time,
            incident_address, incident_area, incident_city,
            incident_state, incident_pincode
        ]

        if not all(required_fields):
            flash("Please fill in all complaint details.", "error")
            return redirect(url_for("register_complaint"))

        if not incident_pincode.isdigit() or len(incident_pincode) != 6:
            flash("Please enter a valid 6-digit pincode.", "error")
            return redirect(url_for("register_complaint"))

        # AI CATEGORY PREDICTION
        category, confidence = classify_complaint(description)

        # MANUAL REVIEW CHECK
        review_required = (
            confidence < 60 or category == "Unable to classify"
        )

        # PRIORITY
        priority = "Medium"

        # GENERATE UNIQUE COMPLAINT ID
        complaint_id = "CMP-" + uuid.uuid4().hex[:10].upper()

        # INCIDENT DATE AND TIME
        incident_datetime = datetime.strptime(
            f"{incident_date} {incident_time}",
            "%Y-%m-%d %H:%M"
        ).astimezone().isoformat()

        # COMPLAINT DATA
        complaint_data = {
            "complaint_id": complaint_id,
            "citizen_id": session["citizen_id"],
            "auth_user_id": session["user_id"],
            "branch_id": 1,
            "subject": subject,
            "description": description,
            "category": str(category),
            "confidence": confidence,
            "incident_datetime": incident_datetime,
            "incident_address": incident_address,
            "incident_area": incident_area,
            "incident_city": incident_city,
            "incident_state": incident_state,
            "incident_pincode": incident_pincode,
            "status": "Submitted",
            "priority": priority,
            "review_required": review_required,
            "last_updated": datetime.now().astimezone().isoformat()
        }

        # SAVE COMPLAINT IN SUPABASE
        client = get_authenticated_client()

        if client is None:
            flash("Your session has expired. Please log in again.", "error")
            return redirect(url_for("register"))

        response = (
            client.table("complaints")
            .insert(complaint_data)
            .execute()
        )

        if response.data:
            return render_template(
                "complaint_success.html",
                complaint_id=complaint_id,
                category=category,
                confidence=confidence,
                priority=priority,
                review_required=review_required
            )

        flash("Complaint could not be saved. Please try again.", "error")
        return redirect(url_for("register_complaint"))

    except Exception as error:
        print("Complaint submission error:", error)
        flash("Unable to submit complaint. Please try again.", "error")
        return redirect(url_for("register_complaint"))


# =====================================================
# 12. TRACK COMPLAINT
# =====================================================

@app.route("/track", methods=["GET"])
def track_page():

    if not session.get("logged_in") or not session.get("citizen_id"):
        flash("Please log in to track your complaint.", "error")
        return redirect(url_for("register"))

    return render_template("track.html")


@app.route("/track-complaint", methods=["POST"])
def track_complaint():

    if not session.get("logged_in") or not session.get("citizen_id"):
        flash("Please log in to track your complaint.", "error")
        return redirect(url_for("register"))

    try:
        complaint_id = request.form.get("complaint_id", "").strip()

        if not complaint_id:
            flash("Please enter your Complaint ID.", "error")
            return redirect(url_for("track_page"))

        client = get_authenticated_client()

        if client is None:
            flash("Your session has expired. Please log in again.", "error")
            return redirect(url_for("register"))

        response = (
            client.table("complaints")
            .select(
                "complaint_id, subject, category, priority, status, "
                "incident_datetime, last_updated, description"
            )
            .eq("complaint_id", complaint_id)
            .eq("auth_user_id", session["user_id"])
            .maybe_single()
            .execute()
        )

        if response.data:
            return render_template(
                "track_result.html",
                complaint=response.data
            )

        flash("No complaint found with this Complaint ID.", "error")
        return redirect(url_for("track_page"))

    except Exception as error:
        print("Complaint tracking error:", error)
        flash("Unable to track complaint. Please try again.", "error")
        return redirect(url_for("track_page"))




# =====================================================
# 13. POLICE LOGIN
# =====================================================

@app.route("/police-login", methods=["GET", "POST"])
def police_login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Please enter both username and password.", "error")
            return redirect(url_for("police_login"))

        try:
            print("POLICE LOGIN ATTEMPT:", username)
            response = supabase.rpc(
                "police_login",
                {
                    "p_username": username,
                    "p_password": password
                }
            ).execute()
            print("POLICE RPC RESPONSE:", response.data)

            officers = response.data or []

            if not officers:
                flash("Invalid username or password.", "error")
                return redirect(url_for("police_login"))

            officer = officers[0]

            session["police_logged_in"] = True
            session["police_id"] = officer["officer_id"]
            session["police_username"] = officer["officer_username"]
            session["police_name"] = officer["officer_name"]
            session["police_badge"] = officer["officer_badge"]

            flash("Police login successful!", "success")
            return redirect(url_for("police_dashboard"))

        except Exception as error:
            print("Police login error:", error)
            flash("Unable to process police login. Please try again.", "error")
            return redirect(url_for("police_login"))

    return render_template("police_login.html")
    
# =====================================================
# 14. POLICE DASHBOARD
# =====================================================

@app.route("/police-dashboard")
def police_dashboard():

    if not session.get("police_logged_in"):
        flash("Please log in as police officer first.", "error")
        return redirect(url_for("police_login"))

    try:
        police_client = get_police_supabase_client()

        # GET LOGGED-IN OFFICER DETAILS
        officer_response = (
            police_client.table("police_officers")
            .select("id, username, full_name, badge_number, branch_id")
            .eq("id", session["police_id"])
            .maybe_single()
            .execute()
        )

        officer = officer_response.data

        if not officer:
            session.clear()
            flash("Police officer account not found.", "error")
            return redirect(url_for("police_login"))

        branch_id = officer["branch_id"]

        # GET BRANCH DETAILS
        branch_response = (
            police_client.table("police_branches")
            .select("id, branch_name")
            .eq("id", branch_id)
            .maybe_single()
            .execute()
        )

        branch = branch_response.data

        if not branch:
            flash("Police branch not found.", "error")
            return redirect(url_for("home"))

        # GET ONLY THIS BRANCH'S COMPLAINTS
        complaint_response = (
            police_client.table("complaints")
            .select("*")
            .eq("branch_id", branch_id)
            .order("created_at", desc=True)
            .execute()
        )

        complaints = complaint_response.data or []

        # GET CITIZEN DETAILS
        citizen_ids = list({
            complaint["citizen_id"]
            for complaint in complaints
            if complaint.get("citizen_id") is not None
        })

        citizens = {}

        if citizen_ids:

            citizen_response = (
                police_client.table("citizens")
                .select(
                    "id, full_name, mobile_number, email, "
                    "address, area, city, state, pincode"
                )
                .in_("id", citizen_ids)
                .execute()
            )

            citizens = {
                citizen["id"]: citizen
                for citizen in (citizen_response.data or [])
            }

        # ATTACH CITIZEN DETAILS TO COMPLAINTS
        for complaint in complaints:

            citizen = citizens.get(
                complaint.get("citizen_id"), {}
            )

            complaint["citizen_name"] = citizen.get("full_name", "Not Available")
            complaint["citizen_mobile"] = citizen.get("mobile_number", "Not Available")
            complaint["citizen_email"] = citizen.get("email", "Not Available")
            complaint["citizen_address"] = citizen.get("address", "Not Available")
            complaint["citizen_area"] = citizen.get("area", "Not Available")
            complaint["citizen_city"] = citizen.get("city", "Not Available")
            complaint["citizen_state"] = citizen.get("state", "Not Available")
            complaint["citizen_pincode"] = citizen.get("pincode", "Not Available")

        # DASHBOARD STATISTICS
        stats = {
            "total": len(complaints),
            "submitted": sum(c.get("status") == "Submitted" for c in complaints),
            "reviewed": sum(c.get("status") == "Reviewed" for c in complaints),
            "in_progress": sum(c.get("status") == "In Progress" for c in complaints),
            "completed": sum(c.get("status") == "Completed" for c in complaints)
        }

        return render_template(
            "police_dashboard.html",
            officer=officer,
            branch=branch,
            complaints=complaints,
            stats=stats
        )

    except Exception as error:
        print("Police dashboard error:", error)
        flash("Unable to load police dashboard. Please try again.", "error")
        return redirect(url_for("police_login"))


# =====================================================
# 15. UPDATE COMPLAINT STATUS
# =====================================================

@app.route("/update-complaint-status", methods=["POST"])
def update_complaint_status():

    if not session.get("police_logged_in"):
        flash("Please log in first.", "error")
        return redirect(url_for("police_login"))

    try:
        complaint_id = request.form.get("complaint_id", "").strip()
        new_status = request.form.get("status", "").strip()

        allowed_statuses = [
            "Submitted",
            "Reviewed",
            "In Progress",
            "Completed"
        ]

        if not complaint_id or new_status not in allowed_statuses:
            flash("Invalid complaint or status.", "error")
            return redirect(url_for("police_dashboard"))

        police_client = get_police_supabase_client()

        # VERIFY OFFICER'S BRANCH
        officer_response = (
            police_client.table("police_officers")
            .select("branch_id")
            .eq("id", session["police_id"])
            .maybe_single()
            .execute()
        )

        officer = officer_response.data

        if not officer:
            session.clear()
            flash("Police officer not found.", "error")
            return redirect(url_for("police_login"))

        branch_id = officer["branch_id"]

        # VERIFY COMPLAINT BELONGS TO THIS BRANCH
        complaint_response = (
            police_client.table("complaints")
            .select("id")
            .eq("complaint_id", complaint_id)
            .eq("branch_id", branch_id)
            .maybe_single()
            .execute()
        )

        if not complaint_response.data:
            flash("Complaint not found in your branch.", "error")
            return redirect(url_for("police_dashboard"))

        # UPDATE STATUS
        (
            police_client.table("complaints")
            .update({
                "status": new_status,
                "last_updated": datetime.now().astimezone().isoformat()
            })
            .eq("complaint_id", complaint_id)
            .eq("branch_id", branch_id)
            .execute()
        )

        flash("Complaint status updated successfully!", "success")

    except Exception as error:
        print("Complaint status update error:", error)
        flash("Unable to update complaint status.", "error")

    return redirect(url_for("police_dashboard"))


# =====================================================
# 16. CITIZEN LOGOUT
# =====================================================

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


# =====================================================
# 17. RUN FLASK APPLICATION
# =====================================================

if __name__ == "__main__":
    app.run(debug=True)
