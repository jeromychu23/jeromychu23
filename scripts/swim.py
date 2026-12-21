"""Reuse snk's timed head and tail paths, including its grid-clearing schedule."""
import re
from pathlib import Path
from sys import argv
from fish import FRAMES, PALETTE


def sprite(frame):
    shapes = []
    for key, color in PALETTE.items():
        commands = []
        for y, row in enumerate(frame):
            for match in re.finditer(key + '+', row):
                width = len(match.group())
                commands.append(f'M{match.start()} {y}h{width}v1h-{width}z')
        shapes.append(f'<path fill="{color}" d="{"".join(commands)}"/>')
    return ''.join(shapes)


def swim(svg):
    if 'class="s s0"' not in svg or '.s.s0{' not in svg:
        raise ValueError("Missing snk head animation")
    svg = re.sub(r'viewBox="[^"]+" width="880" height="192"',
                 'viewBox="-52 -56 952 232" width="952" height="232"', svg)
    svg = re.sub(r'<rect class="s s\d+"[^>]+/>', '', svg)
    bubbles = ''.join(
        f'<g class="s s{n}"><circle cx="8" cy="8" r="{r}" fill="#73cafa" stroke="#3264ad"/>'
        f'<circle cx="7" cy="6" r="{r/3}" fill="white"/></g>'
        for n, r in [(3, 3), (2, 4), (1, 5)]
    )
    frames = ''.join(f'<g class="pose{n}">{sprite(frame)}</g>' for n, frame in enumerate(FRAMES))
    art = f"""<style>
    @keyframes step{{0%,49.99%{{opacity:1}}50%,100%{{opacity:0}}}}
    .pose0,.pose1{{animation:step 360ms steps(1) infinite}}
    .pose1{{animation-delay:-180ms;opacity:0}}
    </style>{bubbles}<g class="s s0"><g transform="translate(-12 -21)" shape-rendering="crispEdges">{frames}</g></g>"""
    return svg.replace('</svg>', art + '</svg>')


if __name__ == '__main__':
    for source in map(Path, argv[1:]):
        source.with_name(source.name.replace('snake-', 'fish-')).write_text(swim(source.read_text()))
