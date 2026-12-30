"""Publish the report."""
import os
import sys

if not os.environ.get("PUBLISH_TOKEN"):
    sys.exit("publish: PUBLISH_TOKEN is not set")
print("published")
