"""
PythonAnywhere WSGI configuration.
Paste into Web -> WSGI configuration file and set PROJECT_HOME to your backend folder.
"""
import os
import sys

PROJECT_HOME = "/home/YOUR_PA_USERNAME/mandi/backend"
if PROJECT_HOME not in sys.path:
    sys.path.insert(0, PROJECT_HOME)

from dotenv import load_dotenv  # noqa: E402
load_dotenv(os.path.join(PROJECT_HOME, ".env"))

from app import app as application  # noqa: E402,F401
