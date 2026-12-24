import os
import json
import uuid
import base64
import logging
from datetime import datetime, timezone
from decimal import Decimal
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

TABLE_NAME = os.environ.get("TABLE_NAME", "LostFound_Items")
BUCKET_NAME = os.environ.get("BUCKET_NAME", "campus-lost-found-images-2027")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)
s3 = boto3.client("s3")
ALLOWED_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}

def response(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
        },
        "body": json.dumps(body, default=decimal_default)
    }

def decimal_default(value):
    if isinstance(value, Decimal):
        return float(value)
    raise TypeError(f"Cannot serialize {type(value).__name__}")

def parse_body(event):
    body = event.get("body")
    if not body:
        return {}
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")
    return body if isinstance(body, dict) else json.loads(body)

def signed_item(item):
    result = dict(item)
    key = result.get("imageKey")
    if key:
        try:
            result["photoUrl"] = s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": BUCKET_NAME, "Key": key},
                ExpiresIn=3600
            )
        except ClientError:
            logger.exception("Could not generate image URL for %s", key)
            result["photoUrl"] = None
    else:
        result["photoUrl"] = None
    return result

def create_report(event):
    try:
        data = parse_body(event)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return response(400, {"error": "Request body must be valid JSON"})

    report_type = str(data.get("reportType", "")).lower().strip()
    title = str(data.get("title", "")).strip()
    location = str(data.get("location", "")).strip()
    if report_type not in ("lost", "found"):
        return response(400, {"error": "reportType must be lost or found"})
    if not title or not location:
        return response(400, {"error": "title and location are required"})

    item_id = str(uuid.uuid4())
    image_key = ""
    image_b64 = data.get("imageBase64")
    if image_b64:
        content_type = data.get("imageContentType") or data.get("imageMimeType") or data.get("mimeType") or "image/jpeg"
        if content_type not in ALLOWED_TYPES:
            return response(400, {"error": "Image must be JPEG, PNG or WebP"})
        try:
            image_bytes = base64.b64decode(image_b64, validate=True)
        except Exception:
            return response(400, {"error": "imageBase64 is not valid base64"})
        if len(image_bytes) > 5 * 1024 * 1024:
            return response(400, {"error": "Image must be 5 MB or smaller"})
        extension = ALLOWED_TYPES[content_type]
        image_key = f"items/{item_id}.{extension}"
        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=image_key,
            Body=image_bytes,
            ContentType=content_type
        )

    item = {
        "itemId": item_id,
        "reportType": report_type,
        "status": "OPEN",
        "title": title,
        "description": str(data.get("description", "")).strip(),
        "location": location,
        "contact": str(data.get("contact", "")).strip(),
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "aiStatus": "PENDING" if image_key else "NO_IMAGE",
        "aiLabels": [],
        "aiDetectedText": "",
        "imageKey": image_key
    }
    try:
        table.put_item(Item=item, ConditionExpression="attribute_not_exists(itemId)")
    except ClientError:
        logger.exception("Could not save report")
        return response(500, {"error": "Could not save report"})
    return response(201, {"message": "Report created successfully", "itemId": item_id, "item": signed_item(item)})

def get_all_items(event):
    params = (event.get("queryStringParameters") or {})
    report_type = params.get("reportType")
    status = params.get("status")
    scan_kwargs = {}
    items = []
    while True:
        result = table.scan(**scan_kwargs)
        items.extend(result.get("Items", []))
        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break
        scan_kwargs["ExclusiveStartKey"] = last_key
    if report_type:
        items = [x for x in items if x.get("reportType") == report_type.lower()]
    if status:
        items = [x for x in items if x.get("status") == status.upper()]
    items.sort(key=lambda x: x.get("createdAt", ""), reverse=True)
    return response(200, {"totalItems": len(items), "items": [signed_item(x) for x in items]})

def get_single_item(event):
    params = event.get("queryStringParameters") or {}
    item_id = params.get("itemId")
    if not item_id:
        return response(400, {"error": "itemId query parameter is required"})
    result = table.get_item(Key={"itemId": item_id})
    item = result.get("Item")
    if not item:
        return response(404, {"error": "Item not found"})
    return response(200, {"item": signed_item(item)})

def lambda_handler(event, context):
    method = event.get("httpMethod", "")
    path = event.get("resource") or event.get("path", "")
    if method == "OPTIONS":
        return response(200, {"message": "CORS preflight"})
    if method == "POST" and path.endswith("/report"):
        return create_report(event)
    if method == "GET" and path.endswith("/items"):
        return get_all_items(event)
    if method == "GET" and path.endswith("/item"):
        return get_single_item(event)
    return response(404, {"error": "Route not found", "method": method, "path": path})
