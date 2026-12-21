"""Follow snk's animation using the original character sheet, embedded offline."""
import base64
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

ART = Path(__file__).resolve().parents[1] / 'art'


# Paths in the original PNG coordinates. Draw the hoodie last so it covers
# the hip joints and the tail stays in front of the boots in the rear view.
PARTS = {
    'front': (435, 564,
              'M150 449 Q182 454 214 454 V564 H150 L143 480Z',
              'M214 454 Q246 454 274 449 L285 480 V564 H214Z'),
    'back': (410, 565,
             'M145 450 L196 455 L204 465 V565 H133 L134 476 L151 473Z',
             'M204 464 Q226 486 269 493 L267 565 H204Z'),
    'left': (343, 546,
             'M91 434 Q122 436 160 432 L157 449 L176 470 L165 546 H69 L73 490 L101 461Z'),
}


STRIDE_MS = 720


def move(kind, values, content, period=STRIDE_MS):
    sequence = ';'.join(values)
    return (f'<g transform="{kind}({values[0]})">'
            f'<animateTransform attributeName="transform" type="{kind}" '
            f'values="{sequence}" dur="{period}ms" repeatCount="indefinite"/>'
            f'{content}</g>')


# Shoulder, sleeve outline, and the hair or jacket revealed by a moving arm.
# All coordinates are local to the corresponding original PNG.
ARMS = {
    'front': [
        ('139 322', 'M127 317 Q149 308 158 338 L136 421 Q133 430 126 430 L116 440 L91 436 L80 416 Q73 402 87 380Z'),
        ('289 322', 'M300 317 Q281 308 268 339 L288 422 Q295 432 301 430 L312 440 L336 435 L346 412 Q350 396 336 377Z'),
    ],
    'back': [
        ('136 316', 'M129 296 Q151 306 147 348 L122 424 L107 434 L88 438 L67 413 Q55 396 70 376Z'),
        ('277 316', 'M284 296 Q262 306 265 348 L289 424 L305 434 L324 438 L344 413 Q356 396 342 376Z'),
    ],
    'left': [
        ('136 312', 'M105 325 Q116 285 147 294 Q166 299 167 328 L176 389 Q178 405 162 410 L158 418 L148 425 L117 424 L110 419 L110 410 Q92 405 96 386Z'),
    ],
}


def arms(name):
    clips, moving, backing = '', '', ''
    for index, (pivot, path) in enumerate(ARMS[name]):
        key = f'{name}-arm-{index}'
        clips += f'<clipPath id="{key}"><path d="{path}"/></clipPath>'
        sleeve = f'<g clip-path="url(#{key})"><use xlink:href="#sheet-{name}"/></g>'
        if name == 'left':
            # At heel strike the near arm trails the forward leg.
            angles = [-17, -14, -2, 11, 17, 14, 2, -11, -17]
            backing += ('<path fill="#6194cb" d="M108 329Q132 300 159 320L175 400'
                        'Q159 423 112 416L94 396Z"/>'
                        '<path fill="#497ab5" d="M108 410H163V426H108Z"/>')
        else:
            # Foreshorten the swing in the front and rear projections.
            sign = 1 if index == 0 else -1
            angles = [sign * a for a in (0, -3, -5, -4, 0, 5, 8, 6, 0)]
            lifts = [0, -3, -4, -3, 0, -6, -11, -7, 0]
            if index == 1:
                angles = angles[4:] + angles[1:5]
                lifts = lifts[4:] + lifts[1:5]
            sleeve = move('translate', [f'0 {y}' for y in lifts], sleeve)
            backing += f'<path fill="#485e99" stroke="#2e4077" stroke-width="1.5" d="{path}"/>'
        moving += move('rotate', [f'{a} {pivot}' for a in angles], sleeve)
    return clips, backing + moving


def pose(name):
    width, height, *cuts = PARTS[name]
    png = base64.b64encode((ART / f'{name}.png').read_bytes()).decode()
    image = (f'<image id="sheet-{name}" width="{width}" height="{height}" '
             f'xlink:href="data:image/png;base64,{png}"/>')
    # A single outer contour avoids overlapping holes at the leg seam.
    hem = {
        'front': 'H285 V480 L274 449 Q214 459 150 449 L143 480 V564',
        'back': 'H269 V493 Q226 486 196 455 L145 450 L151 473 L134 476 V565',
        'left': 'H165 L176 470 L157 449 L160 432 Q122 436 91 434 L101 461 L73 490 L69 546',
    }[name]
    body = f'M0 0 H{width} V{height} {hem} H0Z'
    layers = []
    for index, path in enumerate([body, *cuts]):
        key = f'{name}-cut-{index}'
        image += f'<clipPath id="{key}"><path d="{path}"/></clipPath>'
        layers.append(f'<g clip-path="url(#{key})"><use xlink:href="#sheet-{name}"/></g>')

    if name == 'left':
        # The side view has only one unobstructed boot. Offset its second
        # instance by half a stride and shade it to indicate depth.
        boot = layers[1]
        far = move('rotate', ['-23 126 436', '0 126 436', '23 126 436',
                              '4 126 436', '-23 126 436'], boot)
        near = move('rotate', ['23 126 436', '4 126 436', '-23 126 436',
                               '0 126 436', '23 126 436'], boot)
        far = move('translate', ['0 -5', '0 -22', '0 -5', '0 0', '0 -5'], far)
        near = move('translate', ['0 -5', '0 0', '0 -5', '0 -22', '0 -5'], near)
        legs = f'<g opacity=".90">{far}</g>{near}'
    else:
        legs = move('translate', ['0 -3', '-3 -31', '0 -3', '0 0', '0 -3'], layers[1])
        legs += move('translate', ['0 -3', '0 0', '0 -3', '3 -31', '0 -3'], layers[2])
    clips, sleeves = arms(name)
    image += clips
    character = move('translate', ['0 0', '0 -10', '0 0'],
                     legs + layers[0] + sleeves, STRIDE_MS // 2)
    scale = 66 / height
    x = (52 - width * scale) / 2
    return (image + f'<g id="pose-{name}" transform="translate({x} 0) scale({scale})">'
            f'{character}</g>')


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
