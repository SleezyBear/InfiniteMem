import runpy, sys
from pathlib import Path
sys.path.extend([str(Path.cwd()), str(Path('src').resolve()), str(Path('.venv/Lib/site-packages').resolve())])
module = sys.argv[1]
sys.argv = [module, *sys.argv[2:]]
runpy.run_module(module, run_name='__main__')
