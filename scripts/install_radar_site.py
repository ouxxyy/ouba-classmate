"""Install a stream of static files on the configured mirror. Run via SSH on the host."""
import os
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile

def main(target):
    if not (target/"index.html").is_file():
        raise ValueError("Existing mirror root is missing")
    with tempfile.TemporaryDirectory(prefix=".radar-stage-",dir=target.parent) as tmp:
        stage=Path(tmp)
        with tarfile.open(mode="r|gz",fileobj=sys.stdin.buffer) as tar:
            for entry in tar:
                if entry.isdir():continue
                rel=Path(entry.name)
                if not entry.isfile() or rel.is_absolute() or ".." in rel.parts:raise ValueError("Unexpected archive entry")
                path=stage/rel
                path.parent.mkdir(exist_ok=True,parents=True)
                with tar.extractfile(entry) as src, path.open("wb") as dst:shutil.copyfileobj(src,dst)
                path.chmod(0o644)
        paths=[p.relative_to(stage) for p in stage.rglob("*") if p.is_file()]
        for rel in ("index.html","radar/api/latest.json","radar/feed.xml","radar/openapi.json","sitemap.xml"):
            if not (stage/rel).is_file():raise ValueError("Incomplete build: "+rel)
        for rel in sorted(paths,key=lambda p:(p==Path("index.html"),p.suffix==".html",str(p))):
            dest=target/rel
            if target not in dest.resolve().parents:raise ValueError("Unexpected target path")
            dest.parent.mkdir(parents=True,exist_ok=True)
            os.replace(stage/rel,dest)
        # Remove only generated detail pages that no longer meet the sample threshold.
        for category in ("salary","employers"):
            for old in (target/"radar"/category).glob("*/index.html"):
                if old.relative_to(target) not in paths and "AI职场雷达" in old.read_text():
                    old.unlink()

if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
