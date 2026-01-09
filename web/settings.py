import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

if os.getenv("USE_SQLITE", "true").lower() == "true":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("POSTGRES_DB", "cemicdb"),
            "USER": os.getenv("POSTGRES_USER", "cemic"),
            "PASSWORD": os.getenv("POSTGRES_PASSWORD", "cemicpass"),
            "HOST": os.getenv("POSTGRES_HOST", "127.0.0.1"),
            "PORT": os.getenv("POSTGRES_PORT", "5432"),
            "CONN_MAX_AGE": 60,
            "OPTIONS": {"connect_timeout": 5},
        }
    }
LOGGING = {
  "version": 1,
  "disable_existing_loggers": False,
  "handlers": {
    "file": {
      "class": "logging.FileHandler",
      "filename": str(BASE_DIR / "app.log"),
      "formatter": "standard",
    }
  },
  "formatters": {
    "standard": {"format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"}
  },
  "loggers": {
    "django.request": {"handlers": ["file"], "level": "WARNING", "propagate": True},
    "gestor": {"handlers": ["file"], "level": "INFO", "propagate": True},
  },
}
