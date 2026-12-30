"""Link historical score rows to User IDs. Use --backup to apply the changes."""

import argparse
import os
import sys
from pathlib import Path

from bson.json_util import CANONICAL_JSON_OPTIONS, dumps

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import database
from score_users import score_name_key, user_ids_by_name, user_names_by_id


def migrate(backup):
    with database().connect_db() as client:
        db = client["score"]
        users = user_ids_by_name(user_names_by_id(db))
        scores = db["score"]
        updates = []
        linked = 0
        unmatched = 0

        for game in scores.find({"scores.name": {"$exists": True}}, {"scores": 1}):
            before = game["scores"]
            after = []
            for player in before:
                if "name" in player and not player.get("user_id"):
                    user_id = users.get(score_name_key(player["name"]))
                    if user_id:
                        player = {**player, "user_id": user_id}
                        del player["name"]
                        linked += 1
                    else:
                        unmatched += 1
                after.append(player)
            if after != before:
                updates.append((game["_id"], before, after))

        print(f"紐づけ対象: {linked}行 / 未照合: {unmatched}行")
        if backup is None or not updates:
            return

        # Save the original arrays before touching any score documents.
        with open(
            backup,
            "x",
            encoding="utf-8",
            opener=lambda path, flags: os.open(path, flags, 0o600),
        ) as output:
            for game_id, before, _ in updates:
                output.write(dumps({"_id": game_id, "scores": before}, json_options=CANONICAL_JSON_OPTIONS))
                output.write("\n")

        updated = 0
        for game_id, before, after in updates:
            result = scores.update_one({"_id": game_id, "scores": before}, {"$set": {"scores": after}})
            updated += result.modified_count
        print(f"更新: {updated}試合 / 同時変更でスキップ: {len(updates) - updated}試合")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup", type=Path, help="Write original scores here and apply the migration")
    migrate(parser.parse_args().backup)
