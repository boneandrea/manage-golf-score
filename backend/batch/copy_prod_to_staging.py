"""Copy the production MongoDB score database to the staging score database."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit

from pymongo import MongoClient
from pymongo.errors import CollectionInvalid, PyMongoError


SOURCE_DB = "score"
TARGET_DB = "score"
LOCK_COLLECTION = "__staging_copy_lock"


def write_config(path, uri):
    # JSON is valid YAML. A private file keeps the URI out of the command line.
    path.touch(mode=0o600, exist_ok=False)
    path.write_text(json.dumps({"uri": uri}), encoding="utf-8")


def collection_ids(database):
    return {
        uuid
        for collection in database.list_collections()
        if (uuid := collection.get("info", {}).get("uuid")) is not None
    }


def verify_separate_databases(source, staging):
    source_process = source.client.admin.command("hello").get("topologyVersion", {}).get("processId")
    staging_process = staging.client.admin.command("hello").get("topologyVersion", {}).get("processId")
    if source_process is not None and source_process == staging_process:
        raise RuntimeError("本番とステージングが同じMongoDBサーバーを指しています。")

    source_ids = collection_ids(source)
    if not source_ids:
        raise RuntimeError(f"コピー元の {SOURCE_DB} にUUIDを確認できるコレクションがありません。")
    if source_ids & collection_ids(staging):
        raise RuntimeError("本番とステージングに同じコレクションUUIDがあるため中止しました。")


def staging_collections(staging):
    return [
        name
        for name in staging.list_collection_names()
        if name != LOCK_COLLECTION and not name.startswith("system.")
    ]


def copy_database(production_uri, staging_uri, *, replace=False):
    if production_uri == staging_uri:
        raise RuntimeError("本番とステージングに異なるMongoDB接続先を指定してください。")
    if urlsplit(staging_uri).path not in ("", "/"):
        raise RuntimeError("STAGING_MONGODB_URI のパスは空にしてください。認証DBは authSource で指定できます。")

    for tool in ("mongodump", "mongorestore"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"{tool} が見つかりません。")

    connection_options = {"serverSelectionTimeoutMS": 5000, "readPreference": "primary"}
    with (
        MongoClient(production_uri, **connection_options) as source_client,
        MongoClient(staging_uri, **connection_options) as staging_client,
    ):
        source = source_client[SOURCE_DB]
        staging = staging_client[TARGET_DB]
        verify_separate_databases(source, staging)
        if not replace and staging_collections(staging):
            raise RuntimeError("ステージングに既存データがあります。入れ替える場合は --replace を指定してください。")

        try:
            staging.create_collection(LOCK_COLLECTION)
        except CollectionInvalid:
            raise RuntimeError("別のコピー処理が実行中です。") from None

        try:
            with tempfile.TemporaryDirectory(prefix="golf-staging-copy-") as tmp:
                source_config = Path(tmp) / "source.yml"
                target_config = Path(tmp) / "target.yml"
                archive = Path(tmp) / "score.archive.gz"
                write_config(source_config, production_uri)
                write_config(target_config, staging_uri)

                subprocess.run(
                    ["mongodump", f"--config={source_config}", f"--db={SOURCE_DB}",
                     f"--archive={archive}", "--gzip"],
                    check=True,
                )

                verify_separate_databases(source, staging)
                existing = staging_collections(staging)
                if existing and not replace:
                    raise RuntimeError("ステージングに既存データがあるため中止しました。")
                for collection in existing:
                    staging.drop_collection(collection)

                subprocess.run(
                    ["mongorestore", f"--config={target_config}", f"--archive={archive}", "--gzip",
                     f"--nsInclude={SOURCE_DB}.*", f"--nsExclude={SOURCE_DB}.{LOCK_COLLECTION}",
                     "--stopOnError"],
                    check=True,
                )
        finally:
            staging.drop_collection(LOCK_COLLECTION)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Set PROD_MONGODB_URI (read-only) and STAGING_MONGODB_URI before running.",
    )
    parser.add_argument("--replace", action="store_true", help="ステージング score の既存コレクションとビューを破棄する")
    args = parser.parse_args()
    production_uri = os.environ.get("PROD_MONGODB_URI")
    staging_uri = os.environ.get("STAGING_MONGODB_URI")
    if not production_uri or not staging_uri:
        parser.error("PROD_MONGODB_URI と STAGING_MONGODB_URI を設定してください。")

    try:
        copy_database(production_uri, staging_uri, replace=args.replace)
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"{error.cmd[0]} に失敗しました。終了コード {error.returncode}\n")
    except (RuntimeError, OSError, PyMongoError) as error:
        parser.exit(1, f"{error}\n")
    print(f"ステージングの {TARGET_DB} へのコピーが完了しました。")


if __name__ == "__main__":
    main()
