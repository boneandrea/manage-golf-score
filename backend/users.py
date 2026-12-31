import os
from datetime import datetime, timezone

from bson.objectid import ObjectId
from flask import Blueprint, jsonify, request
from flask_cors import CORS
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from database import database
from score_users import game_uses_user


module_users = Blueprint("users", __name__, url_prefix="/api/users")
frontend_origins = ["http://localhost:8003", "http://localhost:3000"]
if os.getenv("FRONTEND_URL"):
    frontend_origins.append(os.environ["FRONTEND_URL"].rstrip("/"))
CORS(module_users, origins=frontend_origins, methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])

MAX_SAFE_INTEGER = 2**53 - 1
DUPLICATE_NAME_MESSAGE = "この名前のユーザはすでに登録されています。"


def timestamp(value):
    return value.replace(tzinfo=timezone.utc).isoformat(timespec="milliseconds")


def serialize_user(user):
    return {
        "id": str(user["_id"]),
        "name": user["name"],
        "hdcp": user["hdcp"],
        "withdrawn": user.get("withdrawn") is True,
        "created_at": timestamp(user["created_at"]),
        "updated_at": timestamp(user["updated_at"]),
    }


def read_user_payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return None, "ユーザ情報を JSON で指定してください。"

    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        return None, "名前を入力してください。"
    name = name.strip()
    if " " in name or "\u3000" in name:
        return None, "名前の途中に半角・全角スペースは使えません。"

    hdcp = payload.get("hdcp")
    if type(hdcp) is not int or abs(hdcp) > MAX_SAFE_INTEGER:
        return None, "HDCP は整数で入力してください。"

    values = {"name": name, "hdcp": hdcp}
    if "withdrawn" in payload:
        withdrawn = payload["withdrawn"]
        if not isinstance(withdrawn, bool):
            return None, "退会フラグには true または false を指定してください。"
        values["withdrawn"] = withdrawn

    return values, None


@module_users.route("", methods=["GET"])
def list_users():
    with database().connect_db() as client:
        db = client["score"]
        if not db.list_collection_names(filter={"name": "user"}):
            db.command("create", "user")
        users = db["user"].find().sort("_id", -1)
        return jsonify([serialize_user(user) for user in users])


@module_users.route("", methods=["POST"])
def create_user():
    values, error = read_user_payload()
    if error:
        return jsonify(error=error), 400

    now = datetime.now(timezone.utc)
    values.setdefault("withdrawn", False)
    user = {"_id": ObjectId(), **values, "created_at": now, "updated_at": now}
    with database().connect_db() as client:
        users = client["score"]["user"]
        try:
            users.create_index("name", unique=True)
            users.insert_one(user)
        except DuplicateKeyError:
            return jsonify(error=DUPLICATE_NAME_MESSAGE), 409
    return jsonify(serialize_user(user)), 201


@module_users.route("/<user_id>", methods=["GET", "PUT", "DELETE"])
def user_detail(user_id):
    if not ObjectId.is_valid(user_id):
        return jsonify(error="ユーザ ID が不正です。"), 400

    criteria = {"_id": ObjectId(user_id)}
    if request.method == "PUT":
        values, error = read_user_payload()
        if error:
            return jsonify(error=error), 400
        values["updated_at"] = datetime.now(timezone.utc)

    with database().connect_db() as client:
        db = client["score"]
        users = db["user"]
        if request.method == "DELETE":
            user = users.find_one(criteria, {"name": 1})
            if user is None:
                return jsonify(error="ユーザが見つかりません。"), 404
            if game_uses_user(db["score"], user):
                return jsonify(error="スコアまたは飲み会に紐づいているユーザは削除できません。"), 409
            if users.delete_one(criteria).deleted_count:
                return "", 204
            return jsonify(error="ユーザが見つかりません。"), 404
        if request.method == "PUT":
            try:
                users.create_index("name", unique=True)
                user = users.find_one_and_update(criteria, {"$set": values}, return_document=ReturnDocument.AFTER)
            except DuplicateKeyError:
                return jsonify(error=DUPLICATE_NAME_MESSAGE), 409
        else:
            user = users.find_one(criteria)

    if user is None:
        return jsonify(error="ユーザが見つかりません。"), 404
    return jsonify(serialize_user(user))
