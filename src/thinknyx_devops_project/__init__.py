# DevOps Course
# adding flask dependency
from flask import Flask, render_template

#creating flask app
app = Flask(__name__)

#adding home route
@app.route("/")
def home():
    return render_template("home.html")

#adding services route
@app.route("/services")
def services():
    return render_template("services.html")

@app.route("/health")
def health():
    return render_template("health.html")

def main():
    app.run(host="0.0.0.0",debug=True, port=8080)
#Running Server on localhost
if __name__ == "__main__":
    main()