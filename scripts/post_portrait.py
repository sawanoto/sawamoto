"""Prepare gallery JPEGs locally. Only --publish contacts the configured Worker."""
import argparse
import http.client
import io
import json
import os
import re
import sys
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageOps


def prepare(path):
    if path.stat().st_size > 40_000_000:
        raise ValueError("入力画像は40MBまでです")
    with Image.open(path, formats=["JPEG", "PNG", "WEBP"]) as image:
        if image.width * image.height > 40_000_000 or getattr(image, "is_animated", False):
            raise ValueError("4000万画素以下の静止画を選んでください")
        image = ImageOps.exif_transpose(image)
        image.thumbnail((1920, 1920), Image.Resampling.LANCZOS)
        rgba = image.convert("RGBA")
        clean = Image.new("RGB", image.size, "white")
        clean.paste(rgba, mask=rgba.getchannel("A"))
        for quality in (88, 78, 65, 50):
            out = io.BytesIO()
            clean.save(out, "JPEG", quality=quality)
            if out.tell() <= 1_500_000:
                return out.getvalue()
    raise ValueError("画像を縮小してください")


def encode(args):
    boundary = uuid.uuid4().hex
    body = bytearray()
    for key in ("category", "date", "comment", "source", "drawing", "reference"):
        value = getattr(args, key)
        if value is None:
            continue
        header = f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"'
        if isinstance(value, Path):
            header += f'; filename="{key}.jpg"\r\nContent-Type: image/jpeg'
            content = prepare(value)
        else:
            content = value.encode()
        body.extend((header + "\r\n\r\n").encode() + content + b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode())
    return bytes(body), "multipart/form-data; boundary=" + boundary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--category", default="portrait", choices=["portrait"])
    for field in ("date", "comment", "source"):
        parser.add_argument("--" + field)
    parser.add_argument("--id", type=uuid.UUID, default=uuid.uuid4())
    parser.add_argument("--publish", action="store_true", help="画像と入力情報を一般公開します")
    args = parser.parse_args()
    if args.id.version != 4:
        parser.error("UUID v4 が必要です")
    body, mime = encode(args)
    print(f"ID {args.id} / {len(body)} bytes", flush=True)
    if not args.publish:
        print("画像変換のみ。送信していません。")
        return
    origin = urlsplit(os.environ["GALLERY_ORIGIN"])
    if (origin.scheme != "https" or not re.fullmatch(r"[A-Za-z0-9.-]+", origin.netloc)
            or origin.path not in ("", "/") or origin.query or origin.fragment):
        raise ValueError("投稿用のHTTPSオリジンを設定してください")
    headers = {"Content-Type": mime, "Idempotency-Key": str(args.id),
               "CF-Access-Client-Id": os.environ["CF_ACCESS_CLIENT_ID"],
               "CF-Access-Client-Secret": os.environ["CF_ACCESS_CLIENT_SECRET"]}
    # No redirects: Access login pages and other hosts must never receive credentials.
    conn = http.client.HTTPSConnection(origin.netloc, timeout=60)
    try:
        conn.request("POST", "/api/v1/submissions", body, headers)
        response = conn.getresponse()
        if response.status != 201 or response.headers.get_content_type() != "application/json":
            sys.exit(f"HTTP {response.status}。投稿結果を一覧で確認してください。")
        result = json.loads(response.read(4096))
        if result.get("id") != str(args.id) or not isinstance(result.get("number"), int):
            sys.exit("応答を確認できません。投稿一覧を確認してください。")
        print(f'登録しました。No. {result["number"]}')
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, http.client.HTTPException, Image.DecompressionBombError):
        sys.exit("画像、接続設定、通信状態を確認してください。再送時は同じ --id を指定してください。")
