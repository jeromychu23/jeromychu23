"""Follow snk's animation using the original character sheet, embedded offline."""
import base64
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

ART = Path(__file__).resolve().parents[1] / 'art'


def pose(name):
    png = base64.b64encode((ART / f'{name}.png').read_bytes()).decode()
    return (f'<image id="pose-{name}" width="52" height="66" '
            f'preserveAspectRatio="xMidYMid meet" xlink:href="data:image/png;base64,{png}"/>')


def directions(svg):
    # snk groups repeated coordinates under comma-separated percentages.
    body = svg.split('@keyframes s0{', 1)[1].split('}.s.s0', 1)[0]
    positions = {}
    for times, x, y in re.findall(r'([0-9.,%]+)\{transform:translate\((-?\d+)px,(-?\d+)px\)\}', body):
        for t in times.split(','):
            positions[float(t.rstrip('%'))] = int(x), int(y)
    if 0 not in positions or len(positions) < 2:
        raise ValueError('Missing snake movement keyframes')
    positions.setdefault(100, positions[0])
    points = sorted(positions.items())
    turns = {}
    facing = 'front'
    for (t, (x, y)), (_, (nx, ny)) in zip(points, points[1:]):
        if ny != y:
            facing = 'back' if ny < y else 'front'
        elif nx != x:
            facing = 'left' if nx < x else 'right'
        if not turns or facing != turns[next(reversed(turns))]:
            turns[t] = facing
    return turns


def swim(svg):
    turns = directions(svg)
    duration = re.search(r'\.s\{[^}]*?(\d+ms)', svg)[1]
    styles, views = [], []
    for side in ('front', 'back', 'left', 'right'):
        frames = ''.join(f'{t:g}%{{opacity:{int(f == side)}}}' for t, f in turns.items())
        initial = int(side == turns[0])
        styles.append(f'@keyframes show{side}{{{frames}100%{{opacity:{initial}}}}}')
        styles.append(f'.{side}{{opacity:{initial};animation:show{side} {duration} steps(1,end) infinite}}')
        source = 'left' if side == 'right' else side
        mirror = ' transform="translate(52 0) scale(-1 1)"' if side == 'right' else ''
        views.append(f'<g class="{side}"><use xlink:href="#pose-{source}"{mirror}/></g>')

    svg = svg.replace('<svg ', '<svg xmlns:xlink="http://www.w3.org/1999/xlink" ', 1)
    svg = re.sub(r'viewBox="[^"]+" width="880" height="192"',
                 'viewBox="-52 -56 952 232" width="952" height="232"', svg)
    svg = re.sub(r'<rect class="s s\d+"[^>]+/>', '', svg)
    bubbles = ''.join(
        f'<g class="s s{n}"><circle cx="8" cy="8" r="{r}" fill="#73cafa" stroke="#3264ad"/>'
        f'<circle cx="7" cy="6" r="{r/3}" fill="white"/></g>'
        for n, r in [(3, 3), (2, 4), (1, 5)]
    )
    art = f"""<style>{''.join(styles)}</style>
    <defs>{pose('front')}{pose('back')}{pose('left')}</defs>
    {bubbles}<g class="s s0"><g transform="translate(-18 -25)">{''.join(views)}</g></g>"""
    result = svg.replace('</svg>', art + '</svg>')
    ElementTree.fromstring(result)
    return result


if __name__ == '__main__':
    for source in map(Path, sys.argv[1:]):
        source.with_name(source.name.replace('snake-', 'fish-')).write_text(swim(source.read_text()))
