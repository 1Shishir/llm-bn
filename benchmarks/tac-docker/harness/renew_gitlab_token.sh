#!/bin/bash
# Extends the expiry of GitLab's "root-token" (used by every GitLab grader).
# The token was baked into the image with a 365-day expiry and is expired; every
# GitLab reset recreates the container from that image, so this must run after each reset.
for i in $(seq 1 30); do
docker inspect gitlab >/dev/null 2>&1 || { echo "no gitlab container, skipping"; exit 0; }
  out=$(docker exec gitlab gitlab-rails runner \
    "t=PersonalAccessToken.find_by(name: 'root-token'); t.update_columns(expires_at: Date.today + 10.years); puts t.reload.expires_at" 2>/dev/null) \
    && { echo "root-token renewed until $(echo "$out" | tail -1)"; exit 0; }
  sleep 10
done
echo "could not renew root-token" >&2
exit 1
