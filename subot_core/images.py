"""Keep only HTTPS preview links hosted by the marketplaces."""

from urllib.parse import urlsplit

SUBITO_CDN = "images.sbito.it"
IMAGE_HOSTS = (SUBITO_CDN, "subito.it", "vinted.net", "vinted.com", "vinted.it", "wallapop.com", "wallapopcdn.com")


def allowed_url(value, hosts=IMAGE_HOSTS):
    if not isinstance(value, str) or any(c in value for c in "\\\r\n\t "):
        return False
    try:
        parts = urlsplit(value)
        return (parts.scheme == "https" and parts.username is None
                and parts.port in (None, 443) and bool(parts.hostname)
                and any(parts.hostname == h or parts.hostname.endswith("." + h) for h in hosts))
    except ValueError:
        return False


def image_fields(item):
    for key in ("photo", "images", "photos", "image", "image_url"):
        image = item.get(key)
        if isinstance(image, list):
            image = image[0] if image else None
        if isinstance(image, dict):
            base = image.get("cdnBaseUrl")
            if allowed_url(base, (SUBITO_CDN,)):
                parts = urlsplit(base)
                return {"image_url": parts._replace(query="rule=vertical-mini-card-2x-auto", fragment="").geturl()}
            urls = image.get("urls") or image
            if not isinstance(urls, dict):
                continue
            for field in ("medium", "small", "default", "url", "big", "large", "original"):
                if allowed_url(urls.get(field)):
                    return {"image_url": urls[field]}
        elif allowed_url(image):
            return {"image_url": image}
    return {}
