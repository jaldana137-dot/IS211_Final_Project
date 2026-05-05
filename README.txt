Blog Project (Project Option 2)


This is my blog web application for the project. It's written in Python
using Flask, with HTML templates and a SQLite database. I went ahead and
did all four extra credit features.


How to run
----------
You need Python 3 and Flask. If you don't have Flask:
    pip install flask (gotta have python installed obviously and the add Pyrhon to PATH" option enabled when installed)

Then in this folder:

    python init_db.py     <- only the first time, makes the database
    python app.py         <- starts the server

Open your browser and go to:  http://127.0.0.1:5000


Logins
------
There are two test accounts in the database:

    admin / admin1234
    jane  / hello123

(The second one is just to show that multiple users actually works.)


Files
-----
app.py            - the Flask app, all the routes are in here
init_db.py        - creates blog.db and adds some example posts
templates/        - all the HTML pages
static/style.css  - the stylesheet


Extra credit
------------
1. Multiple users - there's a users table and the login uses it. Each
   user only sees their own posts on the dashboard, and can only edit/
   delete their own posts. Passwords are stored as plain text on purpose
   (the assignment said that was fine).

2. Permalinks - every post has its own URL like /post/3. The permalink
   is shown on the home page so it's easy to copy.

3. Unpublish - on the dashboard each post has an Unpublish button that
   hides it from the public site but keeps it in the database. There's
   also a Publish button to put it back.

4. Categories - users can make their own list of categories on the
   /categories page. The Add and Edit post forms have a dropdown for
   picking a category. On the home page the category shows up as a link
   that goes to a page with only the posts in that category.


Stuff I learned / had trouble with
----------------------------------
- I had to look up LEFT JOIN vs JOIN. Without LEFT JOIN, posts that
  didn't have a category were just disappearing from the home page.
- Sessions were confusing at first, but once I figured out that
  session["user_id"] just stays around between requests it was fine.
- I made delete/unpublish use POST forms instead of GET links, because
  the teacher mentioned that GETs shouldn't change data.
- HTML in the post content needed the |safe filter in Jinja or it
  showed up as text instead of formatted HTML.
