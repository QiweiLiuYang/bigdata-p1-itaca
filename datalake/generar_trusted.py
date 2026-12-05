import io, json, os, boto3
import pandas as pd
from botocore.client import Config
from dotenv import load_dotenv

BUCKET = "datalake"

load_dotenv()
s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="admin",
    aws_secret_access_key=os.getenv("MINIO_PASSWORD"),
    config=Config(signature_version="s3v4"),
    region_name="us-east-1"
)

objetos = []

for pagina in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix="raw/itaca/"):
    objetos += pagina.get("Contents", [])


ultimos = {}
for obj in objetos:
    particion = obj["Key"].rsplit("/", 1)[0]
    if particion not in ultimos or obj["Key"] > ultimos[particion]["Key"]:
        ultimos[particion] = obj

total_raw = total_trusted = 0
for particion, obj in sorted(ultimos.items()):
    cuerpo = s3.get_object(Bucket=BUCKET, Key=obj["Key"])["Body"].read()
    df = pd.DataFrame(json.loads(cuerpo))

    buffer = io.BytesIO()
    df.to_parquet(buffer, engine="pyarrow", compression="snappy", index=False)

    _, proyecto, tabla, anyo = particion.split("/")
    key = f"trusted/{proyecto}/{tabla}/{anyo}/{tabla}.parquet"
    s3.put_object(Bucket=BUCKET, Key=key, Body=buffer.getvalue())

    tam_raw, tam_trusted = obj["Size"], buffer.getbuffer().nbytes
    total_raw += tam_raw
    total_trusted += tam_trusted
    print(f"{key}: {tam_raw / 1024:.0f} KB -> {tam_trusted / 1024:.0f} KB ({1 - tam_trusted / tam_raw:.0%} menos)")

print(f"TOTAL: {total_raw / 1024 / 1024:.1f} MB -> {total_trusted / 1024 / 1024:.1f} MB ({1 - total_trusted / total_raw:.0%} menos)")