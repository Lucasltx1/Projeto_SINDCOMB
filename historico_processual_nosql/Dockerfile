FROM python:3.12-slim

WORKDIR /atividade
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY crud_mongodb.py test_crud.py dados_exemplo.json ./
CMD ["python", "crud_mongodb.py", "demo"]
