"""Run python -m app.review.assets once when provisioning a review worker."""
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

DIRECTORY = Path(__file__).resolve().parent / ".review-assets"
SCRIPTS = {
    "react.js": "https://cdn.jsdelivr.net/npm/react@18.3.1/umd/react.development.js",
    "react-dom.js": "https://cdn.jsdelivr.net/npm/react-dom@18.3.1/umd/react-dom.development.js",
    "babel.js": "https://cdn.jsdelivr.net/npm/@babel/standalone@7.26.10/babel.min.js",
    "tailwind.js": "https://cdn.jsdelivr.net/npm/unpack-tailwindcss-3.4.17@3.4.17/dist/tailwindcss-3.4.17.js",
}

DIGESTS = {
    "react.js": "28348fef6cb0ed8b2ceeb22deaf824428fd13875d84c73d38f77dd216fc24e7f",
    "react-dom.js": "f9044a5e9c39db8bb1a204dff924e526ec0a621e695bb69de1035811be8709e4",
    "babel.js": "7acf405141ca9e611b6d40aeef52071432d5f387cf906fc3556fb9f0b1a28601",
    "tailwind.js": "176e894661aa9cdc9a5cba6c720044cbbf7b8bd80d1c9a142a7c24b1b6c50d15",
}


def install():
    DIRECTORY.mkdir(exist_ok=True)
    for name, url in SCRIPTS.items():
        target = DIRECTORY / name
        if target.exists() and sha256(target.read_bytes()).hexdigest() == DIGESTS[name]:
            continue
        with urlopen(url, timeout=90) as response:
            bundle = response.read()
        if sha256(bundle).hexdigest() != DIGESTS[name]:
            raise ValueError(f"Unexpected digest for {name}")
        with NamedTemporaryFile(dir=DIRECTORY, delete=False) as out:
            out.write(bundle)
        Path(out.name).replace(DIRECTORY / name)


if __name__ == "__main__":
    install()
