# System Architecture

## Overview

The Campus Lost & Found Portal is a serverless web application deployed in AWS Region `ap-southeast-2` (Asia Pacific – Sydney).

## AWS resources

| Resource | Name | Responsibility |
|---|---|---|
| S3 website bucket | `campus-lost-found-portal-2027` | Hosts `index.html` |
| S3 image bucket | `campus-lost-found-images-2027` | Stores user-uploaded item images privately |
| DynamoDB table | `LostFound_Items` | Stores lost/found reports, AI analysis and possible matches |
| Lambda | `ReportAPI_Task27` | Creates reports and retrieves report data |
| Lambda | `ImageAnalysis_Task27` | Calls Rekognition and updates item AI fields |
| Lambda | `MatchingEngine_Task27` | Calculates possible lost/found matches |
| API Gateway REST API | `SCDLLostFoundAPI_Task27` | Exposes the frontend API routes |

## Request flow

1. A student opens the static website hosted on the S3 website bucket.
2. The browser calls API Gateway over HTTPS.
3. API Gateway routes `/report`, `/items`, and `/item` requests to `ReportAPI_Task27`.
4. The report Lambda stores item records in DynamoDB. If an image is supplied as base64, it uploads it to the private image bucket.
5. The S3 object-created event for the `items/` prefix triggers `ImageAnalysis_Task27`.
6. ImageAnalysis calls Amazon Rekognition `DetectLabels` and `DetectText`, then stores the results in DynamoDB.
7. The browser calls `POST /match`; API Gateway invokes `MatchingEngine_Task27`.
8. MatchingEngine compares the source record with opposite-type reports and stores/returns possible matches.

## API routes

| Method | Route | Lambda | Purpose |
|---|---|---|---|
| POST | `/report` | ReportAPI_Task27 | Create lost/found report |
| GET | `/items` | ReportAPI_Task27 | List reports |
| GET | `/item?itemId=...` | ReportAPI_Task27 | Retrieve one report |
| POST | `/match` | MatchingEngine_Task27 | Find possible matches |

## Security notes

- Keep the image bucket private.
- The ReportAPI Lambda generates short-lived presigned URLs for image display.
- Do not commit AWS access keys, secret keys, passwords, or other credentials.
- The sample frontend uses the project's API Gateway invoke URL. Replace it if the API is redeployed with a different ID or stage.
- The current sample uses permissive CORS headers for a student demonstration. For production, restrict allowed origins to the deployed website origin and consider authentication and authorization.

## Matching limitations

The included matching function uses a simple rule-based score based on text overlap, exact location match, shared Rekognition labels, and shared detected text. It is not a trained machine-learning model and does not perform pixel-by-pixel image similarity.
