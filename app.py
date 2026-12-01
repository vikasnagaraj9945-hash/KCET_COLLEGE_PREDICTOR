from flask import Flask, render_template, request, redirect, url_for, session, Response
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_connection
import csv
import io

app = Flask(__name__)

app.secret_key = "kcet_college_predictor_secret_key"


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# =========================================================
# REGISTER
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password:
            return render_template(
                "register.html",
                error="Please fill all fields."
            )

        if password != confirm_password:
            return render_template(
                "register.html",
                error="Passwords do not match."
            )

        if len(password) < 6:
            return render_template(
                "register.html",
                error="Password must contain at least 6 characters."
            )

        connection = None
        cursor = None

        try:

            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                "SELECT id FROM users WHERE email = %s",
                (email,)
            )

            existing_user = cursor.fetchone()

            if existing_user:
                return render_template(
                    "register.html",
                    error="Email already registered. Please login."
                )

            hashed_password = generate_password_hash(password)

            cursor.execute(
                """
                INSERT INTO users (name, email, password)
                VALUES (%s, %s, %s)
                """,
                (name, email, hashed_password)
            )

            connection.commit()

            return redirect(
                url_for("login", registered="1")
            )

        except Exception as e:

            if connection:
                connection.rollback()

            print("Registration error:", e)

            return render_template(
                "register.html",
                error="Registration failed. Please try again."
            )

        finally:

            if cursor:
                cursor.close()

            if connection:
                connection.close()

    return render_template("register.html")


# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        connection = None
        cursor = None

        try:

            connection = get_connection()

            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT id, name, email, password
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(
                user["password"],
                password
            ):

                session["user_id"] = user["id"]
                session["user_name"] = user["name"]
                session["user_email"] = user["email"]

                return redirect(url_for("dashboard"))

            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        except Exception as e:

            print("Login error:", e)

            return render_template(
                "login.html",
                error="Unable to login. Please try again."
            )

        finally:

            if cursor:
                cursor.close()

            if connection:
                connection.close()

    registered = request.args.get("registered")

    success = None

    if registered == "1":
        success = "Account created successfully. Please login."

    return render_template(
        "login.html",
        success=success
    )


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        name=session.get("user_name"),
        email=session.get("user_email")
    )


# =========================================================
# PREDICTION
# =========================================================

@app.route("/predict", methods=["GET", "POST"])
def predict():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        try:

            rank = int(request.form["rank"])
            category = request.form["category"]
            branch = request.form["branch"]

        except (ValueError, KeyError):

            return render_template(
                "predict.html",
                error="Please enter valid prediction details."
            )

        from predictor import predict_colleges

        results = predict_colleges(
            rank,
            category,
            branch
        )

        # -------------------------------------------------
        # SAVE LAST PREDICTION DETAILS
        # -------------------------------------------------

        session["last_prediction"] = {
            "rank": rank,
            "category": category,
            "branch": branch
        }

        return render_template(
            "result.html",
            results=results,
            rank=rank,
            category=category,
            branch=branch
        )

    return render_template("predict.html")


# =========================================================
# DOWNLOAD LAST PREDICTED REPORT
# =========================================================

@app.route("/download-report")
def download_report():

    if "user_id" not in session:
        return redirect(url_for("login"))

    # -----------------------------------------------------
    # CHECK WHETHER A PREDICTION EXISTS
    # -----------------------------------------------------

    last_prediction = session.get("last_prediction")

    if not last_prediction:

        return redirect(
            url_for("predict")
        )

    rank = last_prediction["rank"]
    category = last_prediction["category"]
    branch = last_prediction["branch"]

    # -----------------------------------------------------
    # GET PREDICTION RESULTS AGAIN
    # -----------------------------------------------------

    from predictor import predict_colleges

    results = predict_colleges(
        rank,
        category,
        branch
    )

    # -----------------------------------------------------
    # CREATE CSV IN MEMORY
    # -----------------------------------------------------

    output = io.StringIO()

    writer = csv.writer(output)

    # -----------------------------------------------------
    # REPORT TITLE
    # -----------------------------------------------------

    writer.writerow([
        "KCET COLLEGE PREDICTION REPORT"
    ])

    writer.writerow([])

    writer.writerow([
        "KCET Rank",
        rank
    ])

    writer.writerow([
        "Category",
        category
    ])

    writer.writerow([
        "Branch",
        branch
    ])

    writer.writerow([
        "Total Colleges",
        len(results)
    ])

    writer.writerow([])

    # -----------------------------------------------------
    # TABLE HEADER
    # -----------------------------------------------------

    writer.writerow([
        "No.",
        "College Code",
        "College Name",
        "Branch",
        "Category",
        "Round",
        "Cutoff Rank",
        "District",
        "Year",
        "Prediction Score",
        "Chance"
    ])

    # -----------------------------------------------------
    # COLLEGE DATA
    # -----------------------------------------------------

    for index, college in enumerate(
        results,
        start=1
    ):

        writer.writerow([
            index,
            college.get("college_code", ""),
            college.get("college_name", ""),
            college.get("branch", ""),
            college.get("category", ""),
            college.get("round", ""),
            college.get("cutoff_rank", ""),
            college.get("district", ""),
            college.get("year", ""),
            str(
                college.get(
                    "prediction_score",
                    ""
                )
            ) + "%",
            college.get(
                "preference",
                ""
            )
        ])

    # -----------------------------------------------------
    # PREPARE DOWNLOAD
    # -----------------------------------------------------

    csv_data = output.getvalue()

    output.close()

    filename = (
        f"KCET_Prediction_"
        f"Rank_{rank}_"
        f"{branch}.csv"
    )

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition":
                f"attachment; filename={filename}"
        }
    )


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )