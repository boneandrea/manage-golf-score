"""Copy HDCP members into the user collection."""

import sys
from datetime import datetime, timezone
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import database
from users import MAX_SAFE_INTEGER


def migrate_members():
    with database().connect_db() as client:
        db = client["score"]
        users = db["user"]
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

    print(f"登録: {registered}件 / 登録済み: {existing}件")


if __name__ == "__main__":
    migrate_members()
