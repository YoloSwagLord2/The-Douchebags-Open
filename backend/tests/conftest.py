import os
import tempfile

# Settings are read once, at import. Point them at throwaway values before any
# app module loads, so the tests do not depend on a developer's local .env.
os.environ["MEDIA_ROOT"] = tempfile.mkdtemp(prefix="dbo-test-media-")
os.environ["STATIC_ROOT"] = os.path.join(tempfile.gettempdir(), "dbo-test-static-missing")
os.environ["CORS_ORIGINS"] = "http://localhost:5173"
os.environ["JWT_SECRET"] = "test-secret"
