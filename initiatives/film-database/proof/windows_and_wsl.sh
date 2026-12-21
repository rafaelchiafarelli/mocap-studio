D=/mnt/g/mocap-studio-downloads/scratch-film-db; cd $D
PY=/mnt/g/mocap-studio-downloads/apps/python/3.12.10/tools/python.exe; V=~/.local/share/mocap-storyboard/venv/bin/python
W='G:\mocap-studio-downloads\scratch-film-db\lib;G:\mocap-studio-downloads\scratch-film-db\code'
PYTHONPATH=code $V - <<'X'
import sys; sys.argv=['x','--none']; sys.path.insert(0,'.')
import two_writers as t
from mocap_contracts import db
with db.open('w/m.sqlite') as d: d.requests.create(t.request('request-w-1'))
X
WSLENV=PYTHONPATH PYTHONPATH="$W" timeout 40 $PY two_writers.py --job count_checked w/m.sqlite 150 w/m.log > w/win.txt 2>&1 &
PYTHONPATH=code timeout 40 $V two_writers.py --job count_checked w/m.sqlite 150 w/m.log > w/wsl.txt 2>&1 &
wait
PYTHONPATH=code $V -c "
from mocap_contracts import db
import sqlite3
print('integrity', sqlite3.connect('w/m.sqlite').execute('pragma integrity_check').fetchone())
with db.open('w/m.sqlite') as d: print('kept', d.requests.read('request-w-1').what,'of 300')"
cat w/m.log; tail -1 w/win.txt; tail -1 w/wsl.txt
