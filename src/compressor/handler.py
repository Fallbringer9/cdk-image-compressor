import os
import io
import json
import base64
import boto3
from datetime import datetime, timezone
from PIL import Image

s3 = boto3.client("s3")

BUCKET = os.environ.get("BUCKET_NAME")
PREFIX = os.environ.get("OUTPUT_PREFIX", "compressed/")

def _resp(status, obj):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(obj),
    }

def handler(event, context):
    try:
        # 1) Body brut (API Gateway → Lambda)
        if "body" not in event:
            return _resp(400, {"error": "Missing body"})

        raw = event["body"]
        if event.get("isBase64Encoded"):  # si API GW a encodé le body en base64
            raw = base64.b64decode(raw).decode("utf-8")

        # 2) JSON attendu: {"filename": "...", "content": "<base64>"}
        data = json.loads(raw)
        filename = data.get("filename")
        content_b64 = data.get("content")

        if not filename or not content_b64:
            return _resp(400, {"error": "filename and content (base64) are required"})
        if "/" in filename:
            return _resp(400, {"error": "filename must not contain '/'"})

        # 3) Décodage base64
        try:
            img_bytes = base64.b64decode(content_b64)
        except Exception:
            return _resp(400, {"error": "content must be valid base64"})

        original_size = len(img_bytes)

        # 4) Ouvrir l'image et compresser
        try:
            with Image.open(io.BytesIO(img_bytes)) as im:
                original_format = (im.format or "").upper()
                out = io.BytesIO()

                if original_format in ("JPEG", "JPG"):
                    im = im.convert("RGB")
                    im.save(out, format="JPEG", quality=70, optimize=True)
                    content_type = "image/jpeg"

                elif original_format == "PNG":
                    # On reste en PNG mais optimisé (perte faible, ratio modéré)
                    im.save(out, format="PNG", optimize=True)
                    content_type = "image/png"

                else:
                    # Fallback: encoder en WEBP pour un bon ratio par défaut
                    im = im.convert("RGB")
                    im.save(out, format="WEBP", quality=75, method=6)
                    content_type = "image/webp"
                    # Option: renommer l'extension si besoin (pas fait ici)

                out_bytes = out.getvalue()
                compressed_size = len(out_bytes)
        except Exception as e:
            return _resp(400, {"error": f"invalid image or unsupported format: {str(e)}"})

        # 5) Clé S3 de sortie
        key = f"{PREFIX}{filename}"

        # 6) Upload S3
        s3.put_object(
            Bucket=BUCKET,
            Key=key,
            Body=out_bytes,
            ContentType=content_type,
            Metadata={
                "original_size": str(original_size),
                "compressed_size": str(compressed_size),
                "original_format": original_format,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )

        # 7) Réponse
        ratio = 0.0
        if original_size > 0:
            ratio = round(1 - (compressed_size / original_size), 3)

        return _resp(201, {
            "message": "compressed",
            "bucket": BUCKET,
            "key": key,
            "original_size": original_size,
            "compressed_size": compressed_size,
            "ratio": ratio,
            "format": content_type
        })

    except json.JSONDecodeError:
        return _resp(400, {"error": "invalid JSON"})
    except Exception as e:
        # Log minimal côté CloudWatch
        return _resp(500, {"error": str(e)})