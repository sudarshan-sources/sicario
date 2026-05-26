"""
Entry point for Sicario Restaurant System.
Starts the Flask development server with SocketIO support.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from app import create_app, socketio, db


if __name__ == '__main__':
    app = create_app()
    
    # Development: use SocketIO development server with auto-reload
    if os.environ.get('FLASK_ENV') == 'development':
        socketio.run(
            app,
            host='0.0.0.0',
            port=5000,
            debug=True,
            use_reloader=True,
            log_output=True
        )
    else:
        # Production: use gunicorn instead
        socketio.run(app, host='0.0.0.0', port=5000)
