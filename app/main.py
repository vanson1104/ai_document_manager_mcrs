from sys import platform
import decouple
import uvicorn
import sys
import os
sys.path.insert(0, '..')
if platform == "darwin" or platform=="win32":
    decouple.config = decouple.Config(decouple.RepositoryEnv(sys.argv[1]))
    uvicorn.run("src.app:app", host="0.0.0.0", port=int(decouple.config('PORT')))
    quit()
decouple.config = decouple.Config(decouple.RepositoryEnv(os.getenv("env")))
from app.src.app import app