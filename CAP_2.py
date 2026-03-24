import re
import os
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class Action:
    text: str
    target: str


@dataclass
class Room:
    title: str
    label: str
    description: str
    actions: list[Action] = field(default_factory=list)


def parse_game_md(path: str) -> dict[str, Room]:
    rooms: dict[str, Room] = {}
    current: Optional[Room] = None
    desc_lines: list[str] = []

    RE_TITLE  = re.compile(r'^#\s+(.+)')
    RE_LABEL  = re.compile(r'^label:\s*(\S+)')
    RE_ACTION = re.compile(r'^\d+\.\s+\[(.+?)\]\((\S+?)\)')

    def save_current():
        if current:
            current.description = ' '.join(desc_lines).strip()
            rooms[current.label] = current

    for raw_line in Path(path).read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if m := RE_TITLE.match(line):
            save_current()
            current = Room(title=m.group(1), label='', description='')
            desc_lines = []
        elif m := RE_LABEL.match(line):
            if current:
                current.label = m.group(1)
        elif m := RE_ACTION.match(line):
            if current:
                current.actions.append(Action(text=m.group(1), target=m.group(2)))
        elif line and current and current.label:
            desc_lines.append(line)

    save_current()
    return rooms


def generate_dot(rooms: dict[str, Room]) -> str:
    lines = [
        'digraph game {',
        '    rankdir=LR;',
        '    node [shape=box, style=filled, fillcolor=lightyellow, fontname="Arial"];',
    ]
    for label, room in rooms.items():
        lines.append(f'    {label} [label="{room.title}"];')
    for label, room in rooms.items():
        for action in room.actions:
            lines.append(f'    {label} -> {action.target} [label="{action.text[:20]}"];')
    lines.append('}')
    return '\n'.join(lines)


HTML_TEMPLATE = '''\
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Текстовая игра</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Georgia', serif;
      background: #1a1a2e; color: #e0e0e0;
      min-height: 100vh; display: flex;
      justify-content: center; align-items: center;
    }}
    #game {{
      max-width: 680px; width: 95%;
      background: #16213e; border: 1px solid #0f3460;
      border-radius: 12px; padding: 2.5rem;
      box-shadow: 0 8px 40px rgba(0,0,0,0.6);
    }}
    h1 {{
      font-size: 1.6rem; color: #e94560;
      margin-bottom: 1.2rem; border-bottom: 1px solid #0f3460;
      padding-bottom: 0.6rem;
    }}
    #description {{
      line-height: 1.8; margin-bottom: 2rem;
      color: #c0c0d0; font-size: 1.05rem;
    }}
    .action-btn {{
      display: block; width: 100%; padding: 0.8rem 1.2rem;
      margin-bottom: 0.7rem; background: #0f3460;
      border: 1px solid #e94560; border-radius: 6px;
      color: #e0e0e0; font-size: 1rem; cursor: pointer;
      text-align: left; transition: background 0.2s;
    }}
    .action-btn:hover {{ background: #e94560; color: #fff; }}
    .action-btn::before {{ content: attr(data-num) ". "; color: #e94560; font-weight: bold; }}
    .action-btn:hover::before {{ color: #fff; }}
    #map-section {{
      margin-top: 2rem; border-top: 1px solid #0f3460; padding-top: 1.5rem;
    }}
    #map-section summary {{
      color: #888; cursor: pointer; font-size: 0.9rem;
    }}
    #dot-output {{
      background: #0d1b2a; padding: 1rem;
      border-radius: 6px; margin-top: 0.8rem;
      font-family: monospace; font-size: 0.8rem;
      color: #7fdbca; white-space: pre; overflow-x: auto;
    }}
  </style>
</head>
<body>
<div id="game">
  <h1 id="room-title"></h1>
  <div id="description"></div>
  <div id="actions"></div>
  <details id="map-section">
    <summary>🗺 Карта мира (Graphviz DOT)</summary>
    <pre id="dot-output">{dot_code}</pre>
  </details>
</div>
<script>
const ROOMS = {rooms_json};
const START = {start_label};

function showRoom(label) {{
  const room = ROOMS[label];
  if (!room) {{ alert('Комната не найдена: ' + label); return; }}
  document.getElementById('room-title').textContent = room.title;
  document.getElementById('description').textContent = room.description;
  const actionsEl = document.getElementById('actions');
  actionsEl.innerHTML = '';
  room.actions.forEach((action, idx) => {{
    const btn = document.createElement('button');
    btn.className = 'action-btn';
    btn.dataset.num = idx + 1;
    btn.textContent = action.text;
    btn.onclick = () => showRoom(action.target);
    actionsEl.appendChild(btn);
  }});
  history.replaceState(null, '', '#' + label);
}}

const startRoom = location.hash.slice(1) || START;
showRoom(startRoom);
</script>
</body>
</html>
'''


def generate_html_project(rooms: dict[str, Room], output_dir: str, start_label: str = None) -> str:
    os.makedirs(output_dir, exist_ok=True)

    if start_label is None:
        start_label = next(iter(rooms))

    world = {
        label: {
            'title': room.title,
            'description': room.description,
            'actions': [{'text': a.text, 'target': a.target} for a in room.actions]
        }
        for label, room in rooms.items()
    }

    dot_code = generate_dot(rooms)
    html = HTML_TEMPLATE.format(
        rooms_json=json.dumps(world, ensure_ascii=False, indent=2),
        start_label=json.dumps(start_label),
        dot_code=dot_code,
    )

    out_path = os.path.join(output_dir, 'index.html')
    Path(out_path).write_text(html, encoding='utf-8')

    dot_path = os.path.join(output_dir, 'game_world.dot')
    Path(dot_path).write_text(dot_code, encoding='utf-8')

    return out_path


if __name__ == '__main__':
    rooms = parse_game_md('game.md')
    out = generate_html_project(rooms, 'game_html', start_label='start')
    print(f'HTML-проект создан: {out}')
    print(f'DOT-файл карты:     game_html/game_world.dot')