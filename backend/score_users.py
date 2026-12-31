import re


def score_name_key(name):
    if not isinstance(name, str):
        return ""
    return name.strip().replace(" ", "").replace("\u3000", "")


def user_names_by_id(db):
    return {str(user["_id"]): user["name"] for user in db["user"].find({}, {"name": 1})}


def user_ids_by_name(names):
    return {score_name_key(name): user_id for user_id, name in names.items()}


def add_score_display_names(game, names):
    for player in game.get("scores") or []:
        user_id = player.get("user_id")
        if user_id in names:
            player["name"] = names[user_id]


def game_uses_user(games, user):
    user_id = str(user["_id"])
    references = [{"scores.user_id": user_id}, {"dinner": user_id}]
    legacy_name = score_name_key(user["name"])
    if legacy_name:
        name_pattern = "[ \u3000]*".join(map(re.escape, legacy_name))
        references.append({
            "scores": {
                "$elemMatch": {
                    "user_id": {"$in": [None, ""]},
                    "name": {"$regex": rf"^[\s　]*{name_pattern}[\s　]*$"},
                }
            }
        })
    return games.find_one({"$or": references}, {"_id": 1}) is not None


def link_players(players, names):
    if not isinstance(players, list):
        raise ValueError("スコアを指定してください。")

    ids_by_name = user_ids_by_name(names)
    for index, player in enumerate(players, start=1):
        if not isinstance(player, dict):
            raise ValueError(f"{index}行目のスコア形式が正しくありません。")
        user_id = player.get("user_id") or ids_by_name.get(score_name_key(player.get("name")))
        if not isinstance(user_id, str) or user_id not in names:
            raise ValueError(f"{index}行目のユーザを選択してください。")
        player["user_id"] = user_id
        player.pop("name", None)


def link_game_users(game, names):
    players = game.get("scores")
    link_players(players, names)
    if "dinner" not in game:
        return

    dinner = game["dinner"]
    if not isinstance(dinner, list) or any(
        not isinstance(user_id, str) or user_id not in names for user_id in dinner
    ):
        raise ValueError("飲み会参加者は登録済みのユーザから選択してください。")
    game["dinner"] = list(dict.fromkeys(dinner))
    for player in players:
        player.pop("dinner", None)
