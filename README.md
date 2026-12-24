# Campus Lost & Found Portal

An AWS-based serverless web application that helps students report lost or found belongings, browse reports, analyze uploaded photographs, and discover possible matches.

## Project features

- Submit lost and found item reports.
- Browse and filter reported items.
- Upload an optional JPG, PNG, or WebP photograph.
- Store item images in a private Amazon S3 bucket.
- Generate temporary presigned URLs for image viewing.
- Analyze uploaded images with Amazon Rekognition.
- Detect object labels and readable text.
- Find possible matches between lost and found reports.
- Store reports, AI analysis and matching results in Amazon DynamoDB.

## Technology stack

- Frontend: HTML, CSS, JavaScript
- Hosting and object storage: Amazon S3
- Backend compute: AWS Lambda (Python 3.12)
- API: Amazon API Gateway REST API
- Database: Amazon DynamoDB
- Image analysis: Amazon Rekognition

## Architecture

See [`documentation/architecture.md`](documentation/architecture.md) for the architecture and request flow.

## Repository structure

```text
campus-lost-found-portal/
├── frontend/
│   └── index.html
├── lambda/
│   ├── ReportAPI_Task27/
│   │   └── lambda_function.py
│   ├── ImageAnalysis_Task27/
│   │   └── lambda_function.py
│   └── MatchingEngine_Task27/
│       └── lambda_function.py
├── documentation/
│   └── architecture.md
├── screenshots/
│   └── README.md
└── README.md
```

## AWS configuration

The project was configured in AWS Region `ap-southeast-2` (Asia Pacific – Sydney).

| Resource | Configured name |
|---|---|
| Website S3 bucket | `campus-lost-found-portal-2027` |
| Private image S3 bucket | `campus-lost-found-images-2027` |
| DynamoDB table | `LostFound_Items` |
| Report Lambda | `ReportAPI_Task27` |
| Image analysis Lambda | `ImageAnalysis_Task27` |
| Matching Lambda | `MatchingEngine_Task27` |
| API Gateway REST API | `SCDLLostFoundAPI_Task27` |

## API endpoints

Base URL:

```text
https://jj4coeve34.execute-api.ap-southeast-2.amazonaws.com/dev
```

| Method | Endpoint | Description |
|---|---|---|
| POST | `/report` | Create a lost/found report |
| GET | `/items` | Retrieve reports |
| GET | `/item?itemId=ITEM_ID` | Retrieve one report |
| POST | `/match` | Find possible matches |

Example matching request:

```json
{
  "itemId": "YOUR_ITEM_ID"
}
```

## Lambda environment variables

Configure these in each Lambda function's **Configuration → Environment variables**.

**ReportAPI_Task27**
- `TABLE_NAME=LostFound_Items`
- `BUCKET_NAME=campus-lost-found-images-2027`

**ImageAnalysis_Task27**
- `TABLE_NAME=LostFound_Items`

**MatchingEngine_Task27**
- `TABLE_NAME=LostFound_Items`

The Lambda execution role must have only the permissions needed for DynamoDB, S3 and Rekognition operations.

## Deployment notes

This repository contains the application source files. It does not automatically deploy AWS resources.

1. Upload `frontend/index.html` to the website S3 bucket.
2. Copy each Lambda source file into the corresponding Lambda function in the AWS Console and deploy it.
3. Confirm the API Gateway routes are integrated with the correct Lambda functions and deployed to the `dev` stage.
4. Confirm the private image bucket has an S3 object-created notification for the `items/` prefix targeting `ImageAnalysis_Task27`.
5. Confirm the required IAM permissions and Lambda environment variables are configured.

## Matching approach and limitations

The included Matching Engine uses a transparent rule-based score based on text overlap, location match, shared AI labels, and shared detected text. It is not a trained machine-learning model and does not compare image pixels directly. Results should be treated as possible matches for human review.

## Security

- Never publish AWS access keys, secret keys, passwords, or credentials.
- Keep the image bucket private.
- Do not commit real student contact details or private records.
- The API URL is a public endpoint identifier, not an AWS secret. Consider adding authentication, rate limiting, and stricter CORS before production use.

## Future enhancements

- Student authentication and authorization.
- Email/SMS notifications.
- More advanced image embeddings and visual similarity.
- Administrative dashboard and report moderation.
- Support for multiple campuses.

## Screenshots

Add project screenshots to the `screenshots/` folder. See `screenshots/README.md` for the suggested list.

## Author

**Anmol Gajbhiye**
