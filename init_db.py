# init_db.py
# This script sets up the database for the blog app.
# I run this one time before starting the app to create the tables
# and add some example data so the page is not empty.
#
# To use it: open a terminal and run:  python init_db.py

import sqlite3
import os

# the name of the database file we will make
DB_FILE = "blog.db"

# if the database already exists I delete it so we get a fresh one
# (this is helpful while I am still working on the project)
if os.path.exists(DB_FILE):
    os.remove(DB_FILE)
    print("Old database removed.")

# connect (this also creates the file if it does not exist)
conn = sqlite3.connect(DB_FILE)
cur = conn.cursor()

# ---------- create the tables ----------

# users table -- for extra credit #1 (multiple users)
# NOTE: the assignment said we don't need to encrypt the password
# so I am just storing it as plain text. In a real project this would be bad.
cur.execute("""
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL
)
""")

# categories table -- for extra credit #4
# each category belongs to a user so different users can have their own list
cur.execute("""
CREATE TABLE categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")

# posts table -- the main thing the blog is about
# is_published is 1 when the post should show on the site, 0 when unpublished
# (extra credit #3). category_id can be NULL if the user did not pick one.
cur.execute("""
CREATE TABLE posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    author_id INTEGER NOT NULL,
    category_id INTEGER,
    published_date TEXT NOT NULL,
    is_published INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (author_id) REFERENCES users(id),
    FOREIGN KEY (category_id) REFERENCES categories(id)
)
""")

print("Tables created.")

# ---------- add some starter data ----------

# add two users so we can show the multi-user feature works
cur.execute("INSERT INTO users (username, password) VALUES (?, ?)",
            ("admin", "admin1234"))
cur.execute("INSERT INTO users (username, password) VALUES (?, ?)",
            ("jane", "hello123"))

# get the ids back
admin_id = 1
jane_id = 2

# add some categories for admin
categories_for_admin = ["Music", "Psychology", "Philosophy", "Art", "Math", "Finance"]
for name in categories_for_admin:
    cur.execute("INSERT INTO categories (name, user_id) VALUES (?, ?)",
                (name, admin_id))

# helper -- I want to look up a category id by its name
def get_cat_id(name):
    row = cur.execute("SELECT id FROM categories WHERE name = ? AND user_id = ?",
                      (name, admin_id)).fetchone()
    return row[0]

# example posts. The content is HTML on purpose because the assignment said
# the content is "textual (HTML) content".
sample_posts = [
    {
        "title": "Why I Love Listening to Jazz",
        "category": "Music",
        "content": (
            "<p>Jazz is one of my favorite types of music to listen to while I study. "
            "There is something about the swinging rhythm and the improvisation that "
            "makes me want to keep going.</p>"
            "<p>My favorite artist right now is <strong>Miles Davis</strong>. His album "
            "<em>Kind of Blue</em> is on repeat in my playlist.</p>"
        ),
        "date": "2026-04-28 09:15:00",
    },
    {
        "title": "A Few Notes on Cognitive Biases",
        "category": "Psychology",
        "content": (
            "<p>Cognitive biases are tricks our brain plays on us without us noticing. "
            "One of the most famous ones is <strong>confirmation bias</strong>, which is "
            "when we only pay attention to information that agrees with what we already "
            "believe.</p>"
            "<p>Knowing about these biases doesn't fix them, but it does help us slow "
            "down and think.</p>"
        ),
        "date": "2026-04-29 11:30:00",
    },
    {
        "title": "Stoicism for Beginners",
        "category": "Philosophy",
        "content": (
            "<p>Stoicism is an old school of philosophy that focuses on what we can "
            "control vs what we cannot. The basic idea is: don't get upset about things "
            "that are out of your hands.</p>"
            "<p>Some famous stoics are Marcus Aurelius, Seneca, and Epictetus. I have "
            "been reading <em>Meditations</em> a little bit each morning and it is "
            "really calming.</p>"
        ),
        "date": "2026-04-30 08:00:00",
    },
    {
        "title": "Visiting the Art Museum This Weekend",
        "category": "Art",
        "content": (
            "<p>This weekend I went to the art museum downtown and saw a lot of cool "
            "paintings. My favorite one was a big landscape by an impressionist artist "
            "with crazy colors in the sky.</p>"
            "<p>I tried to sketch some of the paintings in my notebook. I am not very "
            "good at drawing yet but it was fun.</p>"
        ),
        "date": "2026-05-01 17:45:00",
    },
    {
        "title": "Learning Calculus the Hard Way",
        "category": "Math",
        "content": (
            "<p>Calculus has been kicking my butt this semester. Derivatives made sense "
            "pretty fast, but integrals are a different story.</p>"
            "<p>What is helping me is doing one practice problem every day, even when "
            "I don't feel like it. Slowly things are starting to click.</p>"
        ),
        "date": "2026-05-02 14:20:00",
    },
    {
        "title": "Saving Money as a Student",
        "category": "Finance",
        "content": (
            "<p>Trying to save money in college is tough but it is possible. Here are "
            "some things that helped me:</p>"
            "<ul>"
            "<li>Cook more, eat out less.</li>"
            "<li>Use student discounts every chance you get.</li>"
            "<li>Put a little bit into a savings account each week, even $5.</li>"
            "</ul>"
            "<p>It really does add up over time.</p>"
        ),
        "date": "2026-05-03 10:05:00",
    },
]

for p in sample_posts:
    cur.execute("""
        INSERT INTO posts (title, content, author_id, category_id, published_date, is_published)
        VALUES (?, ?, ?, ?, ?, 1)
    """, (p["title"], p["content"], admin_id, get_cat_id(p["category"]), p["date"]))

# add one post by jane to show multi-user works
cur.execute("INSERT INTO categories (name, user_id) VALUES (?, ?)", ("General", jane_id))
jane_cat_id = cur.lastrowid
cur.execute("""
    INSERT INTO posts (title, content, author_id, category_id, published_date, is_published)
    VALUES (?, ?, ?, ?, ?, 1)
""", (
    "Hello from Jane",
    "<p>Hi! I'm Jane and this is my first post on this blog. I share an account "
    "with admin but I have my own posts and categories.</p>",
    jane_id,
    jane_cat_id,
    "2026-05-03 18:00:00",
))

conn.commit()
conn.close()

print("Sample data added. Database is ready!")
print("Default login -> username: admin   password: admin1234")
print("Second user   -> username: jane    password: hello123")
