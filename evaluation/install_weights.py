"""공개 가중치 v1.0.0을 ChessCoach 데이터 폴더에 설치하고 크기와 해시를 기록해요.

zip은 컨테이너의 임시 폴더에 받아서 컨테이너와 함께 사라지게 해요.
"""
import hashlib
import pathlib
import tempfile
import urllib.request
import zipfile

URL = "https://github.com/chrisbutner/ChessCoachData/releases/download/v1.0.0/Data.zip"
DATA = pathlib.Path.home() / ".local/share/ChessCoach"
RECORD = pathlib.Path("results/weights.txt")


def main():
    with tempfile.TemporaryDirectory() as temporary:
        path = pathlib.Path(temporary) / "Data.zip"
        urllib.request.urlretrieve(URL, path)
        digest = hashlib.sha256()
        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(1 << 20), b""):
                digest.update(chunk)
        record = f"url: {URL}\nsize: {path.stat().st_size}\nsha256: {digest.hexdigest()}\n"

        # 이전 기록이 있으면 같은 파일인지 확인해요.
        if RECORD.exists() and RECORD.read_text().split("files:")[0] != record:
            raise SystemExit(f"downloaded file differs from {RECORD}:\n{record}")

        with zipfile.ZipFile(path) as archive:
            archive.extractall(DATA)
            files = [f"  {info.file_size:>11} {info.filename}" for info in archive.infolist()
                     if not info.is_dir()]

    RECORD.parent.mkdir(exist_ok=True)
    RECORD.write_text(record + "files:\n" + "\n".join(files) + "\n")
    print(RECORD.read_text())


if __name__ == "__main__":
    main()
