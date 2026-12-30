"""Copy HDCP members into the user collection."""

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
from pymongo import MongoClient
from users import MAX_SAFE_INTEGER


def migrate_members(uri, *, dry_run=False):
    with MongoClient(uri) as client:
        db = client["score"]
        users = db["user"]
        if dry_run:
            known_names = set(users.distinct("name"))
        else:
            users.create_index("name", unique=True)

        now = datetime.now(timezone.utc)
        registered = 0
        existing = 0
        members = db["members"].find({}, {"name": 1, "hdcp": 1}).sort("_id", 1)
        with members:
            for member in members:
                name_value = member["name"]
                name = name_value.strip().replace(" ", "").replace("\u3000", "")
                if not name:
                    raise ValueError(f"HDCP member {member['_id']} has no name")

                hdcp_value = member["hdcp"]
                if isinstance(hdcp_value, bool) or not isinstance(hdcp_value, (int, float, str)):
                    raise ValueError(f"HDCP member {member['_id']} has an invalid HDCP")
                hdcp = int(hdcp_value)
                if abs(hdcp) > MAX_SAFE_INTEGER or (
                    isinstance(hdcp_value, float) and hdcp != hdcp_value
                ):
                    raise ValueError(f"HDCP member {member['_id']} has an invalid HDCP")

                if dry_run:
                    if name in known_names:
                        existing += 1
                    else:
                        known_names.add(name)
                        registered += 1
                    continue

                result = users.update_one(
                    {"name": name},
                    {
                        "$setOnInsert": {
                            "hdcp": hdcp,
                            "created_at": now,
                            "updated_at": now,
                        }
                    },
                    upsert=True,
                )
                if result.upserted_id is None:
                    existing += 1
                else:
                    registered += 1

    label = "登録予定" if dry_run else "登録"
    print(f"{label}: {registered}件 / 登録済み: {existing}件")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--staging", action="store_true", help="STAGING_MONGODB_URI を使用")
    target.add_argument("--production", action="store_true", help="PROD_MONGODB_URI を使用")
    parser.add_argument("--dry-run", action="store_true", help="書き込まずに件数を確認")
    args = parser.parse_args()
    load_dotenv()
    key = "STAGING_MONGODB_URI" if args.staging else "PROD_MONGODB_URI"
    uri = os.getenv(key, "").strip()
    if not uri.startswith(("mongodb://", "mongodb+srv://")):
        parser.error(f"{key} に MongoDB URI を設定してください。")
    if args.staging and uri == os.getenv("PROD_MONGODB_URI", "").strip():
        parser.error("staging と本番の接続先が同じです。")
    if args.production and not args.dry_run:
        if input("本番の score.user に書き込みます。続行するには production と入力: ") != "production":
            sys.exit("中止しました。")
    migrate_members(uri, dry_run=args.dry_run)
