from pathlib import Path
import sys, subprocess, json

root = Path(__file__).resolve().parents[1]
if not (root / '制作总控/studio.sqlite3').exists():
    subprocess.run([sys.executable, '-B', str(root / 'examples/init_demo.py')], check=True)
tools = root / 'local-tools'
config = dict(command=sys.executable, args=['-E','-s','-B',str(tools / 'agent_mcp.py')])
(tools / 'animation-studio.mcp.json').write_text(json.dumps({'mcpServers':{'animation_studio':config}}), encoding='utf-8')
