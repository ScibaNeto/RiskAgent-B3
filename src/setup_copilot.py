"""Instala o motor de inferência e os pesos fixados do Copilot local para Windows x64."""
import hashlib
import os
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / ".copilot"
ENGINE = "https://github.com/ggml-org/llama.cpp/releases/download/b6000/llama-b6000-bin-win-cpu-x64.zip"
MODEL = (
    "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/"
    "9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf"
)


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download(url, name, digest):
    path = ROOT / name
    if path.is_file() and checksum(path) == digest:
        return path
    with tempfile.TemporaryDirectory(dir=ROOT) as staging:
        partial = Path(staging) / name
        with urlopen(url, timeout=120) as response, partial.open("wb") as output:
            shutil.copyfileobj(response, output)
        if checksum(partial) != digest:
            raise ValueError("Download incompleto ou hash divergente: " + name)
        os.replace(partial, path)
    return path


def install():
    ROOT.mkdir(exist_ok=True)
    archive = download(ENGINE, "engine.zip", "b32ae2698268562f951c983cac8333607b9d5b546de17fd800a02fbc58b06b6d")
    with ZipFile(archive) as package, tempfile.TemporaryDirectory(dir=ROOT) as staging:
        for entry in package.infolist():
            name = Path(entry.filename)
            if name.name == "llama-cli.exe" or name.suffix.lower() == ".dll":
                partial = Path(staging) / name.name
                with package.open(entry) as source, partial.open("wb") as target:
                    shutil.copyfileobj(source, target)
                os.replace(partial, ROOT / name.name)
    download(MODEL, "model.gguf", "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db")
    print("Modelo e motor verificados.")


if __name__ == "__main__":
    install()
