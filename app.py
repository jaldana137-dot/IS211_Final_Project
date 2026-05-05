# app.py -- main file for my blog project
# uses Flask + sqlite3
#
# to run:
#   python init_db.py    <-- only the first time
#   python app.py
# then go to http://127.0.0.1:5000 in the browser

from flask import Flask, render_template, request, redirect, url_for, session, abort
import sqlite3
from datetime import datetime

app = Flask(__name__)

# you need this for sessions to work (for the login). I picked a random string.
# the teacher said in real apps you should not just hardcode this, but for now
# it is ok.
app.secret_key = "my-blog-secret-key-12345"

DB_FILE = "blog.db"


# ------------------- helpers -------------------

# little helper so I don't write sqlite3.connect over and over
def get_db():
    conn = sqlite3.connect(DB_FILE)
    # this lets me do row["title"] instead of row[0], row[1] which kept
    # confusing me at the start of the project
    conn.row_factory = sqlite3.Row
    return conn


# returns the user dict if logged in, otherwise None
def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    # print("current user is:", user["username"] if user else None)  # for debugging
    return user


# I found this on stackoverflow -- context_processor puts the variable in
# EVERY template so I don't have to pass current_user=... in every single
# render_template call. Saved me a lot of typing.
@app.context_processor
def inject_user():
    return {"current_user": current_user()}


# ------------------- public pages (no login needed) -------------------

@app.route("/")
def index():
    # main page -- show all the published posts, newest at the top.
    # I join the users table to get the author name, and LEFT JOIN
    # categories because some posts might not have a category (NULL).
    # I had to look up LEFT JOIN because at first I was using a regular JOIN
    # and posts without a category were disappearing from the page.
    conn = get_db()
    posts = conn.execute("""
        SELECT posts.id, posts.title, posts.content, posts.published_date,
               posts.is_published,
               users.username AS author_name,
               categories.id AS category_id,
               categories.name AS category_name
        FROM posts
        JOIN users ON users.id = posts.author_id
        LEFT JOIN categories ON categories.id = posts.category_id
        WHERE posts.is_published = 1
        ORDER BY posts.published_date DESC
    """).fetchall()
    conn.close()
    return render_template("index.html", posts=posts)


# single post page -- this is the permalink (extra credit #2).
# every post has a URL like /post/3 you can copy and share
@app.route("/post/<int:post_id>")
def view_post(post_id):
    conn = get_db()
    post = conn.execute("""
        SELECT posts.id, posts.title, posts.content, posts.published_date,
               posts.is_published,
               users.username AS author_name,
               categories.id AS category_id,
               categories.name AS category_name
        FROM posts
        JOIN users ON users.id = posts.author_id
        LEFT JOIN categories ON categories.id = posts.category_id
        WHERE posts.id = ?
    """, (post_id,)).fetchone()
    conn.close()

    # if no post with that id -> show 404
    if post is None:
        abort(404)

    # if the post is unpublished, only the author should see it.
    # I had a bug here at first where anybody could see unpublished posts
    # by just typing the URL. This fixes that.
    if post["is_published"] == 0:
        user = current_user()
        if user is None or user["username"] != post["author_name"]:
            abort(404)

    return render_template("post.html", post=post)


# show only the posts that are in one specific category (extra credit #4)
@app.route("/category/<int:category_id>")
def view_category(category_id):
    conn = get_db()
    category = conn.execute("SELECT * FROM categories WHERE id = ?",
                            (category_id,)).fetchone()
    if category is None:
        conn.close()
        abort(404)

    posts = conn.execute("""
        SELECT posts.id, posts.title, posts.content, posts.published_date,
               users.username AS author_name,
               categories.id AS category_id,
               categories.name AS category_name
        FROM posts
        JOIN users ON users.id = posts.author_id
        LEFT JOIN categories ON categories.id = posts.category_id
        WHERE posts.category_id = ? AND posts.is_published = 1
        ORDER BY posts.published_date DESC
    """, (category_id,)).fetchall()
    conn.close()
    return render_template("category.html", category=category, posts=posts)


# ------------------- login / logout -------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    # if they are already logged in just go straight to the dashboard
    if current_user() is not None:
        return redirect(url_for("dashboard"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        # NOTE: passwords are stored in plain text in the database. The
        # assignment said this is fine for now, but in a real app we would
        # need to hash them (bcrypt etc).
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            (username, password)
        ).fetchone()
        conn.close()

        if user is not None:
            # login worked -> remember which user this is in the session
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard"))
        else:
            error = "Wrong username or password. Please try again."

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    # taking the user_id out of the session = logged out
    session.pop("user_id", None)
    return redirect(url_for("index"))


# ------------------- dashboard (logged in only) -------------------

@app.route("/dashboard")
def dashboard():
    user = current_user()
    if user is None:
        # not logged in -> send them to the login page
        return redirect(url_for("login"))

    conn = get_db()
    posts = conn.execute("""
        SELECT posts.id, posts.title, posts.published_date, posts.is_published,
               categories.name AS category_name
        FROM posts
        LEFT JOIN categories ON categories.id = posts.category_id
        WHERE posts.author_id = ?
        ORDER BY posts.published_date DESC
    """, (user["id"],)).fetchall()
    conn.close()

    return render_template("dashboard.html", posts=posts)


# ------------------- add / edit / delete / unpublish posts -------------------

@app.route("/add", methods=["GET", "POST"])
def add_post():
    user = current_user()
    if user is None:
        return redirect(url_for("login"))

    conn = get_db()

    # need to grab the user's categories so they show up in the dropdown
    categories = conn.execute(
        "SELECT * FROM categories WHERE user_id = ? ORDER BY name",
        (user["id"],)
    ).fetchall()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        category_raw = request.form.get("category_id", "")

        # category dropdown gives us a string. "0" or "" means no category
        # was picked, so we store NULL in the DB. Otherwise convert to int.
        if category_raw == "" or category_raw == "0":
            category_id = None
        else:
            category_id = int(category_raw)

        # quick check -- don't let them submit an empty post
        if title == "" or content == "":
            conn.close()
            return render_template("add_post.html",
                                   categories=categories,
                                   error="Please fill out both title and content.")

        # use the current date/time as the published date
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn.execute("""
            INSERT INTO posts (title, content, author_id, category_id, published_date, is_published)
            VALUES (?, ?, ?, ?, ?, 1)
        """, (title, content, user["id"], category_id, now))
        conn.commit()
        conn.close()
        return redirect(url_for("dashboard"))

    conn.close()
    return render_template("add_post.html", categories=categories, error=None)


@app.route("/edit/<int:post_id>", methods=["GET", "POST"])
def edit_post(post_id):
    user = current_user()
    if user is None:
        return redirect(url_for("login"))

    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()

    # only the author of the post should be able to edit it.
    # if it doesn't exist or it's not theirs, just 404.
    if post is None or post["author_id"] != user["id"]:
        conn.close()
        abort(404)

    categories = conn.execute(
        "SELECT * FROM categories WHERE user_id = ? ORDER BY name",
        (user["id"],)
    ).fetchall()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        category_raw = request.form.get("category_id", "")

        if category_raw == "" or category_raw == "0":
            category_id = None
        else:
            category_id = int(category_raw)

        if title == "" or content == "":
            conn.close()
            return render_template("edit_post.html",
                                   post=post,
                                   categories=categories,
                                   error="Please fill out both title and content.")

        # TODO: maybe add a "last edited" date column later? Not required.
        conn.execute("""
            UPDATE posts
            SET title = ?, content = ?, category_id = ?
            WHERE id = ?
        """, (title, content, category_id, post_id))
        conn.commit()
        conn.close()
        return redirect(url_for("dashboard"))

    conn.close()
    return render_template("edit_post.html", post=post, categories=categories, error=None)


@app.route("/delete/<int:post_id>", methods=["POST"])
def delete_post(post_id):
    # I set this to POST only because the teacher said GET requests should
    # not change anything in the database. So you can't delete a post just
    # by visiting a URL, you have to use the form on the dashboard.
    user = current_user()
    if user is None:
        return redirect(url_for("login"))

    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if post is None or post["author_id"] != user["id"]:
        conn.close()
        abort(404)

    conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))


# extra credit #3 -- unpublish a post (hide it from the public site
# but keep it in the database). I also added a re-publish route below
# so you can put it back online when you want to.
@app.route("/unpublish/<int:post_id>", methods=["POST"])
def unpublish_post(post_id):
    user = current_user()
    if user is None:
        return redirect(url_for("login"))

    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if post is None or post["author_id"] != user["id"]:
        conn.close()
        abort(404)

    conn.execute("UPDATE posts SET is_published = 0 WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))


@app.route("/publish/<int:post_id>", methods=["POST"])
def publish_post(post_id):
    user = current_user()
    if user is None:
        return redirect(url_for("login"))

    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if post is None or post["author_id"] != user["id"]:
        conn.close()
        abort(404)

    conn.execute("UPDATE posts SET is_published = 1 WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))


# ------------------- manage categories (extra credit #4) -------------------

@app.route("/categories", methods=["GET", "POST"])
def manage_categories():
    user = current_user()
    if user is None:
        return redirect(url_for("login"))

    conn = get_db()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name != "":
            conn.execute("INSERT INTO categories (name, user_id) VALUES (?, ?)",
                         (name, user["id"]))
            conn.commit()

    categories = conn.execute(
        "SELECT * FROM categories WHERE user_id = ? ORDER BY name",
        (user["id"],)
    ).fetchall()
    conn.close()
    return render_template("manage_categories.html", categories=categories)


@app.route("/categories/delete/<int:category_id>", methods=["POST"])
def delete_category(category_id):
    user = current_user()
    if user is None:
        return redirect(url_for("login"))

    conn = get_db()
    cat = conn.execute("SELECT * FROM categories WHERE id = ?",
                       (category_id,)).fetchone()
    if cat is None or cat["user_id"] != user["id"]:
        conn.close()
        abort(404)

    # at first I just deleted the category and got an error because some
    # posts still referenced it. So now I set those posts' category_id to
    # NULL first, then delete the category. The posts stay, they just
    # don't have a category anymore.
    conn.execute("UPDATE posts SET category_id = NULL WHERE category_id = ?",
                 (category_id,))
    conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("manage_categories"))


# ------------------- start the server -------------------

if __name__ == "__main__":
    # debug=True so I can see errors in the browser while I'm still
    # working on it. Should turn this off later if it gets deployed for real.
    app.run(debug=True)
