import logging
import pandas as pd
import io
import os
import json

from azure.storage.blob import BlobServiceClient


def main(myblob: bytes):

    logging.info("CSV changed. Starting cleaning process.")

    try:
        # Read CSV
        df = pd.read_csv(io.BytesIO(myblob))

        # Data cleaning
        df = df.drop_duplicates()
        df = df.fillna(0)

        connection_string = os.getenv(
            "AzureWebJobsStorage"
        )

        blob_service = BlobServiceClient.from_connection_string(
            connection_string
        )

        # Save cleaned CSV
        clean_csv = io.StringIO()
        df.to_csv(clean_csv, index=False)

        clean_blob = blob_service.get_blob_client(
            container="datasets",
            blob="All_Diets_Clean.csv"
        )

        clean_blob.upload_blob(
            clean_csv.getvalue(),
            overwrite=True
        )

        # Pre-calculate summary values
        summary = {
            "average_protein":
                float(df["Protein(g)"].mean()),
            "average_carbs":
                float(df["Carbs(g)"].mean()),
            "average_fat":
                float(df["Fat(g)"].mean())
        }

        summary_blob = blob_service.get_blob_client(
            container="datasets",
            blob="summary.json"
        )

        summary_blob.upload_blob(
            json.dumps(summary),
            overwrite=True
        )

        logging.info(
            "Clean CSV and summary cache created."
        )

    except Exception as e:
        logging.error(str(e))