import os
import logging
from decimal import Decimal
from urllib.parse import unquote_plus
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

TABLE_NAME = os.environ.get("TABLE_NAME", "LostFound_Items")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)
rekognition = boto3.client("rekognition")

def lambda_handler(event, context):
    processed = 0
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = unquote_plus(record["s3"]["object"]["key"])
        if not key.startswith("items/"):
            logger.info("Skipping object outside items/ prefix: %s", key)
            continue

        # The ReportAPI creates image keys as items/<itemId>.<extension>.
        item_id = key.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        try:
            labels_response = rekognition.detect_labels(
                Image={"S3Object": {"Bucket": bucket, "Name": key}},
                MaxLabels=20,
                MinConfidence=50
            )
            text_response = rekognition.detect_text(
                Image={"S3Object": {"Bucket": bucket, "Name": key}}
            )
            labels = [
                {"name": label["Name"], "confidence": Decimal(str(label["Confidence"]))}
                for label in labels_response.get("Labels", [])
            ]
            detected_text = " ".join(
                item["DetectedText"] for item in text_response.get("TextDetections", [])
                if item.get("Type") == "LINE"
            )
            table.update_item(
                Key={"itemId": item_id},
                UpdateExpression="SET aiLabels = :labels, aiDetectedText = :text, aiStatus = :status",
                ExpressionAttributeValues={
                    ":labels": labels,
                    ":text": detected_text,
                    ":status": "COMPLETED"
                }
            )
            logger.info("Image analysis completed for item: %s", item_id)
            processed += 1
        except ClientError as error:
            logger.exception("Image analysis failed for %s: %s", key, error)
            try:
                table.update_item(
                    Key={"itemId": item_id},
                    UpdateExpression="SET aiStatus = :status",
                    ExpressionAttributeValues={":status": "FAILED"}
                )
            except ClientError:
                logger.exception("Could not update failure status for %s", item_id)
            raise
    return {"statusCode": 200, "processed": processed}
