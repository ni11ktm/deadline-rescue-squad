#!/usr/bin/env bash
# Quick cURL demo script for judges / live demo
# Usage:  BASE_URL=http://localhost:8000 bash curl_demo.sh
#         BASE_URL=https://YOUR-SERVICE.a.run.app bash curl_demo.sh

BASE_URL="${BASE_URL:-http://localhost:8000}"
echo "=== Deadline Rescue Squad — API Demo ==="
echo "Base URL: $BASE_URL"
echo ""

# ── 1. Health check ───────────────────────────────────────────────────────────
echo "--- [1] Health check ---"
curl -s "$BASE_URL/health" | python3 -m json.tool
echo ""

# ── 2. Register user ──────────────────────────────────────────────────────────
echo "--- [2] Register demo user ---"
REGISTER_RESP=$(curl -s -X POST "$BASE_URL/users/register" \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","name":"Alex Demo"}')
echo "$REGISTER_RESP" | python3 -m json.tool
USER_ID=$(echo "$REGISTER_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])" 2>/dev/null)
echo "User ID: $USER_ID"
echo ""

# ── 3. Ingest tasks ───────────────────────────────────────────────────────────
echo "--- [3] Ingest tasks ---"
curl -s -X POST "$BASE_URL/tasks/ingest" \
  -H "Content-Type: application/json" \
  -d "{
    \"user_id\": \"$USER_ID\",
    \"tasks\": [
      {\"title\":\"Submit CS501 Assignment 3\",\"priority\":1,\"estimated_hours\":6,\"due_date\":\"2024-04-12T23:59:00\",\"tags\":[\"assignment\"]},
      {\"title\":\"Prepare MATH301 exam notes\",\"priority\":1,\"estimated_hours\":8,\"due_date\":\"2024-04-14T09:00:00\",\"tags\":[\"exam\"]},
      {\"title\":\"Project milestone slides\",\"priority\":2,\"estimated_hours\":3,\"due_date\":\"2024-04-10T14:00:00\",\"tags\":[\"presentation\"]}
    ]
  }" | python3 -m json.tool
echo ""

# ── 4. Sync calendar (mock) ──────────────────────────────────────────────────
echo "--- [4] Sync calendar ---"
curl -s -X POST "$BASE_URL/sync/calendar" \
  -H "Content-Type: application/json" \
  -d "{\"user_id\":\"$USER_ID\"}" | python3 -m json.tool
echo ""

# ── 5. Run rescue plan (KEY DEMO STEP) ───────────────────────────────────────
echo "--- [5] Generate Rescue Plan (multi-agent workflow) ---"
curl -s -X POST "$BASE_URL/workflow/rescue-plan" \
  -H "Content-Type: application/json" \
  -d "{
    \"user_id\": \"$USER_ID\",
    \"user_message\": \"I have two assignments due this week, one project meeting, and exam prep. I am completely overloaded. Help me recover my week.\",
    \"include_calendar\": true,
    \"include_gmail\": true,
    \"include_drive\": false
  }" | python3 -m json.tool
echo ""

# ── 6. Retrieve latest plan ───────────────────────────────────────────────────
echo "--- [6] Retrieve latest plan ---"
curl -s "$BASE_URL/plans/$USER_ID/latest" | python3 -m json.tool
echo ""

echo "=== Demo complete ==="
