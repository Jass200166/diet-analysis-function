import logging
import azure.functions as func
import os
from azure.storage.blob import BlobServiceClient
import pandas as pd
from io import BytesIO
import json

def main(req: func.HttpRequest) -> func.HttpResponse:
    logging.info("Diet analysis HTTP trigger started.")

    try:
        connect_str = os.getenv("AzureWebJobsStorage")
        blob_service = BlobServiceClient.from_connection_string(connect_str)

        container_name = "datasets"
        blob_name = "All_Diets.csv"

        blob_client = blob_service.get_blob_client(
            container=container_name,
            blob=blob_name
        )

        csv_bytes = blob_client.download_blob().readall()

        df = pd.read_csv(BytesIO(csv_bytes))

        # Search / Filter
        diet = req.params.get("diet")
        keyword = req.params.get("keyword", "")

        if diet:
            df = df[
                df["Diet_type"]
                .astype(str)
                .str.lower() == diet.lower()
            ]

        if keyword:
            df = df[
                df["Recipe_name"]
                .astype(str)
                .str.contains(
                    keyword,
                    case=False,
                    na=False
                )
            ]

        # Pagination
        page = int(req.params.get("page", 1))
        page_size = 10

        start = (page - 1) * page_size
        end = start + page_size

        page_df = df.iloc[start:end]

        # Summary
        summary = {
            "average_protein": float(df["Protein(g)"].mean()),
            "average_carbs": float(df["Carbs(g)"].mean()),
            "average_fat": float(df["Fat(g)"].mean())
        }

        # Charts
        calories_list = (
            page_df["Protein(g)"] * 4 +
            page_df["Carbs(g)"] * 4 +
            page_df["Fat(g)"] * 9
        ).fillna(0).tolist()

        protein_list = (
            page_df["Protein(g)"]
            .fillna(0)
            .tolist()
        )

        # Recipe Results
        recipes = []

        for _, row in page_df.iterrows():
            recipes.append({
                "Recipe_name": str(row["Recipe_name"]),
                "Cuisine_type": str(row["Cuisine_type"]),
                "Diet_type": str(row["Diet_type"]),
                "Protein": float(row["Protein(g)"]),
                "Carbs": float(row["Carbs(g)"]),
                "Fat": float(row["Fat(g)"])
            })

        response = {
            "summary": summary,

            "recipes": recipes,

            "pagination": {
                "page": page,
                "page_size": page_size,
                "total_records": int(len(df))
            },

            "charts": {
                "protein_list": protein_list,
                "calories_list": calories_list
            }
        }

        return func.HttpResponse(
            json.dumps(response, indent=2),
            mimetype="application/json",
            status_code=200
        )

    except Exception as e:

        logging.error(str(e))

        return func.HttpResponse(
            json.dumps({
                "error": str(e)
            }),
            mimetype="application/json",
            status_code=500
        )
