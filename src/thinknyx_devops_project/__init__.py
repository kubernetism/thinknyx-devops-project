# DevOps Course
# adding flask dependency
from flask import Flask

#creating flask app
app = Flask(__name__)

#adding home route
@app.route("/")
def home():
    return {"message": "Hello World! Welcome to Thinknyx DevOps Project!"}

#adding services route
@app.route("/services")
def services():
    return {"Web Services Version":"1.233.34.3"}

@app.route("/health")
def health():
    return {"status":"healthy"}

def main():
    app.run(host="0.0.0.0",debug=True, port=8080)
#Running Server on localhost
if __name__ == "__main__":
    main()