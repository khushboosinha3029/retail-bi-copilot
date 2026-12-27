"""Build the versioned, attributed CSV from the original public UCI workbook."""
from pathlib import Path
import hashlib, json, argparse, tempfile, urllib.request, zipfile
from copilot.data import ROOT, read_source, clean

URL="https://archive.ics.uci.edu/static/public/352/online%2Bretail.zip"

def prepare(source: Path, output: Path):
    frame,audit=clean(read_source(source))
    output.mkdir(parents=True,exist_ok=True)
    frame.to_csv(output/"online_retail_clean.csv.gz",index=False,compression={"method":"gzip","mtime":0})
    audit.update({"source":"Chen, D. (2015), Online Retail, UCI Machine Learning Repository",
        "doi":"10.24432/C5BW33","license":"CC BY 4.0",
        "source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
        "start":frame.day.min(),"end":frame.day.max(),"compressed_csv_sha256":hashlib.sha256((output/"online_retail_clean.csv.gz").read_bytes()).hexdigest()})
    (output/"audit.json").write_text(json.dumps(audit,indent=2)+"\n")
    print(json.dumps(audit,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,help="Path to downloaded Online Retail.xlsx or raw CSV")
    p.add_argument("--output",type=Path,default=ROOT/"data")
    args=p.parse_args()
    if args.source:
        prepare(args.source,args.output)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"download.zip"
            urllib.request.urlretrieve(URL,dest)
            with zipfile.ZipFile(dest) as z:
                xlsx=Path(tmp)/"Online Retail.xlsx"
                xlsx.write_bytes(z.read("Online Retail.xlsx"))
            prepare(xlsx,args.output)
