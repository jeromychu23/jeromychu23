"""大肥魚 — left half of each pixel row, mirrored around the hood seam."""
PALETTE = dict(
    k='#171e46', b='#36619f', s='#6299d2', l='#96cffa', w='#fffaff',
    h='#35386d', a='#505793', v='#767ec4', f='#ffe6df', p='#ff9eaf',
    e='#2444a1', i='#53caff', d='#22447b', t='#cee6ff',
)

HALF = """
................kkkk
.............kkkllll
...........kkllsssss
.........kkllsssssss
........klssssssssss
.......klssssssskkkk
......klsssssskkwwww
.....klsskksskwwwwkk
.....ksskwkskwwwkkhh
....klsskkkskwkwhhha
....ksssssskwwkhhhaa
...kssdksskwkkhhaaaa
..ksssssskwwkhhaaaav
.ksssbddskwkhhaavaaa
ksssbssskwwkhhaaaaha
kbbbbbsskwwkhhaaafha
.kkkkbsskwhkhhaafffh
....kbsskwhkhhafffff
....kbbskwhkfhfkkkkf
.....kbdkwhkffkkweek
....kkddkwakffkewwek
...ksbkbkhakffkeeiek
...kbkwwkhakffkiiiik
....ktwtkhakppfkiikf
....kakkhaaakpffffff
...khaakhaaahkkfffff
...khaakhaaahbbkkkkk
..khaabkahahklsstwwt
..khaabkabhksslstkkb
.khaabkabhkslsswksww
.khaakabhkssssswkbbb
.kahkaabksssssstsssk
khakaabkssbssswwwsss
kakaaabksssbssstssss
kkhaabkswtssbsssssbb
khaabkswwwssbssssbss
kabbksssstssbssssbss
.kkbkbbbbbbkbsssssss
...kkttttkkkbbbbbbbb
....kkkkkk.kdddddddd
...........kkkkkkkkk
............kfffffk.
............kpppppk.
...........kwwwwwwwk
...........ktwwttwtk
............kbbssbk.
............kswwssk.
............kbbbbbk.
.............kkkkk..
""".split()


def pose(step):
    rows = [row + row[::-1] for row in HALF]
    assert all(len(row) == 40 for row in rows)
    for y in range(18, 24):
        half = rows[y][:14] + rows[y][15:20] + "f"
        rows[y] = half + half[::-1]
    rows[24] = rows[24][:19] + 'pp' + rows[24][21:]
    # Lift alternate boots and sway the long locks of hair.
    for y in range(41, len(rows)):
        rows[y] = rows[y][:20] + (rows[y+1][20:] if y+1 < len(rows) else '.'*20)
    for y in range(31, 39):
        rows[y] = '.' + rows[y][0:4] + rows[y][5:]
    if step:
        return [row[::-1] for row in rows]
    return rows


FRAMES = [pose(0), pose(1)]
