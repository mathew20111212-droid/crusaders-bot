from flask import Flask
import threading
import os

app = Flask(name)

@app.route('/')
@app.route('/health')
def health():
    return 'OK', 200

def run():
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = threading.Thread(target=run)
    t.daemon = True
    t.start()
