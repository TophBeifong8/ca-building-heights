"""Download the Bishkek building heights from Watson et al. (2022)."""
import zipfile

from cabh.config import load_config
from cabh.download import download

URL = "https://zenodo.org/records/6619130/files/ZENODO_published.zip?download=1"
MD5 = "a136da9653c50bf0fa856acb389b93ee"  # from the Zenodo record

cfg = load_config()
out = cfg["data_dir"] / "raw" / "watson2022"
zip_path = download(URL, out / "ZENODO_published.zip", md5=MD5)

with zipfile.ZipFile(zip_path) as z:
    # the trained model (330 MB) is not needed here
    names = [n for n in z.namelist() if n != "trained_rcnn.zip"]
    z.extractall(out, members=names)
print("done:", out)
