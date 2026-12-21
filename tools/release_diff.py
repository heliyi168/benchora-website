#!/usr/bin/env python3
"""Generate a machine-readable release diff against a Git baseline."""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".svg"}

class RefParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.refs=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag == "a" and a.get("href"): self.refs.append(a["href"])
        for key in ("src", "poster", "data"):
            if a.get(key) and tag in {"img","script","source","video","audio","iframe","object","embed","input"}:
                self.refs.append(a[key])
        if tag in {"img","source"} and a.get("srcset"):
            self.refs.extend(x.strip().split()[0] for x in a["srcset"].split(",") if x.strip())

def git(args: list[str], check=True) -> str:
    p=subprocess.run(["git",*args],cwd=ROOT,text=True,capture_output=True)
    if check and p.returncode: raise RuntimeError(p.stderr.strip() or "git command failed")
    return p.stdout

def baseline_files(ref: str) -> dict[str, bytes]:
    names=git(["ls-tree","-r","--name-only",ref,"site"]).splitlines()
    out={}
    for name in names:
        if name.startswith("site/"):
            p=subprocess.run(["git","show",f"{ref}:{name}"],cwd=ROOT,capture_output=True)
            if p.returncode == 0: out[name[5:]]=p.stdout
    return out

def baseline_dir_files(directory: Path) -> dict[str, bytes]:
    site_dir=directory / "site"
    if not site_dir.is_dir(): raise RuntimeError(f"baseline directory has no site/ folder: {site_dir}")
    return {p.relative_to(site_dir).as_posix():p.read_bytes() for p in site_dir.rglob("*") if p.is_file()}

def extract_refs(raw: bytes) -> set[str]:
    parser=RefParser()
    try: parser.feed(raw.decode("utf-8"))
    except UnicodeDecodeError: return set()
    return set(parser.refs)

def local_target(ref: str, page: Path) -> Path | None:
    if not ref or ref.startswith(("#","mailto:","tel:","javascript:","data:","blob:","//")): return None
    u=urlsplit(ref)
    if u.scheme or u.netloc or not u.path: return None
    decoded=unquote(u.path)
    return (SITE / decoded.lstrip("/")) if decoded.startswith("/") else (page.parent / decoded)

def invalid_links() -> list[dict]:
    bad=[]
    for page in sorted(SITE.rglob("*.html")):
        for ref in extract_refs(page.read_bytes()):
            target=local_target(ref,page)
            if target is not None and not target.resolve().is_relative_to(SITE.resolve()):
                bad.append({"page":page.relative_to(SITE).as_posix(),"reference":ref,"reason":"escapes_publish_root"})
            elif target is not None and not target.exists():
                bad.append({"page":page.relative_to(SITE).as_posix(),"reference":ref,"reason":"missing_local_target"})
    return bad

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--base-ref",default="HEAD^")
    ap.add_argument("--base-dir",help="Optional extracted previous release root containing site/ (takes precedence over Git)")
    ap.add_argument("--output",default="tools/build-summary.json")
    args=ap.parse_args()
    base={}; baseline_available=False; baseline_error=None
    try:
        if args.base_dir:
            base=baseline_dir_files(Path(args.base_dir).resolve()); baseline_available=True
        else:
            base=baseline_files(args.base_ref); baseline_available=True
    except Exception as exc: baseline_error=str(exc)

    current={p.relative_to(SITE).as_posix():p.read_bytes() for p in SITE.rglob("*") if p.is_file()}
    current_pages={k:v for k,v in current.items() if k.endswith(".html")}
    base_pages={k:v for k,v in base.items() if k.endswith(".html")}
    changed=[]
    for name in sorted(set(current_pages)|set(base_pages)):
        old,new=base_pages.get(name),current_pages.get(name)
        if old != new:
            changed.append({"page":name,"change":"added" if old is None else "removed" if new is None else "modified",
                            "old_sha256":hashlib.sha256(old).hexdigest() if old is not None else None,
                            "new_sha256":hashlib.sha256(new).hexdigest() if new is not None else None})

    old_links=set().union(*(extract_refs(v) for v in base_pages.values())) if base_pages else set()
    new_links=set().union(*(extract_refs(v) for v in current_pages.values())) if current_pages else set()
    image_changes=[]
    old_images={k:v for k,v in base.items() if Path(k).suffix.lower() in IMAGE_EXTS}
    new_images={k:v for k,v in current.items() if Path(k).suffix.lower() in IMAGE_EXTS}
    for name in sorted(set(old_images)|set(new_images)):
        old,new=old_images.get(name),new_images.get(name)
        old_size=len(old) if old is not None else None; new_size=len(new) if new is not None else None
        if old_size != new_size:
            image_changes.append({"path":name,"old_bytes":old_size,"new_bytes":new_size,
                                  "delta_bytes":(new_size or 0)-(old_size or 0),
                                  "change":"added" if old is None else "removed" if new is None else "resized"})

    try: commit=git(["rev-parse","HEAD"]).strip()
    except Exception: commit=None
    report={
      "schema_version":"1.0",
      "generated_at":datetime.now(timezone.utc).isoformat(),
      "commit":commit,
      "baseline":{"ref":args.base_ref,"directory":Path(args.base_dir).name if args.base_dir else None,"available":baseline_available,"error":baseline_error},
      "changed_pages":changed,
      "links":{"added":sorted(new_links-old_links) if baseline_available else [],
               "removed":sorted(old_links-new_links) if baseline_available else [],
               "invalid_local_links":invalid_links()},
      "image_size_changes":image_changes if baseline_available else [],
      "notes":["Link additions/removals are aggregated across HTML pages.",
               "External links are not probed; invalid_local_links covers local references only.",
               "No baseline means diff arrays are empty by design; current invalid local links are still checked."]
    }
    out=ROOT/args.output; out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}; baseline={'available' if baseline_available else 'unavailable'}; changed_pages={len(changed)}; invalid_local_links={len(report['links']['invalid_local_links'])}")
    return 1 if report["links"]["invalid_local_links"] else 0

if __name__ == "__main__": raise SystemExit(main())
