from flask import Flask, render_template, request
from database import *

app = Flask(__name__)


@app.route("/")
def index():

    df = obtener_todos()

    candidatos = df.to_dict(
        orient="records"
    )

    return render_template(
        "index.html",
        candidatos=candidatos
    )


if __name__ == "__main__":
    app.run(debug=True)