"""Production WSGI entry point using Waitress."""

import os

from waitress import serve

from agrimind import create_app

env_name = os.getenv("FLASK_ENV", "production")
app = create_app(env_name)

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "5000"))
    threads = int(os.getenv("WAITRESS_THREADS", "8"))
    app.logger.info("Starting AgriMind Waitress WSGI server on %s:%s (env=%s)", host, port, env_name)
    serve(app, host=host, port=port, threads=threads)
