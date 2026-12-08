from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return {"message": "Hello from /home dir"}

@app.route("/services")
def services():
    return {"Web Services Version":"1.233.34.3"}
if __name__ == "__main__":
    app.run(host="0.0.0.0",debug=True, port=8080)
