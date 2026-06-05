#!/bin/bash

PROJECT_ID="brave-night-495615-s8"
REGION="us-central1"

echo "Building and Deploying API to Cloud Run..."
cp Dockerfile.api Dockerfile
gcloud builds submit --tag gcr.io/$PROJECT_ID/resume-api .
gcloud run deploy resume-api \
  --image gcr.io/$PROJECT_ID/resume-api \
  --platform managed \
  --region $REGION \
  --allow-unauthenticated \
  --port 18510 \
  --set-env-vars MONGO_URI="mongodb+srv://hansika:hansika123@cluster0.v3mgar3.mongodb.net/?appName=Cluster0",MLABS_API_KEY="sk-98f97395b5622d0f7b9842ddda76a7929567dcd84fafa44e263b8507d3a95390",MLABS_BASE_URL="https://mlabs.machint.com/8100/v1",MLABS_MODEL="gemma4-awq"

API_URL=$(gcloud run services describe resume-api --platform managed --region $REGION --format 'value(status.url)')
echo "API deployed at: $API_URL"

echo "Building and Deploying UI to Cloud Run..."
cp Dockerfile.ui Dockerfile
gcloud builds submit --tag gcr.io/$PROJECT_ID/resume-ui .
rm Dockerfile
gcloud run deploy resume-ui \
  --image gcr.io/$PROJECT_ID/resume-ui \
  --platform managed \
  --region $REGION \
  --allow-unauthenticated \
  --port 18501 \
  --set-env-vars API_URL="$API_URL"

UI_URL=$(gcloud run services describe resume-ui --platform managed --region $REGION --format 'value(status.url)')
echo "UI deployed at: $UI_URL"
