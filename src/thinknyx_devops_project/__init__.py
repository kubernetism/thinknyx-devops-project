# DevOps Course
# adding flask dependency
from flask import Flask, jsonify, render_template, request

from .build_info import get_build_info
from .cron_builder import PRESETS, CronError, build_cron_line, describe, install_command

#creating flask app
app = Flask(__name__)

#every template can show which build and pod is answering
@app.context_processor
def inject_build():
    return {"build": get_build_info()}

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

#adding build info route, used by the UI to follow the GitOps cycle
@app.route("/api/version")
def version():
    response = jsonify(get_build_info())
    response.headers["Cache-Control"] = "no-store"
    return response

#adding linux cron job creator route (only builds text, never runs the command)
@app.route("/linux-cron-job-creator", methods=["GET", "POST"])
def cron_creator():
    form = {"minute": "*", "hour": "*", "day_of_month": "*", "month": "*",
            "day_of_week": "*", "command": "", "user": "", "log_file": ""}
    result, error, status = None, None, 200
    if request.method == "POST":
        form = {key: request.form.get(key, "").strip() for key in form}
        try:
            schedule = {k: form[k] for k in ("minute", "hour", "day_of_month", "month", "day_of_week")}
            line = build_cron_line(**schedule, command=form["command"],
                                   user=form["user"] or None, log_file=form["log_file"] or None)
            result = {
                "line": line,
                "meaning": describe(**schedule),
                "install": None if form["user"] else install_command(line),
            }
        except CronError as exc:
            error, status = {"message": str(exc), "field": exc.field}, 400
    return render_template("cron_job_creator.html", form=form, result=result,
                           error=error, presets=PRESETS), status

def main():
    app.run(host="0.0.0.0",debug=True, port=8080)
#Running Server on localhost
if __name__ == "__main__":
    main()