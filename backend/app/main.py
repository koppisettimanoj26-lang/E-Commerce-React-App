from fastapi import FastAPI
from database import Database
app = FastAPI(title="E-Commerence Project DB check")
@app.get('/test-db')
def test_db(db:Database):
    cursor = db.cursor()
    cursor.execute("select 1")
    result = cursor.fetchone()
    return {"status": "Connected to Mysql",
            "result":result}

if __name__ == "__main__":
    import uvicorn 
    uvicorn.run(app,port = 8005)