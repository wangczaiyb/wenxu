"""Initialize database: alembic upgrade head + seed built-in templates/themes."""
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"


def main():
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND)
    if result.returncode != 0:
        sys.exit(result.returncode)
    sys.path.insert(0, str(BACKEND))
    from app.infrastructure.database.session import SessionLocal
    from app.services.seed import seed_builtin

    db = SessionLocal()
    try:
        seed_builtin(db)
        print("Built-in templates and themes seeded.")
    finally:
        db.close()
    print("Database initialized.")


if __name__ == "__main__":
    main()