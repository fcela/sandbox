import pandas as pd
from io import BytesIO
import requests
import json
import pyarrow

from datarobot_drum.drum.enum import PredictionServerMimetypes


def score(data, port = "8081"):
  b_buf = BytesIO()
  b_buf.write(data.to_csv(index=False).encode("utf-8"))
  b_buf.seek(0)
  url = f"http://127.0.0.1:{port}/predict/"
  files = [
    ('X', b_buf)
  ]
  response = requests.request(
    "POST",
    url,
    files = files,
    timeout=None,
    verify=False
  )
  return response


def score_arrow(data, port = "8081"):

  arrow_dataset_buf = pyarrow.ipc.serialize_pandas(data, preserve_index=False).to_pybytes()

  response = requests.post(f"http://127.0.0.1:{port}/predict/", data = arrow_dataset_buf,
          headers = {"Content-Type": f"{PredictionServerMimetypes.APPLICATION_X_APACHE_ARROW_STREAM}"})
  
  return response


if __name__ == "__main__":
    
   X = pd.read_csv("data/taiwan_credit.csv")
   X = X.drop(columns="default_payment_next_month")
   print(json.loads(score(X).text))
   print(json.loads(score_arrow(X).text))

   

