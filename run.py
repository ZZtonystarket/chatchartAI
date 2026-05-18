import sys
sys.path.insert(0, "D:/Chat2ChartAI")

import uvicorn
from dotenv import load_dotenv
load_dotenv("D:/Chat2ChartAI/.env")

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8201, reload=True)
