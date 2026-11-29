"""
Equiforge Quantitative Terminal Application Entrypoint.
The application backend is served via FastAPI in server.py.
Frontend is built with React, Vite, and Apache ECharts.
"""
import sys
import subprocess

if __name__ == "__main__":
    print("Equiforge is powered by FastAPI and React. Starting server...")
    subprocess.run([sys.executable, "server.py"])
