import boto3
import pandas as pd
from sqlalchemy import create_engine
import os

# Load config from environment
S3_BUCKET = os.getenv("S3_BUCKET_NAME", "mazagluebucket")
S3_KEY = os.getenv("S3_FILE_KEY", "data/customers_advanced.csv")

RDS_HOST = os.getenv("RDS_HOST")
RDS_PORT = int(os.getenv("RDS_PORT", 3306))
RDS_USER = os.getenv("RDS_USER")
RDS_PASSWORD = os.getenv("RDS_PASSWORD")
RDS_DB = os.getenv("RDS_DB")
RDS_TABLE = os.getenv("RDS_TABLE", "customers")

GLUE_DB = os.getenv("GLUE_DB", "my_glue_dbs")
GLUE_TABLE = os.getenv("GLUE_TABLE", "my_glue_table")
GLUE_S3_PATH = os.getenv("GLUE_S3_PATH", f"s3://{S3_BUCKET}/glue-data/")

REGION = os.getenv("AWS_DEFAULT_REGION", "ap-south-1")

# Initialize AWS clients
s3 = boto3.client("s3", region_name=REGION)
glue = boto3.client("glue", region_name=REGION)

# Download CSV from S3
csv_file = "/tmp/temp_data.csv"
s3.download_file(S3_BUCKET, S3_KEY, csv_file)

# Load CSV into pandas
df = pd.read_csv(csv_file)

# Try upload to RDS
try:
    engine = create_engine(f"mysql+pymysql://{RDS_USER}:{RDS_PASSWORD}@{RDS_HOST}:{RDS_PORT}/{RDS_DB}")
    df.to_sql(RDS_TABLE, engine, if_exists='append', index=False)
    print(f"✅ Data uploaded to RDS table `{RDS_TABLE}`")

except Exception as e:
    print(f"❌ RDS upload failed: {e}")
    print("➡️ Falling back to AWS Glue...")

    try:
        glue.create_table(
            DatabaseName=GLUE_DB,
            TableInput={
                'Name': GLUE_TABLE,
                'StorageDescriptor': {
                    'Columns': [{'Name': col, 'Type': 'string'} for col in df.columns],
                    'Location': GLUE_S3_PATH,
                    'InputFormat': 'org.apache.hadoop.mapred.TextInputFormat',
                    'OutputFormat': 'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat',
                    'SerdeInfo': {
                        'SerializationLibrary': 'org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe'
                    }
                },
                'TableType': 'EXTERNAL_TABLE'
            }
        )
        print(f"✅ Glue table `{GLUE_TABLE}` created at {GLUE_S3_PATH}")

    except Exception as e2:
        print(f"❌ Glue table creation failed: {e2}")

