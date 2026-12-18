import hashlib
import os
import secrets
import time
import requests
from flask import abort
from flask import jsonify
from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session
)
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

from db import get_db_connection, check_db_connection

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv(
    "FLASK_SECRET_KEY",
    "development-only-change-this-key"
)


@app.route("/")
def home():
    return render_template(
        "index.html",
        database_connected=check_db_connection()
    )


@app.route("/health")
def health():
    database_connected = check_db_connection()
    return {
        "app": "CodeArena",
        "status": "ok",
        "database": "connected" if database_connected else "disconnected"
    }, 200


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "student")

        if not name or not email or not password:
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("register"))

        if len(name) > 100 or len(email) > 255:
            flash("Name or email is too long.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        if role not in ("student",):
            flash("Invalid role selected.", "error")
            return redirect(url_for("register"))

        password_hash = generate_password_hash(password)
        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
                """,
                (name, email, password_hash, role)
            )
            connection.commit()

            flash("Account created successfully. Please log in.", "success")
            return redirect(url_for("login"))

        except Exception as error:
            if connection is not None:
                connection.rollback()

            # Avoid exposing database details to website visitors.
            if getattr(error, "errno", None) == 1062:
                flash("This email is already registered.", "error")
            else:
                app.logger.exception("Registration failed")
                flash("Registration failed. Please try again.", "error")

        finally:
            if cursor is not None:
                cursor.close()
            if connection is not None and connection.is_connected():
                connection.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT id, name, email, password_hash, role
                FROM users
                WHERE email = %s
                """,
                (email,)
            )
            user = cursor.fetchone()

            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["user_name"] = user["name"]
                session["user_role"] = user["role"]

                return redirect(url_for("dashboard"))

            flash("Invalid email or password.", "error")

        except Exception:
            app.logger.exception("Login failed")
            flash("Unable to log in right now. Please try again.", "error")

        finally:
            if cursor is not None:
                cursor.close()
            if connection is not None and connection.is_connected():
                connection.close()

    return render_template("login.html")



@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        flash("Please log in to access your dashboard.", "error")
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        user_id = session["user_id"]

        # Count all submissions and accepted submissions
        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_submissions,
                COALESCE(SUM(CASE WHEN status = 'Accepted' THEN 1 ELSE 0 END), 0)
                    AS accepted_submissions
            FROM submissions
            WHERE user_id = %s
            """,
            (user_id,)
        )
        stats = cursor.fetchone() or {}
        stats["total_submissions"] = int(stats.get("total_submissions") or 0)
        stats["accepted_submissions"] = int(
            stats.get("accepted_submissions") or 0
        )

        # Count unique problems solved
        cursor.execute(
            """
            SELECT COUNT(DISTINCT problem_id) AS problems_solved
            FROM submissions
            WHERE user_id = %s AND status = 'Accepted'
            """,
            (user_id,)
        )
        solved_row = cursor.fetchone() or {}
        stats["problems_solved"] = int(solved_row.get("problems_solved") or 0)

        # Add each problem's best score only once
        cursor.execute(
            """
            SELECT COALESCE(SUM(best_score), 0) AS total_score
            FROM (
                SELECT problem_id, MAX(score) AS best_score
                FROM submissions
                WHERE user_id = %s AND status = 'Accepted'
                GROUP BY problem_id
            ) AS problem_scores
            """,
            (user_id,)
        )
        score_row = cursor.fetchone() or {}
        stats["total_score"] = int(score_row.get("total_score") or 0)

        # Count total available problems
        cursor.execute("SELECT COUNT(*) AS total FROM problems")
        total_problems = int((cursor.fetchone() or {}).get("total") or 0)

        cursor.execute(
            """
            SELECT difficulty, COUNT(*) AS total
            FROM problems
            GROUP BY difficulty
            """
        )
        difficulty_totals = {
            "Easy": 0,
            "Medium": 0,
            "Hard": 0
        }
        for row in cursor.fetchall():
            difficulty_totals[row["difficulty"]] = row["total"]

        # Solved problems by difficulty
        cursor.execute(
            """
            SELECT p.difficulty, COUNT(DISTINCT p.id) AS solved
            FROM problems p
            JOIN submissions s ON s.problem_id = p.id
            WHERE s.user_id = %s AND s.status = 'Accepted'
            GROUP BY p.difficulty
            """,
            (user_id,)
        )
        difficulty_rows = cursor.fetchall()

        difficulty_stats = {
            "Easy": 0,
            "Medium": 0,
            "Hard": 0
        }

        for row in difficulty_rows:
            difficulty_stats[row["difficulty"]] = row["solved"]

        # Five most recent submissions
        cursor.execute(
            """
            SELECT
                p.title AS problem_title,
                s.language,
                s.status,
                s.score,
                s.submitted_at
            FROM submissions s
            JOIN problems p ON p.id = s.problem_id
            WHERE s.user_id = %s
            ORDER BY s.submitted_at DESC, s.id DESC
            LIMIT 5
            """,
            (user_id,)
        )
        recent_submissions = cursor.fetchall()

        return render_template(
            "dashboard.html",
            user_name=session.get("user_name", "Coder"),
            stats=stats,
            total_problems=total_problems,
            difficulty_totals=difficulty_totals,
            difficulty_stats=difficulty_stats,
            recent_submissions=recent_submissions
        )

    except Exception:
        app.logger.exception("Dashboard loading failed")
        return "Unable to load the dashboard right now.", 500

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()



@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("login"))


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        if not app.debug:
            flash(
                "Temporary reset links are available only in local development.",
                "error"
            )
            return redirect(url_for("forgot_password"))

        email = request.form.get("email", "").strip().lower()
        reset_url = None

        if email:
            connection = None
            cursor = None

            try:
                connection = get_db_connection()
                cursor = connection.cursor(dictionary=True)

                cursor.execute(
                    "SELECT id FROM users WHERE email = %s",
                    (email,)
                )
                user = cursor.fetchone()

                if user:
                    token = secrets.token_urlsafe(32)

                    token_hash = hashlib.sha256(
                        token.encode("utf-8")
                    ).hexdigest()

                    cursor.execute(
                        """
                        INSERT INTO password_resets
                            (user_id, token_hash, expires_at, used_at)
                        VALUES (
                            %s, %s,
                            DATE_ADD(UTC_TIMESTAMP(), INTERVAL 15 MINUTE),
                            NULL
                        )
                        """,
                        (user["id"], token_hash)
                    )
                    connection.commit()
                    reset_url = url_for(
                        "reset_password",
                        token=token,
                        _external=True
                    )

                flash(
                    "If that email is registered, a temporary reset link "
                    "has been generated. It expires in 15 minutes.",
                    "success"
                )

            except Exception:
                if connection is not None:
                    connection.rollback()

                app.logger.exception(
                    "Password reset request failed"
                )
                flash(
                    "Unable to process your request right now.",
                    "error"
                )

            finally:
                if cursor is not None:
                    cursor.close()

                if connection is not None and connection.is_connected():
                    connection.close()
        else:
            flash("Please enter your email address.", "error")

        return render_template(
            "forgot_password.html",
            reset_url=reset_url
        )

    return render_template("forgot_password.html")


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    # Hash the token before searching the database
    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, user_id
            FROM password_resets
            WHERE token_hash = %s
              AND expires_at > UTC_TIMESTAMP()
              AND used_at IS NULL
            """,
            (token_hash,)
        )
        reset_record = cursor.fetchone()

        if not reset_record:
            abort(400, description="This reset link is invalid or expired.")

        if request.method == "POST":
            password = request.form.get("password", "")
            confirm_password = request.form.get(
                "confirm_password", ""
            )

            if len(password) < 8:
                flash(
                    "Password must contain at least 8 characters.",
                    "error"
                )
            elif password != confirm_password:
                flash("Passwords do not match.", "error")
            else:
                password_hash = generate_password_hash(password)

                # Update password only if the token is still valid
                cursor.execute(
                    """
                    UPDATE users
                    SET password_hash = %s
                    WHERE id = %s
                    """,
                    (password_hash, reset_record["user_id"])
                )

                cursor.execute(
                    """
                    UPDATE password_resets
                    SET used_at = UTC_TIMESTAMP()
                    WHERE id = %s
                      AND used_at IS NULL
                      AND expires_at > UTC_TIMESTAMP()
                    """,
                    (reset_record["id"],)
                )

                if cursor.rowcount != 1:
                    connection.rollback()
                    abort(
                        400,
                        description="This reset link is invalid or expired."
                    )

                # Invalidate all other reset links for this user
                cursor.execute(
                    """
                    UPDATE password_resets
                    SET used_at = UTC_TIMESTAMP()
                    WHERE user_id = %s
                      AND used_at IS NULL
                    """,
                    (reset_record["user_id"],)
                )

                connection.commit()
                flash(
                    "Password changed successfully. Please log in.",
                    "success"
                )
                return redirect(url_for("login"))

    except Exception:
        if connection is not None:
            connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()

    return render_template("reset_password.html", token=token)

@app.route("/problems")
def problems():
    if "user_id" not in session:
        flash("Please log in to view coding problems.", "error")
        return redirect(url_for("login"))

    search = request.args.get("search", "").strip()[:100]
    category = request.args.get("category", "").strip()
    difficulty = request.args.get("difficulty", "").strip()

    allowed_categories = ["C", "C++", "Python", "Java", "DSA"]
    allowed_difficulties = ["Easy", "Medium", "Hard"]

    if category not in allowed_categories:
        category = ""

    if difficulty not in allowed_difficulties:
        difficulty = ""

    query = """
        SELECT id, title, slug, category, difficulty, points
        FROM problems
        WHERE 1 = 1
    """
    params = []

    if search:
        query += " AND title LIKE %s"
        params.append("%" + search + "%")

    if category:
        query += " AND category = %s"
        params.append(category)

    if difficulty:
        query += " AND difficulty = %s"
        params.append(difficulty)

    query += """
        ORDER BY
            FIELD(difficulty, 'Easy', 'Medium', 'Hard'),
            title ASC
    """

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, tuple(params))
        problem_list = cursor.fetchall()

        return render_template(
            "problems.html",
            problems=problem_list,
            search=search,
            selected_category=category,
            selected_difficulty=difficulty
        )

    except Exception:
        app.logger.exception("Could not load coding problems")
        return "Unable to load problems right now.", 500

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

@app.route("/problems/<slug>")
def problem_detail(slug):
    if "user_id" not in session:
        flash("Please log in to solve problems.", "error")
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, title, slug, category, difficulty,
                   statement, input_format, output_format,
                   constraints_text, points, time_limit_ms,
                   memory_limit_mb
            FROM problems
            WHERE slug = %s
            """,
            (slug,)
        )

        problem = cursor.fetchone()

        if problem is None:
            return "Problem not found.", 404

        return render_template("problems_details.html", problem=problem)

    except Exception:
        app.logger.exception("Could not load problem details")
        return "Unable to load this problem right now.", 500

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

@app.route("/api/run", methods=["POST"])
def run_code():
    if "user_id" not in session:
        return jsonify({"error": "Please log in first."}), 401

    data = request.get_json(silent=True) or {}
    source_code = data.get("source_code", "")
    language = data.get("language", "")
    stdin = data.get("stdin", "")

    if not isinstance(source_code, str) or not source_code.strip():
        return jsonify({"error": "Please enter your code."}), 400

    if len(source_code) > 20000:
        return jsonify({"error": "Code is too long."}), 400

    if not isinstance(stdin, str) or len(stdin) > 10000:
        return jsonify({"error": "Input is too long or invalid."}), 400

    if language not in LANGUAGE_IDS:
        return jsonify({"error": "Unsupported language."}), 400

    try:
        result = execute_with_judge0(source_code, language, stdin)
        status = result.get("status") or {}
        return jsonify({
            "status": status.get("description", "Unknown"),
            "stdout": result.get("stdout") or "",
            "stderr": result.get("stderr") or "",
            "compile_output": result.get("compile_output") or "",
            "message": result.get("message") or "",
            "time": result.get("time"),
            "memory": result.get("memory")
        })

    except requests.RequestException:
        app.logger.exception("Judge0 request failed")
        return jsonify({
            "error": "Could not contact the code execution service. Please try again."
        }), 502
    except TimeoutError:
        app.logger.warning("Code execution timed out")
        return jsonify({
            "error": "Code execution took too long. Please try again."
        }), 504
JUDGE0_URL = os.getenv("JUDGE0_URL", "https://ce.judge0.com")

LANGUAGE_IDS = {
    "c": 50,
    "cpp": 54,
    "python": 71,
    "java": 62
}


def execute_with_judge0(source_code, language, stdin):
    """Execute code in Judge0's sandbox."""
    if language not in LANGUAGE_IDS:
        raise ValueError("Unsupported language.")

    response = requests.post(
        f"{JUDGE0_URL}/submissions",
        params={"base64_encoded": "false", "wait": "false"},
        json={
            "source_code": source_code,
            "language_id": LANGUAGE_IDS[language],
            "stdin": stdin,
            "cpu_time_limit": 3,
            "wall_time_limit": 5,
            "memory_limit": 128000
        },
        timeout=10
    )
    response.raise_for_status()
    token = response.json().get("token")

    if not token:
        raise RuntimeError("Judge0 did not return a token.")

    for _ in range(30):
        time.sleep(1)

        result_response = requests.get(
            f"{JUDGE0_URL}/submissions/{token}",
            params={
                "base64_encoded": "false",
                "fields": (
                    "stdout,stderr,compile_output,message,"
                    "status,time,memory"
                )
            },
            timeout=10
        )
        result_response.raise_for_status()
        result = result_response.json()
        status_id = result.get("status", {}).get("id")

        # IDs 1 and 2 mean In Queue and Processing.
        if status_id not in (1, 2):
            return result

    raise TimeoutError("Execution took too long.")


@app.route("/api/submit", methods=["POST"])
def submit_code():
    if "user_id" not in session:
        return jsonify({"error": "Please log in first."}), 401

    data = request.get_json(silent=True) or {}
    source_code = data.get("source_code", "")
    language = data.get("language", "")
    problem_id = data.get("problem_id")

    if not isinstance(source_code, str) or not source_code.strip():
        return jsonify({"error": "Please enter your code."}), 400

    if len(source_code) > 20000:
        return jsonify({"error": "Code is too long."}), 400

    if language not in LANGUAGE_IDS:
        return jsonify({"error": "Unsupported language."}), 400

    try:
        problem_id = int(problem_id)
        if problem_id <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid problem ID."}), 400

    connection = None
    cursor = None
    submission_id = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, points FROM problems WHERE id = %s",
            (problem_id,)
        )
        problem = cursor.fetchone()

        if not problem:
            return jsonify({"error": "Problem not found."}), 404

        cursor.execute(
            """SELECT input_data, expected_output
               FROM test_cases
               WHERE problem_id = %s
               ORDER BY id""",
            (problem_id,)
        )
        test_cases = cursor.fetchall()

        if not test_cases:
            return jsonify({
                "error": "This problem has no test cases yet."
            }), 400

        if len(test_cases) > 50:
            return jsonify({
                "error": "This problem has too many test cases."
            }), 400

        cursor.execute(
            """INSERT INTO submissions
            (user_id, problem_id, language, source_code, status, score)
            VALUES (%s, %s, %s, %s, 'Pending', 0)""",
            (
                session["user_id"],
                problem_id,
                language,
                source_code
            )
        )
        submission_id = cursor.lastrowid
        connection.commit()

        passed = 0
        final_status = "Accepted"
        failure_details = ""
        max_time = 0.0
        max_memory = None

        for case in test_cases:
            result = execute_with_judge0(
                source_code,
                language,
                case["input_data"] or ""
            )

            status = result.get("status", {}).get(
                "description", "Unknown"
            )

            if status != "Accepted":
                failure_details = "\n".join(
                    detail
                    for detail in (
                        result.get("compile_output"),
                        result.get("stderr"),
                        result.get("message")
                    )
                    if detail
                )
                if status == "Compilation Error":
                    final_status = "Compilation Error"
                elif status.startswith("Runtime Error"):
                    final_status = "Runtime Error"
                elif status in ("Time Limit Exceeded",
                                "Memory Limit Exceeded"):
                    final_status = status
                else:
                    final_status = status

                break

            actual = (result.get("stdout") or "").strip()
            expected = (case["expected_output"] or "").strip()

            if actual != expected:
                final_status = "Wrong Answer"
                failure_details = "Program output did not match the expected output."
                break

            passed += 1

            if result.get("time") is not None:
                max_time = max(max_time, float(result["time"]))

            if result.get("memory") is not None:
                max_memory = max(
                    max_memory or 0, int(result["memory"])
                )

        score = (
            round(problem["points"] * passed / len(test_cases))
            if final_status == "Accepted"
            else 0
        )

        cursor.execute(
            """UPDATE submissions
               SET status = %s, score = %s, execution_time_ms = %s,
                   memory_kb = %s
               WHERE id = %s AND user_id = %s""",
            (
                final_status,
                score,
                int(max_time * 1000),
                max_memory,
                submission_id,
                session["user_id"]
            )
        )
        connection.commit()

        return jsonify({
            "submission_id": submission_id,
            "status": final_status,
            "passed": passed,
            "total": len(test_cases),
            "score": score,
            "details": failure_details
        })

    except TimeoutError as exc:
        if connection is not None and cursor is not None and submission_id is not None:
            cursor.execute(
                """UPDATE submissions
                   SET status = 'Execution Error'
                   WHERE id = %s AND user_id = %s AND status = 'Pending'""",
                (submission_id, session["user_id"])
            )
            connection.commit()
        app.logger.warning("Code submission timed out: %s", exc)
        return jsonify({
            "error": "Code execution took too long. Your attempt is saved in submission history.",
            "submission_id": submission_id
        }), 504

    except requests.RequestException:
        app.logger.exception("Judge0 request failed")
        if connection is not None and cursor is not None and submission_id is not None:
            cursor.execute(
                """UPDATE submissions
                   SET status = 'Execution Error'
                   WHERE id = %s AND user_id = %s AND status = 'Pending'""",
                (submission_id, session["user_id"])
            )
            connection.commit()
        return jsonify({
            "error": "Code execution service unavailable. Your attempt is saved in submission history.",
            "submission_id": submission_id
        }), 502

    except Exception:
        if connection is not None:
            connection.rollback()
        app.logger.exception("Submission failed")
        if connection is not None and cursor is not None and submission_id is not None:
            cursor.execute(
                """UPDATE submissions
                   SET status = 'Execution Error'
                   WHERE id = %s AND user_id = %s AND status = 'Pending'""",
                (submission_id, session["user_id"])
            )
            connection.commit()
        return jsonify({
            "error": "Submission failed during execution. Your attempt is saved in submission history.",
            "submission_id": submission_id
        }), 500

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

@app.route("/api/bookmarks/<int:problem_id>", methods=["POST"])
def toggle_bookmark(problem_id):
    if "user_id" not in session:
        return jsonify({"error": "Please log in first."}), 401

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM problems WHERE id = %s",
            (problem_id,)
        )
        if cursor.fetchone() is None:
            return jsonify({"error": "Problem not found."}), 404

        cursor.execute(
            """SELECT id FROM bookmarks
               WHERE user_id = %s AND problem_id = %s""",
            (session["user_id"], problem_id)
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                "DELETE FROM bookmarks WHERE id = %s",
                (existing[0],)
            )
            saved = False
        else:
            cursor.execute(
                """INSERT INTO bookmarks (user_id, problem_id)
                   VALUES (%s, %s)""",
                (session["user_id"], problem_id)
            )
            saved = True

        connection.commit()
        return jsonify({"saved": saved})

    except Exception:
        if connection is not None:
            connection.rollback()
        app.logger.exception("Bookmark operation failed")
        return jsonify({"error": "Bookmark operation failed."}), 500

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

@app.route("/submissions")
def submission_history():
    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """SELECT p.title, s.language, s.status, s.score,
                      s.execution_time_ms, s.submitted_at
               FROM submissions s
               JOIN problems p ON p.id = s.problem_id
               WHERE s.user_id = %s
               ORDER BY s.submitted_at DESC, s.id DESC
               LIMIT 100""",
            (session["user_id"],)
        )

        rows = cursor.fetchall()
        return render_template("submission.html", submissions=rows)

    except Exception:
        app.logger.exception("History loading failed")
        return "Unable to load submission history.", 500

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

@app.route("/leaderboard")
def leaderboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """SELECT u.name,
                      COALESCE(SUM(b.score), 0) AS total_score,
                      COUNT(b.problem_id) AS problems_solved
               FROM users u
               LEFT JOIN (
                   SELECT user_id, problem_id, MAX(score) AS score
                   FROM submissions
                   WHERE status = 'Accepted'
                   GROUP BY user_id, problem_id
               ) b ON b.user_id = u.id
               WHERE u.role = 'student'
               GROUP BY u.id, u.name
               ORDER BY total_score DESC,
                        problems_solved DESC,
                        u.name ASC
               LIMIT 100"""
        )

        rows = cursor.fetchall()
        return render_template("leaderboard.html", leaderboard=rows)

    except Exception:
        app.logger.exception("Leaderboard loading failed")
        return "Unable to load leaderboard.", 500

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

if __name__ == "__main__":
    app.run(debug=True)
