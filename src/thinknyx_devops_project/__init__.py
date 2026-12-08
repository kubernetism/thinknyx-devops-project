# DevOps Course
# adding flask dependency
from flask import Flask

#creating flask app
app = Flask(__name__)

#adding home route
@app.route("/")
def home():
    return {"message": "Hello from /home dir"}

#adding services route
@app.route("/services")
def services():
    return {"Web Services Version":"1.233.34.3"}

#Running Server on localhost
if __name__ == "__main__":
    app.run(host="0.0.0.0",debug=True, port=8080)
