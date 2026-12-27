from pathlib import Path
import tempfile
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'Data'; UNITY = ROOT / 'Unity/Assets/Kagami'; WEB = ROOT / 'Web'
CACHE = Path(tempfile.gettempdir()) / 'kagami-cache'; CACHE.mkdir(exist_ok=True)
