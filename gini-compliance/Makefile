.PHONY: install run api test front
install:
	cd backend && pip install -r requirements.txt
run:
	cd backend && python main.py --inventory data/final_match_1000.xlsx
api:
	cd backend && uvicorn app.api:app --reload --port 8000
test:
	cd backend && python -m pytest tests/ -v
front:
	cd frontend && npm install && npm start
