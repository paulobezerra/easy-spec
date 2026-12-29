"""WSGI app: GET /<code> redirects."""

from links import db


def make_app(path):
    def app(environ, start_response):
        connection = db.connect(path)
        try:
            url = db.resolve(connection, environ["PATH_INFO"].lstrip("/"))
        finally:
            connection.close()
        start_response("302 Found", [("Location", url)])
        return [b""]

    return app
