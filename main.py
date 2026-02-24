from flask import Flask

app = Flask(__name__)


@app.get('/')
def home():
    return {'ok': True, 'name': 'autofix-pip-repro'}


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)
